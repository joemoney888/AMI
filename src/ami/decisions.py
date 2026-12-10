"""Distinct immutable records for forecasts, reassessments and outcomes."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Mapping

from .domain import EventTimes, InstrumentId, Timeframe, freeze_json_mapping, require_utc


class DecisionKind(str, Enum):
    ORIGINAL_FORECAST = "original_forecast"
    REASSESSMENT = "reassessment"
    SIMULATED_OUTCOME = "simulated_outcome"
    PAPER_POSITION = "paper_position"
    EXECUTION_OBSERVATION = "execution_observation"


@dataclass(frozen=True)
class DecisionRecord:
    record_id: str
    kind: DecisionKind
    instrument: InstrumentId
    timeframe: Timeframe
    times: EventTimes
    reference_id: str | None
    status: str
    rationale: str
    payload: Mapping[str, Any]
    schema_version: int = 1

    def __post_init__(self) -> None:
        if not self.record_id.strip() or not self.status.strip() or not self.rationale.strip():
            raise ValueError("record_id, status and rationale are required")
        if not isinstance(self.kind, DecisionKind):
            raise TypeError("kind must be a DecisionKind enum member")
        if self.kind is DecisionKind.ORIGINAL_FORECAST:
            if self.reference_id is not None:
                raise ValueError("original forecast cannot reference a later record")
        elif not self.reference_id or self.reference_id == self.record_id:
            raise ValueError("subsequent records require a distinct parent/original forecast reference")
        if self.schema_version != 1:
            raise ValueError("unsupported decision schema version")
        object.__setattr__(self, "payload", freeze_json_mapping(self.payload))


@dataclass(frozen=True)
class ForecastPlan:
    """Descriptive plan fields only; this type cannot submit or activate a trade."""
    direction: str
    entry_zone: tuple[Decimal, Decimal] | None
    invalidation: Decimal | None
    targets: tuple[Decimal, ...]
    horizon: str
    expires_at: datetime
    assumptions: tuple[str, ...] = ()
    issued_at: datetime | None = None

    def __post_init__(self) -> None:
        if self.direction not in {"long", "short", "neutral", "watch"}:
            raise ValueError("direction must be long, short, neutral or watch")
        if self.entry_zone is not None:
            if (len(self.entry_zone) != 2 or any(not isinstance(x, Decimal) or not x.is_finite() or x <= 0
                                                 for x in self.entry_zone)):
                raise ValueError("entry zone must contain two finite positive Decimal prices")
            if self.entry_zone[0] > self.entry_zone[1]:
                raise ValueError("entry zone lower bound must not exceed upper bound")
        if self.invalidation is not None and (
            not isinstance(self.invalidation, Decimal) or not self.invalidation.is_finite()
            or self.invalidation <= 0
        ):
            raise ValueError("invalidation must be a finite positive Decimal price")
        if any(not isinstance(x, Decimal) or not x.is_finite() or x <= 0 for x in self.targets):
            raise ValueError("targets must be finite positive Decimal prices")
        if self.entry_zone is not None and self.direction == "long":
            if self.invalidation is not None and self.invalidation >= self.entry_zone[0]:
                raise ValueError("long invalidation must be below the entry zone")
            if any(target <= self.entry_zone[1] for target in self.targets):
                raise ValueError("long targets must be above the entry zone")
        if self.entry_zone is not None and self.direction == "short":
            if self.invalidation is not None and self.invalidation <= self.entry_zone[1]:
                raise ValueError("short invalidation must be above the entry zone")
            if any(target >= self.entry_zone[0] for target in self.targets):
                raise ValueError("short targets must be below the entry zone")
        if not self.horizon.strip():
            raise ValueError("horizon is required")
        expires = require_utc(self.expires_at, "expires_at")
        object.__setattr__(self, "expires_at", expires)
        if self.issued_at is not None:
            issued = require_utc(self.issued_at, "issued_at")
            if expires <= issued:
                raise ValueError("forecast expiry must be later than its issue time")
            object.__setattr__(self, "issued_at", issued)
