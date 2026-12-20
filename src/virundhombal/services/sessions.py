"""Stateless session transport. Replay facts against an independently checked plan."""

from uuid import uuid4

from ..buffers import budget
from ..continuation import Continuation, forecast
from ..contracts import CookingEvent, RecoveryProposal, RecoveryRequest, decode, encode
from ..models import check, label
from ..optimization import freshness
from ..session import Session
from .planning import accepted, fingerprint
from .recipes import MAX_DURATION, MAX_EVENTS, Problem, bounded, fields


def create(plan, sid):
    recipes, k, options, rows = accepted(plan)
    return Session(
        sid,
        recipes,
        k,
        options["buffers"],
        accepted=(rows, options, plan["reserve"], plan["id"]),
    )


def event(data):
    e = decode(CookingEvent, data)
    bounded(e.at)
    bounded(e.seconds, 172800 if e.kind == "DEADLINE_CHANGED" else MAX_DURATION)
    check(
        len(e.id) <= 128 and len(e.target) <= 160 and len(e.choice) <= 32,
        "Invalid event metadata",
    )
    if e.request:
        bounded(e.request.break_until)
    if e.kind in (
        "SESSION_STARTED",
        "CLOCK",
        "SESSION_PAUSED",
        "SESSION_RESUMED",
        "SESSION_CANCELLED",
        "DEADLINE_CHANGED",
    ):
        check(not e.target, "Unexpected target")
    return e


def snapshot(s, plan):
    state = encode(
        {
            "schema_version": 1,
            "session_id": s.id,
            "revision": s.revision,
            "now": s.now,
            "plan": plan,
            "events": s.events,
        }
    )
    return {**state, "checksum": fingerprint(state)}


def restore(state):
    keys = {
        "schema_version",
        "session_id",
        "revision",
        "now",
        "plan",
        "events",
        "checksum",
    }
    fields(state, keys, keys)
    bounded(state["schema_version"], 1, 1)
    bounded(state["now"])
    n = bounded(state["revision"], MAX_EVENTS, 1)
    check(
        type(state["events"]) is list
        and len(state["events"]) == n
        and label(state["session_id"])
        and len(state["session_id"]) <= 64,
        "Invalid session history",
    )
    check(
        fingerprint({k: v for k, v in state.items() if k != "checksum"})
        == state["checksum"],
        "Inconsistent snapshot",
    )
    events = [event(raw) for raw in state["events"]]
    check(
        events[0].kind == "SESSION_STARTED" and len({e.id for e in events}) == n,
        "Invalid session history",
    )
    s = create(state["plan"], state["session_id"])
    for e in events:
        check(e.revision == s.revision, "Invalid history revision")
        # A fresh, request-local projection can be discarded wholesale on any failure.
        s._update(e)
        s.events.append(e)
    check(s.now == state["now"], "Inconsistent clock")
    return s


def describe(s, plan, previous=0):
    bounded(s.revision, MAX_EVENTS)
    timers = {k: s.timer(k) for k in s.current}
    groups = {}
    for k, t in timers.items():
        groups.setdefault(t["state"], []).append(k)
    f = forecast(s) if s.state == "RUNNING" else None
    missed = any(
        row.start < s.now and k not in s.running and k not in s.done
        for k, row in s.current.items()
    )
    needs = bool(f and (s.dirty or missed))
    p = f["proposal"] if f else None
    projected = bool(f and (needs or f["status"] == "CONDITIONAL"))
    dishes = (
        p.dishes
        if projected
        else {
            rid: max(
                s.done.get(t.key, s.running.get(t.key, s.current[t.key])).finish
                for t in r.steps
            )
            for rid, r in s.graph.recipes.items()
        }
    )
    end = max(dishes.values(), default=None)
    actions = (
        []
        if not f
        else ["recover"]
        if needs
        else [
            "start " + key
            for key in groups.get("READY", [])
            if s.current[key].start == s.now
        ]
    )
    if f:
        actions.extend("confirm " + key for key in s.running)
        actions.extend("continue " + key for key in f["independent"])
    if s.state == "PAUSED":
        actions = ["resume"]
    ready = groups.get("READY", [])
    return {
        "snapshot": snapshot(s, plan),
        "session_id": s.id,
        "revision": s.revision,
        "now": s.now,
        "state": s.state,
        "accepted": s.current,
        "active": s.running,
        "completed": s.done,
        "work_segments": s.segments,
        "ready": ready,
        "pending": [
            k
            for k in s.current
            if k not in s.running and k not in s.done and k not in ready
        ],
        "timers": timers,
        "resources": s.resources,
        "break_history": s.break_history,
        "interruptions": {
            k: {
                "row": row,
                "held": k in s.held,
                "teams": s.teams(k),
                "interruptible": s.graph.tasks[k].interruptible,
            }
            for k, row in s.interrupted.items()
        },
        "deadline": s.deadline,
        "expected_completion": end,
        "buffer": budget(s, end, dishes) if end is not None else None,
        "dishes": {
            rid: freshness(s.graph.recipes[rid], s.preferences[rid], finish, s.deadline)
            for rid, finish in dishes.items()
        },
        "forecast": f["status"] if f else s.state,
        "assumptions": f["assumptions"] if f else [],
        "actions": actions,
        "recovery_required": needs,
        "adjustment": p if needs else None,
        "notifications": s.events[previous:],
        "awaiting": groups.get("AWAITING_CONFIRMATION", []),
    }


