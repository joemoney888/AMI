import unittest
from datetime import datetime, timezone, timedelta
from decimal import Decimal

from ami.domain import Bar, InstrumentId, Provenance, Timeframe
from ami.features import calculate_features


def make_bars(n):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    result = []
    for i in range(n):
        close = Decimal(100 + i)
        result.append(Bar(InstrumentId("NAS100"), "TEST", Timeframe("5m"),
            start + timedelta(minutes=5*i), start + timedelta(minutes=5*(i+1)),
            close-Decimal("0.5"), close+Decimal("1"), close-Decimal("1"),
            close, Decimal("10"), True, Provenance("fixture")))
    return result


class FeatureTests(unittest.TestCase):
    def test_warmup_and_prefix_snapshot(self):
        bars = make_bars(60)
        prefix_snapshot = calculate_features(bars[:40])
        self.assertIsNone(calculate_features(bars[:10]).ema20)
        self.assertIsNone(calculate_features(bars[:10]).atr14)
        self.assertIsNotNone(prefix_snapshot.ema20)
        self.assertIsNone(prefix_snapshot.ema50)
        self.assertIsNotNone(calculate_features(bars[:60]).ema50)
        self.assertEqual(calculate_features(bars[:60]).rsi14, Decimal(100))
        # Future bars are not accepted as an argument to the prefix calculation.
        self.assertEqual(prefix_snapshot.as_of, bars[39].end_at)

    def test_incomplete_bar_rejected(self):
        bars = make_bars(3)
        bars[-1] = Bar(**{**bars[-1].__dict__, "complete": False})
        with self.assertRaises(ValueError):
            calculate_features(bars)


if __name__ == "__main__":
    unittest.main()
