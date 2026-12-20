"""Evidence from actual assignments and measured counterfactual schedules."""

from dataclasses import dataclass, replace

from .models import check
from .scheduler import schedule


@dataclass(frozen=True)
class Reason:
    code: str
    task: str
    related: tuple[str, ...]
    units: tuple[str, ...]
    start: int
    end: int
    seconds: int
    message: str


def explain(graph, k, candidate, reserve, transition, breaks, reference):
    evidence = []
    previous = {}
    rows = {r.task_id: r for r in candidate.plan.tasks}
    for key, r in rows.items():
        t = graph.tasks[key]
        dish = candidate.dishes[t.recipe_id]
        ready = max([k.start, *(rows[p].finish for p in t.parents)])

        def add(code, a, b, message, related=(), units=(), key=key):
            evidence.append(Reason(code, key, related, units, a, b, b - a, message))

        if t.parents:
            add(
                "DEPENDENCY_WAIT",
                k.start,
                ready,
                f"All prerequisites finish by {ready}.",
                t.parents,
            )
        if not t.cooks:
            add(
                "PASSIVE_COOKING",
                r.start,
                r.finish,
                "No cook reserved during this step.",
                units=r.equipment_ids,
            )
        for u in r.cook_ids + r.equipment_ids:
            cook = u in r.cook_ids
            if u in previous:
                old = previous[u]
                if old.finish > ready:
                    add(
                        "COOK_UNAVAILABLE" if cook else "EQUIPMENT_UNAVAILABLE",
                        max(ready, old.start),
                        old.finish,
                        f"{u} occupied by {old.task_id} until {old.finish}.",
                        (old.task_id,),
                        (u,),
                    )
                    if old.finish == r.start:
                        add(
                            "RESOURCE_CONFLICT",
                            max(ready, old.start),
                            r.start,
                            "Assignment starts at the previous release.",
                            (old.task_id,),
                            (u,),
                        )
                if cook and transition:
                    add(
                        "TRANSITION_ALLOWANCE",
                        old.finish,
                        old.finish + transition,
                        f"{u} has a planned handoff.",
                        (old.task_id,),
                        (u,),
                    )
                ready = max(ready, old.finish + (transition if cook else 0))
            for a, b in breaks.get(u, ()):
                if b <= r.start and b > ready:
                    add(
                        "USER_BREAK" if cook else "EQUIPMENT_UNAVAILABLE",
                        a,
                        b,
                        f"{u} unavailable through {b}.",
                        units=(u,),
                    )
                    ready = b
            previous[u] = r
        if r.start > ready and candidate.plan.strategy.startswith("backward"):
            add(
                "INTENTIONAL_WAIT",
                ready,
                r.start,
                f"Latest placement leaves {r.start - ready}s before {t.name}.",
            )
        if reference.get(key) == r:
            add(
                "SCHEDULE_STABILITY",
                r.start,
                r.finish,
                "Accepted interval and units retained.",
            )
        if dish["finish"] == r.finish:
            add(
                "DEADLINE_PRIORITY",
                min(dish["deadline"], dish["ready"]),
                max(dish["deadline"], dish["ready"]),
                f"Ready at {dish['ready']}, deadline {dish['deadline']}, late by {dish['late']}s.",
            )
            if reserve:
                kept = min(reserve, max(0, dish["slack"]))
                add(
                    "MEAL_BUFFER",
                    dish["ready"],
                    dish["ready"] + kept,
                    f"{kept}s of {reserve}s recommended reserve available.",
                )
            add(
                "FRESHNESS_PREFERENCE",
                r.finish,
                r.finish + dish["wait"],
                f"Selected service {dish['serving']}, wait {dish['wait']}s, preference excess {dish['penalty']}s.",
            )
    return evidence


def compare_kitchens(recipes, k, alternatives):
    check(len(alternatives) <= 8, "At most eight alternatives")
    results = []
    for cooks, burners in [(k.cooks, k.burners), *alternatives]:
        config = replace(k, cooks=cooks, burners=burners)
        plan = schedule(recipes, config).best
        if not results:
            baseline = plan.makespan
        delta = baseline - plan.makespan
        message = (
            f"Estimated preparation changes by {-delta:+d}s from baseline."
            if delta
            else "No measured duration improvement."
        )
        results.append(
            {
                "cooks": cooks,
                "burners": burners,
                "duration": plan.makespan,
                "saved": delta,
                "delay": plan.delay,
                "completion": plan.completion,
                "utilization": plan.utilization,
                "message": message,
            }
        )
    lookup = {(r["cooks"], r["burners"]): r["duration"] for r in results}
    for r in results:
        c, b = r["cooks"], r["burners"]
        gains = {
            kind: r["duration"] - lookup[pair]
            for kind, pair in (("cook", (c + 1, b)), ("burner", (c, b + 1)))
            if pair in lookup
        }
        r["marginal"] = gains
        best = max(gains.values(), default=0)
        r["likely_limit"] = [
            kind for kind, gain in gains.items() if gain == best and gain > 0
        ]
    return results
