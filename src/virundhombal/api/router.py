"""Shared HTTP boundary. No user data or exception traces are logged."""

import json
import math
import os
from urllib.parse import parse_qsl, unquote, urlsplit
from uuid import uuid4

from ..contracts import encode
from ..services import planning, recipes, sessions
from ..services.recipes import MAX_BODY, Problem

PREFIX = "/api/v1/"
SESSIONS = ("start", "events", "restore", "recovery", "accept", "reject")
ROUTES = {
    "health": "GET",
    "recipes": "GET",
    "recipes/validate": "POST",
    "plans": "POST",
    "insights": "POST",
    **{"sessions/" + name: "POST" for name in SESSIONS},
}


def invoke(path, query, data):
    if path == "health":
        return {
            "service": "Virundhombal",
            "status": "ok",
            "api_version": "v1",
            "capabilities": [
                "recipes",
                "plans",
                "insights",
                "sessions",
                "recovery",
                "restore",
            ],
        }
    if path == "recipes":
        return recipes.cards(query)
    if path == "recipes/validate":
        recipes.fields(data, ("recipe",), ("recipe",))
        return recipes.summary(data["recipe"])
    if path.startswith("recipes/"):
        return recipes.default(path.split("/")[1])
    if path == "plans":
        return planning.plan(data)
    if path == "insights":
        return planning.insights(data)
    return sessions.handle(path.split("/")[1], data)


def inspect_json(x, depth=0):
    if depth > 24:
        raise ValueError("Too deeply nested")
    if type(x) is float and not math.isfinite(x):
        raise ValueError("Non-finite number")
    if isinstance(x, str):
        if len(x) > 2048:
            raise ValueError("Text too long")
        x.encode("utf8")
    if type(x) is dict:
        for k, v in x.items():
            inspect_json(k, depth + 1)
            inspect_json(v, depth + 1)
    elif type(x) is list:
        for v in x:
            inspect_json(v, depth + 1)


def route(method, target, headers=None, body=b"", request_id=None, problem=None, identity=None):
    meta = {"api_version": "v1", "request_id": request_id or uuid4().hex}
    headers = {k.lower(): v for k, v in (headers or {}).items()}
    response = {
        "Content-Type": "application/json; charset=utf-8",
        "Cache-Control": "no-store",
        "Vary": "Origin",
    }
    origin = headers.get("origin")
    origins = os.getenv(
        "VIRUNDHOMBAL_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000"
    ).split(",")
    if origin and origin in origins and "\n" not in origin and "\r" not in origin:
        response.update(
            {
                "Access-Control-Allow-Origin": origin,
                "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type, Authorization",
            }
        )
    try:
        if problem:
            raise problem
        if len(body) > MAX_BODY:
            raise Problem(413, "TOO_LARGE", "Request exceeds byte limit")
        url = urlsplit(target)
        path = unquote(url.path).removeprefix(PREFIX)
        private = path == "me/recipes" or (path.startswith("me/recipes/") and path.count("/") == 2)
        expected = method if private and method in ("GET", "POST", "PUT", "DELETE", "OPTIONS") else ROUTES.get(path)
        if path.startswith("recipes/") and path.count("/") == 1 and not expected:
            expected = "GET"
        if not url.path.startswith(PREFIX) or not expected:
            raise Problem(404, "NOT_FOUND", "Unknown endpoint")
        if method == "OPTIONS":
            data = {}
        elif method != expected:
            response["Allow"] = expected + ", OPTIONS"
            raise Problem(405, "METHOD_NOT_ALLOWED", "Unsupported method")
        else:
            payload = {}
            if method in ("POST", "PUT"):
                if (
                    headers.get("content-type", "").split(";")[0].strip().lower()
                    != "application/json"
                ):
                    raise Problem(415, "CONTENT_TYPE", "Expected application/json")
                try:
                    payload = json.loads(body.decode("utf8"))
                    inspect_json(payload)
                    if type(payload) is not dict:
                        raise ValueError
                except (ValueError, RecursionError):
                    raise Problem(
                        400, "INVALID_JSON", "Expected bounded UTF-8 JSON object"
                    ) from None
            if private:
                from ..services.cloud import handle
                data = handle(method, path, payload, identity)
            else:
                data = invoke(path, dict(parse_qsl(url.query, max_num_fields=32)), payload)
        result = {"success": True, "data": encode(data), "meta": meta}
        return (
            200,
            response,
            json.dumps(
                result, ensure_ascii=False, allow_nan=False, separators=(",", ":")
            ).encode(),
        )
    except Problem as exc:
        err = exc
    except ValueError as exc:
        err = Problem(422, "INVALID_INPUT", str(exc)[:180])
    except (KeyError, TypeError, IndexError, AttributeError, OverflowError):
        err = Problem(422, "INVALID_INPUT", "Missing or invalid field")
    except Exception:  # noqa: BLE001 - transport boundary must never expose a traceback
        err = Problem(500, "INTERNAL_ERROR", "Unexpected application error")
    result = {
        "success": False,
        "error": {"code": err.code, "message": str(err), "details": err.details},
        "meta": meta,
    }
    return err.status, response, json.dumps(result).encode()
