# Brick catalog

Status: **done** = shipped in v0.1 with tests; **next** = designed, not built.

## Kernel

| Brick | Module | Status |
| --- | --- | --- |
| Contracts (8 protocols) | `kernel/contracts.py` | done |
| Envelope models (Document, Finding, Citation, Usage, GroundingReport, RunRecord) | `kernel/models.py` | done |
| Named registry | `kernel/registry.py` | done |
| Dotted-ref plugin loader with options | `kernel/plugins.py` | done |
| Manifest schema + relative path resolution | `kernel/manifest.py` | done |
| Token estimation | `kernel/tokens.py` | done |

## Gateway

| Brick | Module | Status | Practice precedent |
| --- | --- | --- | --- |
| OpenAI-compatible client with usage/cache extraction | `gateway/openai_compat.py` | done | all eight repos |
| SubQ Savant factory (env-configured) | `gateway/savant.py` | done | `pcw/savant.py`, `subq_auditor.py` |
| Offline scripted client | `gateway/offline.py` | done | `MOCK_MODE`, `SUBQ_OFFLINE`, `--client mock`, `FixtureModel` |
| Pricing + priced usage | `gateway/pricing.py` | done | scorecards in the audit apps |
| Context-aware routing (standard vs long-context tier) | `gateway/router.py` | next | `shared/model_router.py` |

## Context

| Brick | Module | Status | Practice precedent |
| --- | --- | --- | --- |
| Directory corpus | `context/ingest.py` | done | corpus loaders in every app |
| RBAC filter + finding inherits strictest cited access | `context/rbac.py` | done | `rbac_filter.py`, deal-to-production role model |
| Full-context packet builder (`[[DOC-00N]]`, stable prefix, request last) | `context/packet.py` | done | `pcw/context.py`, `packet_builder.py`, `binder_assembler.py` |
| Context budget report | `context/budget.py` | done | `fde/tools/context_budget.py` |
| JSON findings contract, malformed output surfaced | `context/contract.py` | done | finding schemas in every app |
| Prompt pack loader | `context/prompts.py` | done | per-app prompt builders |
| Chunked-RAG baseline (TF-IDF / BM25) | `context/rag.py` | done | `rag_baseline.py`, `pcw/rag.py` |

## Grounding

| Brick | Module | Status | Practice precedent |
| --- | --- | --- | --- |
| Normalization (NFKC, quotes, dashes, whitespace) | `grounding/normalize.py` | done | `healthloop/verify.py`, `pcw/review.py` |
| Citation verifier with per-finding issues | `grounding/verifier.py` | done | same |
| Per-role verdict downgrade + hallucinated-span rate | `grounding/policy.py` | done | `healthloop/verify.py` |

## Rules

| Brick | Module | Status | Practice precedent |
| --- | --- | --- | --- |
| Rule engine with error capture | `rules/engine.py` | done | orchestrators in every app |
| Cross-document number consistency | `rules/builtin.py` | done | policy-vs-contract checks |
| Forbidden pattern with exact line evidence | `rules/builtin.py` | done | access-control checks |
| Decimal money helpers | `rules/money.py` | done | `margin_guardrails.py` |
| Rule pack loader from manifest | `app.py` | done | - |

## HITL

| Brick | Module | Status | Practice precedent |
| --- | --- | --- | --- |
| Fail-closed review gate (confidence, citations, grounding, impact) | `hitl/gate.py` | done | `src/hitl.py`, confidence gates everywhere |
| Review queue state machine + audit log | `hitl/queue.py` | done | HITL lanes in the consoles |
| Review queue + run persistence (atomic JSON, locks, quarantine) | `hitl/store.py` | done | JSON stores in `supplychain-contextmax` |
| Workbench adapter registry (`seed_cases`, `run`, `resolve`) | `hitl/console.py` | done | `hitl_console/workflows.py` |
| RAG-baseline workflow adapter (A/B in the console) | `hitl/console.py` | done | A/B harnesses in the audit apps |
| Web console (FastAPI + static UI: runs, findings, evidence, review lane, scorecard) | `console/` | done | React consoles + static dashboards |
| Trace view (timed pipeline steps in every run record) | `kernel/trace.py`, `console/` | done | `TraceViewer.tsx` |
| Multi-workflow tabs | `console/` | done | workflow switcher in the enterprise console |
| Console auth: loopback default, token for remote | `console/server.py` | done | `src/security.py` in `supplychain-contextmax` |

## Evals

| Brick | Module | Status | Practice precedent |
| --- | --- | --- | --- |
| Golden set schema + documented matcher | `evals/golden.py` | done | `golden_dataset.json` in every audit app |
| Recall / precision / grounding / F1 | `evals/metrics.py` | done | `eval_runner.py` in every app |
| Scorecard (Markdown + JSON) | `evals/scorecard.py` | done | `scorecard.html`, eval dashboards |
| Eval source filter (score model findings separately from rules) | `app.py` | done | model-pipeline scorecards |
| Ablation runner (arms, perturbations, agreement/kappa) | `evals/ablation.py` | next | `fde-health-loop/ablation/` |

## Delivery

| Brick | Module | Status | Practice precedent |
| --- | --- | --- | --- |
| Markdown run report | `delivery/exports.py` | done | remediation playbooks, blueprints |
| JSON run artifact | `delivery/exports.py` | done | handoff bundles |
| FDE kit templates (discovery, inventory, 30/60/90, field notes) | `delivery/kit.py` | done | `healthcare-subq-app/fde/` |
| Web console (findings, evidence, HITL, scorecard, trace) | `console/` | done | React consoles + static dashboards |
| Adoption report (runs, workflows, verdicts, cost) | `delivery/adoption.py` | done | `tools/adoption_report.py` |

## Synth

| Brick | Module | Status | Practice precedent |
| --- | --- | --- | --- |
| Seeded retention corpus with planted divergence | `synth/generators.py` | done | `synth.py`, `kt_synth.py` |
| Scaled filler corpus for budget tests | `synth/generators.py` | done | `corpus_synthesizer.py`, `generate_dataset.py` |
| Trap/decoy golden-set generator | `synth/golden.py` | next | golden datasets in the audit apps |
