# Offline evidence and data-foundation package

**Status:** Implemented on an isolated feature branch; not validated as a trading capability.
**Roadmap:** Phase 0 foundations; supports Phase 1 market-data foundations and Phase 8 learning/evidence.
**Scope:** Offline domain contracts and deterministic local calculations only.

## Design decisions

1. Canonical instrument identity is an AMI-owned identifier, distinct from provider symbols and venue aliases. Venue/product metadata is explicit and is not inferred from a ticker.
2. All instants are timezone-aware UTC datetimes. Bars carry timeframe, source provenance and an explicit completed flag. A bar's duration must match its declared timeframe; feature calculations reject incomplete, mixed-venue, overlapping or out-of-order bars. Gaps remain permitted because sessions can close.
3. Every evidence/decision record has a schema version, stable event ID, event time and knowable-at time. Knowability cannot precede the event. Historical knowledge must not be backdated.
4. The JSONL ledger is append-only, hash-chained and refuses duplicate IDs, backwards event time, backwards append time and records knowable after the append clock. Verification checks those chronology constraints. It is tamper-evident, not tamper-proof. A single writer per ledger path is required; multi-process locking/transactional recovery is not claimed.
5. Features are causal snapshots calculated only from completed bars supplied up to the snapshot time. Warm-up values remain null until sufficient observations exist. Venue is part of the snapshot identity.
6. Freshness is assessed per instrument and venue using an explicit as-of time and maximum age. Session calendars, holidays and DST are deliberately not inferred; callers must supply a correctly session-adjusted expected timestamp/age policy. Unknown and unavailable remain distinct.
7. Costs carry an explicit enum evidence class: measured, modelled, assumed or unknown. String lookalikes are rejected rather than silently interpreted. Unknown is never converted to zero. A measured spread requires timestamped bid/ask evidence.
8. Forecasts, reassessments, simulated outcomes, paper positions and execution observations use distinct record kinds. Follow-on records must reference a distinct parent ID; cross-record existence and kind consistency require a future ledger-level relationship validator and are not claimed by this value object. Forecast prices must be finite positive Decimal values; directional targets and invalidation are checked against the entry zone, and expiry is checked against issue time when supplied. No execution adapter or order instruction exists.
9. JSON payload roots must be mappings and are copied into recursively immutable containers.

## Modules

- `ami.domain`: identifiers, bars, provenance and common timestamps.
- `ami.ledger`: append-only event ledger and integrity verification.
- `ami.features`: causal EMA, Wilder ATR/RSI and efficiency ratio.
- `ami.quality`: per-instrument freshness classification.
- `ami.costs`: measured/modelled/assumed/unknown cost evidence.
- `ami.decisions`: immutable forecast, reassessment and outcome record types.

## Acceptance criteria

- Standard-library-only, deterministic and offline.
- Reject naive timestamps, incomplete bars, invalid OHLCV, timeframe-duration mismatches and overlapping/out-of-order bars.
- Ledger detects changed content, broken links, duplicate IDs, invalid event timing and non-chronological append timestamps.
- Feature outputs for a given supplied prefix are unaffected by data outside that prefix; venue mixing is rejected.
- Freshness distinguishes fresh, stale, unknown and unavailable per instrument.
- Cost evidence rejects untyped evidence classes and never treats unknown costs as zero.
- Decision records preserve original forecast separately from later reassessments and outcomes; price values are validated.
- Tests exercise these contracts; passing tests do not establish market validity, edge, operational suitability or trading authority.

## Explicit exclusions

No provider/broker connectivity, collection or refresh; no calendar integration; no scanner; no strategy search or Goldilocks recognition; no backtest, paper trading, risk-limit activation, sizing, order-capable code or execution. No historical market data is bundled or fetched.
