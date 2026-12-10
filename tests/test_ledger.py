import json
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path

from ami.ledger import EvidenceLedger, LedgerError, LedgerEvent


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger = EvidenceLedger(Path(self.tmp.name) / "events.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def event(self, event_id, minutes=0):
        at = self.now + timedelta(minutes=minutes)
        return LedgerEvent(event_id, "observation", at, at, {"value": event_id})

    def test_append_and_verify_chain(self):
        self.ledger.append(self.event("e1"), appended_at=self.now)
        self.ledger.append(self.event("e2", 1), appended_at=self.now + timedelta(minutes=1))
        self.assertEqual(self.ledger.verify()["records"], 2)

    def test_duplicate_future_and_backwards_time_rejected(self):
        self.ledger.append(self.event("e1"), appended_at=self.now)
        with self.assertRaises(LedgerError):
            self.ledger.append(self.event("e1"), appended_at=self.now)
        future = LedgerEvent("e2", "x", self.now, self.now + timedelta(days=1), {})
        with self.assertRaises(LedgerError):
            self.ledger.append(future, appended_at=self.now)
        with self.assertRaises(LedgerError):
            self.ledger.append(self.event("e3", -1), appended_at=self.now)
        with self.assertRaises(LedgerError):
            self.ledger.append(self.event("e3", 1), appended_at=self.now - timedelta(seconds=1))

    def test_verifier_detects_non_chronological_append_time(self):
        self.ledger.append(self.event("e1"), appended_at=self.now)
        self.ledger.append(self.event("e2", 1), appended_at=self.now + timedelta(minutes=1))
        records = [json.loads(line) for line in self.ledger.path.read_text().splitlines()]
        records[1]["appended_at"] = self.now.isoformat().replace("+00:00", "Z")
        # The altered record hash is also recomputed to isolate the chronology check.
        from ami.ledger import _digest
        body = {k: v for k, v in records[1].items() if k != "record_hash"}
        records[1]["record_hash"] = _digest(body)
        self.ledger.path.write_text("\n".join(json.dumps(r) for r in records) + "\n")
        with self.assertRaises(LedgerError):
            self.ledger.verify()

    def test_tampering_detected_and_corrupt_ledger_not_extended(self):
        self.ledger.append(self.event("e1"), appended_at=self.now)
        record = json.loads(self.ledger.path.read_text())
        record["payload"]["value"] = "changed"
        self.ledger.path.write_text(json.dumps(record) + "\n")
        with self.assertRaises(LedgerError):
            self.ledger.verify()
        with self.assertRaises(LedgerError):
            self.ledger.append(self.event("e2", 1), appended_at=self.now + timedelta(minutes=1))


if __name__ == "__main__":
    unittest.main()
