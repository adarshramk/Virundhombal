"""Run the scheduling fixtures and optionally emit JSON."""

import argparse
import json
from dataclasses import asdict

from ..models import Attention, CookingTask, KitchenConfiguration, Recipe
from ..scheduler import schedule


def minutes(n):
    return n * 60


def dish(key, name, rows, course="side"):
    return Recipe(
        key,
        name,
        tuple(
            CookingTask(
                i,
                key,
                title,
                minutes(m),
                {"Burner": b},
                tuple(dep),
                Attention.ACTIVE if c else Attention.PASSIVE,
                c,
            )
            for i, title, m, c, b, dep in rows
        ),
        course=course,
    )


def lunch():
    return [
        dish(
            "rice",
            "Vegetable Biryani",
            [
                ("A", "Wash rice", 5, 1, 0, ""),
                ("B", "Soak rice", 20, 0, 0, "A"),
                ("C", "Chop vegetables", 10, 1, 0, ""),
                ("D", "Prepare masala", 15, 1, 1, "C"),
                ("E", "Cook biryani", 20, 0, 1, "BD"),
            ],
            "main",
        ),
        dish(
            "paneer",
            "Paneer gravy",
            [("F", "Chop onions", 10, 1, 0, ""), ("G", "Prepare gravy", 20, 1, 1, "F")],
        ),
        dish("sweet", "Payasam", [("H", "Prepare payasam", 15, 1, 1, "")], "dessert"),
    ]


def benchmark():
    return [
        dish(
            "bench",
            "Burner benchmark",
            [
                (str(i), f"Job {i}", m, 0, 1, "")
                for i, m in enumerate([15, 15, 10, 10, 10], 1)
            ],
        )
    ]


def kitchen(c, b):
    return KitchenConfiguration(39600, 46800, c, b)


def clock(s):
    return f"{s // 3600:02}:{s // 60 % 60:02}"


def report():
    for title, recipes, configs in [
        ("A. Festive lunch", lunch(), [(2, 2)]),
        ("B. Two burners", benchmark(), [(0, 2)]),
        ("C. Resource comparison", lunch(), [(1, 1), (1, 2), (2, 1), (2, 2), (3, 3)]),
    ]:
        for c, b in configs:
            k = kitchen(c, b)
            result = schedule(recipes, k)
            total = sum(t.duration for r in recipes for t in r.steps)
            yield {
                "title": title,
                "kitchen": k,
                "recipes": recipes,
                "sequential": total,
                "saved": total - result.best.makespan,
                "result": result,
            }


def display(data):
    print(
        "# Milestone 1 results\n\nScheduling fixtures only. These provide no cooking or food safety guidance. Times are local. Durations are minutes."
    )
    for item in data:
        k = item["kitchen"]
        r = item["result"]
        best = r.best
        if item["title"].startswith("C"):
            if (k.cooks, k.burners) == (1, 1):
                print(
                    "\n## C. Resource comparison\n\nSame festive lunch and serving window as A.\n\n| Cooks | Burners | Strategy | Duration | Bound | Gap | Delay | Valid |\n|---|---|---|---|---|---|---|---|"
                )
            print(
                f"| {k.cooks} | {k.burners} | {best.strategy} | {best.makespan // 60} | {r.lower_bound // 60} | {r.gap // 60} | {best.delay // 60} | {not best.errors} |"
            )
            continue
        print(
            f"\n## {item['title']}\n\n{k.cooks} cooks, {k.burners} burners, {clock(k.start)} to {clock(k.deadline)}.\n"
        )
        print(", ".join(x.name for x in item["recipes"]))
        print("\n| Strategy | Duration | Delay | Valid |\n|---|---|---|---|")
        for x in r.candidates:
            print(
                f"| {x.strategy} | {x.makespan // 60} | {x.delay // 60} | {not x.errors} |"
            )
        print(
            f"\nSequential {item['sequential'] // 60}, best {best.makespan // 60} ({best.strategy}), saved {item['saved'] // 60}. Critical path {r.critical_path // 60}, lower bound {r.lower_bound // 60}, gap {r.gap // 60}. Makespan proven optimal by bound match = {r.proven}."
        )
        print(
            "\n| Task | Step | Requires | Start | End | Units |\n|---|---|---|---|---|---|"
        )
        tasks = {t.key: t for recipe in item["recipes"] for t in recipe.steps}
        for row in best.tasks:
            t = tasks[row.task_id]
            print(
                f"| {t.key} | {t.name} | {', '.join(t.parents) or '-'} | {clock(row.start)} | {clock(row.finish)} | {', '.join(row.cook_ids + row.equipment_ids) or '-'} |"
            )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    if parser.parse_args().json:
        print(json.dumps(list(report()), default=asdict))
    else:
        display(report())


if __name__ == "__main__":
    main()
