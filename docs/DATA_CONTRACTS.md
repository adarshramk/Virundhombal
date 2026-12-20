# JSON contracts v1

## Milestone 4 transport

The [HTTP API](API_REFERENCE.md) wraps the existing v1 records in success/data/meta or success/error/meta envelopes. The plan object contains schema_version, id, inputs, tasks and reserve. The API session snapshot contains schema_version, session_id, plan, now, revision, events and checksum. Use the HTTP restore endpoint for this snapshot. The older standalone CookingSession export has no optimized plan and is reserved for legacy Python sessions.

The browser returns the whole snapshot and the chosen full proposal or continuation. No server-side lookup is needed. Hashes detect accidental mutation and provide no authenticity guarantee. The backend reconstructs history and verifies rows independently. The frontend must guard concurrent local writes.

## Milestone 3 compatibility

Recipe.freshness_window remains optional. No fields were added to existing v1 records. Pass planning settings separately, keyed by recipe instance. For example, decode this record with loads(Preference, raw) from the contracts module using Preference from optimization.

```json
{"schema_version":1,"serving":47700,"deadline":47700,"window":600,"weight":2,"rest":120,"enabled":true}
```

Course deadlines map course names to integer absolute seconds. Breaks map unit IDs to ordered pairs of integer start and end seconds. The optimization demo JSON is a reporting projection. Use Session.export for replay.

The forecast wrapper adds status, intervention, assumptions, reasons and independent options around an unchanged RecoveryProposal. CONTINUATION_STARTED targets a task key at the current logical timestamp and revision. The service reconstructs its immediate allocation deterministically. Clients should pass the selected option to Session.continue_step and refresh after every change.

Use virundhombal.contracts.dumps(record) and loads(RecordType, raw). Every dataclass object carries integer schema_version 1. Arrays represent tuples. Maps use string keys. Enums encode their string values. All fields including defaults are emitted and required. Missing fields, unknown fields, wrong primitive types and unsupported nested versions fail decoding. Domain rules and session transitions run at construction or application. Use Session.restore to validate a session event stream. The enclosing route or caller selects the record type.

All timestamps share an integer seconds timeline. Durations, offsets and buffers use seconds. minutes(5) returns 300. Keep IDs stable when editing names or amounts. Assign a distinct recipe instance ID to repeated dishes and update the owning recipe_id on every step. Dependency IDs are local. A scheduled key joins instance and step with a slash. A session owns a serialized recipe snapshot and a separate graph with read-only equipment counts.

## Example recipe with Tamil labels

```json
{
  "schema_version": 1, "id": "rice-2", "name": "சாதம்",
  "base_servings": 4, "course": "side", "priority": 0, "freshness_window": null,
  "ingredients": [
    {"schema_version": 1, "name": "அரிசி", "quantity": 2, "unit": "cup", "notes": ""}
  ],
  "steps": [
    {"schema_version": 1, "id": "wash", "recipe_id": "rice-2",
     "name": "Wash rice", "description": "", "duration": 300,
     "equipment": {}, "dependencies": [], "attention": "active",
     "cooks": 1, "interruptible": true}
  ]
}
```

## Event and request examples

```json
{"schema_version":1,"id":"lunch-14","revision":14,"at":45900,"kind":"EQUIPMENT_FAILED","target":"Burner-2","seconds":0,"choice":"","request":null}
```

```json
{"schema_version":1,"accelerated":false,"split":true,"cook":"","break_until":0}
```

The session ID scopes event routing. target is a task key, unit ID or proposal ID. seconds carries extension, confirmed remainder, break duration or absolute new deadline. choice is the interruption decision. request embeds the selected RecoveryRequest for acceptance or rejection.

## Other records

| Type | Contents |
|---|---|
| KitchenConfiguration | start, deadline, cooks, burners, ovens, pressure_cookers and other capacities |
| CookingSession | id, recipes, kitchen, buffers and ordered events. Revision equals applied event count. Current state is derived on replay. |
| BufferConfig | transition, enabled, override and four reserve tiers |
| ResourceState | offline unit IDs, breaks by end timestamp, occupied units mapped to owning tasks |
| ScheduledTask | task_id, start, finish and allocations grouped by unit type |
| RecoveryProposal | id, revision, trigger, request, previous and completion times, rows, changed and preserved IDs, changes to allocations, metrics, buffers, dishes, courses, explanations, alternative labels and blocked reasons |
| Error | code and human-readable message for a validation error |

Proposal IDs are deterministic for the session log and request. Use Session.alternatives() to materialize alternative schedules. Blocked proposals have null completion and empty forecast rows. Compare actual resource ownership with forecast rows before displaying suggested releases. Treat derived state as read-only and submit events for all mutations.
