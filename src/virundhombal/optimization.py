"""Pre-cooking search. Times and all duration objectives are integer seconds."""

from dataclasses import dataclass, replace
from enum import StrEnum
from itertools import pairwise

from .buffers import adjust
from .contracts import BufferConfig
from .graph import Graph
from .models import ScheduleResult, check, count
from .scheduler import schedule, simulate
from .validation import validate


class Mode(StrEnum):
    BALANCED = "BALANCED"
    FASTEST = "FASTEST"
    FRESHNESS_FIRST = "FRESHNESS_FIRST"
    STABLE_RECOVERY = "STABLE_RECOVERY"


@dataclass(frozen=True)
class Preference:
    serving: int | None = None
    deadline: int | None = None
    window: int | None = None
    weight: int = 1
    rest: int = 0
    enabled: bool = True

    def __post_init__(self):
        count(self.weight)
        count(self.rest)
        for n in (self.serving, self.deadline, self.window):
            if n is not None:
                count(n)
        check(type(self.enabled) is bool, "Invalid preference")


def freshness(recipe, p, finish, deadline):
    due = deadline if p.deadline is None else p.deadline
    serving = due if p.serving is None else p.serving
    window = recipe.freshness_window if p.window is None else p.window
    wait = max(0, serving - finish)
    penalty = max(0, wait - window) if p.enabled and window is not None else 0
    ready = finish + p.rest
    return {
        "finish": finish,
        "ready": ready,
        "serving": serving,
        "deadline": due,
        "wait": wait,
        "penalty": penalty,
        "weighted": penalty * p.weight,
        "late": max(0, ready - due),
        "slack": due - ready,
        "earliest_service": max(ready, serving),
    }


@dataclass(frozen=True)
class Candidate:
    plan: ScheduleResult
    dishes: dict
    cooks: dict
    imbalance: int
    penalty: int
    violations: int
    lateness: int
    displacement: int
    changed: int
    first: int
    span: int
    deficit: int


@dataclass
class Optimization:
    mode: Mode
    best: Candidate
    candidates: list[Candidate]
    reserve: int
    bound: int
    swaps: int
    refinements: int
    rejected: list[str]
    explanations: list


def workload(rows, k, breaks, start, end):
    result = {}
    for uid in k.units["Cook"]:
        jobs = [r for r in rows if uid in r.cook_ids]
        active = sum(r.finish - r.start for r in jobs)
        reserved = sum(
            max(0, min(end, b) - max(start, a)) for a, b in breaks.get(uid, ())
        )
        available = end - start - reserved
        result[uid] = {
            "active": active,
            "tasks": len(jobs),
            "break": reserved,
            "available": available,
            "idle": available - active,
            "utilization": 100 * active / available if available else 0,
        }
    return result


def choose_units(task, row, inventory, limits, breaks, anchor, reverse):
    """Prefer the original assignment on ties, allowing substitutions during outages."""
    allocation = {}
    for kind, n in task.demand.items():
        choices = []
        for u in inventory[kind]:
            t = limits.get(u, anchor)
            t = min(anchor, t) if reverse else max(anchor, t)
            for a, b in sorted(breaks.get(u, ()), reverse=reverse):
                if reverse and t > b and t - task.duration >= b:
                    break
                if reverse and t > a and t - task.duration < b:
                    t = a
                if not reverse and t < b and t + task.duration > a:
                    t = b
            choices.append((-t if reverse else t, u not in row.allocations[kind], u))
        allocation[kind] = tuple(x[2] for x in sorted(choices)[:n])
    return replace(row, allocations=allocation)


