# Consumer frontend

Open http://127.0.0.1:8000/ after starting the [local development server](LOCAL_DEVELOPMENT.md). The static application has no build or runtime package installation. The Python service remains responsible for planning, recovery, validation and event replay.

## Modules

| File under frontend | Responsibility |
|---|---|
| index.html and style.css | Semantic shell, initial theme, inline banana leaf, responsive layout, dialogs and keyboard focus |
| config.js | API root, defaulting to /api/v1 |
| js/app.js | Navigation, cookbook, default detail cache, selection, planning lifecycle and action serialization |
| js/common.js | Fetch, errors, escaping, time formatting and shared controls |
| js/art.js | Deterministic SVG bowls using the approved illustration function and eight additional variations |
| js/editor.js | Personal copies, local ingredients, stable step keys, sequence editing and validation |
| js/plan.js | Kitchen settings, scheduling payload, timeline lanes, row details and optional insights |
| js/live.js | Session events, recovery decisions, local countdowns and live resource views |
| js/storage.js | Serialized IndexedDB transactions and version checks |

The original HTML stays in reference and is never served. The approved header, typography, colors, cards, dark theme and visual proportions carry over. The application adds recipe filtering, a mobile kitchen shortcut, a larger editor and explicit recovery choices. The local server serves an exact allowlist of static files inside frontend. A new module must also be added to that list.

## Planning

On first use the cookbook selects Paneer Butter Masala, Jeera Rice and Paal Payasam. Default details load from the catalogue. Editing a default produces a new personal recipe. Existing personal steps retain IDs. Ordered mode derives prerequisites from visual order. Disable it to choose prerequisites manually. A hands-free step with no equipment can represent a rest. Servings describe a recipe and do not scale time.

Changing a planning input clears the candidate, advances a generation counter and debounces the next plan request. Late responses cannot replace a more recent version. An explicit failed regeneration leaves the previous valid plan available. Detailed recipe text stays local. The timeline places each interval at its actual offset divided by the plan span. Multiple overlapping steps in one lane get separate tracks. Gaps remain visible. The insights action requests separate baseline comparisons on demand.

## Cooking

Start cooking confirms the recommended logical start and begins real-time countdowns immediately. This is a logical kitchen clock and does not wait until the device's wall clock reaches the scheduled hour. The exact accepted plan goes to sessions/start. Due eligible tasks start through individual TASK_STARTED events. Starts follow accepted timestamps and assignments. Overdue dispatch after a delayed browser tick triggers synchronization instead of silently inventing work. For explicitly accepted immediate recovery steps the preview timestamp is the countdown origin, as the dialog states.

Each redraw calculates logical now from the last confirmed timestamp plus whole elapsed seconds since its saved browser anchor. Remaining seconds clamp at zero. Overdue time is separate. Other timers continue through dialogs. An explicit pause freezes logical time. The browser sends events for actual transitions and requests synchronization after navigation or restoration. It never posts per-second countdown updates.

Recovery first records progress or disruption as a fact. The browser submits the selected proposal with its revision and ID. A rejected plan preserves confirmed work. Blocked sessions offer individually validated continuation and explicit restart or confirmed remaining duration. A conditional projection does not release a resource. Use one active cooking tab. See [storage behavior](BROWSER_STORAGE.md).

## Publishing boundary

The frontend directory is an independent static root. Set apiBase in config.js to an HTTPS API root ending in /api/v1 without a trailing slash when hosting separately. Allow the exact browser origin on the API. Never include credentials in the static files. No hosting resources or authentication are configured in this milestone.
