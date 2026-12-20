from virundhombal.api.router import route
from virundhombal.contracts import encode
from virundhombal.examples.recovery_demo import single

from .test_backend import K, api, send


def test_rest_and_course_reserve():
    meal = api(
        "plans",
        {
            "recipes": [{"recipe": encode(single("cake", "Cake", 10, "dessert"))}],
            "kitchen": K,
            "courses": {"dessert": 47700},
            "buffers": {"override": 300},
            "preferences": {"cake": {"rest": 120, "window": 600}},
        },
    )
    s = api("sessions/start", {"plan": meal["plan"]})
    assert s["expected_completion"] == 47280 and s["buffer"]["remaining"] == 300
    assert s["dishes"]["cake"]["ready"] == 47400
    s = send(s, "TASK_STARTED", "cake/1")
    s = send(s, "TASK_EXTENDED", "cake/1", seconds=120)
    assert s["buffer"]["remaining"] == 180 and s["adjustment"]["buffers"]["delay"] == 0
    assert s["adjustment"]["metrics"]["buffer_change"] == 120


def test_calendar_recovery():
    meal = api(
        "plans",
        {
            "recipes": [{"recipe": encode(single("p", "Pot", 10))}],
            "kitchen": {**K, "burners": 1},
            "breaks": {"Burner-1": [[39600, 40800]]},
        },
    )
    s = api("sessions/start", {"plan": meal["plan"], "at": 39600})
    p = api(
        "sessions/recovery",
        {"snapshot": s["snapshot"], "request": {"accelerated": True}},
    )["proposal"]
    assert p["rows"]["p/1"]["start"] == 40800
    s = api("sessions/accept", {"snapshot": s["snapshot"], "proposal": p})
    send(s, "TASK_STARTED", "p/1", status=409)
    s = send(s, "TASK_STARTED", "p/1", 1200)
    assert s["resources"]["occupied"]["Burner-1"] == "p/1"


def test_partial_and_restore():
    meal = api(
        "plans",
        {"recipes": ["cucumber-raita", "jeera-rice"], "kitchen": {**K, "burners": 1}},
    )
    s = api("sessions/start", {"plan": meal["plan"]})
    s = send(s, "EQUIPMENT_FAILED", "Burner-1")
    f = api("sessions/recovery", {"snapshot": s["snapshot"]})
    assert f["status"] == "BLOCKED"
    selected = f["independent"]["cucumber-raita/1"]
    s = api("sessions/accept", {"snapshot": s["snapshot"], "continuation": selected})
    restored = api("sessions/restore", {"snapshot": s["snapshot"]})
    assert restored["active"]["cucumber-raita/1"] == selected["row"]
    assert restored["recovery_required"] and restored["resources"]["offline"] == [
        "Burner-1"
    ]


def test_origin_and_private_fields():
    _, headers, _ = route(
        "OPTIONS", "/api/v1/plans", {"Origin": "https://unlisted.invalid"}
    )
    assert "Access-Control-Allow-Origin" not in headers
    recipe = api("recipes/jeera-rice")["recipe"]
    recipe["ingredients"][0]["quantity"] = False
    assert api("recipes/validate", {"recipe": recipe}, 422)["details"][0][
        "field"
    ].endswith("quantity")
