"""Atomic event application and replay over an immutable JSON seed."""

from copy import deepcopy
from dataclasses import replace
from itertools import combinations

from .buffers import adjust
from .contracts import (
    BufferConfig,
    CookingEvent,
    CookingSession,
    RecoveryRequest,
    ResourceState,
    dumps,
    loads,
)
from .graph import Graph
from .models import check, label
from .recovery import preview, unavailable
from .scheduler import schedule


class _FrozenDemand(dict):
    """Read-only equipment counts for the recipe graph held by a session."""

    def _deny(self, *args, **kwargs):
        raise TypeError("Session recipe snapshots are immutable")

    __setitem__ = __delitem__ = clear = update = setdefault = pop = popitem = (
        __ior__
    ) = _deny

    def __deepcopy__(self, memo):
        return self


class Session:
    def __init__(self, id, recipes, kitchen, buffers=None, *, accepted=None):
        buffers = buffers or BufferConfig()
        check(label(id), "Session ID required")
        self._seed = dumps(CookingSession(id, tuple(recipes), kitchen, buffers))
        seed = loads(CookingSession, self._seed)
        self.id = id
        snapshots = tuple(
            replace(
                r,
                steps=tuple(
                    replace(t, equipment=_FrozenDemand(t.equipment)) for t in r.steps
                ),
            )
            for r in seed.recipes
        )
        self.graph = Graph(snapshots)
        self.kitchen = seed.kitchen
        self.units = self.kitchen.units
        self.buffers = buffers
        self.calendar = {}
        self.preferences = {}
        self.plan_id = ""
        self.reserve = None
        if accepted is None:
            plan = schedule(seed.recipes, self.kitchen).best
            self.raw = plan.makespan
            self.original = adjust(plan.tasks, self.graph, buffers.transition)
        else:
            rows, options, self.reserve, self.plan_id = accepted
            self.calendar = options["breaks"]
            self.preferences = options["preferences"]
            self.original = {r.task_id: r for r in rows}
            self.raw = max(r.finish for r in rows) - min(r.start for r in rows)
        self.planned_start = min(r.start for r in self.original.values())
        self.current = deepcopy(self.original)
        self.history = []
        self.now = kitchen.start
        self.deadline = kitchen.deadline
        self.state = "PLANNED"
        self.events = []
        self.done = {}
        self.running = {}
        self.interrupted = {}
        self.held = set()
        self.break_history = []
        self.segments = []
        self.remaining = {k: t.duration for k, t in self.graph.tasks.items()}
        self.offline = set()
        self.breaks = {}
        self.dirty = False
        self.expired = set()
        self.expected_at_completion = {}
        self.rejected = set()

    @property
    def previous(self):
        return max(r.finish for r in self.current.values())

    @property
    def revision(self):
        return len(self.events)

    @property
    def resources(self):
        occupied = {
            u: key
            for key, row in self.running.items()
            for u in row.cook_ids + row.equipment_ids
        }
        # A departing cook does not remove a pot from its appliance.
        for key in self.held:
            occupied.update(dict.fromkeys(self.interrupted[key].equipment_ids, key))
        return ResourceState(
            tuple(sorted(self.offline)),
            dict(self.breaks),
            occupied,
        )

    def teams(self, key):
        """Exact teams that can take over immediately on the same equipment."""
        row = self.interrupted[key]
        remaining = self.remaining[key]
        occupied = self.resources.occupied

        def available(u):
            return (
                u not in self.offline
                and u not in self.breaks
                and occupied.get(u, key) == key
                and all(
                    self.now + remaining <= a or self.now >= b
                    for a, b in self.calendar.get(u, ())
                )
            )

        if (
            key not in self.held
            or not remaining
            or not all(map(available, row.equipment_ids))
        ):
            return {}
        free = [u for u in self.units["Cook"] if available(u)]
        return {
            ",".join(u.split("-")[1] for u in team): team
            for team in combinations(free, len(row.cook_ids))
        }

    def _start_break(self, cook, end):
        self.breaks[cook] = end
        self.break_history.append(
            {
                "cook": cook,
                "start": self.now,
                "duration": end - self.now,
                "until": end,
                "end": None,
            }
        )

    def _end_break(self, cook):
        until = self.breaks.pop(cook)
        interval = next(b for b in reversed(self.break_history) if b["cook"] == cook)
        interval["end"] = min(self.now, until)

    def export(self):
        return dumps(
            replace(loads(CookingSession, self._seed), events=tuple(self.events))
        )

    @classmethod
    def restore(cls, raw):
        seed = loads(CookingSession, raw)
        s = cls(seed.id, seed.recipes, seed.kitchen, seed.buffers)
        for e in seed.events:
            s.apply(e)
        return s

    def status(self, key):
        if key in self.done:
            return "COMPLETED"
        if self.state == "CANCELLED":
            return "CANCELLED"
        if key in self.interrupted:
            return "INTERRUPTED"
        if key in self.running:
            return (
                "AWAITING_CONFIRMATION"
                if self.running[key].finish <= self.now
                else "IN_PROGRESS"
            )
        if key in unavailable(self):
            return "BLOCKED"
        if not all(p in self.done for p in self.graph.tasks[key].parents):
            return "PENDING"
        row = self.current[key]
        if self.dirty or any(
            u in self.resources.occupied or u in self.offline or u in self.breaks
            for u in row.cook_ids + row.equipment_ids
        ):
            return "BLOCKED"
        return "READY"

    def timer(self, key):
        row = self.running.get(key) or self.done.get(key) or self.interrupted.get(key)
        active = key in self.running
        return {
            "state": self.status(key),
            "planned_finish": self.current[key].finish,
            "expected": row.finish if active else None,
            "actual_start": row.start if row else None,
            "actual_finish": row.finish if key in self.done else None,
            "elapsed": sum(
                seg.finish - seg.start for seg in self.segments if seg.task_id == key
            )
            + (
                self.now - row.start
                if active
                else row.finish - row.start
                if key in self.done
                else 0
            ),
            "remaining": max(0, row.finish - self.now)
            if active
            else self.remaining[key],
            "overdue": max(0, self.now - row.finish) if active else 0,
            "confirmation": active and self.now >= row.finish,
        }

    def send(self, kind, target="", *, at=None, seconds=0, choice="", request=None):
        return self.apply(
            CookingEvent(
                f"{self.id}-{self.revision}",
                self.revision,
                self.now if at is None else at,
                kind,
                target,
                seconds,
                choice,
                request,
            )
        )

    def tick(self, clock):
        if self.state == "RUNNING":
            self.send("CLOCK", at=clock())

    def decide(self, proposal, accept):
        check(proposal.revision == self.revision, "Stale proposal")
        check(
            proposal == preview(self, proposal.request),
            "Proposal does not match session",
        )
        self.send(
            "SCHEDULE_ACCEPTED" if accept else "SCHEDULE_REJECTED",
            proposal.id,
            request=proposal.request,
        )

    def alternatives(self):
        return {
            "together": preview(self),
            "split dessert": preview(self, RecoveryRequest(split=True)),
            "accelerate": preview(
                self,
                RecoveryRequest(
                    accelerated=True,
                    split=bool(self.history and self.history[-1][2].split),
                ),
            ),
        }

    def options(self, key, custom):
        check(type(custom) is int and custom > 0, "Positive custom break required")
        row = self.done[key]
        options = {"continue": preview(self, RecoveryRequest(accelerated=True))}
        for cook in row.cook_ids:
            for name, end in (
                ("original", self.expected_at_completion[key]),
                ("custom", self.now + custom),
            ):
                if end > self.now:
                    options[f"{cook} {name}"] = preview(
                        self, RecoveryRequest(cook=cook, break_until=end)
                    )
        return options

    def continue_step(self, option):
        from .continuation import independent

        check(
            independent(self).get(option.row.task_id) == option,
            "Stale or invalid continuation",
        )
        self.send("CONTINUATION_STARTED", option.row.task_id)

    def batch(self, events):
        """Commit simultaneous facts together before any dispatch decision."""
        check(
            events
            and len({e.at for e in events}) == 1
            and all(
                e.kind
                not in (
                    "TASK_STARTED",
                    "TASK_RESUMED",
                    "CONTINUATION_STARTED",
                    "SCHEDULE_ACCEPTED",
                )
                for e in events
            ),
            "Expected simultaneous facts",
        )
        staged = deepcopy(self)
        for e in events:
            staged.apply(e)
        self.__dict__.update(staged.__dict__)

    def apply(self, event):
        event = loads(CookingEvent, dumps(event))
        for old in self.events:
            if old.id == event.id:
                check(old == event, "Event ID reused")
                return False
        check(event.revision == self.revision, "Stale revision")
        candidate = deepcopy(self)
        candidate._update(event)
        candidate.events.append(event)
        self.__dict__.update(candidate.__dict__)
        return True

    def _update(self, e):
        k = e.target
        kind = e.kind
        check(e.at >= self.now, "Cannot rewrite past")
        check(self.state not in ("COMPLETED", "CANCELLED"), "Session closed")
        if self.state == "PAUSED":
            check(
                e.at == self.now and kind in ("SESSION_RESUMED", "SESSION_CANCELLED"),
                "Clock frozen",
            )
        if self.state == "PLANNED":
            check(
                kind in ("SESSION_STARTED", "SESSION_CANCELLED"), "Start session first"
            )
        self.now = e.at
        for cook, end in list(self.breaks.items()):
            if end <= self.now and not (
                kind == "BREAK_ENDED" and k == cook and end == self.now
            ):
                self._end_break(cook)
        if kind == "SESSION_CANCELLED":
            self.state = "CANCELLED"
            self.running.clear()
            for cook in list(self.breaks):
                self._end_break(cook)
            self.held.clear()
            return
        if kind == "SESSION_STARTED":
            check(self.state == "PLANNED", "Already started")
            self.state = "RUNNING"
            self.dirty = self.now != self.planned_start
            return
        if kind == "SESSION_RESUMED":
            check(self.state == "PAUSED", "Session is not paused")
            self.state = "RUNNING"
            return
        if kind == "SESSION_PAUSED":
            self.state = "PAUSED"
            return
        if kind == "CLOCK":
            return
        if kind == "DEADLINE_CHANGED":
            check(e.seconds >= self.now, "Past deadline")
            self.deadline = e.seconds
            self.dirty = True
            return
        if kind in ("SCHEDULE_ACCEPTED", "SCHEDULE_REJECTED"):
            check(
                e.request is not None and e.at == self.events[-1].at,
                "Preview required at current time",
            )
            proposal = preview(self, e.request)
            check(
                k == proposal.id and not proposal.blocked, "Invalid or blocked proposal"
            )
            if kind == "SCHEDULE_REJECTED":
                self.rejected.add(k)
            else:
                self.history.append(
                    (self.revision + 1, deepcopy(self.current), e.request)
                )
                self.current = proposal.rows
                if e.request.cook:
                    self._start_break(e.request.cook, e.request.break_until)
                self.dirty = False
            return
        if kind == "BREAK_EXTENDED":
            check(k in self.breaks and e.seconds > 0, "Expected an active break")
            check(
                self.breaks[k] + e.seconds <= 172800, "Break outside planning horizon"
            )
            self.breaks[k] += e.seconds
            next(b for b in reversed(self.break_history) if b["cook"] == k)["until"] = (
                self.breaks[k]
            )
            self.dirty = True
            return
        if kind in ("BREAK_STARTED", "BREAK_ENDED"):
            check(k in self.units["Cook"], "Unknown cook")
            if kind == "BREAK_STARTED":
                check(
                    k not in self.resources.occupied
                    and k not in self.breaks
                    and k not in self.offline
                    and e.seconds > 0,
                    "Cook cannot take break",
                )
                check(self.now + e.seconds <= 172800, "Break outside planning horizon")
                self._start_break(k, self.now + e.seconds)
                self.dirty = True
            else:
                check(k in self.breaks, "No active break")
                self._end_break(k)
            return
        if kind in (
            "EQUIPMENT_FAILED",
            "COOK_UNAVAILABLE",
            "EQUIPMENT_RESTORED",
            "COOK_AVAILABLE",
        ):
            check(
                any(k in group for group in self.units.values())
                and (k in self.units["Cook"]) == kind.startswith("COOK"),
                "Unknown resource",
            )
            if kind in ("EQUIPMENT_RESTORED", "COOK_AVAILABLE"):
                check(k in self.offline, "Already available")
                self.offline.remove(k)
                if kind == "COOK_AVAILABLE":
                    self.dirty = True
            else:
                check(k not in self.offline, "Already unavailable")
                if k in self.breaks:
                    self._end_break(k)
                self.offline.add(k)
                self.dirty = True
                key = self.resources.occupied.get(k)
                if key in self.running:
                    if kind == "COOK_UNAVAILABLE":
                        self.held.add(key)
                    row = self.running.pop(key)
                    self.remaining[key] = max(0, row.finish - self.now)
                    self.interrupted[key] = replace(row, finish=self.now)
                    self.segments.append(self.interrupted[key])
            return
        check(k in self.graph.tasks, "Unknown task")
        if kind == "TASK_RESUMED":
            check(k in self.held, "Expected an interrupted supervised activity")
            team = self.teams(k).get(e.choice)
            check(team is not None, "The selected team or equipment is unavailable")
            prior = self.interrupted.pop(k)
            self.held.remove(k)
            self.running[k] = replace(
                prior,
                start=self.now,
                finish=self.now + self.remaining[k],
                allocations={**prior.allocations, "Cook": team},
            )
            self.dirty = True
            return
        if kind == "TASK_RECOVERY":
            check(k in self.interrupted, "No interrupted work")
            if e.choice == "complete":
                row = self.interrupted.pop(k)
                self.held.discard(k)
                self.segments.remove(row)
                self.expected_at_completion[k] = row.finish + self.remaining[k]
                self.done[k] = row
                self.remaining[k] = 0
                self.dirty = True
                self._finish_if_done()
                return
            if e.choice == "pause":
                check(
                    k in self.held
                    and self.graph.tasks[k].interruptible
                    and self.remaining[k] > 0,
                    "Cannot pause this task",
                )
                self.held.remove(k)
                return
            check(
                e.choice in ("resume", "restart", "wait", "manual"),
                "Invalid intervention",
            )
            if e.choice in ("wait", "manual"):
                return
            if e.choice == "resume":
                check(e.seconds > 0, "Confirm remaining duration")
            self.remaining[k] = (
                e.seconds if e.choice == "resume" else self.graph.tasks[k].duration
            )
            self.held.discard(k)
            del self.interrupted[k]
            self.dirty = True
            return
        if kind == "CONTINUATION_STARTED":
            from .continuation import independent

            check(e.at == self.events[-1].at, "Refresh continuation at current time")
            option = independent(self).get(k)
            check(option is not None, "No safe independent continuation")
            self.running[k] = option.row
            self.dirty = True
            return
        if kind == "TASK_STARTED":
            row = self.current[k]
            if e.choice == "confirm" and self.now > row.start:
                check(self.status(k) == "READY", "Task is no longer available")
                finish = self.now + self.remaining[k]
                check(
                    all(
                        finish <= a or self.now >= b
                        for u in row.cook_ids + row.equipment_ids
                        for a, b in self.calendar.get(u, ())
                    ),
                    "Calendar collision",
                )
                # Keep the physical assignment the cook confirmed. Replan only future work.
                row = replace(row, start=self.now, finish=finish)
                self.running[k] = row
                self.dirty = True
                return
            check(
                self.status(k) == "READY" and self.now == row.start,
                "Task unavailable or requires new forecast",
            )
            self.running[k] = row
            return
        check(k in self.running, "Task is not running")
        row = self.running[k]
        if kind == "TASK_TIMER_EXPIRED":
            check(
                row.finish <= self.now and (k, row.finish) not in self.expired,
                "Invalid expiry",
            )
            self.expired.add((k, row.finish))
        elif kind == "TASK_EXTENDED":
            check(e.seconds > 0, "Positive extension required")
            self.running[k] = replace(row, finish=max(row.finish, self.now) + e.seconds)
            self.dirty = True
        elif kind == "TASK_COMPLETED":
            self.expected_at_completion[k] = row.finish
            self.done[k] = replace(self.running.pop(k), finish=self.now)
            self.remaining[k] = 0
            if self.now > self.current[k].finish:
                self.dirty = True
            self._finish_if_done()
        else:
            raise ValueError("Unknown event")

    def _finish_if_done(self):
        if len(self.done) == len(self.current):
            self.state = "COMPLETED"
            for cook in list(self.breaks):
                self._end_break(cook)
