"""Per-instrument freshness classification; no implicit session-calendar inference."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

from .domain import InstrumentId, require_utc


class FreshnessState(str, Enum):
    FRESH = "fresh"
    STALE = "stale"
    UNKNOWN = "unknown"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class FreshnessResult:
    instrument: InstrumentId
    venue: str
    state: FreshnessState
    observed_at: datetime | None
    checked_at: datetime
    age: timedelta | None
    reason: str


def classify_freshness(instrument: InstrumentId, venue: str, observed_at: datetime | None,
                       checked_at: datetime, max_age: timedelta, *,
                       unavailable_reason: str | None = None) -> FreshnessResult:
    checked = require_utc(checked_at, "checked_at")
    if not venue.strip() or max_age < timedelta(0):
        raise ValueError("venue required and max_age cannot be negative")
    if unavailable_reason is not None:
        return FreshnessResult(instrument, venue, FreshnessState.UNAVAILABLE, None, checked,
                               None, unavailable_reason)
    if observed_at is None:
        return FreshnessResult(instrument, venue, FreshnessState.UNKNOWN, None, checked,
                               None, "no observation timestamp supplied")
    observed = require_utc(observed_at, "observed_at")
    age = checked - observed
    if age < timedelta(0):
        return FreshnessResult(instrument, venue, FreshnessState.UNKNOWN, observed, checked,
                               age, "observation is in the future")
    if age > max_age:
        return FreshnessResult(instrument, venue, FreshnessState.STALE, observed, checked,
                               age, "observation exceeds configured maximum age")
    return FreshnessResult(instrument, venue, FreshnessState.FRESH, observed, checked,
                           age, "observation is within configured maximum age")
