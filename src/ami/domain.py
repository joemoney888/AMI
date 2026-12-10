"""Shared offline domain contracts for AMI evidence and market observations."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
import re
from types import MappingProxyType
from typing import Any

SCHEMA_VERSION = 1
_ID = re.compile(r"^[A-Z0-9][A-Z0-9._:-]{0,63}$")


def require_utc(value: datetime, field: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    if value.utcoffset().total_seconds() != 0:
        raise ValueError(f"{field} must be UTC")
    return value.astimezone(timezone.utc)


def timeframe_duration(value: str) -> timedelta:
    match = re.fullmatch(r"([1-9][0-9]*)(s|m|h|d|w)", value)
    if not match:
        raise ValueError("timeframe must be a positive integer followed by s/m/h/d/w")
    amount, unit = int(match.group(1)), match.group(2)
    return amount * {"s": timedelta(seconds=1), "m": timedelta(minutes=1),
                     "h": timedelta(hours=1), "d": timedelta(days=1),
                     "w": timedelta(weeks=1)}[unit]


def freeze_json_mapping(value: Mapping[str, Any]) -> Mapping[str, Any]:
    """Copy a JSON object into recursively immutable containers."""
    if not isinstance(value, Mapping):
        raise TypeError("payload root must be a mapping")
    detached = json.loads(json.dumps(value, allow_nan=False))
    if not isinstance(detached, dict):
        raise TypeError("payload root must be a JSON object")

    def freeze(item: Any) -> Any:
        if isinstance(item, dict):
            return MappingProxyType({key: freeze(child) for key, child in item.items()})
        if isinstance(item, list):
            return tuple(freeze(child) for child in item)
        return item

    return freeze(detached)


@dataclass(frozen=True)
class InstrumentId:
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not _ID.fullmatch(self.value):
            raise ValueError("instrument ID must be a canonical uppercase AMI identifier")


@dataclass(frozen=True)
class Timeframe:
    value: str

    def __post_init__(self) -> None:
        timeframe_duration(self.value)


@dataclass(frozen=True)
class Provenance:
    source: str
    source_record_id: str | None = None
    retrieved_at: datetime | None = None
    notes: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.source, str) or not self.source.strip():
            raise ValueError("source is required")
        if self.retrieved_at is not None:
            object.__setattr__(self, "retrieved_at", require_utc(self.retrieved_at, "retrieved_at"))


@dataclass(frozen=True)
class Bar:
    instrument: InstrumentId
    venue: str
    timeframe: Timeframe
    start_at: datetime
    end_at: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal | None
    complete: bool
    provenance: Provenance
    # Time the completed observation became available to AMI, distinct from
    # bar completion and provider retrieval time. None means unknown.
    available_at: datetime | None = None

    def __post_init__(self) -> None:
        start = require_utc(self.start_at, "start_at")
        end = require_utc(self.end_at, "end_at")
        if not isinstance(self.venue, str) or not self.venue.strip() or end <= start:
            raise ValueError("venue is required and bar end must follow start")
        if end - start != timeframe_duration(self.timeframe.value):
            raise ValueError("bar interval must exactly match its declared timeframe")
        if type(self.complete) is not bool:
            raise TypeError("complete must be a bool")
        vals = (self.open, self.high, self.low, self.close)
        if any(not isinstance(v, Decimal) or not v.is_finite() for v in vals):
            raise ValueError("OHLC values must be finite Decimal instances")
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("high must be >= open, close and low")
        if self.low > min(self.open, self.close, self.high):
            raise ValueError("low must be <= open, close and high")
        if self.volume is not None and (
            not isinstance(self.volume, Decimal) or not self.volume.is_finite() or self.volume < 0
        ):
            raise ValueError("volume must be a finite non-negative Decimal")
        object.__setattr__(self, "start_at", start)
        object.__setattr__(self, "end_at", end)
        if self.available_at is not None:
            available = require_utc(self.available_at, "available_at")
            if available < end:
                raise ValueError("available_at cannot precede bar completion")
            object.__setattr__(self, "available_at", available)


@dataclass(frozen=True)
class EventTimes:
    event_at: datetime
    knowable_at: datetime

    def __post_init__(self) -> None:
        event = require_utc(self.event_at, "event_at")
        knowable = require_utc(self.knowable_at, "knowable_at")
        if knowable < event:
            raise ValueError("knowable_at cannot precede event_at")
        object.__setattr__(self, "event_at", event)
        object.__setattr__(self, "knowable_at", knowable)


def decimal_value(value: Any) -> Decimal:
    """Parse a finite Decimal without silently accepting binary float input."""
    if isinstance(value, float):
        raise TypeError("use strings or Decimal, not binary floats")
    result = value if isinstance(value, Decimal) else Decimal(str(value))
    if not result.is_finite():
        raise ValueError("value must be finite")
    return result
