"""Causal descriptive features over completed bars; not strategy signals."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Sequence

from .domain import Bar, require_utc


@dataclass(frozen=True)
class FeatureSnapshot:
    instrument_id: str
    venue: str
    timeframe: str
    as_of: datetime
    observations: int
    ema20: Decimal | None
    ema50: Decimal | None
    atr14: Decimal | None
    rsi14: Decimal | None
    efficiency_ratio20: Decimal | None


def _ema(values: Sequence[Decimal], period: int) -> Decimal | None:
    if len(values) < period:
        return None
    current = sum(values[:period], Decimal(0)) / Decimal(period)
    alpha = Decimal(2) / Decimal(period + 1)
    for value in values[period:]:
        current = alpha * value + (Decimal(1) - alpha) * current
    return current


def _wilder(values: Sequence[Decimal], period: int) -> Decimal | None:
    if len(values) < period:
        return None
    current = sum(values[:period], Decimal(0)) / Decimal(period)
    for value in values[period:]:
        current = (current * Decimal(period - 1) + value) / Decimal(period)
    return current


def calculate_features(bars: Sequence[Bar], *, as_of: datetime | None = None) -> FeatureSnapshot:
    """Calculate from completed bars; historical cut-offs require known AMI availability."""
    if as_of is not None:
        cutoff = require_utc(as_of, "as_of")
        bars = [bar for bar in bars if bar.end_at <= cutoff
                and bar.available_at is not None and bar.available_at <= cutoff]
    if not bars:
        raise ValueError("no completed bars are knowable at the requested as_of")
    first = bars[0]
    previous_end = None
    for bar in bars:
        if not bar.complete:
            raise ValueError("incomplete bars cannot enter feature calculations")
        if (bar.instrument != first.instrument or bar.timeframe != first.timeframe
                or bar.venue != first.venue):
            raise ValueError("feature input must contain one instrument, venue and timeframe")
        if previous_end is not None and bar.start_at < previous_end:
            raise ValueError("bar intervals must not overlap or move backwards")
        if previous_end is not None and bar.end_at <= previous_end:
            raise ValueError("bars must be strictly increasing")
        previous_end = bar.end_at

    closes = [b.close for b in bars]
    true_ranges: list[Decimal] = []
    gains: list[Decimal] = []
    losses: list[Decimal] = []
    for i, bar in enumerate(bars):
        if i:
            prev = closes[i - 1]
            true_ranges.append(max(bar.high - bar.low, abs(bar.high - prev), abs(bar.low - prev)))
            change = bar.close - prev
            gains.append(max(change, Decimal(0)))
            losses.append(max(-change, Decimal(0)))

    rsi = None
    avg_gain = _wilder(gains, 14)
    avg_loss = _wilder(losses, 14)
    if avg_gain is not None and avg_loss is not None:
        if avg_gain == 0 and avg_loss == 0:
            rsi = Decimal(50)
        elif avg_loss == 0:
            rsi = Decimal(100)
        else:
            rs = avg_gain / avg_loss
            rsi = Decimal(100) - Decimal(100) / (Decimal(1) + rs)

    er = None
    if len(closes) >= 21:
        net = abs(closes[-1] - closes[-21])
        path = sum((abs(closes[i] - closes[i - 1])
                    for i in range(len(closes) - 20, len(closes))), Decimal(0))
        er = Decimal(0) if path == 0 else net / path

    return FeatureSnapshot(
        instrument_id=first.instrument.value,
        venue=first.venue,
        timeframe=first.timeframe.value,
        as_of=bars[-1].end_at,
        observations=len(bars),
        ema20=_ema(closes, 20),
        ema50=_ema(closes, 50),
        atr14=_wilder(true_ranges, 14),
        rsi14=rsi,
        efficiency_ratio20=er,
    )
