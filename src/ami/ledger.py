"""Append-only, hash-chained local evidence ledger (single-writer contract)."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from .domain import SCHEMA_VERSION, freeze_json_mapping, require_utc

GENESIS = "0" * 64


def _json_ready(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _json_ready(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_json_ready(item) for item in value]
    return value


def canonical_json(value: Any) -> str:
    return json.dumps(_json_ready(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _digest(payload: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def _dt(value: datetime) -> str:
    return require_utc(value, "timestamp").isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class LedgerEvent:
    event_id: str
    kind: str
    event_at: datetime
    knowable_at: datetime
    payload: Mapping[str, Any]
    schema_version: int = SCHEMA_VERSION

    def __post_init__(self) -> None:
        if not self.event_id.strip() or not self.kind.strip():
            raise ValueError("event_id and kind are required")
        event = require_utc(self.event_at, "event_at")
        knowable = require_utc(self.knowable_at, "knowable_at")
        if knowable < event:
            raise ValueError("knowable_at cannot precede event_at")
        object.__setattr__(self, "event_at", event)
        object.__setattr__(self, "knowable_at", knowable)
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError("unsupported schema version")
        object.__setattr__(self, "payload", freeze_json_mapping(self.payload))


class LedgerError(ValueError):
    pass


class EvidenceLedger:
    """JSONL ledger. Use one writer per path; each append is fsynced."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _records(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        records = []
        with self.path.open("r", encoding="utf-8") as handle:
            for number, line in enumerate(handle, 1):
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise LedgerError(f"invalid JSON at line {number}") from exc
                if not isinstance(record, dict):
                    raise LedgerError(f"record at line {number} is not an object")
                records.append(record)
        return records

    def append(self, event: LedgerEvent, *, appended_at: datetime | None = None) -> str:
        now = require_utc(appended_at or datetime.now(timezone.utc), "appended_at")
        if event.knowable_at > now:
            raise LedgerError("future-knowable event refused")
        integrity = self.verify()
        existing = self._records()
        ids = {r.get("event_id") for r in existing}
        if event.event_id in ids:
            raise LedgerError("duplicate event_id")
        if existing:
            last = existing[-1]
            last_event = datetime.fromisoformat(last["event_at"].replace("Z", "+00:00"))
            last_appended = datetime.fromisoformat(last["appended_at"].replace("Z", "+00:00"))
            if event.event_at < last_event:
                raise LedgerError("event time moved backwards")
            if now < last_appended:
                raise LedgerError("append timestamp moved backwards")
            previous = integrity["head_hash"]
        else:
            previous = GENESIS
        body = {
            "schema_version": event.schema_version,
            "event_id": event.event_id,
            "kind": event.kind,
            "event_at": _dt(event.event_at),
            "knowable_at": _dt(event.knowable_at),
            "appended_at": _dt(now),
            "payload": _json_ready(event.payload),
            "previous_hash": previous,
        }
        record = dict(body, record_hash=_digest(body))
        encoded = canonical_json(record) + "\n"
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        return record["record_hash"]

    def verify(self) -> dict[str, Any]:
        records = self._records()
        previous = GENESIS
        ids: set[str] = set()
        last_event: datetime | None = None
        last_appended: datetime | None = None
        for index, record in enumerate(records, 1):
            required = {"schema_version", "event_id", "kind", "event_at", "knowable_at",
                        "appended_at", "payload", "previous_hash", "record_hash"}
            if set(record) != required:
                raise LedgerError(f"unexpected record shape at line {index}")
            if record["schema_version"] != SCHEMA_VERSION:
                raise LedgerError(f"unsupported schema at line {index}")
            if not isinstance(record["event_id"], str) or not record["event_id"]:
                raise LedgerError(f"invalid event ID at line {index}")
            if record["event_id"] in ids:
                raise LedgerError(f"duplicate event_id at line {index}")
            ids.add(record["event_id"])
            if record["previous_hash"] != previous:
                raise LedgerError(f"broken hash link at line {index}")
            body = {k: v for k, v in record.items() if k != "record_hash"}
            if _digest(body) != record["record_hash"]:
                raise LedgerError(f"content hash mismatch at line {index}")
            try:
                event_at = datetime.fromisoformat(record["event_at"].replace("Z", "+00:00"))
                knowable_at = datetime.fromisoformat(record["knowable_at"].replace("Z", "+00:00"))
                appended_at = datetime.fromisoformat(record["appended_at"].replace("Z", "+00:00"))
                for name, value in (("event_at", event_at), ("knowable_at", knowable_at),
                                    ("appended_at", appended_at)):
                    require_utc(value, name)
            except (TypeError, ValueError) as exc:
                raise LedgerError(f"invalid timestamp at line {index}") from exc
            if knowable_at < event_at or knowable_at > appended_at:
                raise LedgerError(f"invalid event timing at line {index}")
            if last_event is not None and event_at < last_event:
                raise LedgerError(f"backwards event time at line {index}")
            if last_appended is not None and appended_at < last_appended:
                raise LedgerError(f"backwards append time at line {index}")
            last_event, last_appended = event_at, appended_at
            previous = record["record_hash"]
        return {"valid": True, "records": len(records), "head_hash": previous}
