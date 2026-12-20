"""Direct API Gateway HTTP API v2 adapter. No SDK or remote calls."""

import base64
from urllib.parse import urlencode

from ..services.recipes import MAX_BODY, Problem
from .router import route


def handler(event, context=None):
    try:
        if event["version"] != "2.0":
            raise ValueError
        ctx = event["requestContext"]
        method = ctx["http"]["method"]
        path = event["rawPath"]
        query = event.get("rawQueryString") or urlencode(
            event.get("queryStringParameters") or {}
        )
        headers = event.get("headers") or {}
        body = event.get("body") or ""
        rid = ctx.get("requestId")
        if (
            not all(isinstance(x, str) for x in (method, path, body, query))
            or not isinstance(headers, dict)
            or not all(isinstance(v, str) for v in headers.values())
            or (rid is not None and not isinstance(rid, str))
        ):
            raise ValueError
        encoded = event.get("isBase64Encoded", False)
        if type(encoded) is not bool:
            raise ValueError
        if len(body) > (4 * ((MAX_BODY + 2) // 3) if encoded else MAX_BODY):
            args = route(
                method,
                path,
                headers,
                request_id=rid,
                problem=Problem(413, "TOO_LARGE", "Request exceeds byte limit"),
            )
        else:
            raw = base64.b64decode(body, validate=True) if encoded else body.encode()
            claims = ctx.get("authorizer", {}).get("jwt", {}).get("claims", {})
            identity = claims.get("sub") if claims.get("token_use") == "access" else None
            args = route(method, path + "?" + query, headers, raw, rid, identity=identity)
    except (KeyError, TypeError, ValueError, AttributeError):
        args = route(
            "", "", problem=Problem(400, "INVALID_EVENT", "Invalid HTTP API v2 event")
        )
    status, headers, body = args
    return {
        "statusCode": status,
        "headers": headers,
        "body": body.decode(),
        "isBase64Encoded": False,
    }
