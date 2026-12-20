import base64
import json
from copy import deepcopy
from pathlib import Path

import pytest

from virundhombal.api.lambda_handler import handler
from virundhombal.api.router import route
from virundhombal.contracts import CookingEvent, encode
from virundhombal.examples.api_demo import MENU, demo, wire
from virundhombal.examples.recovery_demo import single
from virundhombal.services.planning import fingerprint
from virundhombal.services.recipes import MAX_BODY

FIX = Path(__file__).parents[1] / "fixtures"
K = {"start": 39600, "deadline": 46800, "cooks": 2, "burners": 2, "ovens": 1}


def api(path, data=None, status=200):
    code, _headers, body = route(
        "GET" if data is None else "POST",
        "/api/v1/" + path,
        {"Content-Type": "application/json"},
        wire(data) if data is not None else b"",
    )
    res = json.loads(body)
    assert code == status, res.get("error")
    assert res["meta"]["request_id"] and res["meta"]["api_version"] == "v1"
    assert res["success"] == (code == 200)
    return res.get("data", res.get("error"))


def send(s, kind, target="", elapsed=0, seconds=0, status=200):
    e = CookingEvent(
        f"evt{s['revision']}", s["revision"], s["now"] + elapsed, kind, target, seconds
    )
    return api(
        "sessions/events", {"snapshot": s["snapshot"], "events": [encode(e)]}, status
    )


def simple():
    jobs = [{"recipe": encode(single(k, k, 5))} for k in ("a", "b")]
    plan = api(
        "plans",
        {"kitchen": K, "recipes": jobs, "buffers": {"enabled": False, "transition": 0}},
    )
    return api("sessions/start", {"plan": plan["plan"]})


def test_catalogue():
    assert api("health")["status"] == "ok"
    assert len(api("recipes")) == 12
    assert len(api("recipes?q=சப்பாத்தி")) == 1
    assert len(api("recipes?category=dessert")) == 3
    assert api("recipes/no-such-id", status=404)["code"] == "NOT_FOUND"


@pytest.mark.parametrize("key", [r["id"] for r in api("recipes")])
def test_default(key):
    r = api("recipes/" + key)
    assert r["tamil"] and r["recipe"]["ingredients"]
    result = api("recipes/validate", {"recipe": r["recipe"]})
    assert result["valid"] and result["sequential"] > 0
    assert api("plans", {"recipes": [key], "kitchen": K})["status"] == "VALID"


def test_custom():
    r = api("recipes/chapati")["recipe"]
    r["name"] = "எங்கள் சப்பாத்தி"
    r["ingredients"][0]["notes"] = "private family text"
    assert api("recipes/validate", {"recipe": r})["recipe"] == r
    d = api("plans", {"recipes": [{"recipe": r}, {"recipe": r}], "kitchen": K})
    assert set(d["dishes"]) == {
        "chapati",
        "chapati-2",
    } and "private family text" not in str(d)
    assert api("recipes/chapati")["recipe"] != r


@pytest.mark.parametrize(
    "change",
    [
        {"duration": False},
        {"duration": 0},
        {"dependencies": ["missing"]},
        {"dependencies": ["4"]},
        {"equipment": {"Burner": 9}},
        {"cooks": -1},
    ],
)
def test_bad_recipe(change):
    r = api("recipes/chapati")["recipe"]
    r["steps"][0].update(change)
    error = api("recipes/validate", {"recipe": r}, 422)
    assert error["details"][0]["field"].startswith("recipe.steps")


@pytest.mark.parametrize(
    "change",
    [
        {"cooks": True},
        {"burners": -1},
        {"deadline": 300000},
        {"cooks": 9},
        {"burners": 3.5},
    ],
)
def test_kitchen(change):
    api("plans", {"recipes": ["chapati"], "kitchen": {**K, **change}}, 422)


