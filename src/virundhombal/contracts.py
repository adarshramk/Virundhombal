"""Version 1 JSON records. Nested records carry their own version."""

import json
from dataclasses import dataclass, fields, is_dataclass
from enum import Enum
from types import UnionType
from typing import get_args, get_origin, get_type_hints

from .models import KitchenConfiguration, Recipe, ScheduledTask, check, count, label


def minutes(n: int) -> int:
    count(n)
    return n * 60


@dataclass(frozen=True)
class BufferConfig:
    transition: int = 60
    enabled: bool = True
    override: int | None = None
    tiers: tuple[int, ...] = (300, 600, 900, 1200)

    def __post_init__(self):
        count(self.transition)
        if self.override is not None:
            count(self.override)
        check(
            len(self.tiers) == 4 and type(self.enabled) is bool, "Invalid buffer policy"
        )
        for n in self.tiers:
            count(n)

    def reserve(self, duration):
        if not self.enabled:
            return 0
        if self.override is not None:
            return self.override
        return self.tiers[sum(duration >= t for t in (1800, 3600, 7200))]


@dataclass(frozen=True)
class RecoveryRequest:
    accelerated: bool = False
    split: bool = False
    cook: str = ""
    break_until: int = 0

    def __post_init__(self):
        count(self.break_until)
        check(bool(self.cook) == bool(self.break_until), "Break requires cook and end")


@dataclass(frozen=True)
class CookingEvent:
    id: str
    revision: int
    at: int
    kind: str
    target: str = ""
    seconds: int = 0
    choice: str = ""
    request: RecoveryRequest | None = None

    def __post_init__(self):
        check(label(self.id) and label(self.kind), "Missing event ID or kind")
        count(self.revision)
        count(self.at)
        count(self.seconds)


@dataclass(frozen=True)
class CookingSession:
    id: str
    recipes: tuple[Recipe, ...]
    kitchen: KitchenConfiguration
    buffers: BufferConfig
    events: tuple[CookingEvent, ...] = ()


@dataclass(frozen=True)
class ResourceState:
    offline: tuple[str, ...]
    breaks: dict[str, int]
    occupied: dict[str, str]


@dataclass(frozen=True)
class RecoveryProposal:
    id: str
    revision: int
    trigger: CookingEvent | None
    request: RecoveryRequest
    previous: int
    completion: int | None
    rows: dict[str, ScheduledTask]
    changed: tuple[str, ...]
    preserved: tuple[str, ...]
    changes: dict[str, dict[str, tuple[str, ...]]]
    metrics: dict[str, int]
    buffers: dict[str, int]
    dishes: dict[str, int]
    courses: dict[str, int]
    explanations: tuple[str, ...]
    alternatives: tuple[str, ...]
    blocked: dict[str, tuple[str, ...]]


def encode(value):
    if is_dataclass(value):
        return {
            "schema_version": 1,
            **{f.name: encode(getattr(value, f.name)) for f in fields(value)},
        }
    if isinstance(value, dict):
        return {k: encode(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [encode(x) for x in value]
    return value


def decode(cls, data):
    origin = get_origin(cls)
    args = get_args(cls)
    if origin is UnionType:
        if data is None and type(None) in args:
            return None
        return decode(args[0], data)
    if origin is tuple:
        check(type(data) is list, "Expected array")
        return tuple(decode(args[0], x) for x in data)
    if origin is dict:
        check(type(data) is dict, "Expected object")
        return {decode(args[0], k): decode(args[1], v) for k, v in data.items()}
    if is_dataclass(cls):
        check(
            type(data) is dict
            and type(data.get("schema_version")) is int
            and data["schema_version"] == 1,
            "Unsupported schema version",
        )
        hints = get_type_hints(cls)
        check(
            set(data) == set(hints) | {"schema_version"},
            f"Invalid fields for {cls.__name__}",
        )
        return cls(**{k: decode(t, data[k]) for k, t in hints.items()})
    if issubclass(cls, Enum):
        return cls(data)
    check(
        type(data) is cls or (cls is float and type(data) is int),
        f"Expected {cls.__name__}",
    )
    return data


def dumps(record):
    return json.dumps(
        encode(record), ensure_ascii=False, allow_nan=False, sort_keys=True
    )


def loads(cls, raw):
    return decode(cls, json.loads(raw))
