# Live Kitchen

Start cooking opens a real kitchen. There is no mode selector. The browser sends the validated plan and the current timestamp to the Python service. On an on-time start the assignments are unchanged. An early cook may wait or start now. Waiting stores a reminder on the meal plan and requires the cook to come back and start. Recovery considers earlier work if it reduces idle time without increasing freshness penalties. If the kitchen must open earlier, the browser requests a new validated plan. A missed deadline stays on the selected date unless the cook explicitly selects another local date and time. The planner supports up to 172800 seconds from the opening day's local midnight.

## Task workflow

1. A due READY activity shows its instruction, equipment, cook and duration. **Start task** sends TASK_STARTED with the actual timestamp. The service checks readiness again. For a delayed start the explicit confirm choice retains the assignment and checks the calendar before reforecasting future work. Legacy starts still require the scheduled second.
2. Active tasks hold their resources independently. At zero, a timer shows the overdue interval separately. Confirmed prerequisites and released units are required before successors can start. A forecast assuming release is conditional.
3. **Mark as completed** records actual completion even when early. **Need more time** extends from the later of the scheduled finish or current time. Breaks are optional. Passive steps can hold equipment while leaving a cook free.
4. The last confirmation saves an IndexedDB summary. Recent meals retains five real results. Planned duration is the original plan span. Elapsed time runs from opening the kitchen to the last confirmation, including waits and physical time during pauses. Break time sums actual intervals per cook. The recovery count includes automatic schedule acceptances.

## Clock and restoration

The browser stores local midnight as an epoch, the original time zone, the checked session snapshot and the recipe instructions. It derives elapsed seconds from timestamps. The half-second rendering loop never sends countdown ticks. Backwards clock changes cannot reverse observed progress in the open tab. Forward changes behave like elapsed time. Keep the device clock accurate. A repeated local hour uses the browser's default occurrence.

Only explicit pause freezes countdowns. It cannot stop a stove. Resume asks the cook to check ongoing work and counts elapsed wall time. Page visibility, focus, pageshow and reopening reconcile timers and notifications. Restore checks replay without inventing physical starts. Missed clock time is incorporated in the next event. Expired breaks synchronize once.

Use one active tab per origin. Serialized writes compare the IndexedDB record version. Conflicts disable saving in the stale tab and show a reload warning. Storage loss or eviction has no remote backup. Legacy virtual sessions stay separate from any parked physical session. For a temporary API failure keep the tab open, retry the action or return to Live Kitchen to restore. A failed request cannot advance the stateless server independently.

## Recovery decisions

The Python service groups candidate outcomes by scheduled intervals, allocations, dish service and readiness, completion, breaks and blockers. Given a fixed recipe graph and preferences these times determine freshness and deadline impacts. Identical service titles or makespans alone do not determine equivalence.

Routine changes use the same checked acceptance endpoint as manual decisions. The interface uses a 30-second tolerance for small additional delay and preserves accepted service preferences. A meaningful earlier lunch from separate dessert service is explained. An occupied equipment failure interrupts the step. Inspect the dish before choosing a remaining duration or restart. No appliance transfer is assumed. Restoring equipment preserves confirmed work and re-evaluates eligibility.

A pending proposal stores its identity and revision alongside the facts that generated it. Options are recalculated on demand. The server recomputes the proposal and validates the complete selection against session history. The browser replaces its current view, records resolution and clears the pending reference. New facts supersede old previews. Rejection leaves the facts in place. Open Review changes to revisit an unresolved decision. Reload, theme changes and ordinary timer rendering never trigger a historical acceptance dialog.

## Limits

Each snapshot supports 256 events. Even 80 activities can exceed that with delayed starts, late completions and extra decisions. A conservative estimate allows four events per waiting task and two per running task. Near capacity **Download checklist** exports the activities, instructions, resource status and replay snapshot locally. Keep the original session and finish manually from this handover if the ceiling is reached. There is no automatic log truncation or import. The file contains private recipe details.

See [break management](BREAK_MANAGEMENT.md) and [alerts](NOTIFICATIONS.md).
