# AMI development status

**Snapshot date:** 10 December 2026  
**Repository:** `joemoney888/AMI`  
**Branch:** `feature/offline-evidence-foundation`  
**Status:** Offline evidence/data-foundation package implemented; validation pending.

## Implemented in this branch

- Shared domain contracts for canonical AMI instrument IDs, timeframes, UTC timestamps, provenance and completed OHLCV bars.
- Append-only, SHA-256 hash-chained JSONL evidence ledger with duplicate/time guards and integrity verification.
- Causal EMA20/EMA50, Wilder ATR14/RSI14 and 20-observation efficiency ratio over completed bars.
- Per-instrument, venue-scoped fresh/stale/unknown/unavailable classification.
- Explicit measured/modelled/assumed/unknown cost evidence and timestamped spread quote type.
- Separate immutable record kinds for original forecasts, reassessments, simulated outcomes, paper positions and execution observations.
- Design and scope documentation; deterministic offline unit tests.

## Still not implemented

- Provider/data ingestion, session calendar and DST/holiday authority.
- Market-state/Goldilocks recognition, scanners, news/event intelligence, strategy registry/discovery/suitability/selection.
- Opportunity ranking, risk/account protection, sizing, trade lifecycle or paper operation.
- Broker connectivity, order handling, autonomous or live execution.

## Validation status

- Unit tests have been authored but have not yet been run in this snapshot.
- No historical data, market data, providers or brokers were accessed.
- No backtests, experiments, strategy searches, scanner operations or trading actions were performed.
- No source code was copied from or committed to `bot-contest`.
- Passing software tests will not establish market validity, a trading edge, strategy approval or execution readiness.

## Known design limitations

- Ledger is tamper-evident, not tamper-proof; one writer per path is required. Multi-process locking, crash recovery and schema migration are not implemented.
- Freshness is a timestamp-age primitive only. Venue sessions, holidays and DST must be supplied by a future separately specified calendar layer.
- Feature warm-up uses an SMA seed followed by recursive smoothing; this convention must be documented and versioned before any comparison with other implementations.
- Decimal arithmetic is used for deterministic inputs; no provider symbol mapping or contract mechanics are inferred.
- Forecast/outcome types are records only and cannot activate, simulate or execute trades.

## Next step

Run the offline deterministic test suite and inspect the resulting failures before any integration or expansion.
