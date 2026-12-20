import random
from dataclasses import replace
from itertools import combinations

import pytest

from virundhombal.continuation import forecast, independent, validate_step
from virundhombal.contracts import BufferConfig, dumps, loads
from virundhombal.examples.optimization_demo import (
    disruption,
    feast,
    fixture,
    kitchen,
    scenarios,
)
from virundhombal.examples.recovery_demo import NOON, ZERO, single, timers
from virundhombal.insights import compare_kitchens
from virundhombal.models import KitchenConfiguration, Recipe
from virundhombal.optimization import Mode, Preference, freshness, optimize, verify
from virundhombal.session import Session


@pytest.fixture(scope="module")
def results():
    return scenarios()


@pytest.mark.parametrize(
    "finish,expected,late", [(800, 200, 0), (900, 0, 0), (1050, 0, 50)]
)
def test_freshness(finish, expected, late):
    r = replace(single("r", "Test", 1), freshness_window=100)
    assert loads(Recipe, dumps(r)) == r
    d = freshness(r, Preference(weight=2), finish, 1000)
    assert (d["weighted"], d["late"]) == (expected, late)
    assert freshness(r, Preference(enabled=False), finish, 1000)["penalty"] == 0
    assert freshness(r, Preference(serving=1200), finish, 1000)["wait"] == 1200 - finish


def test_modes(results):
    modes = results["A"]
    assert (
        modes["FASTEST"].penalty
        > modes["BALANCED"].penalty
        >= modes["FRESHNESS_FIRST"].penalty
    )
    assert all(c.lateness == 0 for c in modes.values())
    assert modes["FASTEST"].span == 4200
    assert any(r.code == "INTENTIONAL_WAIT" for r in results["reasons"])
    assert all(r.end - r.start == r.seconds >= 0 for r in results["reasons"])


def test_backward_and_fallback(results):
    assert (results["B"].first, results["B"].plan.completion) == (45300, 46500)
    assert results["B"].dishes["main"]["target"] == 46500
    assert (
        results["C"].first == 45600
        and results["C"].deficit == 300
        and results["fallback"]
    )


def test_deadline(results):
    assert results["H"].lateness == 0 and results["H"].penalty > 0
    assert (600, 0) in results["tradeoff"]
    assert results["G"].changed == ()


def test_courses(results):
    d = results["I"].dishes
    assert d["main"]["serving"] == 46800 and d["sweet"]["serving"] == 47700
    assert d["sweet"]["finish"] == 47700
    assert all(v["wait"] == 0 for v in d.values())