def retime(graph, k, rows, transition, breaks, targets=None):
    """Keep each unit's validated ordering. Reverse that order for latest placement."""
    reverse = targets is not None
    placed = {}
    limits = {}
    inventory = k.units
    for row in reversed(rows) if reverse else rows:
        key = row.task_id
        task = graph.tasks[key]
        if breaks:
            anchor = (
                min(
                    [
                        targets[task.recipe_id],
                        *(placed[c].start for c in graph.children[key]),
                    ]
                )
                if reverse
                else max([k.start, *(placed[p].finish for p in task.parents)])
            )
            row = choose_units(task, row, inventory, limits, breaks, anchor, reverse)
        units = row.cook_ids + row.equipment_ids
        if reverse:
            end = min(
                [
                    targets[task.recipe_id],
                    *(placed[c].start for c in graph.children[key]),
                    *(limits[u] for u in units if u in limits),
                ]
            )
            start = end - task.duration
        else:
            start = max(
                [
                    k.start,
                    *(placed[p].finish for p in task.parents),
                    *(limits[u] for u in units if u in limits),
                ]
            )
        pauses = sorted(
            (slot for u in units for slot in breaks.get(u, ())), reverse=reverse
        )
        for a, b in pauses:
            if start < b and start + task.duration > a:
                start = a - task.duration if reverse else b
        if start < k.start:
            return None
        end = start + task.duration
        placed[key] = replace(row, start=start, finish=end)
        for u in units:
            gap = transition if u in row.cook_ids else 0
            limits[u] = start - gap if reverse else end + gap
    return sorted(placed.values(), key=lambda r: (r.start, r.task_id))


def verify(recipes, k, plan, transition, breaks):
    errors = validate(recipes, k, plan)
    check(not errors, str(errors))
    for group in k.units.values():
        for u in group:
            slots = sorted(
                (r.start, r.finish)
                for r in plan.tasks
                if u in r.cook_ids + r.equipment_ids
            )
            gap = transition if u in k.units["Cook"] else 0
            check(
                all(a[1] + gap <= b[0] for a, b in pairwise(slots)), "Handoff collision"
            )
            check(
                all(y <= a or x >= b for x, y in slots for a, b in breaks.get(u, ())),
                "Unavailable unit",
            )


def evaluate(graph, k, rows, name, prefs, transition, breaks, reserve, reference):
    dishes = {}
    usage = {u: 0 for group in k.units.values() for u in group}
    for row in rows:
        rid = graph.tasks[row.task_id].recipe_id
        dishes[rid] = max(dishes.get(rid, 0), row.finish)
        for u in row.cook_ids + row.equipment_ids:
            usage[u] += row.finish - row.start
    end = max(dishes.values())
    first = min(r.start for r in rows)
    span = end - k.start
    delay = max(0, end - k.deadline)
    plan = ScheduleResult(
        "late" if delay else "on_time",
        rows,
        dishes,
        end,
        span,
        delay,
        {u: v / span for u, v in usage.items()},
        name,
        [],
        [],
    )
    verify(list(graph.recipes.values()), k, plan, transition, breaks)
    stats = {
        rid: freshness(graph.recipes[rid], prefs[rid], t, k.deadline)
        for rid, t in dishes.items()
    }
    for rid, d in stats.items():
        d["target"] = min(d["serving"], d["deadline"]) - reserve - prefs[rid].rest
        d["reserve"] = reserve
    cooks = workload(rows, k, breaks, first, end)
    loads = [c["active"] for c in cooks.values()] or [0]
    moved = [r for r in rows if r.task_id in reference and reference[r.task_id] != r]
    distance = sum(abs(reference[r.task_id].start - r.start) for r in moved)
    return Candidate(
        plan,
        stats,
        cooks,
        max(loads) - min(loads),
        sum(d["weighted"] for d in stats.values()),
        sum(d["late"] > 0 for d in stats.values()),
        sum(d["late"] * (1 + graph.recipes[rid].priority) for rid, d in stats.items()),
        distance,
        len(moved),
        first,
        end - first,
        sum(max(0, reserve - d["slack"]) for d in stats.values()),
    )


