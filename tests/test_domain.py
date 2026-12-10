import unittest
from datetime import datetime, timezone, timedelta
from decimal import Decimal

from ami.domain import Bar, EventTimes, InstrumentId, Provenance, Timeframe, freeze_json_mapping


class DomainTests(unittest.TestCase):
    def make_bar(self, complete=True):
        t = datetime(2026, 1, 1, tzinfo=timezone.utc)
        return Bar(InstrumentId("NAS100"), "TEST", Timeframe("5m"), t,
                   t + timedelta(minutes=5), Decimal("10"), Decimal("12"),
                   Decimal("9"), Decimal("11"), Decimal("100"), complete,
                   Provenance("fixture"))

    def test_bar_requires_utc_and_valid_ohlc(self):
        bar = self.make_bar()
        self.assertEqual(bar.close, Decimal("11"))
        with self.assertRaises(ValueError):
            InstrumentId("nas100")
        with self.assertRaises(ValueError):
            Timeframe("0m")
        with self.assertRaises(ValueError):
            Bar(InstrumentId("NAS100"), "TEST", Timeframe("5m"), bar.start_at,
                bar.end_at + timedelta(minutes=5), Decimal("10"), Decimal("12"),
                Decimal("9"), Decimal("11"), Decimal("100"), True, Provenance("fixture"))

    def test_complete_requires_actual_bool(self):
        for invalid in ("true", 1, 0, None):
            with self.subTest(value=invalid), self.assertRaises(TypeError):
                self.make_bar(invalid)

    def test_available_at_is_distinct_and_not_before_completion(self):
        bar = self.make_bar()
        with self.assertRaises(ValueError):
            Bar(**{**bar.__dict__, "available_at": bar.end_at - timedelta(seconds=1)})
        available = bar.end_at + timedelta(seconds=2)
        self.assertEqual(Bar(**{**bar.__dict__, "available_at": available}).available_at, available)

    def test_event_times_cannot_claim_knowledge_before_event(self):
        t = datetime(2026, 1, 1, tzinfo=timezone.utc)
        with self.assertRaises(ValueError):
            EventTimes(t, t - timedelta(seconds=1))

    def test_payload_root_must_be_mapping(self):
        with self.assertRaises(TypeError):
            freeze_json_mapping([1, 2, 3])


if __name__ == "__main__":
    unittest.main()
