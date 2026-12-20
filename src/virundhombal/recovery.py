"""Deterministic forecasts. No forecast grants dispatch permission."""

from dataclasses import replace
from hashlib import sha256

from .buffers import budget
from .contracts import RecoveryProposal, RecoveryRequest, dumps
from .models import ScheduledTask, check
from .optimization import Preference, freshness

COURSES = ("main", "side", "starter", "dessert", "optional")


def fixed(s):
    rows = dict(s.done)
    for key, row in s.running.items():
        rows[key] = replace(row, finish=max(row.finish, s.now + 1))
    return rows


def unavailable(s):
    blocked = {}
    for key, t in s.graph.tasks.items():
        if key in s.done or key in s.running:
            continue
        missing = [
            kind
            for kind, n in t.demand.items()
            if sum(u not in s.offline for u in s.units[kind]) < n
        ]
        if key in s.interrupted:
            missing.append("intervention")
        if missing:
            blocked[key] = tuple(missing)
    return blocked


def generate(s, request, mode):
    rows = fixed(s)
    free = dict(s.breaks)
    if request.cook:
        free[request.cook] = request.break_until
    for key in s.running:
        row = rows[key]
        for u in row.cook_ids:
            free[u] = row.finish + s.buffers.transition
        for u in row.equipment_ids:
            free[u] = row.finish
    trigger = s.events[-1] if s.events else None

    def preferred_units(kind, old, task):
        prior = old.allocations.get(kind, ())
        # On a requested early continuation prefer the same cook for a successor.
        if (
            kind == "Cook"
            and mode != "stable"
            and trigger
            and trigger.kind == "TASK_COMPLETED"
            and trigger.choice == "early"
            and trigger.target in task.parents
        ):
            previous = s.done[trigger.target].cook_ids
            if len(previous) == len(prior):
                return previous
        return prior

    pending = [k for k in s.graph.order if k not in rows]
    while pending:
        choices = []
        for key in pending:
            task = s.graph.tasks[key]
            if not all(p in rows for p in task.parents):
                continue
            old = s.current[key]
            start = max([s.now, *(rows[p].finish for p in task.parents)])
            if mode == "stable":
                start = max(start, old.start)
            allocation = {}
            for kind, n in task.demand.items():
                preferred = preferred_units(kind, old, task)
                pool = [u for u in s.units[kind] if u not in s.offline]
                pool.sort(
                    key=lambda u: (max(start, free.get(u, 0)), u not in preferred)
                )
                allocation[kind] = tuple(pool[:n])
                start = max(start, *(free.get(u, 0) for u in allocation[kind]))
            # A later bottleneck may make the original assignment feasible again.
            for kind, ids in allocation.items():
                preferred = preferred_units(kind, old, task)
                if len(preferred) == len(ids) and all(
                    u not in s.offline and free.get(u, 0) <= start for u in preferred
                ):
                    allocation[kind] = preferred
            for a, b in sorted(
                slot
                for group in allocation.values()
                for u in group
                for slot in s.calendar.get(u, ())
            ):
                if start < b and start + s.remaining[key] > a:
                    start = b
            course = s.graph.recipes[task.recipe_id].course
            priority = {
                "chain": -s.graph.chain[key],
                "course": COURSES.index(course) if course in COURSES else 1,
                "stable": old.start,
                "early": old.start,
            }[mode]
            choices.append(
                (
                    (start, priority, old.start, key),
                    ScheduledTask(key, start, start + s.remaining[key], allocation),
                )
            )
        _, row = min(choices, key=lambda item: item[0])
        pending.remove(row.task_id)
        rows[row.task_id] = row
        for u in row.cook_ids:
            free[u] = row.finish + s.buffers.transition
        for u in row.equipment_ids:
            free[u] = row.finish
    return rows


