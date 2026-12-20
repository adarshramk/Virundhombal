# Milestone 6 · Live cooking

The baseline was d4f4eab with 123 Python tests, four JavaScript tests, the original Edge journey, 12 recipes and 12 endpoints. The interrupted clock, notifications, controls and browser work were reviewed and adapted. The revised brief removed all consumer simulation and demo controls. Controlled clocks and short recipe fixtures live in tests. The approved reference remains separate.

## Verified locally

- Python 3.12.14 ran 127 passing tests. Ruff check and format verification passed. The four earlier demonstrations exited successfully. The original two-cook, two-burner scheduling example still gives 45 minutes. The larger optimization run still covers 80 activities.
- All 16 Node tests passed. Both Edge journeys exercised the actual local HTTP API. The original journey includes intentional regeneration cancellation and cyclic recipe rejection. The real-cooking journey had no unexpected console or network errors. See [scenarios and commands](UI_TEST_RESULTS.md).
- The two-burner fixture confirmed rice and then lost Burner-2 at 12:45 PM. Together service was 1:05 PM. The alternative served lunch at 1:00 PM and dessert at 1:05 PM. Exactly one acceptance survived reload. Equivalent alternatives were grouped separately in Python tests.
- The personal recipe journey created five steps, finished ten minutes of planned work in five, took and extended a break, ended early, waited through another break, lost an idle burner and then an occupied burner, restored equipment and explicitly restarted. A rejected extension forecast stayed rejected on reload. After accepting the revision, four completions and another reload preserved the same decision. The completed meal appeared in recent history.
- The five-minute break showed three minutes after two elapsed minutes, then five after adding two. The cook stayed unavailable. An extension with material serving impact was previewed before commitment. The automated tests observed tone scheduling and audio failure fallback.
- The original and current visual captures retain the navigation, typography, Tamil footer, leaf, food art, recipe cards, timeline and light and dark themes. The main changes are visible common equipment inputs, notification settings, inline task starts and break cards. Screenshots are local artifacts in screenshots/milestone-6, excluded by the repository ignore rules.

## Operating limits

Use one active tab and keep the browser visible for timely alerts. No operating system alarm, physical-device review, listening test or cloud deployment was performed. Clock changes, the two-day horizon and the 256-event manual handover are described in [Live Kitchen](LIVE_KITCHEN.md). See also [breaks](BREAK_MANAGEMENT.md) and [notifications](NOTIFICATIONS.md).

## Later deployment boundary

The existing Python handler is `virundhombal.api.lambda_handler.handler`. Package the contents of src so virundhombal is at the archive root. Include the complete package, especially api, services, the core Python modules and data/recipes with all 12 JSON files. The runtime uses the Python standard library. The HTTP API adapter expects payload version 2.0.

Publish frontend as the static root. Set the exported apiBase in frontend/config.js to the HTTPS service URL ending in /api/v1 without a trailing slash. The current relative value is for same-origin access. Configure the exact allowed frontend origin and verify preflight, routes, logging and deployed behavior during the later AWS milestone. No AWS configuration was changed.
