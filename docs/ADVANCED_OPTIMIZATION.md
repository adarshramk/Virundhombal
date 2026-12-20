# Advanced scheduling

Call optimize before cooking. Existing schedule and Session entry points retain their previous defaults. All times are integer seconds on one absolute timeline.

```python
from virundhombal.examples.demo import lunch, kitchen
from virundhombal.contracts import BufferConfig
from virundhombal.optimization import Mode, Preference, optimize

result = optimize(
    lunch(),
    kitchen(2, 2),
    mode=Mode.BALANCED,
    preferences={"rice": Preference(window=1200, weight=2, rest=300)},
    courses={"dessert": 47700},
    buffers=BufferConfig(transition=60, override=300),
    breaks={"Cook-1": [(40500, 41100)]},
)
print(result.best.dishes, result.best.cooks)
```

## Search and feasibility

The existing engine supplies up to six validated orderings including its bounded swap winner. Add a deadline ordering. For each ordering run a forward and backward placement. The initial best order seeds at most four adjacent priority swaps, each simulated and placed in both directions. The existing search tries at most 32 swaps. The advanced search scores up to 22 placements plus one supplied reference. Equivalent placements may occur. Each candidate passes the original validator and separate checks for transition gaps and unavailability. Rejected backward attempts record which order needed more time.

A feasible forward dispatch order is topological because durations are positive. Reverse it to place successors first. For each task cap its finish by the dish target, the earliest placed child start and the next use of each individual unit. Reserve a transition before the next cook assignment. Subtract the original duration. Slide earlier over intersecting unavailability intervals. The forward mirror uses predecessor finishes and previous unit releases. With calendar constraints the planner can substitute units, preferring previous assignments on ties. Each multi-unit step takes all its units together. Breaks are sorted, disjoint half-open intervals per unit. Equipment downtime uses the same representation.

A start before kitchen opening rejects that backward order. Forward placements remain available and report late readiness or missing reserve. This is heuristic search. A rejected order proves nothing about other orders. The critical path and resource-demand bound applies to the preparation span. Equality can establish minimum span alone.

## Objectives

All modes first minimize the count of late dishes then the sum of late seconds multiplied by one plus recipe priority. Subsequent criteria use these orders.

| Mode | Tie-breaking sequence |
|---|---|
| BALANCED | Reserve shortfall, weighted preference excess, workload spread, stability, span |
| FASTEST | Span, absolute completion, reserve shortfall, preference excess, workload spread, stability |
| FRESHNESS_FIRST | Preference excess, reserve shortfall, span, workload spread, stability |
| STABLE_RECOVERY | Stability, reserve shortfall, preference excess, workload spread, span |

Stability compares changed row count then summed absolute start displacement against a supplied reference mapping. A complete valid reference enters the search directly. Strategy name resolves remaining ties. Without a reference there is no displacement cost. The live session recovery service retains its own imminent-task, assignment and frozen-history rules.

Candidate.span measures last cooking finish minus first actual planned start. The underlying legacy plan.makespan measures elapsed time from kitchen opening, including delayed starts. Compare span to the bound. Use per-dish readiness and lateness for separate service deadlines. The nested legacy plan.delay still uses the shared kitchen deadline.

## Recovery during blockage

Call continuation.forecast(session) to obtain the ordinary proposal, status, assumptions, evidence and independent options. CONFIRMED means no overdue release assumption is in use. Future durations remain estimates. CONDITIONAL means an overdue activity is provisionally released one second after the clock for projection only. BLOCKED means no complete forecast was built. The intervention flag indicates interrupted activities requiring a decision. Physical reservations come only from session.resources.

When blocked, each option represents one immediate task with confirmed parents. Session.continue_step(option) checks revision and current availability, then records CONTINUATION_STARTED. It uses a separate one-step validator and leaves the main schedule invalidated. Options are alternatives, never a batch. Refresh after every decision. This permits chopping while burners are unavailable. No unavailable, occupied or break-reserved unit can be dispatched.

## Cost and limitations

For fixed kitchen size and bounded calendars, each placement is linear in tasks and edges plus sorting. The base simulations can require quadratic ready-list work with sorting. Candidate count is bounded independently of graph size. Recovery still rescans pending work and copies state for event application. Timings are recorded in PERFORMANCE_BENCHMARKS.md. Search does not enumerate arbitrary unit permutations or prove minimum preference penalty. The Milestone 4 HTTP service validates and carries optimized plans into live sessions. Legacy Python callers can still initialize a session directly from recipes.