def distinct_choices(s, alternatives):
    """Same session fixes dependencies, interventions, recipes and freshness policy."""
    unique = {}
    seen = set()
    for name, p in alternatives.items():
        # Each dish's finish fixes freshness, rest and course impacts under this policy.
        # Service can differ even with identical rows, especially for a late dessert.
        service = tuple(
            sorted(
                (
                    rid,
                    max(
                        p.metrics.get("serve", s.deadline),
                        end + s.preferences[rid].rest,
                    ),
                )
                for rid, end in p.dishes.items()
            )
        )
        work = tuple(
            sorted(
                (
                    key,
                    row.start,
                    row.finish,
                    tuple(
                        sorted(
                            (kind, tuple(sorted(units)))
                            for kind, units in row.allocations.items()
                        )
                    ),
                )
                for key, row in p.rows.items()
            )
        )
        key = (
            service,
            work,
            p.completion,
            p.request.cook,
            p.request.break_until,
            tuple(sorted(p.blocked)),
        )
        if key not in seen:
            seen.add(key)
            unique[name] = p
    return unique


def recovery(s, data):
    req = decode(
        RecoveryRequest, {**encode(RecoveryRequest()), **data.get("request", {})}
    )
    bounded(req.break_until)
    f = forecast(s, req)
    p = f["proposal"]
    alternatives = s.alternatives() if not p.blocked else {}
    if "early_task" in data:
        key = data["early_task"]
        check(
            key in s.done and s.done[key].finish < s.expected_at_completion[key],
            "Expected early completion",
        )
        custom = bounded(data.get("custom_seconds", 300), MAX_DURATION, 1)
        bounded(s.now + custom)
        alternatives = {**s.options(key, custom), **alternatives}
    f["choices"] = distinct_choices(s, alternatives)
    faster = alternatives.get("accelerate")
    f["freshness_preserved"] = bool(faster) and all(
        freshness(s.graph.recipes[rid], s.preferences[rid], finish, s.deadline)[
            "weighted"
        ]
        <= freshness(
            s.graph.recipes[rid], s.preferences[rid], p.dishes[rid], s.deadline
        )["weighted"]
        for rid, finish in faster.dishes.items()
    )
    f["affected"] = sorted(
        {s.graph.tasks[k].recipe_id for k in (*p.changed, *p.blocked)}
        | {
            rid
            for rid, r in s.graph.recipes.items()
            if p.dishes.get(rid) is not None
            and p.dishes[rid] != max(s.current[t.key].finish for t in r.steps)
        }
    )
    f["freshness"] = {
        rid: freshness(s.graph.recipes[rid], s.preferences[rid], finish, s.deadline)
        for rid, finish in p.dishes.items()
    }
    return f


def handle(action, data):
    if action == "start":
        fields(data, ("plan", "at"), ("plan",))
        plan = data["plan"]
        s = create(plan, uuid4().hex)
        at = bounded(data.get("at", s.planned_start))
        check(at >= s.kitchen.start, "Before kitchen opening")
        s.send("SESSION_STARTED", at=at)
        return describe(s, plan)
    allowed = {
        "events": ("events",),
        "restore": ("at",),
        "accept": ("proposal", "continuation"),
        "reject": ("proposal",),
        "recovery": ("request", "early_task", "custom_seconds"),
    }
    fields(data, ("snapshot", *allowed[action]), ("snapshot",))
    s = restore(data["snapshot"])
    plan = data["snapshot"]["plan"]
    revision = s.revision
    try:
        if action == "events":
            raw = data["events"]
            check(type(raw) is list and 1 <= len(raw) <= 16, "Expected 1 to 16 events")
            events = [event(x) for x in raw]
            check(
                all(
                    e.kind
                    not in (
                        "SCHEDULE_ACCEPTED",
                        "SCHEDULE_REJECTED",
                        "CONTINUATION_STARTED",
                        "SESSION_STARTED",
                    )
                    and e.request is None
                    for e in events
                ),
                "Use dedicated action",
            )
            if len(events) == 1:
                s.apply(events[0])
            else:
                s.batch(events)
        elif action == "restore":
            at = bounded(data.get("at", s.now))
            check(at >= s.now, "Clock cannot move backwards")
            if at > s.now:
                s.tick(lambda: at)
        elif action == "recovery":
            return recovery(s, data)
        elif "continuation" in data:
            check("proposal" not in data, "Select one action")
            s.continue_step(decode(Continuation, data["continuation"]))
        else:
            proposal = decode(RecoveryProposal, data["proposal"])
            bounded(proposal.request.break_until)
            s.decide(proposal, action == "accept")
    except ValueError as exc:
        raise Problem(409, "SESSION_CONFLICT", str(exc)[:160]) from None
    return describe(s, plan, revision)
