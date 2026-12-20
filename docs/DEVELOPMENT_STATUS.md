# Milestone 1

Implemented and verified locally with CPython 3.12.14, pytest 9.2.0 and Ruff 0.17.8. The 33 tests include corrupted plans and 120 deterministic randomized graphs. See [calculated examples](MILESTONE_1_RESULTS.md) and the root README for reproduction.

The planner uses fixed durations, constant capacities, recipe-local dependencies and one common deadline. It schedules forward without preemption. Freshness and interruptibility are metadata. No UI, runtime timers, storage, deployment or cloud integration is included.

Before Milestone 2, agree on a versioned recipe and kitchen input format, define how repeated recipe instances retain IDs across edits, and choose acceptance cases for the next milestone using the validated fixtures. Preserve reference/Virundhombal_Demo.html unchanged.
