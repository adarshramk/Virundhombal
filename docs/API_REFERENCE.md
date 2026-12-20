# Virundhombal HTTP API v1

Base path /api/v1. Send UTF-8 application/json for POST requests. Every successful call returns HTTP 200 with success true, data and meta containing api_version and request_id. OPTIONS supports browser preflight. GET requests have no body. See [runnable examples](API_EXAMPLES.md) for request construction. The responses below describe data inside the envelope.

| Method and path | Input and validation | Returned data | Typical failures |
|---|---|---|---|
| GET /health | No parameters | Service, status, version and capabilities | 405 for POST |
| GET /recipes | Optional category and q, matched against English and Tamil names | Array of read-only card summaries with id, name, tamil, category, cuisine, illustration, description, servings, step count, freshness and sequential seconds | 405 for POST |
| GET /recipes/{id} | Exact catalogue ID | Presentation fields and full recipe | 404 unknown ID |
| POST /recipes/validate | recipe containing a v1 Recipe | valid, normalized recipe, sequential seconds, peak simultaneous requirements per task and issues | 422 INVALID_RECIPE with field and message, including graph errors |
| POST /plans | recipes and kitchen plus optional planning settings below | status, reusable plan, recommended_start, completion, span, sequential, available_buffer, delay, dishes, workload, utilization, explanations, warnings and assumptions | 422 malformed data, 404 unknown default, 200 INFEASIBLE for impossible capacity |
| POST /insights | recipes, kitchen, alternatives array of [cooks,burners] pairs | Array with baseline, measured alternatives, utilization, marginal gains, delay and likely_limit | 422 invalid or impossible comparison |
| POST /sessions/start | plan returned by /plans, optional at | Session view with exact accepted rows and an adjustment if clock differs | 422 invalid plan or time before kitchen opening |
| POST /sessions/events | snapshot and events array | Updated view, timers and notifications | 409 invalid transition, reused ID with different data or stale revision |
| POST /sessions/recovery | snapshot, optional request, early_task and custom_seconds | status, intervention, reasons, assumptions, primary proposal, choices, affected recipe IDs, freshness and independent options | 409 invalid break or closed session, 200 BLOCKED for disruption |
| POST /sessions/accept | snapshot and one proposal or continuation | Updated view after recomputing and checking the selected action | 409 stale or altered proposal |
| POST /sessions/reject | snapshot and proposal | Updated view preserving completed work and outages | 409 stale or altered proposal |
| POST /sessions/restore | snapshot, optional absolute at | Checked, replayed session view with updated timers | 422 inconsistent snapshot, 409 backwards time |

## Meal input

Each recipes entry is a catalogue ID string, an object with id and optional instance_id, or an object with recipe and optional instance_id. Repeated IDs get deterministic suffixes in submission order. Supply explicit IDs to preserve identity across reorderings. See [recipe format](RECIPE_FORMAT.md).

Kitchen requires integer start, deadline, cooks and burners. Optional ovens and pressure_cookers default to zero. other maps custom equipment names to unit counts. The earliest kitchen start and intended serving deadline are absolute seconds on one timeline. Use the following optional settings.

- mode accepts BALANCED (default), FASTEST, FRESHNESS_FIRST or STABLE_RECOVERY. Without an accepted reference, initial stability costs are zero.
- buffers accepts transition, enabled, override and tiers in seconds. Defaults follow [buffer management](BUFFER_MANAGEMENT.md).
- courses maps a course to its absolute deadline. preferences maps instance IDs to serving, deadline, window, weight, rest and enabled. Explicit recipe deadlines override courses.
- breaks maps a unit such as Cook-1 or Burner-2 to sorted disjoint [start,end) unavailability pairs. Future recovery placements honor these intervals.

