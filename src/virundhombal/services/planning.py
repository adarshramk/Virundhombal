"""Shared planning input normalization and stateless accepted-plan validation."""

from hashlib import sha256

from ..contracts import BufferConfig, decode, dumps, encode
from ..graph import Graph
from ..insights import compare_kitchens
from ..models import KitchenConfiguration, ScheduledTask, check, label
from ..optimization import Mode, Preference, evaluate, optimize
from .recipes import (
    MAX_RECIPES,
    MAX_TASKS,
    MAX_TYPES,
    MAX_UNITS,
    bounded,
    default,
    fields,
    instance,
    validate_recipe,
)


def meal(data):
    items = data["recipes"]
    check(
        type(items) is list and 0 < len(items) <= MAX_RECIPES,
        "Expected 1 to 12 recipes",
    )
    recipes = []
    seen = set()
    for item in items:
        if isinstance(item, str):
            item = {"id": item}
        fields(item, ("id", "recipe", "instance_id"))
        check(
            ("id" in item) != ("recipe" in item), "Select one default or custom recipe"
        )
        r = validate_recipe(
            item["recipe"] if "recipe" in item else default(item["id"])["recipe"]
        )
        key = item.get("instance_id", r.id)
        if "instance_id" not in item:
            index = 2
            while key in seen:
                key = f"{r.id[:59]}-{index}"
                index += 1
        check(key not in seen, "Duplicate instance ID")
        recipes.append(instance(r, key))
        seen.add(key)
        check(sum(len(r.steps) for r in recipes) <= MAX_TASKS, "Too many tasks")
    k = decode(
        KitchenConfiguration,
        {
            "schema_version": 1,
            "other": {},
            "ovens": 0,
            "pressure_cookers": 0,
            **data["kitchen"],
        },
    )
    bounded(k.deadline)
    check(len(k.capacity) <= MAX_TYPES, "Too many resource types")
    for name, n in k.capacity.items():
        check(len(name) <= 48, "Resource type too long")
        bounded(n, MAX_UNITS)
    return recipes, k


def inputs(data):
    fields(
        data,
        ("recipes", "kitchen", "mode", "buffers", "preferences", "courses", "breaks"),
        ("recipes", "kitchen"),
    )
    recipes, k = meal(data)
    mode = Mode(data.get("mode", "BALANCED"))
    buffers = decode(
        BufferConfig, {**encode(BufferConfig()), **data.get("buffers", {})}
    )
    for v in (buffers.transition, *buffers.tiers, buffers.override or 0):
        bounded(v)
    courses = data.get("courses", {})
    check(type(courses) is dict and len(courses) <= 12, "Invalid course targets")
    for name, v in courses.items():
        check(label(name), "Invalid course")
        bounded(v)
    raw = data.get("preferences", {})
    check(
        type(raw) is dict and raw.keys() <= {r.id for r in recipes},
        "Unknown recipe preference",
    )
    prefs = {}
    for r in recipes:
        p = decode(
            Preference,
            {
                **encode(Preference()),
                "deadline": courses.get(r.course),
                **raw.get(r.id, {}),
            },
        )
        for v in (p.serving, p.deadline, p.window, p.rest, p.weight):
            if v is not None:
                bounded(v)
        prefs[r.id] = p
    breaks = data.get("breaks", {})
    check(type(breaks) is dict and len(breaks) <= 96, "Invalid availability")
    units = {u for group in k.units.values() for u in group}
    for uid, windows in breaks.items():
        check(
            uid in units and type(windows) is list and len(windows) <= 16,
            "Unknown unit or excessive calendar",
        )
        last = 0
        for pair in windows:
            check(type(pair) is list and len(pair) == 2, "Expected time pair")
            last = bounded(pair[1], minimum=bounded(pair[0], minimum=last) + 1)
    return (
        recipes,
        k,
        {
            "mode": mode,
            "buffers": buffers,
            "preferences": prefs,
            "courses": courses,
            "breaks": breaks,
        },
    )


def insights(data):
    fields(
        data,
        ("recipes", "kitchen", "alternatives"),
        ("recipes", "kitchen", "alternatives"),
    )
    recipes, k = meal(data)
    pairs = data["alternatives"]
    check(type(pairs) is list and len(pairs) <= 8, "Too many alternatives")
    for pair in pairs:
        check(type(pair) is list and len(pair) == 2, "Expected cook and burner counts")
        for v in pair:
            bounded(v, MAX_UNITS)
    return compare_kitchens(recipes, k, pairs)


def fingerprint(value):
    return sha256(dumps(value).encode()).hexdigest()


def plan(data):
    recipes, k, options = inputs(data)
    graph = Graph(recipes)
    try:
        graph.bounds(k)
    except ValueError as exc:
        return {"status": "INFEASIBLE", "warnings": [str(exc)]}
    result = optimize(recipes, k, **options)
    c = result.best
    bounded(c.plan.completion)
    seed = encode(
        {
            "schema_version": 1,
            "inputs": {
                "recipes": [{"recipe": r, "instance_id": r.id} for r in recipes],
                "kitchen": k,
                **options,
            },
            "tasks": c.plan.tasks,
            "reserve": result.reserve,
        }
    )
    seed["id"] = fingerprint(seed)
    slack = min(d["slack"] for d in c.dishes.values())
    return {
        "status": "VALID",
        "plan": seed,
        "recommended_start": c.first,
        "completion": c.plan.completion,
        "span": c.span,
        "sequential": sum(t.duration for t in graph.tasks.values()),
        "dishes": c.dishes,
        "available_buffer": min(result.reserve, max(0, slack)),
        "delay": max(0, -slack),
        "workload": c.cooks,
        "utilization": c.plan.utilization,
        "explanations": result.explanations,
        "warnings": ["Late dish readiness"]
        if slack < 0
        else ["Reduced reserve"]
        if slack < result.reserve
        else [],
        "assumptions": ["Durations and availability are estimates"],
    }


def accepted(seed):
    keys = {"id", "schema_version", "inputs", "tasks", "reserve"}
    fields(seed, keys, keys)
    check(
        bounded(seed["schema_version"], 1, 1) == 1
        and seed["id"] == fingerprint({k: v for k, v in seed.items() if k != "id"}),
        "Inconsistent plan",
    )
    recipes, k, opts = inputs(seed["inputs"])
    check(
        seed["inputs"]["recipes"]
        == encode([{"recipe": r, "instance_id": r.id} for r in recipes]),
        "Expected self-contained scheduling snapshots",
    )
    graph = Graph(recipes)
    graph.bounds(k)
    check(
        type(seed["tasks"]) is list and len(seed["tasks"]) == len(graph.tasks),
        "Invalid plan length",
    )
    rows = decode(tuple[ScheduledTask, ...], seed["tasks"])
    check({r.task_id for r in rows} == graph.tasks.keys(), "Invalid task references")
    for row in rows:
        bounded(row.finish)
        check(
            k.start <= row.start < row.finish
            and len(row.allocations) <= MAX_TYPES
            and all(len(v) <= MAX_UNITS for v in row.allocations.values()),
            "Invalid interval or assignments",
        )
    reserve = bounded(seed["reserve"])
    b = opts["buffers"]
    check(
        reserve in (b.tiers if b.enabled and b.override is None else (b.reserve(0),)),
        "Invalid meal reserve",
    )
    evaluate(
        graph,
        k,
        rows,
        "accepted",
        opts["preferences"],
        b.transition,
        opts["breaks"],
        reserve,
        {},
    )
    return recipes, k, opts, rows
