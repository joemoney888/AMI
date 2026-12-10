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
        if self.kind is DecisionKind.ORIGINAL_FORECAST and self.reference_id is not None:
            raise ValueError("original forecast cannot reference a later record")
        if self.kind is not DecisionKind.ORIGINAL_FORECAST and not self.reference_id:
            raise ValueError("subsequent records must reference the original forecast or parent record")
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

    def __post_init__(self) -> None:
        if self.direction not in {"long", "short", "neutral", "watch"}:
            raise ValueError("direction must be long, short, neutral or watch")
        if self.entry_zone and self.entry_zone[0] > self.entry_zone[1]:
            raise ValueError("entry zone lower bound must not exceed upper bound")
        if not self.horizon.strip():
            raise ValueError("horizon is required")
        require_utc(self.expires_at, "expires_at")
