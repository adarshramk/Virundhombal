"""One-step, explicitly accepted dispatch when the complete forecast is blocked."""

from dataclasses import dataclass

from .insights import Reason
from .models import ScheduledTask, check
from .recovery import preview, unavailable


@dataclass(frozen=True)
class Continuation:
    revision: int
    row: ScheduledTask


def validate_step(s, row):
    check(s.state == "RUNNING" and unavailable(s), "Full forecast is not blocked")
    key = row.task_id
    t = s.graph.tasks[key]
    check(
        key not in s.done and key not in s.running and key not in s.interrupted,
        "Step already active or resolved",
    )
    check(
        all(p in s.done and s.done[p].finish <= s.now for p in t.parents),
        "Unconfirmed parent",
    )
    check(
        row.start == s.now and row.finish == s.now + s.remaining[key],
        "Wrong continuation interval",
    )
    check(
        {k: len(v) for k, v in row.allocations.items()} == t.demand, "Wrong allocation"
    )
    for kind, units in row.allocations.items():
        check(len(set(units)) == len(units), "Duplicate unit")
        for u in units:
            check(
                u in s.units[kind]
                and u not in s.offline
                and u not in s.resources.occupied
                and u not in s.breaks
                and all(
                    row.finish <= a or row.start >= b for a, b in s.calendar.get(u, ())
                ),
                "Unavailable unit",
            )


def independent(s):
    if s.state != "RUNNING" or not unavailable(s):
        return {}
    blocked = set(s.offline) | set(s.breaks) | set(s.resources.occupied)
    options = {}
    for key, t in s.graph.tasks.items():
        if (
            key in s.running
            or key in s.done
            or key in s.interrupted
            or not all(p in s.done for p in t.parents)
        ):
            continue
        allocation = {}
        for kind, n in t.demand.items():
            free = tuple(
                u
                for u in s.units[kind]
                if u not in blocked
                and all(
                    s.now + s.remaining[key] <= a or s.now >= b
                    for a, b in s.calendar.get(u, ())
                )
            )
            if len(free) < n:
                break
            allocation[kind] = free[:n]
        else:
            row = ScheduledTask(key, s.now, s.now + s.remaining[key], allocation)
            validate_step(s, row)
            options[key] = Continuation(s.revision, row)
    return options


def forecast(s, request=None):
    proposal = preview(s, request)
    assumptions = []
    reasons = []
    for key, row in s.running.items():
        if row.finish <= s.now:
            assumptions.append(f"{key} release at {s.now + 1} requires confirmation")
            reasons.append(
                Reason(
                    "AWAITING_CONFIRMATION",
                    key,
                    (),
                    row.cook_ids + row.equipment_ids,
                    row.finish,
                    s.now,
                    s.now - row.finish,
                    "Timer elapsed. Units remain reserved.",
                )
            )
    for u in sorted(s.offline):
        event = next(
            e
            for e in reversed(s.events)
            if e.target == u and e.kind in ("EQUIPMENT_FAILED", "COOK_UNAVAILABLE")
        )
        reasons.append(
            Reason(
                "EQUIPMENT_FAILURE"
                if event.kind == "EQUIPMENT_FAILED"
                else "COOK_UNAVAILABLE",
                next(
                    (
                        k
                        for k, r in s.interrupted.items()
                        if u in r.cook_ids + r.equipment_ids
                    ),
                    "",
                ),
                (),
                (u,),
                event.at,
                s.now,
                s.now - event.at,
                f"{u} unavailable since {event.at}.",
            )
        )
    status = (
        "BLOCKED" if proposal.blocked else "CONDITIONAL" if assumptions else "CONFIRMED"
    )
    return {
        "status": status,
        "intervention": bool(s.interrupted),
        "assumptions": assumptions,
        "reasons": reasons,
        "proposal": proposal,
        "independent": independent(s),
    }
