# AMI implementation repository structure

**Status:** Initial structural proposal/scaffold. This is not a claim that any AMI capability is implemented.

## Repository boundaries

- This repository (`joemoney888/AMI`) owns AMI application code, application tests, runtime interfaces and implementation-specific documentation.
- `joemoney888/ami-analysis-skills` remains authoritative for the master plan, architecture, governance, specifications, research protocols, market knowledge and AI contributor skills.
- `joemoney888/bot-contest` remains the separate demo-account LLM competition. Its code and workflows are not AMI's application codebase and must not be changed as collateral.
- Existing code or evidence from `bot-contest` may be assessed and selectively adapted only through an explicitly authorised task. Preserve provenance and applicable licences/notices. Do not wholesale-copy or assume a feature is integrated.

## Initial directory layout

```text
AMI/
├── README.md
├── LICENSE
├── pyproject.toml
├── .gitignore
├── docs/
│   ├── REPOSITORY_STRUCTURE.md
│   └── DEVELOPMENT_STATUS.md
├── src/
│   └── ami/
│       └── __init__.py
└── tests/
    └── README.md
```

The Python `src/` layout is an initial packaging convention, selected because the existing AMI-related code and evidence foundations inspected to date are Python. It does not settle every future technology choice or authorise code migration.

## Intended capability boundaries

The following are planned logical areas, not existing modules:

1. **Market data and operational foundations:** instrument identity, venue/product mechanics, timestamps, sessions, data quality, freshness, costs and provenance.
2. **Market intelligence:** causal market-state and price-behaviour recognition, including structure, trend, range, volatility and transitions.
3. **Scanning and coverage:** broad instrument/timeframe scanning, inclusion/exclusion reasons and explicit coverage gaps.
4. **News and event intelligence:** approved, source-attributed and time-correct information.
5. **Strategy registry and lifecycle:** versioned hypotheses, intended/unsuitable/unknown conditions, evaluation and controlled status changes.
6. **Trading intelligence:** opportunity comparison, ranking, complete conditional plans and explainable abstention.
7. **Risk and account protection:** independent decision gates, position/portfolio exposure and operational safeguards.
8. **Trade management:** authorised position lifecycle and reconciliation.
9. **Learning and diagnostics:** immutable decision records, forecast/outcome attribution and controlled improvement.
10. **Validation and execution boundary:** isolated testing and explicit permission enforcement.

These boundaries must follow the master plan and detailed specifications. Do not create parallel or duplicate subsystems before reconciling existing foundations.

## Required dependency order

Market/data integrity → market understanding → scanner coverage → news/event context and strategy registry/suitability → trading intelligence → independent risk and trade management → learning/controlled paper operation → execution-readiness assessment.

The Goldilocks rule is mandatory: recognise market conditions using decision-time information before assessing strategy suitability and selecting or abstaining. Learning must distinguish recognition errors, selection errors and strategy behaviour within its claimed conditions.

## Implementation and permission rules

- Every implementation task must identify the capability, roadmap phase, exact files/paths, branch and acceptance criteria.
- Read the canonical master plan first and record its exact commit SHA.
- Inspect current AMI branch state and relevant existing code before designing a new component.
- Keep market data, research, recommendation, risk approval, owner authorisation and broker execution as separate authority boundaries.
- No broker integration, order-capable code, live/autonomous execution, new provider, subscription, data collection, backtest campaign or candidate search without separate explicit owner approval.
- Do not change `main`, repository protections or workflows without explicit owner approval.
- A passing unit test establishes only the tested software behaviour; it does not establish a trading edge, strategy approval or execution readiness.

## Migration policy

No source code has been migrated by creating this scaffold. Any future port from `bot-contest` must be preceded by a read-only source review, branch/commit identification, dependency and licence assessment, conflict analysis and explicit approval of the exact files and tests. Preserve the Stage 2A evidence history; do not replace or rewrite it.
