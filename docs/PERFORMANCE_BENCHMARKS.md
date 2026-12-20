# Performance benchmarks

CPython 3.12.14 Windows 11 AMD64. Median of 3 runs per size using perf_counter. Each five-step dish has one passive stage. Three cooks and two burners share the workload. Optimization includes candidate validation. Validation measures a separate selected-plan check. Recovery measures a forecast after a one-minute extension. Setup and printing excluded. Candidates count validated advanced plans. Swaps include legacy and advanced local trials. Bound, span, weighted penalty and imbalance use seconds.

| Tasks | Schedule ms | Validate ms | Recover ms | Candidates | Swaps | Bound | Span | Penalty | Imbalance |
|---|---|---|---|---|---|---|---|---|---|
| 10 | 15.081 | 0.178 | 3.069 | 22 | 36 | 960 | 960 | 0 | 120 |
| 25 | 33.28 | 0.258 | 9.458 | 22 | 36 | 1440 | 1980 | 0 | 0 |
| 50 | 57.421 | 0.462 | 35.841 | 22 | 36 | 2970 | 3720 | 2820 | 60 |
| 80 | 169.612 | 1.055 | 104.156 | 22 | 36 | 4860 | 6360 | 9000 | 60 |

Local timings vary by machine and load. No cloud runtime was measured.
