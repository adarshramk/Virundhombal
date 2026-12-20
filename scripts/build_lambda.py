"""Build the Python 3.12 handler and offline HTTP API v2 console events."""

import json

from deployment import DIST, ROOT, archive, report

MODULES = [
    "__init__",
    "buffers",
    "continuation",
    "contracts",
    "graph",
    "insights",
    "models",
    "optimization",
    "recovery",
    "scheduler",
    "session",
    "validation",
    "api/__init__",
    "api/lambda_handler",
    "api/router",
    "services/__init__",
    "services/planning",
    "services/recipes",
    "services/sessions",
    "services/cloud",
]
RECIPES = [
    "carrot-halwa",
    "chapati",
    "cucumber-raita",
    "eggless-christmas-cake",
    "gobi-manchurian",
    "jeera-rice",
    "paal-payasam",
    "paneer-butter-masala",
    "tomato-soup",
    "vegetable-biryani",
    "vegetable-cutlet",
    "vegetable-kurma",
]
MENU = {
    "recipes": ["jeera-rice", "paal-payasam", "cucumber-raita"],
    "kitchen": {"start": 39600, "deadline": 46800, "cooks": 2, "burners": 2},
}
TARGET = DIST / "virundhombal-lambda.zip"


def event(path, payload=None):
    method = "GET" if payload is None else "POST"
    url = "/api/v1/" + path
    result = {
        "version": "2.0",
        "routeKey": "ANY /api/v1/{proxy+}",
        "rawPath": url,
        "rawQueryString": "",
        "headers": {"accept": "application/json"},
        "requestContext": {
            "stage": "$default",
            "requestId": "console-" + path.replace("/", "-"),
            "http": {"method": method, "path": url, "protocol": "HTTP/1.1"},
        },
        "pathParameters": {"proxy": path},
        "isBase64Encoded": False,
    }
    if payload is not None:
        result["headers"]["content-type"] = "application/json"
        result["body"] = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return result


def build():
    paths = [f"virundhombal/{m}.py" for m in MODULES]
    paths.extend(f"virundhombal/data/recipes/{r}.json" for r in RECIPES)
    archive(TARGET, {p: (ROOT / "src" / p).read_bytes() for p in paths})
    for name, fixture in {
        "health": event("health"),
        "recipes": event("recipes"),
        "plan": event("plans", MENU),
    }.items():
        path = DIST / f"{name}-event.json"
        path.write_text(
            json.dumps(fixture, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        report(path)


if __name__ == "__main__":
    build()
