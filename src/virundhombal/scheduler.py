from dataclasses import dataclass
from itertools import combinations, islice

from .graph import Graph
from .models import KitchenConfiguration, Recipe, ScheduledTask, ScheduleResult, check
from .validation import validate


@dataclass
class Comparison:
    best: ScheduleResult
    candidates: list[ScheduleResult]
    critical_path: int
    workload: dict[str, int]
    lower_bound: int
    gap: int
    proven: bool


def score(result, kitchen):
    late = [
        end - kitchen.deadline
        for end in result.dishes.values()
        if end > kitchen.deadline
    ]
    loads = [result.utilization[u] for u in kitchen.units["Cook"]]
    spread = max(loads, default=0) - min(loads, default=0)
    return len(late), sum(late), result.makespan, spread, result.strategy


def allocate(task, units, busy, loads):
    assignment = {}
    for kind, n in task.demand.items():
        free = [u for u in units[kind] if u not in busy]
        if len(free) < n:
            return None
        if kind == "Cook":
            free.sort(key=loads.get)
        assignment[kind] = tuple(free[:n])
    return assignment


def simulate(graph, kitchen, name, priority):
    now = kitchen.start
    units = kitchen.units
    loads = {u: 0 for group in units.values() for u in group}
    remaining = graph.indegree.copy()
    ready = list(graph.roots)
    busy = set()
    running = []
    rows = []
    dishes = {}
    reasons = []
    while ready or running:
        for key in sorted(ready, key=priority):
            task = graph.tasks[key]
            allocation = allocate(task, units, busy, loads)
            if allocation is None:
                continue
            ready.remove(key)
            for group in allocation.values():
                busy.update(group)
                for u in group:
                    loads[u] += task.duration
            row = ScheduledTask(key, now, now + task.duration, allocation)
            rows.append(row)
            running.append(row)
            reasons.append(
                f"{key} at {now}s under {name}, prerequisites complete and all units free"
            )
            dishes[task.recipe_id] = max(row.finish, dishes.get(task.recipe_id, 0))
        now = min(row.finish for row in running)
        for row in running.copy():
            if row.finish != now:
                continue
            running.remove(row)
            for group in row.allocations.values():
                busy.difference_update(group)
            for child in graph.children[row.task_id]:
                remaining[child] -= 1
                if remaining[child] == 0:
                    ready.append(child)
    span = now - kitchen.start
    delay = max(0, now - kitchen.deadline)
    result = ScheduleResult(
        "late" if delay else "on_time",
        rows,
        dishes,
        now,
        span,
        delay,
        {u: n / span for u, n in loads.items()},
        name,
        [f"Meal delayed by {delay}s"] if delay else [],
        reasons,
    )
    result.errors = validate(list(graph.recipes.values()), kitchen, result)
    return result


def schedule(recipes: list[Recipe], kitchen: KitchenConfiguration) -> Comparison:
    check(isinstance(kitchen, KitchenConfiguration), "Invalid kitchen")
    graph = Graph(recipes)
    work = graph.bounds(kitchen)
    critical = max(graph.chain.values())
    bound = max([critical, *work.values()])

    def main(key):
        r = graph.recipes[graph.tasks[key].recipe_id]
        return r.course != "main", -r.priority

    strategies = {
        "FCFS": lambda k: 0,
        "SPT": lambda k: graph.tasks[k].duration,
        "LPT": lambda k: -graph.tasks[k].duration,
        "Chain": lambda k: -graph.chain[k],
        "Main": main,
    }
    candidates = [simulate(graph, kitchen, n, p) for n, p in strategies.items()]

    def choose(results):
        return min(
            (r for r in results if not r.errors),
            key=lambda r: score(r, kitchen),
            default=None,
        )

    # Explore a bounded neighborhood of input-order priorities.
    order = list(graph.tasks)
    local = None
    for i, j in islice(combinations(range(len(order)), 2), 32):
        order[i], order[j] = order[j], order[i]
        rank = {k: n for n, k in enumerate(order)}
        trial = simulate(graph, kitchen, "Swap", rank.get)
        order[i], order[j] = order[j], order[i]
        local = choose([trial] if local is None else [local, trial])
    if local:
        candidates.append(local)
    best = choose(candidates)
    if best is None:
        raise RuntimeError("No candidate passed validation")
    gap = best.makespan - bound
    return Comparison(best, candidates, critical, work, bound, gap, gap == 0)
