"""Explicit cost evidence; unknown values are never represented as zero."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum

from .domain import require_utc


class EvidenceClass(str, Enum):
    MEASURED = "measured"
    MODELLED = "modelled"
    ASSUMED = "assumed"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class CostComponent:
    name: str
    evidence: EvidenceClass
    value: Decimal | None
    currency_or_unit: str
    source: str | None = None
    observed_at: datetime | None = None
    knowable_at: datetime | None = None
    method: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.evidence, EvidenceClass):
            raise TypeError("evidence must be an EvidenceClass enum member")
        if not self.name.strip() or not self.currency_or_unit.strip():
            raise ValueError("cost name and unit are required")
        if self.evidence is EvidenceClass.UNKNOWN:
            if self.value is not None:
                raise ValueError("unknown cost must have value=None, not zero")
        elif (not isinstance(self.value, Decimal) or not self.value.is_finite()
              or self.value < 0):
            raise ValueError("known cost evidence requires a finite non-negative Decimal value")
        if self.evidence is EvidenceClass.MEASURED:
            if not self.source or self.observed_at is None or self.knowable_at is None:
                raise ValueError("measured cost requires source and observed/knowable timestamps")
        if self.evidence in {EvidenceClass.MODELLED, EvidenceClass.ASSUMED} and not self.method:
            raise ValueError("modelled/assumed cost requires its calculation or assumption method")
        if self.observed_at is not None:
            object.__setattr__(self, "observed_at", require_utc(self.observed_at, "observed_at"))
        if self.knowable_at is not None:
            object.__setattr__(self, "knowable_at", require_utc(self.knowable_at, "knowable_at"))
        if self.observed_at and self.knowable_at and self.knowable_at < self.observed_at:
            raise ValueError("knowable_at cannot precede observed_at")


@dataclass(frozen=True)
class SpreadQuote:
    bid: Decimal
    ask: Decimal
    observed_at: datetime
    knowable_at: datetime
    source: str

    def __post_init__(self) -> None:
        if (not isinstance(self.bid, Decimal) or not isinstance(self.ask, Decimal)
                or not self.bid.is_finite() or not self.ask.is_finite()
                or self.bid <= 0 or self.ask < self.bid):
            raise ValueError("quote requires positive finite Decimal bid and ask >= bid")
        object.__setattr__(self, "observed_at", require_utc(self.observed_at, "observed_at"))
        object.__setattr__(self, "knowable_at", require_utc(self.knowable_at, "knowable_at"))
        if self.knowable_at < self.observed_at or not self.source.strip():
            raise ValueError("quote provenance/timing is invalid")

    @property
    def spread(self) -> Decimal:
        return self.ask - self.bid
