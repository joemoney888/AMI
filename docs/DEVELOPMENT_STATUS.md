# AMI development status

**Snapshot date:** 10 December 2026  
**Repository:** `joemoney888/AMI`  
**Branch:** `feature/offline-evidence-foundation`  
**Status:** Offline evidence/data-foundation package implemented; correction package applied; 15/15 offline tests passed in CI.

## Implemented in this branch

- Shared domain contracts for canonical AMI instrument IDs, timeframes, UTC timestamps, provenance and completed OHLCV bars.
- Append-only, SHA-256 hash-chained JSONL evidence ledger with duplicate/time guards, recursively immutable payloads and integrity verification.
- Causal EMA20/EMA50, Wilder ATR14/RSI14 and 20-observation efficiency ratio over completed bars.
- Per-instrument, venue-scoped fresh/stale/unknown/unavailable classification.
- Explicit measured/modelled/assumed/unknown cost evidence and timestamped spread quote type.
- Separate record kinds for original forecasts, reassessments, simulated outcomes, paper positions and execution observations.
- Strict cost evidence enum typing; event/knowability causality; timeframe and venue/interval feature isolation; chronological append-time verification; mapping-root payload validation; forecast price, directional-level and issue/expiry validation.
- Expanded deterministic offline tests for the corrected contracts and prefix-based feature invariance.

## Still not implemented

- Provider/data ingestion, session calendar and DST/holiday authority.
- Market-state/Goldilocks recognition, scanners, news/event intelligence, strategy registry/discovery/suitability/selection.
- Opportunity ranking, risk/account protection, sizing, trade lifecycle or paper operation.
- Broker connectivity, order handling, autonomous or live execution.

## Validation status

- Previous CI run `48460610219` on commit `7fb67fda28a698ffbf9e2d765690fcd5707bdb36`: 10 tests passed (Python 3.11; offline unit tests). This is historical validation of the earlier implementation, not validation of the correction package.
- GitHub Actions run [48555540611](https://github.com/joemoney888/AMI/actions/runs/48555540611) on code commit `40c5a4caa3b0b1421100a22e66712e503c715c55`: **15 tests passed** (Python 3.11; offline unit tests).
- No historical data, market data, providers or brokers were accessed.
- No backtests, experiments, strategy searches, scanner operations or trading actions were performed.
- No source code was copied from or committed to `bot-contest`.
- Passing software tests do not establish market validity, a trading edge, strategy approval or execution readiness.

## Known design limitations

- Ledger is tamper-evident, not tamper-proof; one writer per path is required. Multi-process locking, crash recovery and schema migration are not implemented.
- Decision value objects validate reference presence and reject self-reference, but do not yet resolve referenced records or verify parent-kind relationships across a ledger.
- Freshness is a timestamp-age primitive only. Venue sessions, holidays and DST must be supplied by a future separately specified calendar layer.
- Feature warm-up uses an SMA seed followed by recursive smoothing; this convention must be documented and versioned before any comparison with other implementations.
- Decimal arithmetic is used for deterministic inputs; no provider symbol mapping or contract mechanics are inferred.
- Forecast/outcome types are records only and cannot activate, simulate or execute trades.

## Review boundary

This branch is ready for independent source review after CI validation, not operational use. Keep it separate; do not merge to `main`, add provider connectivity, run research or introduce trading behaviour without the relevant separate approval.
