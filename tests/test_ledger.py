import json
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path

from ami.ledger import EvidenceLedger, LedgerError, LedgerEvent, _digest


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.clock_value = self.now
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger = EvidenceLedger(Path(self.tmp.name) / "events.jsonl",
                                     clock=lambda: self.clock_value)

    def tearDown(self):
        self.tmp.cleanup()

    def event(self, event_id, minutes=0, knowable_minutes=None):
        at = self.now + timedelta(minutes=minutes)
        knowable = at if knowable_minutes is None else self.now + timedelta(minutes=knowable_minutes)
        return LedgerEvent(event_id, "observation", at, knowable, {"value": event_id})

    def test_append_and_verify_chain(self):
        self.ledger.append(self.event("e1"))
        self.clock_value += timedelta(minutes=1)
        self.ledger.append(self.event("e2", 1))
        self.assertEqual(self.ledger.verify()["records"], 2)

    def test_duplicate_and_future_knowability_rejected(self):
        self.ledger.append(self.event("e1"))
        with self.assertRaises(LedgerError):
            self.ledger.append(self.event("e1"))
        future = LedgerEvent("e2", "x", self.now, self.now + timedelta(days=1), {})
        with self.assertRaises(LedgerError):
            self.ledger.append(future)

    def test_late_arriving_event_is_allowed_but_append_clock_is_monotonic(self):
        self.ledger.append(self.event("e1", -10))
        self.clock_value += timedelta(minutes=1)
        late = LedgerEvent("e2", "observation", self.now - timedelta(minutes=15),
                           self.clock_value, {"value": "late-arriving"})
        self.ledger.append(late)
        self.assertEqual(self.ledger.verify()["records"], 2)
        self.clock_value -= timedelta(seconds=1)
        with self.assertRaisesRegex(LedgerError, "append timestamp moved backwards"):
            self.ledger.append(self.event("e3"))

    def test_verifier_detects_non_chronological_append_time(self):
        self.ledger.append(self.event("e1"))
        self.clock_value += timedelta(minutes=1)
        self.ledger.append(self.event("e2"))
        records = [json.loads(line) for line in self.ledger.path.read_text().splitlines()]
        records[0]["appended_at"] = (self.now + timedelta(minutes=2)).isoformat().replace("+00:00", "Z")
        records[0]["record_hash"] = _digest({k: v for k, v in records[0].items() if k != "record_hash"})
        records[1]["previous_hash"] = records[0]["record_hash"]
        records[1]["record_hash"] = _digest({k: v for k, v in records[1].items() if k != "record_hash"})
        self.ledger.path.write_text("\n".join(json.dumps(r) for r in records) + "\n")
        with self.assertRaisesRegex(LedgerError, "append timestamp moved backwards"):
            self.ledger.verify()

    def test_torn_final_line_is_rejected_and_not_extended(self):
        self.ledger.append(self.event("e1"))
        self.ledger.path.write_bytes(self.ledger.path.read_bytes().rstrip(b"\n"))
        with self.assertRaisesRegex(LedgerError, "incomplete final ledger record"):
            self.ledger.verify()
        with self.assertRaisesRegex(LedgerError, "incomplete final ledger record"):
            self.ledger.append(self.event("e2"))

    def test_verifier_rejects_bool_schema(self):
        self.ledger.append(self.event("e1"))
        record = json.loads(self.ledger.path.read_text())
        record["schema_version"] = True
        body = {k: v for k, v in record.items() if k != "record_hash"}
        record["record_hash"] = _digest(body)
        self.ledger.path.write_text(json.dumps(record) + "\n")
        with self.assertRaisesRegex(LedgerError, "unsupported schema version"):
            self.ledger.verify()

    def test_tampering_detected_and_corrupt_ledger_not_extended(self):
        self.ledger.append(self.event("e1"))
        record = json.loads(self.ledger.path.read_text())
        record["payload"]["value"] = "changed"
        self.ledger.path.write_text(json.dumps(record) + "\n")
        with self.assertRaises(LedgerError):
            self.ledger.verify()
        with self.assertRaises(LedgerError):
            self.ledger.append(self.event("e2"))


if __name__ == "__main__":
    unittest.main()
