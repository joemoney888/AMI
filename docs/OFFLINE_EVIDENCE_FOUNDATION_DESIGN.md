# Offline evidence and data-foundation package

**Status:** Implemented on an isolated feature branch; not validated as a trading capability.
**Roadmap:** Phase 0 foundations; supports Phase 1 market-data foundations and Phase 8 learning/evidence.
**Scope:** Offline domain contracts and deterministic local calculations only.

## Design decisions

1. Canonical instrument identity is an AMI-owned identifier, distinct from provider symbols and venue aliases. Venue/product metadata is explicit and is not inferred from a ticker.
2. All instants are timezone-aware UTC datetimes. Bars carry timeframe, source provenance and an explicit completed flag. Feature calculations reject incomplete bars and non-monotonic timestamps.
3. Every evidence/decision record has a schema version, stable event ID, event time and knowable-at time. Historical knowledge must not be backdated.
4. The JSONL ledger is append-only, hash-chained and refuses duplicate IDs, backwards event time and records knowable after the append clock. It is tamper-evident, not tamper-proof. A single writer per ledger path is required; multi-process locking/transactional recovery is not claimed.
5. Features are causal snapshots calculated only from completed bars supplied up to the snapshot time. Warm-up values remain null until sufficient observations exist.
6. Freshness is assessed per instrument and venue using an explicit as-of time and maximum age. Session calendars, holidays and DST are deliberately not inferred; callers must supply a correctly session-adjusted expected timestamp/age policy. Unknown and unavailable remain distinct.
7. Costs carry an explicit evidence class: measured, modelled, assumed or unknown. Unknown is never converted to zero. A measured spread requires timestamped bid/ask evidence.
8. Forecasts, reassessments, simulated outcomes, paper positions and execution observations use distinct record kinds. No execution adapter or order instruction exists.

## Modules

- `ami.domain`: identifiers, bars, provenance and common timestamps.
- `ami.ledger`: append-only event ledger and integrity verification.
- `ami.features`: causal EMA, Wilder ATR/RSI and efficiency ratio.
- `ami.quality`: per-instrument freshness classification.
- `ami.costs`: measured/modelled/assumed/unknown cost evidence.
- `ami.decisions`: immutable forecast, reassessment and outcome record types.

## Acceptance criteria

- Standard-library-only, deterministic and offline.
- Reject naive timestamps, incomplete bars, invalid OHLCV and out-of-order bars.
- Ledger detects changed content, broken links, duplicate IDs and invalid time ordering.
- Feature outputs are invariant to future-bar append/truncation at a given timestamp.
- Freshness distinguishes fresh, stale, unknown and unavailable per instrument.
- Cost evidence never treats unknown costs as zero and enforces measured quote timestamps.
- Decision records preserve original forecast separately from later reassessments and outcomes.
- Tests exercise these contracts; passing tests do not establish market validity, edge, operational suitability or trading authority.

## Explicit exclusions

No provider/broker connectivity, collection or refresh; no calendar integration; no scanner; no strategy search or Goldilocks recognition; no backtest, paper trading, risk-limit activation, sizing, order-capable code or execution. No historical market data is bundled or fetched.
