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
| js/modes.js | Local start choices, validated date changes and meal summaries |
| js/time.js | Wall clock, time zone formatting, break intervals and history |
| js/notifications.js | Web Audio cues, visual equivalents and deduplication |
| js/storage.js | Serialized IndexedDB transactions and version checks |

The original HTML stays in reference and is never served. The approved header, typography, colors, cards, dark theme and visual proportions carry over. The application adds recipe filtering, a mobile kitchen shortcut, a larger editor and explicit recovery choices. The local server serves an exact allowlist of static files inside frontend. A new module must also be added to that list.

## Planning

On first use the cookbook selects Paneer Butter Masala, Jeera Rice and Paal Payasam. Default details load from the catalogue. Editing a default produces a new personal recipe. Existing personal steps retain IDs. Ordered mode derives prerequisites from visual order. Disable it to choose prerequisites manually. A hands-free step with no equipment can represent a rest. Servings describe a recipe and do not scale time.

Changing a planning input clears the candidate, advances a generation counter and debounces the next plan request. Late responses cannot replace a more recent version. An explicit failed regeneration leaves the previous valid plan available. Detailed recipe text stays local. The timeline places each interval at its actual offset divided by the plan span. Multiple overlapping steps in one lane get separate tracks. Gaps remain visible. The insights action requests separate baseline comparisons on demand.

## Cooking

The consumer kitchen uses real device time. Start cooking opens the accepted schedule directly when on time. Start task records a physical action, while Mark as completed confirms the actual finish. The browser renders independent countdowns from timestamps, clamps them at zero and keeps overdue time separate. Explicit pause freezes rendering time until reconciliation. See [Live Kitchen](LIVE_KITCHEN.md), [break management](BREAK_MANAGEMENT.md) and [notifications](NOTIFICATIONS.md).

IndexedDB retains the workspace and a checked replay snapshot. Session metadata includes the clock origin, time zone, early finish opportunities, pending decision identity, resolved revision, serving agreement and notification records. The five most recent physical meal summaries are saved on completion and accessible from the cookbook. Pre-release virtual runs are retained separately. Theme and alert preferences use localStorage.

Recovery first records progress or disruption as a fact. The browser submits the selected proposal with its revision and ID. A rejected plan preserves confirmed work. Blocked sessions offer individually validated continuation and explicit restart or confirmed remaining duration. A conditional projection does not release a resource. Use one active cooking tab. See [storage behavior](BROWSER_STORAGE.md).

## Publishing boundary

The frontend directory is an independent static root. Set apiBase in config.js to an HTTPS API root ending in /api/v1 without a trailing slash when hosting separately. Allow the exact browser origin on the API. Never include credentials in the static files. No hosting resources or authentication are configured in this milestone.