def test_limits():
    api("plans", {**MENU, "recipes": ["chapati"] * 13}, 422)
    api("plans", {**MENU, "recipes": ["eggless-christmas-cake"] * 9}, 422)
    api("plans", {**MENU, "breaks": {"Cook-12": [[0, 100]]}}, 422)
    assert (
        api("plans", {**MENU, "kitchen": {**K, "burners": 0}})["status"] == "INFEASIBLE"
    )
    assert (
        len(
            api(
                "insights",
                {"recipes": ["chapati"], "kitchen": K, "alternatives": [[1, 1]]},
            )
        )
        == 2
    )


@pytest.mark.parametrize("mode", ["BALANCED", "FASTEST", "FRESHNESS_FIRST"])
def test_preserve_plan(mode):
    meal = api(
        "plans",
        {
            **MENU,
            "mode": mode,
            "courses": {"dessert": 47700},
            "preferences": {"jeera-rice": {"window": 300}},
            "breaks": {"Cook-1": [[39600, 40200]]},
        },
    )
    p = meal["plan"]
    s = api("sessions/start", {"plan": p})
    assert not s["recovery_required"] and s["now"] == meal["recommended_start"]
    assert s["snapshot"]["plan"] == p and s["buffer"]["recommended"] == 300
    assert s["accepted"] == {r["task_id"]: r for r in p["tasks"]}
    assert (
        api("sessions/restore", {"snapshot": s["snapshot"]})["accepted"]
        == s["accepted"]
    )
    late = api("sessions/start", {"plan": p, "at": s["now"] + 100})
    assert late["adjustment"] and late["accepted"] == s["accepted"]
    send(late, "TASK_STARTED", p["tasks"][0]["task_id"], status=409)


def test_backwards():
    data = api(
        "plans",
        {
            "kitchen": K,
            "recipes": [{"recipe": encode(single("main", "M", 20))}],
            "buffers": {"transition": 0, "override": 300},
        },
    )
    assert (data["recommended_start"], data["completion"]) == (45300, 46500)
    s = api("sessions/start", {"plan": data["plan"], "at": 39600})
    assert s["recovery_required"] and s["adjustment"] and s["now"] == 39600


def test_independent_timers():
    s = simple()
    for k in ("a/1", "b/1"):
        s = send(s, "TASK_STARTED", k)
    s = api("sessions/restore", {"snapshot": s["snapshot"], "at": s["now"] + 300})
    assert set(s["awaiting"]) == {"a/1", "b/1"} and len(s["resources"]["occupied"]) == 4
    s = send(s, "TASK_TIMER_EXPIRED", "a/1")
    s = send(s, "TASK_COMPLETED", "a/1")
    assert s["awaiting"] == ["b/1"] and s["state"] == "RUNNING"
    s = send(s, "TASK_EXTENDED", "b/1", 120, 300)
    assert (
        s["timers"]["b/1"]["remaining"] == 300 and len(s["resources"]["occupied"]) == 2
    )


def test_decisions():
    s = send(simple(), "TASK_STARTED", "a/1")
    s = send(s, "TASK_COMPLETED", "a/1", 60)
    data = api("sessions/recovery", {"snapshot": s["snapshot"], "early_task": "a/1"})
    p = next(v for k, v in data["choices"].items() if k.endswith("original"))
    accepted = api("sessions/accept", {"snapshot": s["snapshot"], "proposal": p})
    assert list(accepted["resources"]["breaks"].values()) == [s["now"] + 240]
    api("sessions/accept", {"snapshot": accepted["snapshot"], "proposal": p}, 409)
    fail = send(s, "EQUIPMENT_FAILED", "Burner-2")
    proposal = api("sessions/recovery", {"snapshot": fail["snapshot"]})["proposal"]
    rejected = api(
        "sessions/reject", {"snapshot": fail["snapshot"], "proposal": proposal}
    )
    assert rejected["completed"] == s["completed"] and rejected["resources"][
        "offline"
    ] == ["Burner-2"]
    proposal["completion"] += 1
    api("sessions/accept", {"snapshot": fail["snapshot"], "proposal": proposal}, 409)


