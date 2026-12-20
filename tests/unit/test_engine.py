from dataclasses import replace

import pytest

from virundhombal.graph import Graph
from virundhombal.models import (
    Attention,
    CookingTask,
    Ingredient,
    KitchenConfiguration,
    Recipe,
)
from virundhombal.scheduler import schedule, score
from virundhombal.validation import validate

task = CookingTask("a", "r", "Prep", 10)
recipe = Recipe("r", "பாயசம்", (task,), ingredients=(Ingredient("Milk", 1, "cup"),))
k = KitchenConfiguration(5, 22, 2, 0)


@pytest.mark.parametrize("n", [0, -1, True, 2.1, "5"])
def test_duration(n):
    with pytest.raises(ValueError):
        replace(task, duration=n)


@pytest.mark.parametrize(
    "change",
    [
        {"cooks": -1},
        {"burners": False},
        {"other": {"Mixer": 1.2}},
        {"deadline": 4},
        {"other": {"Cook": 2}},
    ],
)
def test_counts(change):
    with pytest.raises(ValueError):
        replace(k, **change)


@pytest.mark.parametrize("recipes", [[], None, ["x"], [recipe, recipe]])
def test_invalid(recipes):
    with pytest.raises(ValueError):
        schedule(recipes, k)


@pytest.mark.parametrize(
    "steps,error",
    [
        ((task, task), "Duplicate"),
        ((replace(task, dependencies=("z",)),), "Missing"),
        ((replace(task, dependencies=("a",)),), "Self"),
        (
            (
                replace(task, dependencies=("b",)),
                replace(task, id="b", dependencies=("a",)),
            ),
            "Circular",
        ),
    ],
)
def test_graph_errors(steps, error):
    with pytest.raises(ValueError, match=error):
        Graph([replace(recipe, steps=steps)])


def test_instances():
    second = replace(recipe, id="s", steps=(replace(task, recipe_id="s"),))
    assert recipe.name == "பாயசம்"
    pair = [recipe, second]
    assert Graph(pair).roots == ["r/a", "s/a"]
    assert schedule(pair, k).best.makespan == 10
    single = replace(k, cooks=1)
    late = schedule(pair, single).best
    assert (late.status, late.delay, late.makespan) == ("late", 3, 20)
    assert score(late, single)[:2] == (1, 3)


def test_atomic_and_reuse():
    heavy = replace(
        task, cooks=2, equipment={"Burner": 2, "PressureCooker": 1, "Pot": 1}
    )
    meal = [replace(recipe, steps=(heavy, replace(heavy, id="b")))]
    for bad in (k, replace(k, burners=2), replace(k, burners=2, pressure_cookers=1)):
        with pytest.raises(ValueError):
            schedule(meal, bad)
    kitchen = replace(k, burners=2, pressure_cookers=1, other={"Pot": 1})
    result = schedule(meal, kitchen)
    assert result.workload == {
        "Cook": 20,
        "Burner": 20,
        "PressureCooker": 20,
        "Pot": 20,
    }
    a, b = result.best.tasks
    assert a.finish == b.start and a.allocations == b.allocations


def test_blocked_task_holds_nothing():
    wait = replace(task, attention=Attention.PASSIVE, cooks=0, equipment={"Oven": 1})
    blocked = replace(task, id="b", equipment={"Oven": 1})
    meal = [replace(recipe, steps=(wait, blocked, replace(task, id="c")))]
    result = schedule(meal, replace(k, ovens=1, cooks=1))
    assert [r.start for r in result.candidates[0].tasks] == [5, 5, 15]


@pytest.mark.parametrize(
    "code",
    [
        "missing",
        "extra",
        "duplicate",
        "duration",
        "dependency",
        "time",
        "quantity",
        "unit",
        "overlap",
        "metric",
    ],
)
def test_corruption(code):
    first = replace(task, equipment={"Burner": 1})
    meal = [replace(recipe, steps=(first, replace(first, id="b", dependencies=("a",))))]
    kitchen = replace(k, burners=1, cooks=1)
    result = schedule(meal, kitchen).best
    a, b = result.tasks
    result.tasks = {
        "missing": [a],
        "extra": [a, b, replace(b, task_id="unknown")],
        "duplicate": [a, b, b],
        "duration": [a, replace(b, finish=30)],
        "dependency": [a, replace(b, start=5, finish=15)],
        "time": [replace(a, start=0), b],
        "quantity": [a, replace(b, allocations={})],
        "unit": [
            a,
            replace(b, allocations={"Cook": ("Cook-3",), "Burner": ("Burner-1",)}),
        ],
        "overlap": [a, replace(b, start=14, finish=24)],
        "metric": [a, b],
    }[code]
    if code == "metric":
        result.delay = 0
    errors = validate(meal, kitchen, result)
    assert code in {e.code for e in errors}
    if code == "overlap":
        assert sum(e.code == "overlap" for e in errors) == 2
