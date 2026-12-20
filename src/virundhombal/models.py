from dataclasses import dataclass, field
from enum import StrEnum
from math import isfinite


def check(ok, message):
    if not ok:
        raise ValueError(message)


def label(x):
    return isinstance(x, str) and bool(x.strip())


def count(n, minimum=0):
    check(type(n) is int and n >= minimum, f"Expected integer >= {minimum}, got {n!r}")


def resources(mapping):
    check(isinstance(mapping, dict), "Expected resource mapping")
    for key, n in mapping.items():
        check(label(key), "Invalid resource name")
        count(n)


class Attention(StrEnum):
    ACTIVE = "active"
    PASSIVE = "passive"


@dataclass(frozen=True)
class Ingredient:
    name: str
    quantity: float
    unit: str
    notes: str = ""

    def __post_init__(self):
        check(
            label(self.name)
            and label(self.unit)
            and type(self.quantity) in (float, int)
            and isfinite(self.quantity)
            and self.quantity > 0,
            "Invalid ingredient",
        )


@dataclass(frozen=True)
class CookingTask:
    id: str
    recipe_id: str
    name: str
    duration: int
    equipment: dict[str, int] = field(default_factory=dict)
    dependencies: tuple[str, ...] = ()
    attention: Attention = Attention.ACTIVE
    cooks: int = 1
    description: str = ""
    interruptible: bool = False

    def __post_init__(self):
        count(self.duration, 1)
        count(self.cooks)
        resources(self.equipment)
        check(
            "Cook" not in self.equipment
            and isinstance(self.attention, Attention)
            and (self.cooks > 0) == (self.attention == Attention.ACTIVE),
            "Inconsistent attention or cook demand",
        )
        check(
            all(label(x) and "/" not in x for x in (self.id, self.recipe_id))
            and label(self.name),
            "Invalid task",
        )
        d = self.dependencies
        check(
            isinstance(d, tuple) and all(map(label, d)) and len(set(d)) == len(d),
            "Invalid dependency list",
        )

    @property
    def key(self):
        return self.recipe_id + "/" + self.id

    @property
    def parents(self):
        return tuple(self.recipe_id + "/" + x for x in self.dependencies)

    @property
    def demand(self):
        return {k: v for k, v in dict(self.equipment, Cook=self.cooks).items() if v}


@dataclass(frozen=True)
class Recipe:
    id: str
    name: str
    steps: tuple[CookingTask, ...]
    base_servings: int = 1
    ingredients: tuple[Ingredient, ...] = ()
    course: str = "side"
    priority: int = 0
    freshness_window: int | None = None

    def __post_init__(self):
        count(self.base_servings, 1)
        count(self.priority)
        if self.freshness_window is not None:
            count(self.freshness_window)
        check(
            label(self.id)
            and label(self.name)
            and label(self.course)
            and isinstance(self.ingredients, tuple)
            and all(isinstance(i, Ingredient) for i in self.ingredients),
            "Invalid recipe",
        )
        check(
            isinstance(self.steps, tuple)
            and self.steps
            and all(
                isinstance(t, CookingTask) and t.recipe_id == self.id
                for t in self.steps
            ),
            "Invalid steps",
        )


@dataclass(frozen=True)
class KitchenConfiguration:
    start: int
    deadline: int
    cooks: int
    burners: int
    ovens: int = 0
    pressure_cookers: int = 0
    other: dict[str, int] = field(default_factory=dict)

    def __post_init__(self):
        count(self.start)
        count(self.deadline, self.start)
        resources(self.other)
        check(
            not self.other.keys() & {"Cook", "Burner", "Oven", "PressureCooker"},
            "Reserved equipment type",
        )
        resources(self.capacity)

    @property
    def capacity(self):
        return dict(
            self.other,
            Cook=self.cooks,
            Burner=self.burners,
            Oven=self.ovens,
            PressureCooker=self.pressure_cookers,
        )

    @property
    def units(self):
        return {
            k: tuple(f"{k}-{i + 1}" for i in range(n)) for k, n in self.capacity.items()
        }


@dataclass(frozen=True)
class ScheduledTask:
    task_id: str
    start: int
    finish: int
    allocations: dict[str, tuple[str, ...]]

    @property
    def cook_ids(self):
        return self.allocations.get("Cook", ())

    @property
    def equipment_ids(self):
        return tuple(
            u for k, units in self.allocations.items() if k != "Cook" for u in units
        )


@dataclass(frozen=True)
class Error:
    code: str
    message: str


@dataclass
class ScheduleResult:
    status: str
    tasks: list[ScheduledTask]
    dishes: dict[str, int]
    completion: int
    makespan: int
    delay: int
    utilization: dict[str, float]
    strategy: str
    warnings: list[str]
    explanations: list[str]
    errors: list[Error] = field(default_factory=list)
