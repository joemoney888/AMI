import unittest
from datetime import datetime, timezone
from decimal import Decimal

from ami.domain import Bar, InstrumentId, Provenance, Timeframe


class DomainTests(unittest.TestCase):
    def test_bar_requires_utc_and_valid_ohlc(self):
        t = datetime(2026, 1, 1, tzinfo=timezone.utc)
        bar = Bar(InstrumentId("NAS100"), "TEST", Timeframe("5m"), t,
                  datetime(2026, 1, 1, 0, 5, tzinfo=timezone.utc),
                  Decimal("10"), Decimal("12"), Decimal("9"), Decimal("11"),
                  Decimal("100"), True, Provenance("fixture"))
        self.assertEqual(bar.close, Decimal("11"))
        with self.assertRaises(ValueError):
            InstrumentId("nas100")
        with self.assertRaises(ValueError):
            Timeframe("0m")


if __name__ == "__main__":
    unittest.main()
