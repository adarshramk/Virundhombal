import itertools
from collections import defaultdict

from .models import Error, KitchenConfiguration, Recipe, ScheduleResult


def validate(
    recipes: list[Recipe], kitchen: KitchenConfiguration, result: ScheduleResult
) -> list[Error]:
    expected = {t.key: t for r in recipes for t in r.steps}
    units = kitchen.units
    intervals = defaultdict(list)
    seen = {}
    errors = []

    def fail(code, message):
        errors.append(Error(code, message))

    for row in result.tasks:
        key = row.task_id
        if key not in expected:
            fail("extra", f"Unknown task {key}")
            continue
        if key in seen:
            fail("duplicate", f"Repeated task {key}")
        t = expected[key]
        if (
            type(row.start) != int
            or type(row.finish) != int
            or row.start < kitchen.start
            or row.finish <= row.start
        ):
            fail("time", f"Invalid interval for {key}")
            continue
        seen[key] = row
        if row.finish - row.start != t.duration:
            fail("duration", f"Wrong duration for {key}")
        if {kind: len(ids) for kind, ids in row.allocations.items()} != t.demand:
            fail("quantity", f"Incorrect resource counts for {key}")
        for kind, ids in row.allocations.items():
            for uid in ids:
                if uid not in units.get(kind, ()):
                    fail("unit", f"Invalid {kind} allocation {uid} for {key}")
                intervals[uid].append((row.start, row.finish, key))
    for key in expected.keys() - seen.keys():
        fail("missing", f"Missing task {key}")
    dishes = {}
    for key, row in seen.items():
        task = expected[key]
        for p in task.parents:
            if p not in seen or seen[p].finish > row.start:
                fail("dependency", f"{p} must finish before {key} starts")
        dishes[task.recipe_id] = max(dishes.get(task.recipe_id, 0), row.finish)
    for uid, slots in intervals.items():
        slots.sort()
        for a, b in itertools.pairwise(slots):
            if a[1] > b[0]:
                fail("overlap", f"{uid} shared by {a[2]} and {b[2]}")
    end = max(dishes.values(), default=kitchen.start)
    span = end - kitchen.start
    delay = max(0, end - kitchen.deadline)
    usage = {
        u: sum(b - a for a, b, _ in intervals[u]) / span if span else 0
        for group in units.values()
        for u in group
    }
    for field, value in {
        "dishes": dishes,
        "completion": end,
        "makespan": span,
        "delay": delay,
        "status": "late" if delay else "on_time",
        "utilization": usage,
    }.items():
        if getattr(result, field) != value:
            fail("metric", f"Inconsistent {field}")
    return errors
