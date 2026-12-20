# How the scheduler works

## From prerequisites to eligible steps

A directed edge means one step must finish before another starts. A DAG permits branches to run concurrently and joins to wait for every branch. A cycle would wait forever.

Kahn's algorithm counts incoming edges and queues the zero-indegree roots. Remove a root, append it to the order and decrement each child's count. Queue a child when its count reaches zero. If any vertices remain after the queue empties, reject the graph. Missing parents, duplicate IDs and self-links fail earlier. With V tasks and E links, construction and sorting take O(V + E) time and space.

Traverse the order backwards. Each step's chain equals its duration plus the largest child chain, using zero for a leaf. This linear pass counts only the longest branch because independent branches can overlap.

## Scheduling events

Start at kitchen opening with the roots ready. Scan the ready list in priority order. Gather free individual units for every demand in a temporary mapping. Commit only a complete assignment. A blocked step stays ready while smaller feasible steps may proceed. Prefer the least busy cooks by accumulated work. Active tasks need positive cook counts. Passive steps require zero cooks and retain requested equipment. Model intermittent supervision by splitting waits around explicit active check-ins.

Jump directly to the earliest running finish. Release all simultaneous finishes and decrement their children's outstanding counts before dispatching again. Half-open intervals [start, finish) allow immediate reuse. At 11:25 in the lunch plan, soaking and masala both finish, so rice cooking can begin on the released burner. Each dispatch takes the first feasible event under that priority order.

## Comparing plans

FCFS preserves readiness order. SPT favors short durations, LPT long ones, Chain the longest remaining path and Main main courses followed by higher numeric recipe priority within each group. Stable sorting preserves readiness ties. Swap tests up to the first 32 pairs of input positions in lexicographic order, swapping each pair independently and using those static ranks among ready steps. Retain its best valid trial.

The validator reconstructs required IDs, times, demand counts, ownership of units and dependency inequalities. It groups intervals by unit and sorts them to detect adjacent overlaps. It recomputes dish finishes, completion, elapsed time, meal delay, status and utilization. Each error includes a code and message. Every trial goes through validation before ranking.

Every dish has the same mandatory deadline. Minimize late dish count, summed dish lateness, elapsed time, cook utilization range and finally strategy name, in that order. Equal swap scores keep the first trial. The displayed meal delay measures only the last finish past deadline. Future objectives can extend score separately from dispatch.

## Bounds and interpretation

Even unlimited resources cannot shorten the longest chain. For each positive capacity, sum duration times required units and divide by capacity, rounding up to whole seconds. Reject excess demand before simulation. Omit unused zero capacities. The maximum of the path and workload bounds is a lower bound for fixed durations, fixed capacities and mandatory tasks.

For two burners, 60 burner-minutes require at least 30 minutes. Greedy dispatch can leave the final job alone on one burner and finish in 35. Swap groups two 15-minute jobs opposite three 10-minute jobs, meeting the bound. Equality proves minimum makespan only. A positive gap is uncertainty because simultaneous resource requirements and dependencies can prevent attaining the bound. The search does not enumerate every order or intentionally idle resources.

## Cost

For fixed kitchen size there are at most V finish events. Each scans and sorts at most V ready tasks, with linear list removals over at most V total starts. One simulation takes O(V² log(V+1) + E) time and O(V + E) space including graph storage. Validation takes O(V log(V+1) + E) time for a fixed kitchen. There are at most 37 simulations. For larger kitchens, each allocation attempt may additionally scan U units and sort cooks in O(U log(U+1)) time. Storing assignments can require O(VU) space and tuple membership checks in validation cost up to O(U) per assigned unit.
