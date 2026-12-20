# Virundhombal · விருந்தோம்பல்

Your recipes. Your kitchen. Perfectly timed.

## Milestone 5 · Open your cookbook

From a clean checkout with uv available, run these PowerShell commands.

```powershell
uv sync --locked --python 3.12
uv run --locked python -m virundhombal.api.local_server
```

Open [Virundhombal](http://127.0.0.1:8000/). Choose dishes, review the plan and confirm the recommended kitchen start. Stop the server with Ctrl+C. The frontend runs directly from this checkout without a JavaScript build.

See [frontend architecture](docs/FRONTEND_ARCHITECTURE.md), [browser storage](docs/BROWSER_STORAGE.md), [UI tests](docs/UI_TEST_RESULTS.md) and [Milestone 5 results](docs/MILESTONE_5_RESULTS.md).

## Milestone 4 HTTP backend

Open http://127.0.0.1:8000/api/v1/health or follow the [PowerShell walkthrough](docs/API_EXAMPLES.md). The self-contained HTTP demo runs with `uv run --locked python -m virundhombal.examples.api_demo`.

Read the [API reference](docs/API_REFERENCE.md), [recipe format](docs/RECIPE_FORMAT.md), [local development guide](docs/LOCAL_DEVELOPMENT.md), [frontend integration map](docs/FRONTEND_INTEGRATION.md) and [measured local results](docs/MILESTONE_4_RESULTS.md).

## Milestone 3

After syncing the environment below, compare forward and backward plans, inspect live disruption scenarios and measure local performance.

```powershell
uv run --locked python -m virundhombal.examples.optimization_demo
uv run --locked python -m virundhombal.examples.optimization_demo --json
```

Use `--scenarios` or `--performance` to run either section separately. See the [optimization guide](docs/ADVANCED_OPTIMIZATION.md), [freshness model](docs/FRESHNESS_MODEL.md), [kitchen insights](docs/KITCHEN_INSIGHTS.md), [scenario results](docs/MILESTONE_3_RESULTS.md) and [timing measurements](docs/PERFORMANCE_BENCHMARKS.md).

## Milestone 2

Run the event-driven recovery scenarios from PowerShell after syncing the environment below.

```powershell
uv run --locked python -m virundhombal.examples.recovery_demo
uv run --locked python -m virundhombal.examples.recovery_demo --json
```

See [dynamic recovery](docs/DYNAMIC_RECOVERY.md), [JSON contracts](docs/DATA_CONTRACTS.md), [buffer management](docs/BUFFER_MANAGEMENT.md) and [computed recovery results](docs/MILESTONE_2_RESULTS.md).

## Static scheduler

Milestone 1 coordinates several dishes in one kitchen using Python 3.12 and the standard library. All recipes here are scheduling fixtures only and provide no cooking or food safety guidance.

## Run on Windows

With uv available, run these PowerShell commands in the repository root.

```powershell
uv sync --locked --python 3.12
uv run --locked python -m virundhombal.examples.demo
uv run --locked python -m virundhombal.examples.demo --json
uv run --locked pytest -q
uv run --locked ruff check
uv run --locked ruff format --check
```

To refresh the [computed report](docs/MILESTONE_1_RESULTS.md), pipe the text demo to `Set-Content -Encoding ascii docs/MILESTONE_1_RESULTS.md`. The supplied scenarios use ASCII labels. JSON escapes Unicode and reports seconds.

## Use the library

```python
from virundhombal.examples.demo import lunch, kitchen
from virundhombal.scheduler import schedule

comparison = schedule(lunch(), kitchen(2, 2))
for row in comparison.best.tasks:
    print(row.task_id, row.start, row.finish, row.cook_ids, row.equipment_ids)
```

See the [engine walkthrough](docs/SCHEDULING_ENGINE.md), [architecture](docs/ARCHITECTURE.md), [roadmap](docs/PROJECT_BRIEF.md) and [status](docs/DEVELOPMENT_STATUS.md).
