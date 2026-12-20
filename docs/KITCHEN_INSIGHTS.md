# Kitchen insights

Call compare_kitchens(recipes, kitchen, [(1, 2), (2, 1), (2, 2), (3, 3)]) with the desired starting configuration. This optional service runs the legacy zero-buffer scheduler once per configuration, up to eight alternatives. It does not run during ordinary optimization.

Each result contains absolute completion, duration, seconds saved from baseline, deadline delay, per-unit utilization and a measured comparison. Marginal gain compares a tested neighboring configuration with exactly one additional cook or burner. Only positive best measured gains produce possible limits. An empty list means no positive tested neighbor, which includes missing comparisons. Combined changes cannot isolate a single cause.

For the festive lunch, one cook and one burner require 85 minutes. Adding a cook alone reduces the estimate by 15 minutes. Adding a burner alone saves ten. The cook has the stronger measured effect at that configuration. With two cooks and one burner, adding a burner saves twenty minutes. All comparisons depend on the supplied recipes and chosen heuristic.

## Workload

For an advanced plan the reporting interval runs from its first task start through its last task finish. For each cook sum assigned active duration and count assigned tasks. A two-cook task contributes its full time to each cook. Passive intervals have no cook demand. Subtract the intersection of that cook's breaks with the reporting interval to obtain availability. Idle seconds equal available minus active. Utilization is 100 times active divided by available, reported as zero when unavailable throughout. Workload spread is maximum minus minimum active seconds. Legacy equipment and cook utilization are fractions of elapsed kitchen time.

## Explanation evidence

Reason records include a code, task, related tasks, unit IDs, interval endpoints, elapsed seconds and template text. Occupancy and handoff evidence describe actual adjacent assignments. Intentional waits identify unused time before backward placement. Deadline, reserve and freshness evidence use calculated readiness and service. Live forecasts add offline and overdue evidence. Intervals may overlap and should not be summed as a delay attribution.
