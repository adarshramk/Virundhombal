"""Real HTTP round trip through a temporary loopback server."""

import json
from http.client import HTTPConnection
from threading import Thread
from time import perf_counter

from ..api.local_server import server
from ..contracts import CookingEvent, encode

MENU = {
    "recipes": ["jeera-rice", "paal-payasam", "cucumber-raita"],
    "kitchen": {"start": 39600, "deadline": 46800, "cooks": 2, "burners": 2},
    "mode": "BALANCED",
    "buffers": {"transition": 60, "override": 300},
}


def wire(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":")).encode()


def demo():
    measurements = []
    with server(0) as http:
        worker = Thread(target=http.serve_forever, daemon=True)
        worker.start()

        def call(path, **data):
            body = wire(data) if data else b""
            conn = HTTPConnection("127.0.0.1", http.server_port, timeout=15)
            start = perf_counter()
            try:
                conn.request(
                    "POST" if data else "GET",
                    "/api/v1/" + path,
                    body,
                    {"Content-Type": "application/json"},
                )
                response = conn.getresponse()
                raw = response.read()
                measurements.append(
                    (
                        path,
                        len(body),
                        len(raw),
                        round((perf_counter() - start) * 1000, 2),
                    )
                )
                result = json.loads(raw)
                if not result["success"]:
                    raise RuntimeError(result["error"])
                return result["data"]
            finally:
                conn.close()

        def update(s, kind, key, elapsed=0):
            e = CookingEvent(
                f"demo-{s['revision']}", s["revision"], s["now"] + elapsed, kind, key
            )
            return call("sessions/events", snapshot=s["snapshot"], events=[encode(e)])

        try:
            cards = call("recipes")
            meal = call("plans", **MENU)
            plan = meal["plan"]
            s = call("sessions/start", plan=plan)
            preserved = all(
                row == s["accepted"][row["task_id"]] for row in plan["tasks"]
            )
            key = plan["tasks"][0]["task_id"]
            s = update(s, "TASK_STARTED", key)
            s = update(s, "TASK_COMPLETED", key, 60)
            early = call("sessions/recovery", snapshot=s["snapshot"], early_task=key)
            s = call(
                "sessions/accept",
                snapshot=s["snapshot"],
                proposal=early["choices"]["continue"],
            )
            s = update(s, "EQUIPMENT_FAILED", "Burner-2")
            options = call("sessions/recovery", snapshot=s["snapshot"])
            p = options["proposal"]
            s = call("sessions/accept", snapshot=s["snapshot"], proposal=p)
            restored = call("sessions/restore", snapshot=s["snapshot"])
            return {
                "catalogue": len(cards),
                "start": meal["recommended_start"],
                "original": meal["completion"],
                "preserved": preserved,
                "early": key,
                "revised": p["completion"],
                "changed": p["changed"],
                "snapshot_bytes": len(wire(s["snapshot"])),
                "proposal_bytes": len(wire(p)),
                "restored": restored,
                "measurements": measurements,
            }
        finally:
            http.shutdown()
            worker.join()


def main():
    r = demo()
    s = r["restored"]
    print("# Milestone 4 local HTTP results\n")
    print(
        f"Retrieved {r['catalogue']} recipes. Balanced plan for Jeera Rice, Paal Payasam and Cucumber Raita. Times are seconds from midnight. Start {r['start']}, projected completion {r['original']}. Exact assignments preserved = {r['preserved']}."
    )
    print(
        f"\nConfirmed {r['early']} after 60 seconds and accepted immediate continuation. Burner-2 failed. Revised finish {r['revised']}. Changed tasks {r['changed']}. Restored revision {s['revision']}, completed {list(s['completed'])}, offline {s['resources']['offline']}."
    )
    print(
        f"\nSnapshot {r['snapshot_bytes']} bytes. Recovery proposal {r['proposal_bytes']} bytes. One local Windows loopback run using CPython 3.12. Body sizes exclude headers. Elapsed time includes connection and response read.\n"
    )
    print("| Endpoint | Request bytes | Response bytes | Local ms |\n|---|---|---|---|")
    for path, a, b, t in r["measurements"]:
        print(f"| {path} | {a} | {b} | {t} |")


if __name__ == "__main__":
    main()
