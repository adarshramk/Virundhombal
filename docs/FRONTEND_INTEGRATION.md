# Frontend integration map

The approved reference uses build, plan, editor, live, done, delay and outage functions, relative seconds and simulated assignments. Preserve its appearance. Use stable instance/step keys in place of array positions. Convert clock controls to integer absolute seconds before requests. The reference's local animation and acceleration can later drive the same logical clock.

| Screen or interaction | Data and behavior |
|---|---|
| 1. Home and cookbook | GET recipes, merge browser-local personal entries, selected instance IDs and serving settings |
| 2. Recipe cards | id, name, tamil, illustration, description, category, cuisine, base_servings, steps, sequential and freshness_window. Label sequential estimates clearly. |
| 3. Create and edit | Full recipe and presentation metadata, ingredient quantities and units, step dependencies, attention, equipment, duration, interruptibility, validation error field paths |
| 4. Kitchen settings | start, deadline, cooks, burners, ovens, pressure_cookers, other, breaks, buffers and course deadlines |
| 5. Meal planning | POST plans with selected instances, preferences and mode. Display status, warnings, span, sequential, recommended_start, completion and delay. Keep plan unchanged. |
| 6. Timeline | plan.tasks or live accepted rows, allocation lanes, step names and local dependencies from plan.inputs.recipes, start and finish. Preserve blank intervals. |
| 7. Countdown timers | timers keyed by task ID, expected, planned_finish, actual_start, remaining, overdue and confirmation. Completing a step requires a separate event. |
| 8. Upcoming activities | ready, pending, actions and accepted starts in chronological order. Do not dispatch while recovery_required. |
| 9. Cook assignments | allocations.Cook, resources.occupied, resources.breaks and workload. A passive interval may have no assigned cook. |
| 10. Equipment | kitchen capacities, breaks calendar, resources.offline, resources.occupied and equipment allocations. Send unit-specific failure and restoration events. |
| 11. Recovery preview | forecast status, assumptions, intervention, proposal.id, revision, previous, completion, changes, preserved, metrics, explanations and choices. Send the whole selected proposal. During blockage allow one independent option at a time. |
| 12. Early completion dialog | First record TASK_COMPLETED. Then request recovery with early_task and custom_seconds. Show continue, original and custom break choices with saved time and deadline impact. Closing a dialog never reverses completion. |
| 13. Serving forecast | expected_completion, deadline, dishes with ready, serving, earliest_service and late, forecast and assumptions. Show separate dessert readiness for split service. |
| 14. Buffer display | buffer.recommended, remaining, consumed, delay and signed slack. Do not subtract reserve from a finish twice. |
| 15. Kitchen insights | Explicit POST insights with at most eight alternatives. Render measured saved seconds, utilization, marginal and likely_limit. |
| 16. Final summary | state COMPLETED, completed rows with actual intervals, timers.elapsed, accepted plan and snapshot events for interventions, original plan comparison, actual dish finish and rest-aware readiness |

## Clock and synchronization

Keep a browser logical-time anchor from now and a local elapsed-time anchor. Each redraw computes remaining = max(0, expected − logical time) and overdue = max(0, logical time − expected). Never decrement a stored counter on each interval. A timer hitting zero only requests confirmation. Retain its resources and let other timers run. Explicit SESSION_PAUSED freezes logical time. SESSION_RESUMED uses the same frozen timestamp and resets the local anchor.

Persist the latest snapshot, revision, logical time and wall-clock anchor in IndexedDB after each committed response. On visibility changes, background throttling or reload, derive elapsed unpaused seconds from the saved anchor. Detect backward device-clock jumps and ask the user to resolve ambiguous time. Send the snapshot and absolute at to restore. Expired tasks return awaiting confirmation. Do not send a request per second. Synchronize meaningful facts, explicit timer notifications and resume operations. If an accepted start was missed, review an adjustment before dispatching.

Serialize writes per session across tabs. Keep an event ID stable on retries. Key requests by session ID, base revision and client request order. Discard responses superseded by another accepted revision. Request a new proposal after any intervening fact. The stateless service cannot detect two clients independently changing the same older snapshot. No cross-device synchronization is provided.
