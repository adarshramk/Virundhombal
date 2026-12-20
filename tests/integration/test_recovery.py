import random
from dataclasses import replace
from itertools import combinations

import pytest

from virundhombal.contracts import (
    BufferConfig,
    CookingEvent,
    RecoveryRequest,
    dumps,
    loads,
)
from virundhombal.examples.recovery_demo import (
    NOON,
    ZERO,
    begin,
    early,
    meal,
    single,
    timers,
)
from virundhombal.models import Error, Ingredient, KitchenConfiguration, Recipe
from virundhombal.recovery import preview, validate_recovery
from virundhombal.session import Session


@pytest.mark.parametrize("duration,end", [(10, 47100), (15, 47400)])
def test_failure(duration, end):
    s = meal(duration)
    assert s.running["rice/1"].equipment_ids == ("Burner-2",)
    paneer = s.running["paneer/1"]
    events = [
        CookingEvent("rice", s.revision, 45900, "TASK_COMPLETED", "rice/1"),
        CookingEvent("fail", s.revision + 1, 45900, "EQUIPMENT_FAILED", "Burner-2"),
    ]
    s.batch(events)
    s.batch(events)
    assert s.running["paneer/1"] == paneer
    done = s.done.copy()
    with pytest.raises(ValueError):
        s.send("TASK_STARTED", "sweet/1")
    p = preview(s)
    assert (
        p.rows["sweet/1"].start == 46500 and p.completion == end == p.metrics["serve"]
    )
    split = preview(s, RecoveryRequest(split=True))
    assert split.metrics["serve"] == 46800 and split.courses["dessert"] == end
    s.decide(p, False)
    assert s.done == done and s.offline == {"Burner-2"} and s.dirty
    with pytest.raises(ValueError):
        s.decide(split, True)
    s.decide(preview(s), True)
    s.send("TASK_COMPLETED", "paneer/1", at=46500)
    s.send("TASK_STARTED", "sweet/1")
    s.send("TASK_COMPLETED", "sweet/1", at=end)
    assert s.state == "COMPLETED" and s.done["rice/1"] == done["rice/1"]
    assert Session.restore(s.export()).done == s.done
    with pytest.raises(ValueError):
        s.send("SESSION_PAUSED")


def test_early():
    s = early()
    opts = s.options("p/0", 480)
    assert [x.completion for x in opts.values()] == [38400, 38700, 38880]
    assert opts["continue"].metrics["saved"] == 300
    assert s.done["p/0"].finish - s.done["p/0"].start == 300
    s.decide(opts["Cook-1 original"], True)
    assert s.resources.breaks == {"Cook-1": 36600}
    with pytest.raises(ValueError):
        s.send("TASK_STARTED", "p/1")
    s.send("BREAK_ENDED", "Cook-1", at=36600)
    s.send("TASK_STARTED", "p/1")
    assert not s.breaks


def test_independent():
    s = timers()
    s.send("TASK_TIMER_EXPIRED", "a/1", at=NOON + 300)
    assert s.timer("a/1")["confirmation"]
    s.tick(lambda: NOON + 420)
    assert s.state == "RUNNING" and s.timer("a/1")["overdue"] == 120
    assert s.timer("a/1")["remaining"] == 0 and s.timer("b/1")["remaining"] == 300
    assert len(s.resources.occupied) == 4
    s.send("SESSION_PAUSED")
    s.tick(lambda: NOON + 900)
    assert s.now == NOON + 420
    with pytest.raises(ValueError):
        s.send("TASK_COMPLETED", "a/1")
    s.send("SESSION_RESUMED")
    s.send("TASK_EXTENDED", "a/1", seconds=300)
    assert s.running["a/1"].finish == NOON + 720
    assert s.timer("b/1")["remaining"] == 300


def test_simultaneous():
    s = timers(5)
    s.tick(lambda: NOON + 300)
    assert all(s.timer(k)["confirmation"] for k in s.running)
    with pytest.raises(ValueError):
        s.send("TASK_STARTED", "a/2")
    s.send("TASK_COMPLETED", "a/1")
    s.send("TASK_STARTED", "a/2")
    s.tick(lambda: NOON + 360)
    assert s.timer("b/1")["overdue"] == 60 and s.timer("a/2")["remaining"] == 240
    assert len(s.resources.occupied) == 4


