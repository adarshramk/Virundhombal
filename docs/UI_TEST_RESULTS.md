# Browser and JavaScript verification

## Milestone 6

Run from the project root with the local application serving on port 8000. The tests use installed Edge and the locked test-only dependencies under tests/browser.

```powershell
node --test tests/browser/*.test.js
node tests/browser/test.js
node tests/browser/modes.js
```

The original journey now sets the device clock to the accepted recommendation and clicks each physical start. It still checks the actual plan assignments, idle network traffic, early completion, a material extension, rejection, acceptance, equipment updates, paused and running reloads and the three-second activity. The original negative tests deliberately cancel a plan request and submit a cyclic recipe for HTTP 422.

The second journey changes device time using Playwright. It inserts simplified recipe fixtures only into its isolated test profile. Planning, recovery and session calls use the live HTTP service. Its final meal is created through the personal recipe editor.

| Cases | Checked behavior |
|---|---|
| A–E | Independent starts, service equivalence and actual meal vs dessert benefit, one acceptance across four later completions and reload, a fresh disruption after a safe adjustment |
| F–H | At minute seven, a five-minute timer is two minutes overdue while a twelve-minute timer has five minutes left. Simultaneous expiry allows one successor to start. A ten-minute activity is confirmed at five minutes. |
| I–M | Five-minute break, three minutes left, two-minute extension, material delay preview, early end, one natural return alert, no automatic task start and repeated restoration |
| N–P | First-use pressure cooker, explicit zero on reload, missing burner warning, idle and occupied burner loss, restoration, restart, grouped tones, mute, reminder, volume and unavailable audio |
| Q–T | Early, exact, late and next-day scheduling, no consumer simulation, theme and width checks, completed five-step personal meal and history |

The Node suite exercises pure timing, break totals, decision thresholds, storage, grouped and rescheduled alerts, catch-up, summary calculation and the four original utilities. Browser layout checks cover 1440, 1280, 768, 390 and 360 CSS pixels. The captures are under screenshots/milestone-6. A comparison with the earlier cookbook and live captures retained the dishes, colors, logo, typography and panel layout. The setup panel now shows four capacities. Live status messages sit inside the kitchen card so they do not cover break countdowns.

These are browser viewports and Web Audio scheduling observations. Physical devices, sleep behavior on each operating system, assistive technology and audible quality remain unverified.

## Milestone 5 baseline

Playwright Core drove an installed Microsoft Edge browser against the actual loopback server. The test used an isolated browser context and the real default catalogue, planning service and session service. No success responses were stubbed.

| Area | Verified behavior |
|---|---|
| Cookbook | Initial load, 12 defaults, three selected, select and deselect, Tamil search, empty results and category filtering |
| Theme | Switch, dark reload, both cookbook themes and switching inside an editor |
| Editor | Default duplication preserves original, English and Tamil recipe creation, personal edit, refresh persistence, removal, invalid duration and cyclic prerequisites |
| Configuration | Mobile shortcut, mode change with observed FASTEST request and populated estimate |
| Plan | Actual timeline and cook view, task details, bar selection, insights and retained plan after a forced network failure |
| Live | Accepted assignments exactly equal returned plan rows, two independently decreasing timers and no network requests during the sampled idle countdown |
| Recovery | Early confirmation, changed progress, continuation acceptance, extension causing a later forecast, equipment failure, restoration, restart and rejection |
| Restoration | Explicitly paused and running reloads, a three-second test activity restored at zero awaiting confirmation, explicit completion and return to cookbook |

All 23 requested browser behaviors were exercised in one end-to-end journey. Four additional Node tests cover time conversion and countdown clamping, text escaping, planning payload privacy and invalid serving times.

## Responsive review

The test checked document width and element overflow at 1440, 1280, 768, 390 and 360 CSS pixels for the cookbook in both themes, recipe editor, long Tamil card, plan, live kitchen and early and equipment recovery dialogs. Each set passed. Horizontal scrolling is confined to the timeline viewport. These are browser viewport checks, not physical device or screen reader certification.

The reference was rendered in Edge before implementation. Side-by-side visual review retained the original 1120-pixel maximum content width, ivory surface, forest setup panel, gold action, serif headings, leaf and bowl style. The initial bottom shortcut obscured part of a mobile card. It now sits above search. Recovery buttons were separated and grouped after inspecting the failure dialog.

## Console and network

The recorded full run observed 63 API responses. The test deliberately aborted one regeneration request and verified the existing timeline remained usable. Submitting a cyclic recipe produced the expected HTTP 422 console resource error and an inline correction with the form still populated. No other console errors, script exceptions or unexpected failed requests were observed. Request totals may vary slightly with debounce timing.

Run the [development commands](LOCAL_DEVELOPMENT.md) from the project root. The journey writes twelve PNG captures under screenshots/milestone-5. Screenshots, browser state and node_modules are excluded from Git.