def validate_recovery(s, rows, request):
    """Check against facts and kitchen inventory independently of list scheduling."""
    check(rows.keys() == s.graph.tasks.keys(), "Incomplete forecast")
    locked = fixed(s)
    slots = {}
    for key, row in rows.items():
        t = s.graph.tasks[key]
        check(row.task_id == key, "Task identity changed")
        if key in locked:
            check(row == locked[key], "Historical or running task moved")
        else:
            check(
                key not in s.interrupted
                and row.start >= s.now
                and row.finish - row.start == s.remaining[key],
                "Invalid future interval",
            )
        check(
            all(rows[p].finish <= row.start for p in t.parents), "Dependency violation"
        )
        check(
            {k: len(v) for k, v in row.allocations.items()} == t.demand,
            "Wrong resource quantities",
        )
        for kind, ids in row.allocations.items():
            for uid in ids:
                check(uid in s.units[kind], "Unknown unit")
                if key in s.done:
                    continue
                if key not in s.running:
                    check(
                        all(
                            row.finish <= a or row.start >= b
                            for a, b in s.calendar.get(uid, ())
                        ),
                        "Calendar collision",
                    )
                check(
                    uid not in s.offline
                    and row.start >= s.breaks.get(uid, 0)
                    and (uid != request.cook or row.start >= request.break_until),
                    "Unavailable unit",
                )
                slots.setdefault(uid, []).append(
                    (
                        row.start,
                        row.finish + (s.buffers.transition if kind == "Cook" else 0),
                    )
                )
    for intervals in slots.values():
        end = -1
        for start, finish in sorted(intervals):
            check(start >= end, "Resource overlap")
            end = finish


def evaluate(s, rows, req):
    dishes = {}
    courses = {}
    changes = {}
    moved = []
    cooks = equipment = imminent = distance = 0
    for key, r in rows.items():
        rid = s.graph.tasks[key].recipe_id
        course = s.graph.recipes[rid].course
        dishes[rid] = max(dishes.get(rid, 0), r.finish)
        courses[course] = max(courses.get(course, 0), r.finish)
        old = s.current[key]
        if key in s.done or key in s.running or r == old:
            continue
        moved.append(key)
        distance += abs(old.start - r.start)
        imminent += old.start <= s.now + 300
        cooks += old.cook_ids != r.cook_ids
        equipment += old.equipment_ids != r.equipment_ids
        if old.allocations != r.allocations:
            changes[key] = r.allocations
    end = max(dishes.values())
    quality = {
        rid: freshness(
            s.graph.recipes[rid],
            s.preferences.get(rid, Preference(enabled=False)),
            t,
            s.deadline,
        )
        for rid, t in dishes.items()
    }
    late = [rid for rid, d in quality.items() if d["late"]]
    mandatory = [
        rid
        for rid in late
        if not (req.split and s.graph.recipes[rid].course == "dessert")
    ]
    violations = tuple(
        sum(s.graph.recipes[r].course == c for r in mandatory) for c in COURSES
    )
    delay = sum(quality[r]["late"] for r in mandatory)
    cost = (imminent, len(changes), len(moved), distance)
    penalty = sum(d["weighted"] for d in quality.values())
    # A returning cook can unlock parallel work even if a different, longer
    # activity fixes the meal finish. Prefer useful work before displacement.
    if req.accelerated and s.events and s.events[-1].kind == "COOK_AVAILABLE":
        returned = s.events[-1].target
        immediate = any(
            returned in row.cook_ids and row.start == s.now
            for key, row in rows.items()
            if key not in s.running and key not in s.done
        )
        cost = (not immediate, *cost)
    score = (
        violations,
        delay,
        (end, *cost, penalty) if req.accelerated else (penalty, *cost, end),
    )
    metrics = {
        "imminent": imminent,
        "changed": len(moved),
        "displacement": distance,
        "cooks": cooks,
        "equipment": equipment,
        "delay_change": max(0, end - s.deadline) - max(0, s.previous - s.deadline),
        "saved": s.previous - end,
        "idle": min(
            (
                r.start - s.now
                for k, r in rows.items()
                if k not in s.done and k not in s.running
            ),
            default=0,
        ),
    }
    return score, dishes, courses, changes, tuple(moved), metrics