@pytest.mark.parametrize(
    "duration,reserve",
    [(1799, 300), (1800, 600), (3599, 600), (3600, 900), (7199, 900), (7200, 1200)],
)
def test_tiers(duration, reserve):
    assert BufferConfig().reserve(duration) == reserve
    assert BufferConfig(override=34).reserve(duration) == 34
    assert ZERO.reserve(duration) == 0


def test_buffers():
    s = begin([single("meal", "Meal", 50)], buffers=BufferConfig(0))
    b = preview(s).buffers
    assert b["recommended_start"] == NOON and b["completion"] == 46200
    for extension, left, delay in [(300, 300, 0), (600, 0, 300)]:
        s.send("TASK_EXTENDED", "meal/1", seconds=extension)
        b = preview(s).buffers
        assert (b["remaining"], b["delay"]) == (left, delay)
    late = begin(
        [single("meal", "Meal", 50)], start=NOON + 180, buffers=BufferConfig(0)
    )
    assert preview(late).buffers["remaining"] == 420


def test_parallel_handoffs():
    s = begin([single(str(i), "Job", 5) for i in range(4)], buffers=BufferConfig())
    b = preview(s).buffers
    assert (b["raw"], b["adjusted"]) == (600, 660)
    assert {r.finish - r.start for r in s.current.values()} == {300}
    for k in list(s.running):
        s.send("TASK_COMPLETED", k, at=NOON + 300)
    assert preview(s, RecoveryRequest(accelerated=True)).completion == NOON + 600


@pytest.mark.parametrize(
    "kind,unit,restore",
    [
        ("EQUIPMENT_FAILED", "Burner-1", "EQUIPMENT_RESTORED"),
        ("COOK_UNAVAILABLE", "Cook-1", "COOK_AVAILABLE"),
    ],
)
def test_intervention(kind, unit, restore):
    s = meal()
    other = s.running["rice/1"]
    s.send(kind, unit, at=45300)
    assert s.status("paneer/1") == "INTERRUPTED" and s.remaining["paneer/1"] == 1200
    assert s.segments[0].finish - s.segments[0].start == 300
    assert preview(s).blocked and s.running["rice/1"] == other
    s.send(restore, unit)
    assert preview(s).blocked
    s.send("TASK_RECOVERY", "paneer/1", choice="resume", seconds=1111)
    p = preview(s)
    assert p.rows["paneer/1"].finish == 46411 and p.rows["rice/1"] == other


def test_all_blocked():
    s = meal()
    for i in (1, 2):
        s.send("EQUIPMENT_FAILED", f"Burner-{i}")
    p = preview(s)
    assert p.completion is None and "Burner" in p.blocked["sweet/1"]
    with pytest.raises(ValueError):
        s.decide(p, True)


def test_reassignment():
    s = meal()
    s.send("TASK_COMPLETED", "rice/1", at=45900)
    s.send("COOK_UNAVAILABLE", "Cook-2")
    p = preview(s)
    assert p.rows["sweet/1"].cook_ids == ("Cook-1",)
    s.decide(p, True)
    s.send("COOK_AVAILABLE", "Cook-2")
    assert preview(s, RecoveryRequest(accelerated=True)).completion == 46500


def test_events_atomic():
    s = early()
    event = s.events[-1]
    assert not s.apply(event)
    before = s.export()
    for bad in [
        replace(event, id="stale"),
        replace(event, revision=s.revision),
        CookingEvent("bad", s.revision, s.now + 10, "TASK_EXTENDED", "p/0"),
    ]:
        with pytest.raises(ValueError):
            s.apply(bad)
    assert s.export() == before
    s.send("SESSION_CANCELLED")
    assert s.status("p/0") == "COMPLETED" and s.status("p/1") == "CANCELLED"


def test_serialization():
    r = single("a", "பாயசம்", 5)
    s = begin([r])
    r.steps[0].equipment.clear()
    assert s.graph.tasks["a/1"].equipment == {"Burner": 1}
    s.send("TASK_EXTENDED", "a/1", seconds=60)
    s.decide(preview(s), True)
    restored = Session.restore(s.export())
    assert restored.export() == s.export() and preview(restored) == preview(s)
    for obj in (
        r,
        Ingredient("பால்", 1, "cup"),
        r.steps[0],
        s.kitchen,
        s.resources,
        s.current["a/1"],
        s.events[-1],
        RecoveryRequest(),
        preview(s),
        Error("test", "example"),
        s.buffers,
    ):
        assert loads(type(obj), dumps(obj)) == obj
    for raw in ["{}", '{"schema_version":true}', '{"schema_version":2}', "null"]:
        with pytest.raises(ValueError):
            loads(Recipe, raw)


