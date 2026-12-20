"""Run the nine scheduling scenarios and a separate timed workload."""

import argparse
import json
import platform
from dataclasses import replace
from statistics import median
from time import perf_counter

from ..continuation import forecast
from ..contracts import BufferConfig, encode, minutes
from ..insights import compare_kitchens
from ..models import Attention, CookingTask, KitchenConfiguration, Recipe
from ..optimization import Mode, Preference, optimize, verify
from .demo import clock, lunch
from .recovery_demo import NOON, ZERO, begin, single, timers


def kitchen(c=1, b=1, start=NOON):
    return KitchenConfiguration(start, 46800, c, b)


def feast():
    return [
        replace(single(key, key, n, course, burner), freshness_window=minutes(window))
        for key, n, window, course, burner in [
            ("Chapati", 10, 5, "side", True),
            ("Cake", 20, 120, "dessert", False),
            ("Biryani", 25, 20, "main", True),
            ("Paneer gravy", 15, 20, "side", True),
        ]
    ]


def fixture(n):
    recipes = []
    for i in range(n // 5):
        key = f"d{i}"
        steps = []
        for j in range(5):
            passive = j == 2
            steps.append(
                CookingTask(
                    str(j),
                    key,
                    f"Step {j}",
                    60 * (1 + (i * 7 + j * 3) % 6),
                    {"Burner": 1} if j in (1, 2, 4) else {},
                    (str(j - 1),) if j else (),
                    Attention.PASSIVE if passive else Attention.ACTIVE,
                    0 if passive else 1,
                )
            )
        recipes.append(Recipe(key, key, tuple(steps), freshness_window=900))
    return recipes, KitchenConfiguration(0, 21600, 3, 2)


def performance(repeats=3):
    results = []
    for n in (10, 25, 50, 80):
        recipes, k = fixture(n)
        s = begin(recipes, 0, 3, 2)
        s.send("TASK_EXTENDED", next(iter(s.running)), seconds=60)
        times = [[], [], []]
        for _ in range(repeats):
            t = perf_counter()
            result = optimize(recipes, k)
            a = perf_counter()
            verify(recipes, k, result.best.plan, 60, {})
            b = perf_counter()
            forecast(s)
            end = perf_counter()
            for samples, x in zip(times, (a - t, b - a, end - b), strict=True):
                samples.append(x * 1000)
        best = result.best
        results.append(
            {
                "tasks": n,
                "schedule_ms": round(median(times[0]), 3),
                "validate_ms": round(median(times[1]), 3),
                "recover_ms": round(median(times[2]), 3),
                "candidates": len(result.candidates),
                "swaps": result.swaps + result.refinements,
                "bound": result.bound,
                "span": best.span,
                "penalty": best.penalty,
                "imbalance": best.imbalance,
            }
        )
    return {
        "environment": f"{platform.python_implementation()} {platform.python_version()} {platform.system()} {platform.release()} {platform.machine()}",
        "samples": repeats,
        "results": results,
    }


def disruption():
    s = begin(
        [
            single("hot", "Hot", 15),
            single("other", "Other", 12),
            single("veg", "Chop", 5, burner=False),
        ]
    )
    for unit in ("Burner-1", "Burner-2"):
        s.send("EQUIPMENT_FAILED", unit)
    return s


def scenarios():
    recipes = feast()
    k = kitchen(start=39600)
    modes = {m.value: optimize(recipes, k, mode=m, buffers=ZERO).best for m in Mode}
    comparison = optimize(recipes, k, buffers=ZERO)
    job = [single("main", "Main", 20)]
    policy = BufferConfig(0, override=300)
    back = optimize(job, kitchen(), buffers=policy)
    constrained = optimize(job, kitchen(start=45600), buffers=policy)
    insights = compare_kitchens(lunch(), k, [(1, 2), (2, 1), (2, 2), (3, 3)])
    s = disruption()
    blocked = forecast(s)
    s.continue_step(blocked["independent"]["veg/1"])
    timer = timers()
    timer.tick(lambda: NOON + 300)
    conditional = forecast(timer)
    stable = begin(
        [
            single("short", "Short", 5),
            single("long", "Long", 20),
            single("next", "Next", 5),
        ]
    )
    short = min(stable.running, key=lambda key: stable.running[key].finish)
    stable.send("TASK_COMPLETED", short, at=NOON + 180)
    unchanged = forecast(stable)["proposal"]
    conflict = optimize(
        [single("side", "Side", 10, "side"), *job],
        kitchen(),
        buffers=ZERO,
        mode=Mode.FRESHNESS_FIRST,
        preferences={"main": Preference(deadline=44400, serving=45000, window=0)},
    )
    separate = optimize(
        [*job, single("sweet", "Sweet", 10, "dessert")],
        kitchen(),
        buffers=ZERO,
        courses={"dessert": 47700},
        preferences={"sweet": Preference(window=0), "main": Preference(window=0)},
    )
    return {
        "A": modes,
        "reasons": comparison.explanations,
        "B": back.best,
        "C": constrained.best,
        "fallback": constrained.rejected,
        "D": insights,
        "E": blocked,
        "continued": s.running,
        "F": conditional,
        "G": unchanged,
        "H": conflict.best,
        "tradeoff": [(c.lateness, c.penalty) for c in conflict.candidates],
        "I": separate.best,
    }


def display(data):
    print(
        "# Milestone 3 results\n\nTimes are local. Durations and preference penalties use seconds. These illustrative preferences provide no food safety guidance.\n\n## A. Scheduling modes"
    )
    for mode, c in data["A"].items():
        print(
            f"\n### {mode}\n\n{c.plan.strategy}, span {c.span}s, penalty {c.penalty}s, lateness {c.lateness}s.\n"
        )
        for r in c.plan.tasks:
            print(
                f"- {r.task_id} {clock(r.start)} to {clock(r.finish)}, wait {c.dishes[r.task_id.split('/')[0]]['wait']}s"
            )
        for u, load in c.cooks.items():
            print(
                f"- {u} active {load['active']}s, idle {load['idle']}s, utilization {load['utilization']:.1f}%"
            )
    print("\n### Evidence for balanced selection\n")
    for r in data["reasons"]:
        print(f"- {r.task} {r.code} {r.message}")
    for name in ("B", "C"):
        c = data[name]
        print(
            f"\n## {name}. {c.plan.strategy}\n\nStart {clock(c.first)}, finish {clock(c.plan.completion)}, target 12:55, slack {c.dishes['main']['slack']}s, reserve shortfall {c.deficit}s."
        )
    print(data["fallback"][0])
    print(
        "\n## D. Legacy kitchen comparison\n\n| Cooks | Burners | Minutes | Saved minutes | Delay seconds | Marginal gain in seconds | Possible limits |\n|---|---|---|---|---|---|---|"
    )
    for x in data["D"]:
        print(
            f"| {x['cooks']} | {x['burners']} | {x['duration'] // 60} | {x['saved'] // 60} | {x['delay']} | {x['marginal']} | {x['likely_limit']} |"
        )
    print(
        f"\n## E. Independent continuation\n\n{data['E']['status']}. Started {list(data['continued'])} while both burners were offline."
    )
    print(
        f"\n## F. Unconfirmed activity\n\n{data['F']['status']}. {data['F']['assumptions']}"
    )
    print(
        f"\n## G. Early confirmation\n\nChanged {len(data['G'].changed)} pending tasks."
    )
    print(
        f"\n## H. Mandatory deadline\n\nSelected lateness {data['H'].lateness}s, preference penalty {data['H'].penalty}s. Candidate pairs of lateness and penalty in seconds {sorted(set(data['tradeoff']))}."
    )
    print("\n## I. Separate courses\n")
    for key, d in data["I"].dishes.items():
        print(f"- {key} served at {clock(d['serving'])}, wait {d['wait']}s.")


def show_performance(p):
    print("# Performance benchmarks\n")
    print(
        f"{p['environment']}. Median of {p['samples']} runs per size using perf_counter. Each five-step dish has one passive stage. Three cooks and two burners share the workload. Optimization includes candidate validation. Validation measures a separate selected-plan check. Recovery measures a forecast after a one-minute extension. Setup and printing excluded. Candidates count validated advanced plans. Swaps include legacy and advanced local trials. Bound, span, weighted penalty and imbalance use seconds.\n"
    )
    print(
        "| Tasks | Schedule ms | Validate ms | Recover ms | Candidates | Swaps | Bound | Span | Penalty | Imbalance |\n|---|---|---|---|---|---|---|---|---|---|"
    )
    for row in p["results"]:
        print("| " + " | ".join(map(str, row.values())) + " |")
    print("\nLocal timings vary by machine and load. No cloud runtime was measured.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--performance", action="store_true")
    parser.add_argument("--scenarios", action="store_true")
    args = parser.parse_args()
    data = {} if args.performance else scenarios()
    if not args.scenarios:
        data["performance"] = performance()
    if args.json:
        print(json.dumps(encode(data)))
    else:
        if not args.performance:
            display(data)
        if not args.scenarios:
            show_performance(data["performance"])


if __name__ == "__main__":
    main()
