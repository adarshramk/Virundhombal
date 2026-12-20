import random
from itertools import combinations

from virundhombal.examples.demo import benchmark, kitchen, lunch, report
from virundhombal.models import Attention, CookingTask, Recipe
from virundhombal.scheduler import schedule


def test_scenarios():
    data = list(report())
    a, b, *configs = data
    result = a["result"]
    assert a["sequential"] == 115 * 60
    assert result.critical_path == result.lower_bound == 45 * 60
    assert result.best.makespan <= 50 * 60
    assert result == schedule(lunch(), kitchen(2, 2))
    assert b["result"].proven and b["result"].best.makespan == 1800
    assert len(benchmark()[0].steps) == 5
    assert [i["result"].best.makespan // 60 for i in configs] == [85, 75, 70, 50, 45]
    assert all(
        not candidate.errors for i in data for candidate in i["result"].candidates
    )


def test_random_graphs():
    rng = random.Random(2026)
    for _ in range(120):
        k = kitchen(rng.randint(1, 3), rng.randint(1, 3))
        steps = []
        for i in range(rng.randint(1, 10)):
            parents = tuple(t.id for t in steps if rng.random() < 0.25)
            cooks = rng.randint(0, k.cooks)
            steps.append(
                CookingTask(
                    str(i),
                    "r",
                    "job",
                    rng.randint(1, 100),
                    {"Burner": rng.randint(0, k.burners)},
                    parents,
                    Attention.ACTIVE if cooks else Attention.PASSIVE,
                    cooks,
                )
            )
        result = schedule([Recipe("r", "random", tuple(steps))], k)
        for candidate in result.candidates:
            assert not candidate.errors
            rows = {r.task_id: r for r in candidate.tasks}
            assert len(rows) == len(steps) == len(candidate.tasks)
            assert (
                result.lower_bound
                <= candidate.makespan
                == max(r.finish for r in rows.values()) - k.start
            )
            for t in steps:
                r = rows[t.key]
                assert r.start >= k.start and r.finish - r.start == t.duration
                assert len(set(r.cook_ids)) == t.cooks
                assert len(set(r.equipment_ids)) == t.equipment["Burner"]
                assert all(rows["r/" + p].finish <= r.start for p in t.dependencies)
            for a, b in combinations(rows.values(), 2):
                if max(a.start, b.start) < min(a.finish, b.finish):
                    assert set(a.cook_ids + a.equipment_ids).isdisjoint(
                        b.cook_ids + b.equipment_ids
                    )
