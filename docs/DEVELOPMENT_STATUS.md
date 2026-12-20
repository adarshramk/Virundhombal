# Milestone 6

Real kitchen timing, manual task starts, per-cook breaks, grouped recovery decisions, sound settings and recent meal summaries are available locally. The revised brief removed consumer simulation. The local API and static website remain separate. No AWS deployment was performed. See [results](MILESTONE_6_RESULTS.md) and [browser checks](UI_TEST_RESULTS.md).

## Milestone 5 checkpoint

The responsive cookbook, recipe editor, kitchen configuration, optimized timeline, insights, live activities, recovery dialogs and session restoration are implemented. The complete application runs from the source checkout on loopback. See [results](MILESTONE_5_RESULTS.md) and [browser verification](UI_TEST_RESULTS.md).

## Milestone 4 checkpoint

The local v1 HTTP API and direct Lambda adapter share planning, recipe validation and stateless session services. The twelve bundled recipes are editable estimates. Accepted optimized assignments survive session creation and replay. See [local results](MILESTONE_4_RESULTS.md) and [integration steps](FRONTEND_INTEGRATION.md).

The adapter was tested with local HTTP API v2 events. No cloud deployment, frontend implementation, authentication or database has been added.

All 122 tests passed, including 48 API tests and the original 74 regressions. All three earlier demo reports were reproduced. The local wheel contained twelve recipe JSON resources.

## Milestone 3 checkpoint

Implemented standalone pre-cooking optimization, backward placement, configurable freshness and rest preferences, course deadlines, optional kitchen comparisons and structured evidence. Live recovery now exposes conditional forecasts and explicitly accepted independent work during blockage. See [results](MILESTONE_3_RESULTS.md) and [benchmarks](PERFORMANCE_BENCHMARKS.md).

The suite has 74 tests including 30 randomized optimization cases in addition to the earlier static and recovery trials. API integration, UI work, persistence and deployment remain outside this milestone.

## Milestone 2 checkpoint

The local session service now supports independent timers, progress confirmation, interruption decisions, cook availability, adaptive allowances and versioned JSON replay. Recovery previews are validated before selection and accepted separately from facts. See [recovery assumptions](DYNAMIC_RECOVERY.md) and [computed scenarios](MILESTONE_2_RESULTS.md).

The suite includes 59 tests, with 120 seeded static graphs and 60 seeded recovery trials. No frontend, audio, persistent storage or AWS integration has been implemented. Full backward scheduling, freshness optimization and future infrastructure remain planned.

## Milestone 1 checkpoint

Implemented and verified locally with CPython 3.12.14, pytest 9.2.0 and Ruff 0.17.8. The 33 tests include corrupted plans and 120 deterministic randomized graphs. See [calculated examples](MILESTONE_1_RESULTS.md) and the root README for reproduction.

The static planner uses fixed durations, constant capacities, recipe-local dependencies and one common deadline. It schedules forward without preemption.

The approved reference remains unchanged.