def test_invalid_state_and_conflict():
    s = Session("id", [single("a", "A", 1)], KitchenConfiguration(0, 500, 1, 1))
    with pytest.raises(ValueError):
        s.send("TASK_STARTED", "a/1")
    s = early()
    p = preview(s)
    rows = p.rows.copy()
    rows["p/2"] = replace(rows["p/2"], start=36600, finish=37500)
    with pytest.raises(ValueError):
        validate_recovery(s, rows, p.request)


def test_random_recovery():
    rng = random.Random(42)
    for _ in range(60):
        s = begin([single(str(i), "Job", rng.randint(2, 20)) for i in range(6)])
        k = rng.choice(list(s.running))
        s.send("TASK_EXTENDED", k, seconds=rng.randint(1, 900))
        p = preview(s, RecoveryRequest(accelerated=rng.choice([True, False])))
        for a, b in combinations(p.rows.values(), 2):
            if max(a.start, b.start) < min(a.finish, b.finish):
                assert set(a.cook_ids + a.equipment_ids).isdisjoint(
                    b.cook_ids + b.equipment_ids
                )
        s.decide(p, True)
        assert s.current == p.rows


def test_recovery_resource_collision():
    s = begin([single(str(i), "Job", 5) for i in range(4)])
    p = preview(s)
    a, b = [k for k in p.rows if k not in s.running]
    rows = p.rows.copy()
    rows[a] = replace(rows[a], allocations=rows[b].allocations)
    with pytest.raises(ValueError, match="overlap"):
        validate_recovery(s, rows, p.request)
    with pytest.raises(ValueError):
        s.decide(replace(p, rows=rows), True)


def test_stale_clock_and_delayed_completion():
    s = early()
    with pytest.raises(TypeError):
        s.graph.tasks["p/0"].equipment.clear()
    p = preview(s)
    s.tick(lambda: 36630)
    with pytest.raises(ValueError):
        s.decide(p, True)
    s.decide(preview(s), True)
    s.send("TASK_STARTED", "p/1")
    s.send("TASK_COMPLETED", "p/1", at=37900)
    assert s.timer("p/1")["elapsed"] == 1270
    assert preview(s).rows["p/2"].start == 37900
    s.send("DEADLINE_CHANGED", seconds=38000)
    assert preview(s).buffers["delay"] == 800


def test_stable_restoration_and_restart():
    s = meal()
    s.send("EQUIPMENT_FAILED", "Burner-1", at=45300)
    s.send("TASK_RECOVERY", "paneer/1", choice="wait")
    assert preview(s).blocked
    s.send("EQUIPMENT_RESTORED", "Burner-1")
    s.send("TASK_RECOVERY", "paneer/1", choice="restart")
    p = preview(s)
    assert p.rows["paneer/1"].finish == 46800
    s.decide(p, True)
    s.send("TASK_STARTED", "paneer/1")
    assert s.timer("paneer/1")["elapsed"] == 300


def test_break_and_passive():
    from virundhombal.models import Attention

    r = single("x", "Wait", 5)
    passive = replace(r.steps[0], attention=Attention.PASSIVE, cooks=0)
    s = begin(
        [replace(r, steps=(passive, replace(passive, id="2", dependencies=("1",))))],
        buffers=BufferConfig(),
    )
    s.send("BREAK_STARTED", "Cook-1", seconds=600)
    assert preview(s).buffers["adjusted"] == 600
    s.send("BREAK_ENDED", "Cook-1", at=NOON + 60)
    assert not s.breaks


def test_atomic_failed_batch():
    s = meal()
    before = s.export()
    with pytest.raises(ValueError):
        s.batch(
            [
                CookingEvent("a", s.revision, 45900, "TASK_COMPLETED", "rice/1"),
                CookingEvent(
                    "b", s.revision + 1, 45900, "EQUIPMENT_FAILED", "Burner-9"
                ),
            ]
        )
    assert s.export() == before
