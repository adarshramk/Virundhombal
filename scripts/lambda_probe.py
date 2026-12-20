"""Executed by verify_packages in an isolated interpreter with the ZIP extracted."""

import json
import sys
from pathlib import Path

assert sys.version_info[:2] == (3, 12)
assert sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
root = Path.cwd()
sys.path.insert(0, str(root))
from virundhombal.api.lambda_handler import handler

assert callable(handler)
assert (
    Path(handler.__code__.co_filename).resolve()
    == root / "virundhombal/api/lambda_handler.py"
)
fixtures = json.load(sys.stdin)
calls = []


def invoke(event):
    response = json.loads(json.dumps(handler(event)))
    assert response["statusCode"] == 200, response
    assert response["isBase64Encoded"] is False
    assert response["headers"]["Content-Type"].startswith("application/json")
    body = json.loads(response["body"])
    assert (
        body["success"]
        and body["meta"]["request_id"] == event["requestContext"]["requestId"]
    )
    calls.append(event["rawPath"])
    return body["data"]


def call(path, payload=None):
    event = json.loads(json.dumps(fixtures["recipes" if payload is None else "plan"]))
    event["rawPath"] = event["requestContext"]["http"]["path"] = "/api/v1/" + path
    event["pathParameters"]["proxy"] = path
    if payload is not None:
        event["body"] = json.dumps(payload, ensure_ascii=False)
    return invoke(event)


assert invoke(fixtures["health"])["status"] == "ok"
cards = invoke(fixtures["recipes"])
assert len({c["id"] for c in cards}) == len(cards) == 12
for card in cards:
    item = call("recipes/" + card["id"])
    assert item["tamil"] == card["tamil"] and not item["tamil"].isascii()
    recipe = item["recipe"]
    assert recipe["id"] == card["id"]
    recipe["name"] = item["tamil"]
    validated = call("recipes/validate", {"recipe": recipe})
    assert validated["valid"] and validated["recipe"]["name"] == item["tamil"]
meal = invoke(fixtures["plan"])
assert meal["status"] == "VALID"
menu = json.loads(fixtures["plan"]["body"])
assert call("insights", {**menu, "alternatives": [[3, 2], [2, 3]]})
s = call("sessions/start", {"plan": meal["plan"]})
task = meal["plan"]["tasks"][0]["task_id"]
fact = {
    "schema_version": 1,
    "id": "probe",
    "kind": "TASK_STARTED",
    "target": task,
    "at": s["now"],
    "revision": s["revision"],
    "seconds": 0,
    "choice": "",
    "request": None,
}
s = call("sessions/events", {"snapshot": s["snapshot"], "events": [fact]})
assert task in s["active"]
options = call("sessions/recovery", {"snapshot": s["snapshot"]})
decision = {"snapshot": s["snapshot"], "proposal": options["proposal"]}
for action in ("accept", "reject"):
    updated = call("sessions/" + action, decision)
    assert updated["revision"] == s["revision"] + 1
    restored = call("sessions/restore", {"snapshot": updated["snapshot"]})
    assert restored["snapshot"] == updated["snapshot"]
for name, module in sys.modules.items():
    if name.startswith("virundhombal"):
        assert Path(module.__file__).resolve().is_relative_to(root)
print(
    f"Python {sys.version.split()[0]}, isolated handler, 12 recipes, Tamil round trip, {len(calls)} HTTP v2 calls passed"
)
