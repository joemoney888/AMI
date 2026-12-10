# AMI development status

**Snapshot date:** 10 December 2026  
**Repository:** `joemoney888/AMI`  
**Branch:** `feature/offline-evidence-foundation`  
**Status:** Offline evidence/data-foundation package with Stage A evidence-integrity corrections committed for CI validation. Not yet independently re-reviewed.

## Implemented in this branch

- Shared domain contracts for canonical AMI instrument IDs, timeframes, UTC timestamps, provenance and completed OHLCV bars.
- Append-only, SHA-256 hash-chained JSONL evidence ledger with duplicate guards, immutable payloads and integrity verification.
- Ledger append time comes from an injected UTC clock, not a caller-supplied timestamp; append chronology is monotonic while event-time ordering permits late-arriving records.
- Ledger verification validates record structure, types, schema version, timestamps, knowability, payload root and hash chain; a missing final newline blocks verification and further append.
- Bars distinguish market completion, AMI availability and provider retrieval timestamps; historical feature cutoffs exclude bars whose AMI availability is unknown or later than the cutoff.
- Strict boolean validation for completed-bar flags.
- Causal EMA20/EMA50, Wilder ATR14/RSI14 and 20-observation efficiency ratio over completed bars.
- Per-instrument, venue-scoped fresh/stale/unknown/unavailable classification.
- Explicit measured/modelled/assumed/unknown cost evidence and timestamped spread quote type.
- Separate record kinds for original forecasts, reassessments, simulated outcomes, paper positions and execution observations.

## Still not implemented

- Provider/data ingestion, session calendar and DST/holiday authority.
- Market-state/Goldilocks recognition, scanners, news/event intelligence, strategy registry/discovery/suitability/selection.
- Opportunity ranking, risk/account protection, sizing, trade lifecycle or paper operation.
- Broker connectivity, order handling, autonomous or live execution.

## Validation status

- Stage A corrections are committed on the feature branch; the associated GitHub Actions run must pass before these corrections are treated as validated.
- No historical data, market data, providers or brokers were accessed for this correction.
- No backtests, experiments, strategy searches, scanner operations or trading actions were performed.
- No source code was copied from or committed to `bot-contest`.
- Passing software tests do not establish market validity, a trading edge, strategy approval or execution readiness.

## Known design limitations

- Ledger is tamper-evident, not tamper-proof; one writer per path is required. Multi-process locking, crash recovery and schema migration are not implemented. Torn final records are detected and block append; automated recovery is not implemented.
- Decision value objects validate reference presence and reject self-reference, but do not yet resolve referenced records or verify parent-kind relationships across a ledger.
- Freshness is a timestamp-age primitive only. Venue sessions, holidays and DST must be supplied by a future separately specified calendar layer.
- Feature warm-up uses an SMA seed followed by recursive smoothing; this convention must be documented and versioned before any comparison with other implementations.
- Decimal arithmetic is used for deterministic inputs; no provider symbol mapping or contract mechanics are inferred.
- Forecast/outcome types are records only and cannot activate, simulate or execute trades.

## Review boundary

This branch remains isolated pending CI validation and a fresh independent source review. Do not merge to `main`, add provider connectivity, run research or introduce trading behaviour without the relevant separate approval.
