# Dynamic recovery

## Session lifecycle

Session starts PLANNED. SESSION_STARTED opens RUNNING. SESSION_PAUSED freezes logical time until SESSION_RESUMED at the same logical timestamp. SESSION_CANCELLED closes an open session. Confirming the last task closes it as COMPLETED. Terminal sessions reject new actions. Supply seconds on a monotonic logical timeline, excluding paused time. Session.tick accepts a callable returning that time. No sleeps or background workers are involved.

Steps progress from PENDING (waiting on parents) to READY (eligible, possibly scheduled later). BLOCKED denotes missing capacity, occupied units or a plan awaiting replacement. TASK_STARTED requires the accepted start instant, confirmed parents and available assigned units. If that instant has passed, request a new plan. No automatic dispatch occurs.

IN_PROGRESS becomes AWAITING_CONFIRMATION as soon as the clock reaches the independent expected finish. TASK_TIMER_EXPIRED can record an explicit notification once per finish. CLOCK alone suffices to update the timer view. TASK_COMPLETED records actual work and frees units. TASK_EXTENDED retains the units and moves the finish to max(now, expected finish) plus positive seconds. Presets are 60, 300 and 600 seconds. An overdue task still owns its units. Its forecast uses now plus one second as the earliest hypothetical release. A forecast cannot authorize a start.

## Frontend interaction

1. Create Session with a unique ID, recipes, kitchen and buffer configuration. Use the same ID for the lifetime of that session. Keep one writer per session.
2. Send timestamped CookingEvent records with stable IDs and the expected revision. Use apply for external events or send for local calls. A duplicate is a no-op. ID reuse with different data, stale revisions, backwards time and invalid transitions raise ValueError without committing partial changes.
3. Use batch for same-time facts with consecutive revisions in observed order. For the burner example confirm rice then report the failure before requesting any start. The batch rolls back on failure. Read timer(key), resources, state and revision after a successful update. Keep ticking during dialogs. Only explicit pause freezes time.
4. Ask preview(session) for a forecast. Session.alternatives returns together, split dessert and accelerated previews. After an early completion, options(key, custom_seconds) offers immediate progress and per-cook breaks until the expected finish or a custom end. Compare saved time and idle seconds. Breaks reserve cooks only. BREAK_STARTED and BREAK_ENDED also support direct changes. Expired reservations clear on clock advancement.
5. Use decide(proposal, True) or decide(proposal, False). Acceptance recomputes the proposed schedule and records history. If the clock or another fact advances the revision, request a fresh preview. Rejection leaves facts and invalidation intact. An invalidated plan blocks new starts while unaffected timers continue.
6. Export the seed and event log using Session.export(). Session.restore(raw) deterministically rebuilds the session including accepted schedules, actual segments and active breaks. This is an in-memory library. The caller owns storage and synchronization.

## Failures and intervention

EQUIPMENT_FAILED or COOK_UNAVAILABLE removes one unit. If occupied, the step becomes INTERRUPTED. Its elapsed segment is saved and its assignments released. Blocked results map affected recipe/step keys to missing resource kinds or intervention. EQUIPMENT_RESTORED and COOK_AVAILABLE restore capacity at event time. They never restart cooking.

TASK_RECOVERY accepts wait, manual, restart or resume. Wait and manual leave the task interrupted. Restart uses its full recipe estimate. Resume requires an explicit user decision and positive confirmed remaining seconds. Interruptible steps advertise resume directly. Non-interruptible steps require manual judgment before sending an explicit override. There is no food safety inference. Cancellation leaves unfinished tasks CANCELLED.

## Forecast and ranking

Keep completed rows and ongoing assignments fixed. Try original start floors, earliest starts, long chains and course priority. Each pass repeatedly selects a feasible next assignment, honoring breaks, offline units, simultaneous demands and parent finishes. The independent checker validates coverage, fixed work, duration, dependency order, capacity, membership, reservations and per-unit non-overlap before ranking.

Compare late dish counts in main, side, starter, dessert and optional order, then summed lateness. Split service excludes dessert from this deadline objective while retaining all work and reporting dessert lateness. Serve time is the later of deadline and required dish readiness. Compare changes within five minutes, changed assignments, changed tasks, absolute start displacement and finish. Acceleration moves finish ahead of disruption costs. Stable candidate order resolves ties. The plan lists per-dish and per-course readiness. DEADLINE_CHANGED uses an absolute second value.

The planner is heuristic. It does not backtrack, optimize globally or infer unavailable-resource return times. A blocked forecast prevents dispatch from the invalidated plan. Milestone 3 supports [separately validated independent steps](ADVANCED_OPTIMIZATION.md). Replay and copy-on-write favor small family sessions over high-frequency event streams. Clock events are recorded, so send meaningful updates and refresh stale previews.
