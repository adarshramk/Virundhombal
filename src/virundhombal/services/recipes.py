"""Read-only packaged catalogue and bounds shared by all entry points."""

import json
from dataclasses import replace
from importlib.resources import files

from ..contracts import decode
from ..graph import Graph
from ..models import Recipe, check, count, label

MAX_RECIPES = 12
MAX_TASKS = 80
MAX_UNITS = 8
MAX_TYPES = 12
MAX_DURATION = 43200
HORIZON = 172800
MAX_EVENTS = 256
MAX_BODY = 2097152


class Problem(Exception):
    def __init__(self, status, code, message, details=None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.details = details or []


def fields(obj, allowed, required=()):
    check(
        type(obj) is dict and set(required) <= obj.keys() <= set(allowed),
        "Missing or unsupported fields",
    )


def bounded(n, limit=HORIZON, minimum=0):
    count(n, minimum)
    check(n <= limit, "Value exceeds supported range")
    return n


def catalogue():
    root = files("virundhombal").joinpath("data", "recipes")
    return {
        p.name[:-5]: json.loads(p.read_text(encoding="utf8"))
        for p in sorted(root.iterdir(), key=lambda p: p.name)
        if p.name.endswith(".json")
    }


def default(key):
    library = catalogue()
    if key not in library:
        raise Problem(404, "NOT_FOUND", "Unknown recipe")
    return library[key]


def cards(query):
    result = []
    for entry in catalogue().values():
        r = entry["recipe"]
        if query.get("category") and query["category"] != entry["category"]:
            continue
        if (
            query.get("q", "").casefold()
            not in (r["name"] + " " + entry["tamil"]).casefold()
        ):
            continue
        result.append(
            {
                **{k: v for k, v in entry.items() if k != "recipe"},
                **{
                    k: r[k]
                    for k in (
                        "id",
                        "name",
                        "base_servings",
                        "course",
                        "freshness_window",
                    )
                },
                "steps": len(r["steps"]),
                "sequential": sum(t["duration"] for t in r["steps"]),
            }
        )
    return result


def validate_recipe(raw):
    path = "recipe"
    try:
        check(type(raw) is dict, "Expected recipe object")
        data = {"ingredients": [], **raw}
        for key, limit in (("steps", MAX_TASKS), ("ingredients", 100)):
            path = "recipe." + key
            check(
                type(data.get(key)) is list and len(data[key]) <= limit,
                "Invalid collection",
            )
        from ..models import CookingTask, Ingredient

        for name, cls in (("steps", CookingTask), ("ingredients", Ingredient)):
            for i, row in enumerate(data[name]):
                path = f"recipe.{name}[{i}]"
                if cls is CookingTask:
                    path += ".duration"
                    bounded(row.get("duration"), MAX_DURATION, 1)
                    path = f"recipe.steps[{i}].equipment"
                    check(
                        len(row["equipment"]) <= MAX_TYPES, "Too many equipment types"
                    )
                    for n in row["equipment"].values():
                        bounded(n, MAX_UNITS)
                    bounded(row["cooks"], MAX_UNITS)
                    path = f"recipe.steps[{i}]"
                else:
                    path += ".quantity"
                decode(cls, row)
        path = "recipe"
        r = decode(Recipe, data)
        check(
            len(r.id) <= 64
            and all(
                len(t.id) <= 64 and len(t.dependencies) <= MAX_TASKS for t in r.steps
            ),
            "Invalid identifier or dependencies",
        )
        bounded(r.priority, 100)
        if r.freshness_window is not None:
            bounded(r.freshness_window)
        path = "recipe.steps.dependencies"
        Graph([r])
        return r
    except (KeyError, ValueError, TypeError, AttributeError, OverflowError) as exc:
        raise Problem(
            422,
            "INVALID_RECIPE",
            "Recipe validation failed",
            [
                {
                    "field": path,
                    "message": str(exc)[:180]
                    if isinstance(exc, ValueError)
                    else "Invalid field",
                }
            ],
        ) from None


def instance(recipe, key):
    check(label(key) and len(key) <= 64 and "/" not in key, "Invalid instance ID")
    return replace(
        recipe,
        id=key,
        ingredients=(),
        steps=tuple(replace(t, recipe_id=key, description="") for t in recipe.steps),
    )


def summary(raw):
    r = validate_recipe(raw)
    needs = {}
    for t in r.steps:
        for kind, n in t.demand.items():
            needs[kind] = max(n, needs.get(kind, 0))
    return {
        "valid": True,
        "recipe": r,
        "issues": [],
        "requirements": needs,
        "sequential": sum(t.duration for t in r.steps),
    }