def test_kitchens(results):
    assert [r["duration"] // 60 for r in results["D"]] == [85, 75, 70, 50, 45]
    assert results["D"][0]["marginal"] == {"cook": 900, "burner": 600}
    assert results["D"][0]["likely_limit"] == ["cook"]
    assert all(0 <= x <= 1 for r in results["D"] for x in r["utilization"].values())
    r = compare_kitchens([single("x", "Simple", 10)], kitchen(), [(1, 2)])
    assert not r[0]["likely_limit"] and r[1]["saved"] == 0
    with pytest.raises(ValueError):
        compare_kitchens(feast(), kitchen(), [(1, 1)] * 9)


def test_rest_and_transition():
    r = single("a", "First", 5)
    t = r.steps[0]
    r = replace(r, steps=(t, replace(t, id="2", dependencies=("1",))))
    x = optimize(
        [r],
        kitchen(),
        buffers=BufferConfig(60, override=300),
        preferences={"a": Preference(rest=120, window=0)},
    )
    a, b = x.best.plan.tasks
    assert b.start - a.finish == 60
    assert b.finish == 46800 - 420
    assert x.best.dishes["a"]["ready"] == 46500
    assert x.best.span == 660 and x.best.cooks["Cook-1"]["active"] == 600
    assert {"TRANSITION_ALLOWANCE", "MEAL_BUFFER", "DEPENDENCY_WAIT"} <= {
        r.code for r in x.explanations
    }


def test_breaks_and_multi_unit():
    r = single("a", "Work", 5)
    r = replace(r, steps=(replace(r.steps[0], cooks=2, equipment={"Burner": 2}),))
    k = kitchen(2, 2)
    breaks = {"Cook-1": [(46500, 46800)]}
    plan = optimize([r], k, breaks=breaks, buffers=ZERO)
    assert plan.best.plan.completion == 46500
    with pytest.raises(ValueError):
        verify([r], k, plan.best.plan, 0, {"Burner-2": [(46200, 46500)]})
    single_job = optimize([single("j", "Job", 5)], k, breaks=breaks, buffers=ZERO)
    assert single_job.best.plan.tasks[0].cook_ids == ("Cook-2",)


def test_workload():
    recipes, k = fixture(10)
    x = optimize(
        recipes, k, breaks={"Cook-1": [(0, 300)]}, buffers=ZERO, mode=Mode.FASTEST
    )
    assert sum(c["active"] for c in x.best.cooks.values()) == sum(
        t.duration for r in recipes for t in r.steps if t.cooks
    )
    assert x.best.cooks["Cook-1"]["break"] == 300
    for c in x.best.cooks.values():
        assert c["active"] + c["idle"] == c["available"]
        assert c["utilization"] == pytest.approx(100 * c["active"] / c["available"])


def test_accepted_reference():
    k = kitchen(start=39600)
    r = feast()
    initial = optimize(r, k, buffers=ZERO, mode=Mode.FASTEST)
    ref = {
        x.task_id: replace(x, start=x.start + 90, finish=x.finish + 90)
        for x in initial.best.plan.tasks
    }
    stable = optimize(r, k, buffers=ZERO, reference=ref, mode=Mode.STABLE_RECOVERY)
    assert stable.best.changed == 0 and stable.best.first == 39690
    assert any(x.code == "SCHEDULE_STABILITY" for x in stable.explanations)


def test_partial():
    s = disruption()
    f = forecast(s)
    assert f["intervention"] and f["status"] == "BLOCKED"
    assert list(f["independent"]) == ["veg/1"]
    option = f["independent"]["veg/1"]
    with pytest.raises(ValueError):
        validate_step(s, replace(option.row, allocations={"Cook": ("Cook-9",)}))
    with pytest.raises(ValueError):
        s.send("TASK_STARTED", "veg/1")
    s.continue_step(option)
    assert s.dirty and not independent(s)
    with pytest.raises(ValueError):
        s.continue_step(option)
    assert Session.restore(s.export()).running == s.running


def test_conditional():
    s = timers(5)
    assert forecast(s)["status"] == "CONFIRMED"
    s.tick(lambda: NOON + 350)
    f = forecast(s)
    assert len(f["assumptions"]) == 2 and f["status"] == "CONDITIONAL"
    assert len(s.resources.occupied) == 4
    assert all(x.code == "AWAITING_CONFIRMATION" for x in f["reasons"])
    s.send("EQUIPMENT_FAILED", "Burner-1")
    assert not independent(s)


def test_random_determinism_and_collisions():
    rng = random.Random(314)
    for _ in range(30):
        recipes, k = fixture(10)
        k = KitchenConfiguration(
            0, rng.randrange(1200, 5400), rng.randint(1, 3), rng.randint(1, 2)
        )
        gap = rng.randint(0, 120)
        kwargs = {
            "buffers": BufferConfig(gap, override=rng.randint(0, 300)),
            "breaks": {"Cook-1": [(100, 450), (900, 1100)]},
        }
        result = optimize(recipes, k, **kwargs)
        assert result == optimize(recipes, k, **kwargs)
        for c in result.candidates:
            assert c.first >= 0 and c.span >= result.bound
            for a, b in combinations(c.plan.tasks, 2):
                if set(a.cook_ids) & set(b.cook_ids):
                    assert a.finish + gap <= b.start
                if set(a.equipment_ids) & set(b.equipment_ids):
                    assert a.finish <= b.start
