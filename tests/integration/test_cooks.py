"""Progress, availability and physical interventions are separate replayable facts."""

from dataclasses import replace

import pytest

from virundhombal.continuation import independent
from virundhombal.contracts import RecoveryRequest
from virundhombal.examples.recovery_demo import NOON, begin, single
from virundhombal.models import Attention
from virundhombal.recovery import preview
from virundhombal.session import Session


def interrupted(interruptible=False):
    job = single("curry", "Prepare masala", 15)
    job = replace(job, steps=(replace(job.steps[0], interruptible=interruptible),))
    s = begin([job, single("rice", "Rice", 5)], burners=1)
    key = next(iter(s.running))
    cook = s.running[key].cook_ids[0]
    s.send("COOK_UNAVAILABLE", cook, at=NOON + 300)
    return s, key, cook


def test_interruption_holds_equipment_and_rejects_invalid_team():
    s, key, cook = interrupted()
    assert s.timer(key)["elapsed"] == 300 and s.remaining[key] == 600
    assert s.resources.occupied == {"Burner-1": key}
    assert key not in s.done and not independent(s)
    other = next(iter(s.teams(key)))
    with pytest.raises(ValueError):
        s.send("TASK_RESUMED", key, choice=cook[-1])
    with pytest.raises(ValueError):
        s.send("TASK_RECOVERY", key, choice="pause")
    s.send("BREAK_STARTED", "Cook-" + other, seconds=120)
    with pytest.raises(ValueError):
        s.send("TASK_RESUMED", key, choice=other)
    s.send("EQUIPMENT_FAILED", "Burner-1")
    s.send("COOK_AVAILABLE", cook)
    assert not s.teams(key)
    s.send("EQUIPMENT_RESTORED", "Burner-1")
    s.send("TASK_RESUMED", key, choice=cook[-1])
    assert s.running[key].finish == NOON + 900
    with pytest.raises(ValueError):
        s.send("TASK_RESUMED", key, choice=cook[-1])


def test_handover_preserves_segments_through_replay_and_return():
    s, key, cook = interrupted()
    team = next(iter(s.teams(key)))
    s.send("TASK_RESUMED", key, choice=team, at=NOON + 360)
    row = s.running[key]
    assert row.cook_ids == ("Cook-" + team,) and row.finish == NOON + 960
    s.decide(preview(s), True)
    s.send("COOK_AVAILABLE", cook, at=NOON + 420)
    s = Session.restore(s.export())
    assert preview(s).rows[key] == row
    assert s.timer(key)["elapsed"] == 360
    s.send("TASK_COMPLETED", key, at=row.finish)
    assert s.timer(key)["elapsed"] == 900
    assert key not in s.running and not s.resources.occupied


def test_pause_only_after_explicit_release():
    s, key, cook = interrupted(True)
    s.send("TASK_RECOVERY", key, choice="pause")
    assert key in s.interrupted and not s.resources.occupied
    assert s.remaining[key] == 600
    s.send("COOK_AVAILABLE", cook)
    s.send("TASK_RECOVERY", key, seconds=600, choice="resume")
    row = preview(s).rows[key]
    assert row.finish - row.start == 600
    assert not s.running


def test_explicit_completion_at_interruption_excludes_waiting():
    s, key, _ = interrupted()
    s.send("TASK_RECOVERY", key, at=NOON + 390, choice="complete")
    assert s.done[key].finish == NOON + 300
    assert s.timer(key)["elapsed"] == 300
    assert not s.resources.occupied
    with pytest.raises(ValueError):
        s.send("TASK_COMPLETED", key)


def test_break_superseded_and_passive_timer_unchanged():
    r = single("milk", "Rest", 15)
    r = replace(r, steps=(replace(r.steps[0], cooks=0, attention=Attention.PASSIVE),))
    s = begin([r])
    original = s.running.copy()
    s.send("BREAK_STARTED", "Cook-1", seconds=300)
    s.send("BREAK_STARTED", "Cook-2", seconds=300)
    s.send("BREAK_EXTENDED", "Cook-1", seconds=120)
    s.send("COOK_UNAVAILABLE", "Cook-1", at=NOON + 120)
    s.send("COOK_AVAILABLE", "Cook-1", at=NOON + 150)
    assert s.breaks == {"Cook-2": NOON + 300}
    s.tick(lambda: NOON + 360)
    restored = Session.restore(s.export())
    assert restored.running == original and restored.resources.occupied == {
        "Burner-1": "milk/1"
    }
    assert restored.break_history[0]["until"] == NOON + 420
    assert [b["end"] - b["start"] for b in restored.break_history] == [120, 300]


def test_repeated_availability_and_all_cooks_blocked():
    jobs = [single(str(i), str(i), 5) for i in range(4)]
    s = begin(jobs)
    for key in list(s.running):
        s.send("TASK_COMPLETED", key, at=NOON + 300)
    done = s.done.copy()
    for _ in range(3):
        s.send("COOK_UNAVAILABLE", "Cook-2")
        s.decide(preview(s), True)
        assert all(
            "Cook-2" not in v.cook_ids for k, v in s.current.items() if k not in done
        )
        s.send("COOK_AVAILABLE", "Cook-2")
        s.decide(preview(s, RecoveryRequest(accelerated=True)), True)
        assert any(
            "Cook-2" in v.cook_ids and v.start == s.now
            for k, v in s.current.items()
            if k not in done
        )
        assert s.done == done and not s.offline
    s.send("COOK_UNAVAILABLE", "Cook-1")
    s.send("COOK_UNAVAILABLE", "Cook-2")
    assert preview(s).blocked
    s.send("COOK_AVAILABLE", "Cook-1")
    assert not preview(s).blocked
