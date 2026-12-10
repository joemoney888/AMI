"""Append-only, hash-chained local evidence ledger (single-writer contract)."""
from __future__ import annotations

from collections.abc import Callable, Mapping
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
    return json.dumps(_json_ready(value), sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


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
        if not isinstance(self.event_id, str) or not self.event_id.strip():
            raise ValueError("event_id is required")
        if not isinstance(self.kind, str) or not self.kind.strip():
            raise ValueError("kind is required")
        event = require_utc(self.event_at, "event_at")
        knowable = require_utc(self.knowable_at, "knowable_at")
        if knowable < event:
            raise ValueError("knowable_at cannot precede event_at")
        object.__setattr__(self, "event_at", event)
        object.__setattr__(self, "knowable_at", knowable)
        if type(self.schema_version) is not int or self.schema_version != SCHEMA_VERSION:
            raise ValueError("unsupported schema version")
        object.__setattr__(self, "payload", freeze_json_mapping(self.payload))


class LedgerError(ValueError):
    pass


class EvidenceLedger:
    """JSONL ledger. Use one writer per path; each append is fsynced."""

    def __init__(self, path: str | Path, *, clock: Callable[[], datetime] | None = None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def _records(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        raw = self.path.read_bytes()
        if raw and not raw.endswith(b"\n"):
            raise LedgerError("incomplete final ledger record (missing newline); quarantine/recovery required")
        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise LedgerError("ledger is not valid UTF-8") from exc
        records = []
        for number, line in enumerate(content.splitlines(), 1):
            try:
                record = json.loads(line, parse_constant=lambda value: (_ for _ in ()).throw(
                    ValueError(f"invalid JSON constant {value}")))
            except (json.JSONDecodeError, ValueError) as exc:
                raise LedgerError(f"invalid JSON at line {number}") from exc
            if not isinstance(record, dict):
                raise LedgerError(f"record at line {number} is not an object")
            records.append(record)
        return records

    def append(self, event: LedgerEvent) -> str:
        if not isinstance(event, LedgerEvent):
            raise TypeError("event must be a LedgerEvent")
        try:
            now = require_utc(self._clock(), "ledger clock")
        except (TypeError, ValueError) as exc:
            raise LedgerError("ledger clock must return a timezone-aware UTC datetime") from exc
        if event.knowable_at > now:
            raise LedgerError("future-knowable event refused")
        integrity = self.verify()
        existing = self._records()
        ids = {r["event_id"] for r in existing}
        if event.event_id in ids:
            raise LedgerError("duplicate event_id")
        if existing:
            last_appended = datetime.fromisoformat(existing[-1]["appended_at"].replace("Z", "+00:00"))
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
        with self.path.open("ab") as handle:
            handle.write(encoded.encode("utf-8"))
            handle.flush()
            os.fsync(handle.fileno())
        return record["record_hash"]

    def verify(self) -> dict[str, Any]:
        records = self._records()
        previous = GENESIS
        ids: set[str] = set()
        last_appended: datetime | None = None
        required = {"schema_version", "event_id", "kind", "event_at", "knowable_at",
                    "appended_at", "payload", "previous_hash", "record_hash"}
        for index, record in enumerate(records, 1):
            try:
                if set(record) != required:
                    raise ValueError("unexpected record shape")
                if type(record["schema_version"]) is not int or record["schema_version"] != SCHEMA_VERSION:
                    raise ValueError("unsupported schema version")
                if not isinstance(record["event_id"], str) or not record["event_id"].strip():
                    raise ValueError("invalid event ID")
                if not isinstance(record["kind"], str) or not record["kind"].strip():
                    raise ValueError("invalid event kind")
                if record["event_id"] in ids:
                    raise ValueError("duplicate event ID")
                if not isinstance(record["payload"], dict):
                    raise ValueError("payload root is not an object")
                if not isinstance(record["previous_hash"], str) or record["previous_hash"] != previous:
                    raise ValueError("broken hash link")
                if not isinstance(record["record_hash"], str):
                    raise ValueError("record hash is not a string")
                for name in ("event_at", "knowable_at", "appended_at"):
                    if not isinstance(record[name], str):
                        raise ValueError(f"{name} is not a string")
                event_at = require_utc(datetime.fromisoformat(record["event_at"].replace("Z", "+00:00")), "event_at")
                knowable_at = require_utc(datetime.fromisoformat(record["knowable_at"].replace("Z", "+00:00")), "knowable_at")
                appended_at = require_utc(datetime.fromisoformat(record["appended_at"].replace("Z", "+00:00")), "appended_at")
                if knowable_at < event_at or knowable_at > appended_at:
                    raise ValueError("invalid event timing")
                if last_appended is not None and appended_at < last_appended:
                    raise ValueError("append timestamp moved backwards")
                body = {key: value for key, value in record.items() if key != "record_hash"}
                if _digest(body) != record["record_hash"]:
                    raise ValueError("content hash mismatch")
            except (KeyError, TypeError, ValueError, AttributeError) as exc:
                raise LedgerError(f"invalid ledger record at line {index}: {exc}") from exc
            ids.add(record["event_id"])
            previous = record["record_hash"]
            last_appended = appended_at
        return {"valid": True, "records": len(records), "head_hash": previous}
