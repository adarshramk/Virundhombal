"""Reproducible recovery scenarios with a logical clock."""

import argparse
import json

from ..contracts import BufferConfig, RecoveryRequest, encode, minutes
from ..models import CookingTask, KitchenConfiguration, Recipe
from ..recovery import preview
from ..session import Session
from .demo import clock

ZERO = BufferConfig(0, False)
NOON = 43200


def single(key, name, duration, course="main", burner=True):
    return Recipe(
        key,
        name,
        (
            CookingTask(
                "1", key, name, minutes(duration), {"Burner": 1} if burner else {}
            ),
        ),
        course=course,
    )


def begin(recipes, start=NOON, cooks=2, burners=2, buffers=ZERO):
    s = Session(
        "demo", recipes, KitchenConfiguration(start, 46800, cooks, burners), buffers
    )
    s.send("SESSION_STARTED")
    for key, row in s.current.items():
        if row.start == s.now:
            s.send("TASK_STARTED", key)
    return s


def meal(duration=10):
    return begin(
        [
            single("paneer", "Paneer curry", 25),
            single("rice", "Rice", 15, "side"),
            single("sweet", "Payasam", duration, "dessert"),
        ],
        45000,
    )


def early():
    steps = tuple(
        CookingTask(
            str(i), "p", name, minutes(n), dependencies=(str(i - 1),) if i else ()
        )
        for i, (name, n) in enumerate(
            [("Chop onions", 10), ("Prepare gravy", 20), ("Finish paneer", 15)]
        )
    )
    s = begin([Recipe("p", "Paneer", steps)], 36000, 1, 0)
    s.send("TASK_COMPLETED", "p/0", at=36300)
    return s


def timers(second=12):
    a = single("a", "A", 5)
    if second == 5:
        a = Recipe(
            "a",
            "A",
            (*a.steps, CookingTask("2", "a", "Successor", 300, {"Burner": 1}, ("1",))),
        )
    return begin([a, single("b", "B", second)])


def snapshot(s, **choices):
    return {
        "original": s.original,
        "event": s.events[-1],
        "time": s.now,
        "done": s.done,
        "running": s.running,
        "timers": {k: s.timer(k) for k in s.graph.tasks},
        "choices": choices or {"forecast": preview(s)},
    }


def scenarios():
    for n in (10, 15):
        s = meal(n)
        s.send("TASK_COMPLETED", "rice/1", at=45900)
        s.send("EQUIPMENT_FAILED", "Burner-2")
        yield (
            f"A. Burner failure, {n} min Payasam",
            snapshot(
                s, together=preview(s), split=preview(s, RecoveryRequest(split=True))
            ),
        )
    s = early()
    yield "B. Early finish", snapshot(s, **s.options("p/0", 480))
    s = timers()
    s.tick(lambda: NOON + 300)
    yield "C. Independent timers at minute 5", snapshot(s)
    s.tick(lambda: NOON + 420)
    yield "C. Independent timers at minute 7", snapshot(s)
    s = timers(5)
    s.tick(lambda: NOON + 300)
    s.send("TASK_COMPLETED", "a/1")
    s.send("TASK_STARTED", "a/2")
    yield "D. Simultaneous expiry", snapshot(s)
    s = begin([single("meal", "Meal", 50)], buffers=BufferConfig(0))
    for delay in (0, 5, 10):
        if delay:
            s.send("TASK_EXTENDED", "meal/1", seconds=minutes(delay))
        yield f"E. Add {delay} minutes", snapshot(s)
    s = meal()
    s.send("EQUIPMENT_FAILED", "Burner-1", at=45300)
    yield "F. Occupied burner", snapshot(s)
    s.send("EQUIPMENT_FAILED", "Burner-2")
    yield "G. All burners unavailable", snapshot(s)
    s = Session.restore(early().export())
    s.decide(preview(s, RecoveryRequest(accelerated=True)), True)
    s.send("TASK_STARTED", "p/1")
    yield "H. Reload and continue", snapshot(s)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    data = dict(scenarios())
    if parser.parse_args().json:
        print(json.dumps(encode(data)))
        return
    print(
        "# Milestone 2 results\n\nLogical clock times. Buffer values and timers use seconds. Scheduling fixtures only."
    )
    for title, item in data.items():
        print(f"\n## {title}\n")
        print("Original plan\n")
        for key, row in item["original"].items():
            print(
                f"- {key} {clock(row.start)} to {clock(row.finish)} {row.allocations}"
            )
        print(
            f"\n{clock(item['time'])} {item['event'].kind} {item['event'].target}. Completed {list(item['done'])}. Running {list(item['running'])}.\n"
        )
        for k in item["running"]:
            t = item["timers"][k]
            print(
                f"- {k} {t['state']}, remaining {t['remaining']}, overdue {t['overdue']}"
            )
        for name, p in item["choices"].items():
            print(f"\n**{name}** from {clock(p.previous)}")
            if p.blocked:
                print("Blocked.", ", ".join(p.alternatives))
            else:
                b = p.buffers
                print(
                    f"to {clock(p.completion)}, serve {clock(p.metrics['serve'])}. Recommended start {clock(b['recommended_start'])}. Reserve {b['recommended']}, consumed {b['consumed']}, remaining {b['remaining']}, delay {b['delay']}."
                )
            for note in p.explanations:
                print(f"- {note}")


if __name__ == "__main__":
    main()
