import unittest
from datetime import datetime, timezone, timedelta
from decimal import Decimal

from ami.domain import Bar, InstrumentId, Provenance, Timeframe
from ami.features import calculate_features


def make_bars(n, venue="TEST", offset=0, start_index=0, available_delay=0):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    result = []
    for i in range(n):
        index = start_index + i
        close = Decimal(100 + index + offset)
        end = start + timedelta(minutes=5*(index+1))
        result.append(Bar(InstrumentId("NAS100"), venue, Timeframe("5m"),
            start + timedelta(minutes=5*index), end,
            close-Decimal("0.5"), close+Decimal("1"), close-Decimal("1"),
            close, Decimal("10"), True, Provenance("fixture"),
            end + timedelta(seconds=available_delay)))
    return result


class FeatureTests(unittest.TestCase):
    def test_warmup_and_prefix_snapshot_is_future_invariant(self):
        bars = make_bars(60)
        cutoff = bars[39].end_at
        prefix = calculate_features(bars[:40])
        with_future = calculate_features(bars, as_of=cutoff)
        altered_future = make_bars(40) + make_bars(20, offset=500, start_index=40)
        altered_at_cutoff = calculate_features(altered_future, as_of=cutoff)
        self.assertEqual(prefix, with_future)
        self.assertEqual(prefix, altered_at_cutoff)
        self.assertIsNone(calculate_features(bars[:10]).ema20)
        self.assertIsNone(calculate_features(bars[:10]).atr14)
        self.assertIsNotNone(prefix.ema20)
        self.assertIsNone(prefix.ema50)
        self.assertIsNotNone(calculate_features(bars[:60]).ema50)
        self.assertEqual(calculate_features(bars[:60]).rsi14, Decimal(100))

    def test_historical_cutoff_requires_ami_availability(self):
        bars = make_bars(3, available_delay=600)
        cutoff = bars[1].end_at + timedelta(seconds=10)
        with self.assertRaisesRegex(ValueError, "no completed bars are knowable"):
            calculate_features(bars, as_of=cutoff)
        available_bars = make_bars(3)
        snapshot = calculate_features(available_bars, as_of=available_bars[1].end_at)
        self.assertEqual(snapshot.observations, 2)

    def test_incomplete_bar_rejected(self):
        bars = make_bars(3)
        bars[-1] = Bar(**{**bars[-1].__dict__, "complete": False})
        with self.assertRaises(ValueError):
            calculate_features(bars)

    def test_mixed_venues_and_overlapping_intervals_rejected(self):
        bars = make_bars(3)
        mixed = bars[:2] + make_bars(1, venue="OTHER")
        with self.assertRaises(ValueError):
            calculate_features(mixed)
        overlap = bars[:2] + [Bar(InstrumentId("NAS100"), "TEST", Timeframe("5m"),
            bars[1].start_at + timedelta(minutes=1), bars[1].end_at + timedelta(minutes=1),
            Decimal("102"), Decimal("104"), Decimal("101"), Decimal("103"),
            Decimal("10"), True, Provenance("fixture"))]
        with self.assertRaises(ValueError):
            calculate_features(overlap)


if __name__ == "__main__":
    unittest.main()
