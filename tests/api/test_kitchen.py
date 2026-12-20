from virundhombal.contracts import CookingEvent, encode
from virundhombal.examples.recovery_demo import single

from .test_backend import K, api, send, simple


def test_distinct_outcomes_and_actual_confirmed_start():
    s = simple()
    f = api("sessions/recovery", {"snapshot": s["snapshot"]})
    assert list(f["choices"]) == ["together"]
    e = CookingEvent(
        "physical", s["revision"], s["now"] + 7, "TASK_STARTED", "a/1", choice="confirm"
    )
    live = api("sessions/events", {"snapshot": s["snapshot"], "events": [encode(e)]})
    assert live["active"]["a/1"]["start"] == s["now"] + 7
    assert live["active"]["a/1"]["finish"] == s["now"] + 307
    assert live["recovery_required"]
    q = live["adjustment"]
    accepted = api("sessions/accept", {"snapshot": live["snapshot"], "proposal": q})
    api("sessions/accept", {"snapshot": accepted["snapshot"], "proposal": q}, 409)
    restored = api("sessions/restore", {"snapshot": accepted["snapshot"]})
    assert (
        restored["accepted"] == accepted["accepted"]
        and not restored["recovery_required"]
    )


def test_dessert_service_is_not_deduplicated_by_finish():
    plan = api(
        "plans",
        {
            "kitchen": {**K, "start": 45000},
            "mode": "FASTEST",
            "buffers": {"enabled": False, "transition": 0},
            "recipes": [
                {"recipe": encode(single(*args))}
                for args in [
                    ("paneer", "Curry", 25),
                    ("rice", "Rice", 15, "side"),
                    ("sweet", "Payasam", 10, "dessert"),
                ]
            ],
        },
    )
    s = api("sessions/start", {"plan": plan["plan"]})
    s = send(send(s, "TASK_STARTED", "paneer/1"), "TASK_STARTED", "rice/1")
    s = send(send(s, "TASK_COMPLETED", "rice/1", 900), "EQUIPMENT_FAILED", "Burner-2")
    choices = api("sessions/recovery", {"snapshot": s["snapshot"]})["choices"]
    assert choices["together"]["metrics"]["serve"] == 47100
    assert choices["split dessert"]["metrics"]["serve"] == 46800
    assert (
        choices["together"]["completion"]
        == choices["split dessert"]["completion"]
        == 47100
    )


def test_breaks_replay_overlap_extend_and_return():
    s = simple()
    t = s["now"]
    s = send(s, "BREAK_STARTED", "Cook-1", seconds=300)
    s = send(s, "BREAK_STARTED", "Cook-2", seconds=420)
    s = send(s, "BREAK_EXTENDED", "Cook-1", 120, 120)
    assert s["resources"]["breaks"] == {"Cook-1": t + 420, "Cook-2": t + 420}
    s = send(s, "BREAK_ENDED", "Cook-2", 30)
    s = api("sessions/restore", {"snapshot": s["snapshot"], "at": t + 300})
    assert s["resources"]["breaks"] == {"Cook-1": t + 420}
    s = api("sessions/restore", {"snapshot": s["snapshot"], "at": t + 420})
    assert not s["resources"]["breaks"]
    send(s, "BREAK_EXTENDED", "Cook-1", seconds=120, status=409)


def test_cannot_leave_supervised_task():
    s = send(simple(), "TASK_STARTED", "a/1")
    cook = s["active"]["a/1"]["allocations"]["Cook"][0]
    send(s, "BREAK_STARTED", cook, seconds=120, status=409)
