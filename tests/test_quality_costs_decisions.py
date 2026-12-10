import unittest
from datetime import datetime, timezone, timedelta
from decimal import Decimal

from ami.costs import CostComponent, EvidenceClass, SpreadQuote
from ami.decisions import DecisionKind, DecisionRecord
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

    def test_unknown_cost_is_not_zero_and_measured_quote_is_timestamped(self):
        with self.assertRaises(ValueError):
            CostComponent("spread", EvidenceClass.UNKNOWN, Decimal(0), "points")
        unknown = CostComponent("commission", EvidenceClass.UNKNOWN, None, "GBP")
        self.assertIsNone(unknown.value)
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

    def test_subsequent_decision_must_reference_parent(self):
        with self.assertRaises(ValueError):
            DecisionRecord("r1", DecisionKind.REASSESSMENT, InstrumentId("NAS100"),
                Timeframe("5m"), EventTimes(self.now, self.now), None, "warning",
                "test", {})


if __name__ == "__main__":
    unittest.main()
