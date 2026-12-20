# Milestone 6.1 investigation

Reproduced locally in Edge against the Python HTTP application at 0ef4f0e before applying the fix. The controlled clock started at 12:30 PM.

- After Chop onions finished at 12:35 instead of 12:40, IndexedDB contained only the original finish (45600) for Cook-1. The screen showed generic Take a break controls and assigned Prepare masala to Cook-2. There was no persistent decision explaining the five minutes saved. The original finish option disappeared as time passed. The event handler updated the finish marker even for on-time completions and never cleared it on break selection.
- Five minutes into a 15-minute job, marking Cook-2 unavailable returned an empty occupied map. The burner had been released when the session removed the running row. On return the offline list cleared, but the task remained interrupted with only a generic duration/restart prompt. The device had no way to choose a specific validated handover. Generic recovery also preferred the previously accepted allocation when another step was already due. The return event did not invalidate that schedule.
- Code inspection also found that going offline during a break kept the break reservation alive. The summary accumulated time after departure. No permanent calendar exclusion was necessary to reproduce these issues.

## Corrected behaviour

Each cook's early finish now survives replanning and reload until the cook starts work, takes a break or dismisses the choice. The suggested break starts when selected. The session records elapsed break time through expiry, early return or departure.

A departure interrupts active work while keeping its equipment reserved. The session returns eligible teams for each interruption. TASK_RESUMED validates the selected team again and schedules the remaining work from the actual resume time. COOK_AVAILABLE triggers a new plan from current facts. Returning after handover leaves the replacement team in place.

The browser regression in tests/browser/cooks.js exercises these transitions over loopback HTTP with a controlled clock. The backend cases in tests/integration/test_cooks.py cover the session rules independently.
