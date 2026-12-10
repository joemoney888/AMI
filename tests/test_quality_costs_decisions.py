import unittest
from datetime import datetime, timezone, timedelta
from decimal import Decimal

from ami.costs import CostComponent, EvidenceClass, SpreadQuote
from ami.decisions import DecisionKind, DecisionRecord, ForecastPlan
from ami.domain import EventTimes, InstrumentId, Timeframe
from ami.quality import FreshnessState, classify_freshness


class QualityCostDecisionTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 1, 1, tzinfo=timezone.utc)

    def test_freshness_four_states(self):
        iid = InstrumentId("EURUSD")
        args = (iid, "TEST")
        self.assertEqual(classify_freshness(*args, self.now, self.now, timedelta(minutes=5)).state,
                         FreshnessState.FRESH)
        self.assertEqual(classify_freshness(*args, self.now-timedelta(minutes=10), self.now,
                                             timedelta(minutes=5)).state, FreshnessState.STALE)
        self.assertEqual(classify_freshness(*args, None, self.now, timedelta(minutes=5)).state,
                         FreshnessState.UNKNOWN)
        self.assertEqual(classify_freshness(*args, None, self.now, timedelta(minutes=5),
                                             unavailable_reason="venue closed/data unavailable").state,
                         FreshnessState.UNAVAILABLE)

    def test_unknown_cost_type_and_value_are_strict(self):
        with self.assertRaises(ValueError):
            CostComponent("spread", EvidenceClass.UNKNOWN, Decimal(0), "points")
        unknown = CostComponent("commission", EvidenceClass.UNKNOWN, None, "GBP")
        self.assertIsNone(unknown.value)
        with self.assertRaises(TypeError):
            CostComponent("commission", "unknown", Decimal(0), "GBP")
        with self.assertRaises(ValueError):
            CostComponent("spread", EvidenceClass.MEASURED, 0.1, "points",
                          source="fixture", observed_at=self.now, knowable_at=self.now)
        quote = SpreadQuote(Decimal("1.1"), Decimal("1.2"), self.now, self.now, "fixture")
        self.assertEqual(quote.spread, Decimal("0.1"))
        with self.assertRaises(ValueError):
            CostComponent("spread", EvidenceClass.MEASURED, Decimal("0.1"), "points")

    def test_decision_payload_is_deeply_immutable(self):
        payload = {"forecast": {"levels": [100, 105]}}
        record = DecisionRecord("f1", DecisionKind.ORIGINAL_FORECAST, InstrumentId("NAS100"),
            Timeframe("5m"), EventTimes(self.now, self.now), None, "watch", "fixture", payload)
        payload["forecast"]["levels"].append(110)
        self.assertEqual(record.payload["forecast"]["levels"], (100, 105))
        with self.assertRaises(TypeError):
            record.payload["forecast"]["new"] = "value"

    def test_subsequent_decision_must_reference_distinct_parent(self):
        with self.assertRaises(ValueError):
            DecisionRecord("r1", DecisionKind.REASSESSMENT, InstrumentId("NAS100"),
                Timeframe("5m"), EventTimes(self.now, self.now), None, "warning", "test", {})
        with self.assertRaises(ValueError):
            DecisionRecord("r1", DecisionKind.REASSESSMENT, InstrumentId("NAS100"),
                Timeframe("5m"), EventTimes(self.now, self.now), "r1", "warning", "test", {})

    def test_forecast_prices_are_validated(self):
        with self.assertRaises(ValueError):
            ForecastPlan("long", (Decimal("0"), Decimal("10")), None, (), "intraday", self.now)
        with self.assertRaises(ValueError):
            ForecastPlan("short", None, Decimal("10"), (Decimal("-1"),), "intraday", self.now)
        with self.assertRaises(ValueError):
            ForecastPlan("long", (Decimal("100"), Decimal("101")), Decimal("99"),
                         (Decimal("102"),), "intraday", self.now,
                         issued_at=self.now)
        with self.assertRaises(ValueError):
            ForecastPlan("long", (Decimal("100"), Decimal("101")), Decimal("99"),
                         (Decimal("100.5"),), "intraday", self.now + timedelta(hours=1),
                         issued_at=self.now)
        valid = ForecastPlan("long", (Decimal("100"), Decimal("101")), Decimal("99"),
                             (Decimal("102"),), "intraday", self.now + timedelta(hours=1),
                             issued_at=self.now)
        self.assertEqual(valid.issued_at, self.now)


if __name__ == "__main__":
    unittest.main()