def test_batch_pause_and_replay():
    s = send(simple(), "TASK_STARTED", "a/1")
    ev = [
        encode(CookingEvent(str(i), s["revision"] + i, s["now"] + 300, kind, target))
        for i, (kind, target) in enumerate(
            [("TASK_COMPLETED", "a/1"), ("EQUIPMENT_FAILED", "Burner-1")]
        )
    ]
    result = api("sessions/events", {"snapshot": s["snapshot"], "events": ev})
    assert result["completed"] and result["resources"]["offline"] == ["Burner-1"]
    dup = api("sessions/events", {"snapshot": result["snapshot"], "events": ev})
    assert dup["revision"] == result["revision"]
    paused = send(result, "SESSION_PAUSED")
    assert (
        api(
            "sessions/restore",
            {"snapshot": paused["snapshot"], "at": paused["now"] + 300},
        )["now"]
        == paused["now"]
    )
    assert send(paused, "SESSION_RESUMED")["state"] == "RUNNING"


def test_blocked():
    s = send(simple(), "EQUIPMENT_FAILED", "Burner-1")
    s = send(s, "EQUIPMENT_FAILED", "Burner-2")
    assert s["forecast"] == "BLOCKED" and s["expected_completion"] is None
    assert send(s, "EQUIPMENT_RESTORED", "Burner-1")["forecast"] == "CONFIRMED"


def test_tampered_state():
    s = simple()
    state = deepcopy(s["snapshot"])
    state["events"][0]["revision"] = 42
    state["checksum"] = fingerprint({k: v for k, v in state.items() if k != "checksum"})
    api("sessions/restore", {"snapshot": state}, 422)
    p = state["plan"]
    p["tasks"][0]["allocations"]["Cook"] = ["Cook-9"]
    p["id"] = fingerprint({k: v for k, v in p.items() if k != "id"})
    api("sessions/start", {"plan": p}, 422)


@pytest.mark.parametrize(
    "method,path,content,body,status",
    [
        ("POST", "plans", "application/json", b"{", 400),
        ("POST", "plans", "text/plain", b"{}", 415),
        ("POST", "plans", "application/json", b"x" * (MAX_BODY + 1), 413),
        ("POST", "plans", "application/json", b'{"n":NaN}', 400),
        ("GET", "plans", "", b"", 405),
        ("GET", "missing", "", b"", 404),
        ("OPTIONS", "plans", "", b"", 200),
    ],
)
def test_transport(method, path, content, body, status):
    code, h, out = route(
        method,
        "/api/v1/" + path,
        {"content-type": content, "origin": "http://localhost:8000"},
        body,
    )
    assert (
        code == status
        and "Access-Control-Allow-Origin" in h
        and json.loads(out)["meta"]
    )


def test_lambda():
    ev = json.loads((FIX / "lambda-v2.json").read_text())
    result = handler(ev)
    assert json.loads(result["body"])["data"] == api("recipes?category=dessert")
    assert json.loads(result["body"])["meta"]["request_id"] == "local-fixture"
    ev.update(
        rawPath="/api/v1/plans",
        rawQueryString="",
        isBase64Encoded=True,
        body=base64.b64encode((FIX / "api-plan.json").read_bytes()).decode(),
    )
    ev["headers"]["content-type"] = "application/json"
    ev["requestContext"]["http"]["method"] = "POST"
    assert json.loads(handler(ev)["body"])["data"] == api("plans", MENU)
    ev["body"] = "!"
    assert handler(ev)["statusCode"] == 400
    ev["body"] = "A" * (MAX_BODY * 2)
    assert handler(ev)["statusCode"] == 413
    ev.update(body="", isBase64Encoded=False)
    ev["requestContext"]["http"]["method"] = "OPTIONS"
    assert handler(ev)["statusCode"] == 200


def test_http_end_to_end():
    r = demo()
    assert r["catalogue"] == 12 and r["preserved"]
    assert (r["start"], r["original"], r["revised"]) == (44040, 46500, 47820)
    s = r["restored"]
    assert s["resources"]["offline"] == ["Burner-2"] and s["revision"] == 6
    assert s["timers"][r["early"]]["elapsed"] == 60
    assert all(
        "Burner-2" not in row["allocations"].get("Burner", [])
        for key, row in s["accepted"].items()
        if key not in s["completed"]
    )