def preview(s, request=None):
    request = request or RecoveryRequest()
    check(s.state == "RUNNING", "Recovery requires running session")
    if request.cook:
        check(
            request.cook in s.units["Cook"]
            and request.cook not in s.resources.occupied
            and request.cook not in s.offline
            and request.cook not in s.breaks
            and request.break_until > s.now,
            "Invalid break",
        )
    identity = (
        [s.plan_id, s.id, s.events, request] if s.plan_id else [s.export(), request]
    )
    pid = sha256(dumps(identity).encode()).hexdigest()[:24]
    trigger = s.events[-1] if s.events else None
    blocked = unavailable(s)
    alternatives = ("together", "split dessert", "accelerate")
    if blocked:
        notes = tuple(f"{k} blocked by {', '.join(v)}" for k, v in blocked.items())
        options = ["wait for restoration", "manual intervention"]
        for key, row in s.interrupted.items():
            task = s.graph.tasks[key]
            notes += (
                f"{key} interrupted after {row.finish - row.start}s. Explicit decision required.",
            )
            if task.interruptible:
                options.append(f"{key} confirm resume duration")
            else:
                notes += (
                    f"{key} is non-interruptible. Manual review required before resuming.",
                )
            options.append(f"{key} restart")
        return RecoveryProposal(
            pid,
            s.revision,
            trigger,
            request,
            s.previous,
            None,
            {},
            (),
            (*s.done, *s.running),
            {},
            {},
            {},
            {},
            {},
            notes,
            tuple(options),
            blocked,
        )
    candidates = []
    for mode in ("stable", "early", "chain", "course"):
        rows = generate(s, request, mode)
        validate_recovery(s, rows, request)
        candidates.append((evaluate(s, rows, request), rows))
    (_score, dishes, courses, changes, moved, metrics), rows = min(
        candidates, key=lambda x: x[0][0]
    )
    end = max(dishes.values())
    notes = [
        f"{trigger.kind if trigger else 'Plan'} at {s.now}. {len(moved)} future tasks changed."
    ]
    if trigger and trigger.kind == "TASK_EXTENDED":
        key = trigger.target
        descendants = set()
        for node in s.graph.order:
            if node == key or node in descendants:
                descendants.update(s.graph.children[node])
        metrics["extension"] = trigger.seconds
        notes.append(
            f"{key} extended by {trigger.seconds}s to {s.running[key].finish}. Retains {s.running[key].equipment_ids}. Dependent tasks {sorted(descendants)}."
        )
    for key in moved:
        notes.append(
            f"{key} starts at {rows[key].start} instead of {s.current[key].start} with {rows[key].allocations}"
        )
    for rid, t in dishes.items():
        d = freshness(
            s.graph.recipes[rid], s.preferences.get(rid, Preference()), t, s.deadline
        )
        if d["late"]:
            notes.append(f"{s.graph.recipes[rid].name} late by {d['late']}s")
    if any(r.finish <= s.now for r in s.running.values()):
        notes.append("Unconfirmed releases are estimates only")
    if metrics["idle"]:
        notes.append(f"Next pending activity in {metrics['idle']}s.")
    metrics["serve"] = max(
        [
            s.deadline,
            *(
                t + s.preferences[rid].rest if rid in s.preferences else t
                for rid, t in dishes.items()
                if not request.split or s.graph.recipes[rid].course != "dessert"
            ),
        ]
    )
    old_dishes = {
        rid: max(s.current[t.key].finish for t in recipe.steps)
        for rid, recipe in s.graph.recipes.items()
    }
    prior = budget(s, s.previous, old_dishes)
    revised = budget(s, end, dishes)
    metrics["buffer_change"] = revised["consumed"] - prior["consumed"]
    metrics["delay_change"] = revised["delay"] - prior["delay"]
    return RecoveryProposal(
        pid,
        s.revision,
        trigger,
        request,
        s.previous,
        end,
        rows,
        moved,
        tuple(k for k in rows if k not in moved),
        changes,
        metrics,
        revised,
        dishes,
        courses,
        tuple(notes),
        alternatives,
        {},
    )
