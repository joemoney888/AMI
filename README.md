# AMI — Artificial Money Intelligence

AMI is an intended automated trading management system. Its purpose is to understand markets, identify and evaluate opportunities, select suitable strategies, manage authorised positions and protect its account.

This repository is the **implementation home** for AMI. It is separate from the planning/skills repository and the LLM demo trading-bot competition.

## Project repositories

| Repository | Responsibility |
|---|---|
| [AMI](https://github.com/joemoney888/AMI) | AMI application implementation, application tests, runtime interfaces and implementation documentation. |
| [ami-analysis-skills](https://github.com/joemoney888/ami-analysis-skills) | Canonical master plan, architecture, governance, specifications, market knowledge, research/evidence protocols and AI development skills. |
| [bot-contest](https://github.com/joemoney888/bot-contest) | Independent LLM trading-bot competition and its demo-account bots, workflows and contest results. It is not the AMI application repository. |

The repositories are coordinated by the canonical master plan in `ami-analysis-skills`. Read it before starting AMI work:
[AMI Master Plan](https://github.com/joemoney888/ami-analysis-skills/blob/ami-master-plan-skills-integration/docs/AMI_MASTER_PLAN.md).

## Current status

**Offline evidence/data-foundation package implemented on an isolated feature branch; not merged and not an operational trading capability.** The package provides domain contracts, a local evidence ledger, descriptive features, freshness classification, explicit cost evidence and decision-record types. It does not provide provider ingestion, market scanners, strategy selection, risk management, broker connectivity or execution.

## Non-negotiable boundaries

- Market understanding precedes strategy suitability and selection (the Goldilocks principle).
- A strategy candidate is not an approved strategy.
- Scanner alerts and recommendations are not orders.
- Research approval, risk approval, owner authorisation and execution permission are separate.
- No broker connection, order placement, modification/cancellation, autonomous execution, provider call, data collection or research campaign is authorised by this foundation package.
- Preserve evidence provenance and distinguish design, implementation, testing, validation and operational status.
- Never force a trade; explain no-trade outcomes and coverage/safety failures.

## Development

The package uses Python 3.11+ and the standard library at runtime. Run the offline unit suite with:

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
```

See [Repository Structure](docs/REPOSITORY_STRUCTURE.md), [Development Status](docs/DEVELOPMENT_STATUS.md) and [Offline Evidence Foundation Design](docs/OFFLINE_EVIDENCE_FOUNDATION_DESIGN.md).

All implementation requires task-specific owner approval, an approved working branch and the applicable review/testing permissions. Do not treat this repository's existence or foundation package as permission to implement trading behaviour.