def objective(c, mode):
    stability = (c.changed, c.displacement)
    quality = (c.penalty, c.imbalance)
    duration = (c.span, c.plan.completion)
    prefix = (c.violations, c.lateness)
    ranks = {
        Mode.FASTEST: (*duration, c.deficit, *quality, *stability),
        Mode.BALANCED: (c.deficit, *quality, *stability, c.span),
        Mode.FRESHNESS_FIRST: (c.penalty, c.deficit, c.span, c.imbalance, *stability),
        Mode.STABLE_RECOVERY: (*stability, c.deficit, *quality, c.span),
    }
    return (*prefix, *ranks[mode], c.plan.strategy)


def optimize(
    recipes,
    k,
    *,
    mode=Mode.BALANCED,
    preferences=None,
    courses=None,
    buffers=None,
    breaks=None,
    reference=None,
):
    from .insights import explain

    mode = Mode(mode)
    graph = Graph(recipes)
    base = schedule(recipes, k)
    preferences = preferences or {}
    courses = courses or {}
    buffers = buffers or BufferConfig()
    breaks = breaks or {}
    check(preferences.keys() <= graph.recipes.keys(), "Unknown recipe preference")
    for uid, windows in breaks.items():
        check(any(uid in group for group in k.units.values()), "Unknown unit")
        last = 0
        for a, b in windows:
            count(a, last)
            count(b, a + 1)
            last = b
    prefs = {}
    for r in recipes:
        p = preferences.get(r.id, Preference())
        if p.deadline is None:
            p = replace(p, deadline=courses.get(r.course, k.deadline))
        prefs[r.id] = p
    gap = buffers.transition
    adjusted = adjust(base.best.tasks, graph, gap)
    reserve = buffers.reserve(max(r.finish for r in adjusted.values()) - k.start)
    targets = {
        rid: min(p.deadline, p.serving if p.serving is not None else p.deadline)
        - reserve
        - p.rest
        for rid, p in prefs.items()
    }
    plans = []
    rejected = []
    due = simulate(
        graph, k, "Deadline", lambda key: prefs[graph.tasks[key].recipe_id].deadline
    )

    def consider(source):
        if source.errors:
            return
        for direction, limit in (("forward", None), ("backward", targets)):
            name = f"{direction}/{source.strategy}"
            rows = retime(graph, k, source.tasks, gap, breaks, limit)
            if rows is None:
                rejected.append(
                    name + " needs an earlier start for this resource order"
                )
                continue
            plans.append(
                evaluate(
                    graph, k, rows, name, prefs, gap, breaks, reserve, reference or {}
                )
            )

    for source in [*base.candidates, due]:
        consider(source)
    if (
        reference
        and reference.keys() == graph.tasks.keys()
        and all(
            key == row.task_id and row.start >= k.start and row.finish > row.start
            for key, row in reference.items()
        )
    ):
        try:
            plans.append(
                evaluate(
                    graph,
                    k,
                    sorted(reference.values(), key=lambda r: r.start),
                    "accepted",
                    prefs,
                    gap,
                    breaks,
                    reserve,
                    reference,
                )
            )
        except ValueError as exc:
            rejected.append(f"Accepted plan invalid: {exc}")
    best = min(plans, key=lambda c: objective(c, mode))
    # Try adjacent changes to the leading dispatch order, never more than four.
    order = [r.task_id for r in best.plan.tasks]
    refinements = min(4, len(order) - 1)
    for i in range(refinements):
        trial = order.copy()
        trial[i], trial[i + 1] = trial[i + 1], trial[i]
        rank = {key: index for index, key in enumerate(trial)}
        consider(simulate(graph, k, f"Local-{i}", rank.get))
    best = min(plans, key=lambda c: objective(c, mode))
    n = len(graph.tasks)
    return Optimization(
        mode,
        best,
        plans,
        reserve,
        base.lower_bound,
        min(32, n * (n - 1) // 2),
        refinements,
        rejected,
        explain(graph, k, best, reserve, gap, breaks, reference or {}),
    )