The reusable plan contains schema_version, id, normalized inputs, tasks and reserve. Send this object unchanged. Each row includes task_id, start, finish and allocations keyed by resource type. An empty Cook allocation is omitted. Dish metrics include finish, ready, serving, earliest_service, wait, penalty, weighted, late and slack. Cooking completion excludes any subsequent resource-free resting requirement. A plan with late dishes is valid and includes a warning. Insights are opt-in legacy zero-buffer comparisons.

## Session view and clock

Responses contain snapshot, session_id, revision, now, state, deadline, accepted rows, active and completed rows, ready and pending keys, timers, resources, dishes, expected_completion, buffer, forecast, assumptions, actions, awaiting, recovery_required, adjustment and notifications. Ready indicates eligibility. Dispatch only at the accepted timestamp with available resources. The start endpoint opens a logical session without automatically starting tasks. Omitting at chooses recommended_start. To start now send the actual logical time. An earlier or later start returns an explicit adjustment and disables ordinary dispatch until acceptance. Request accelerated recovery to move eligible tasks earlier. No backend clock runs between requests.

Use a fresh unique event id and the current revision. Full v1 events include schema_version, id, revision, at, kind, target, seconds, choice and request. Send request null for external events. A duplicate identical event is idempotent. A batch of two or more events must share one timestamp, use consecutive revisions and contain facts only. Dispatch separately after the batch.

| Event | Target and payload |
|---|---|
| TASK_STARTED, TASK_COMPLETED, TASK_TIMER_EXPIRED | Instance/step key. Timer expiry reserves units until confirmation. |
| TASK_EXTENDED | Running key and positive seconds. Overdue extensions start at now. |
| BREAK_STARTED, BREAK_ENDED | Cook ID and positive seconds for start |
| EQUIPMENT_FAILED, EQUIPMENT_RESTORED | Individual equipment ID |
| COOK_UNAVAILABLE, COOK_AVAILABLE | Individual cook ID |
| TASK_RECOVERY | Interrupted key with choice wait, manual, restart or resume. Resume requires confirmed positive seconds. |
| CLOCK, SESSION_PAUSED, SESSION_RESUMED, SESSION_CANCELLED | Empty target. Resume uses the frozen logical timestamp. |
| DEADLINE_CHANGED | Empty target, new absolute deadline in seconds. Explicit course targets remain fixed. |

Recovery request accepts accelerated, split, cook and break_until. Omitted fields use defaults. For an early completion send early_task and optionally custom_seconds to get remaining-time and custom break choices per cook. Pick a whole proposal including id, revision, request, trigger, previous, completion, changed, preserved, changes, metrics, buffers, rows, dishes, courses, alternatives, blocked and explanations. A blocked forecast can provide one-step independent continuations. Refresh after selecting one. Forecast CONFIRMED means no assumed overdue release. CONDITIONAL projections require confirmation. BLOCKED has no complete finish estimate.

## Bounds and errors

Prototype constants live in services/recipes.py. Requests are limited to 2 MiB, JSON depth 24 and strings of 2,048 characters. Allow 12 recipes, 80 tasks, 100 ingredients per recipe, eight cooks, eight units per type and twelve resource types including Cook. IDs are at most 64 characters per recipe or step. Individual durations are at most 43,200 seconds. Planning timestamps range from zero to 172,800. Each unit can have 16 calendar intervals. Up to eight alternative kitchens, 16 simultaneous events and 256 history entries are supported. Reaching the history ceiling requires ending or starting a new session. No automatic compaction is provided.

Errors contain success false, error.code, error.message, error.details and the same meta shape. Status 400 indicates malformed JSON or transport, 404 missing route or recipe, 405 method, 409 session conflict, 413 size, 415 content type, 422 domain input or snapshot validation, 500 unexpected internal failure. Numeric fields reject booleans and non-finite values.

The server stores no user records. Plan identifiers and snapshot checksums detect accidental changes. They are unkeyed and cannot establish authorship. The server independently checks planning constraints and replays supplied history. A client can supply a different internally consistent history. Revisions protect only the submitted branch. Coordinate browser tabs and discard stale responses locally. There is no cross-device synchronization.
