from collections import deque

from .models import Recipe, check


class Graph:
    def __init__(self, recipes):
        check(
            isinstance(recipes, (tuple, list))
            and recipes
            and all(isinstance(r, Recipe) for r in recipes),
            "Expected nonempty recipe list",
        )
        self.recipes = {r.id: r for r in recipes}
        check(len(self.recipes) == len(recipes), "Duplicate recipe instance")
        self.tasks = {}
        for r in recipes:
            for t in r.steps:
                check(t.key not in self.tasks, f"Duplicate task {t.key}")
                self.tasks[t.key] = t
        self.children = {k: [] for k in self.tasks}
        self.indegree = {}
        for k, t in self.tasks.items():
            self.indegree[k] = len(t.parents)
            for p in t.parents:
                check(p != k, f"Self dependency {k}")
                check(p in self.tasks, f"Missing dependency {p}")
                self.children[p].append(k)
        degree = self.indegree.copy()
        self.roots = [k for k in degree if not degree[k]]
        queue = deque(self.roots)
        self.order = []
        while queue:
            k = queue.popleft()
            self.order.append(k)
            for child in self.children[k]:
                degree[child] -= 1
                if not degree[child]:
                    queue.append(child)
        check(len(self.order) == len(degree), "Circular dependencies")
        self.chain = {}
        for k in reversed(self.order):
            self.chain[k] = self.tasks[k].duration + max(
                (self.chain[c] for c in self.children[k]), default=0
            )

    def bounds(self, kitchen):
        capacity = kitchen.capacity
        work = dict.fromkeys(capacity, 0)
        for t in self.tasks.values():
            for kind, n in t.demand.items():
                check(n <= capacity.get(kind, 0), f"{t.key} needs {n} {kind}")
                work[kind] += n * t.duration
        return {k: (work[k] + n - 1) // n for k, n in capacity.items() if n}
