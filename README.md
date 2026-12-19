# FDE Kit

**The modular bricks of forward-deployed engineering.**

FDE Kit is a practice platform for building FDE applications by assembly
instead of by fork: a long-context model gateway, context packet assembly,
citation grounding, deterministic rule packs, a fail-closed HITL gate,
golden-set evals, synthetic corpora, and the delivery kit - wired together by a
manifest.

The thesis it inherits from the practice apps it generalizes:

> The model finds and cites. Python computes and gates. A human decides.

## Why

Eight practice applications shared most of their shape: a SubQ Savant client
with an offline stand-in, a full-context packet builder, a chunked-RAG baseline,
verbatim citation checks, a confidence-gated review queue, and a scorecard with
recall / precision / grounding / tokens / cost. Each repo re-implemented them.
FDE Kit makes them bricks and leaves the engagement with only what is actually
custom: its corpus, prompt, rules, thresholds, roles, golden set and labels.

## Quickstart

```bash
make install          # python3 -m venv .venv && pip install -e ".[dev]"
make test             # 86 tests, no API key, no network
make demo             # run engagements/example-audit and print the report
make score            # golden-set scorecard for the same run
make console          # serve the HITL console (needs: pip install -e ".[console]")
make templates        # list the packaged FDE delivery templates
```

Everything runs offline by default. To use the real long-context endpoint, set
`SUBQ_API_KEY` and switch `model.provider` to `savant` in the manifest.

The console serves the run history, findings with evidence, the review lane and
the scorecard at http://127.0.0.1:8080 (`fde console <engagement>`). It is
loopback-only unless `CONSOLE_API_TOKEN` is set; remote clients then send the
token as `X-API-Token`, `Authorization: Bearer`, or `?token=` once for the UI.
`fde adoption --runs runs` prints the adoption report from saved runs and
review verdicts.

## Layout

```
fde-kit/
├── src/fde_kit/
│   ├── kernel/       contracts, models, registry, plugin loader, manifest
│   ├── gateway/      Savant / OpenAI-compatible / offline model clients
│   ├── context/      corpus ingest, RBAC, packet builder, budget, output contract
│   ├── grounding/    normalized span verification
│   ├── rules/        rule engine, generic rules, Decimal money
│   ├── hitl/         review gate, review queue
│   ├── evals/        golden sets, metrics, scorecard
│   ├── synth/        seeded corpus generators
│   ├── delivery/     exporters + FDE practice templates
│   ├── console/      FastAPI shell + static HITL console
│   ├── app.py        manifest -> wired Application
│   └── cli.py        run / eval / console / templates
├── engagements/      one folder per FDE application (manifest + corpus + evals)
├── domains/          vertical bricks shared across engagements (planned)
├── docs/             architecture, brick catalog, manifest reference, roadmap
└── tests/            one test file per brick + end-to-end
```

## The three tiers

| Tier | Lives in | Changes per | Examples |
| --- | --- | --- | --- |
| **Core** | `src/fde_kit/` | never (versioned) | packet builder, grounder, HITL gate, scorecard |
| **Domain** | `domains/` | per vertical | FHIR/X12, GRC control maps, margin guardrails |
| **Engagement** | `engagements/<name>/` | per customer | corpus, prompt, rule options, thresholds, golden set |

The rule is mechanical: *two projects need it -> core; two customers in one
vertical -> domain; otherwise engagement.*

`engagements/` ships four reference engagements: the worked `example-audit`,
plus `ciso-ai-readiness-vault`, `deal-to-production-auditor` and
`grc-contradiction-auditor`, migrated from the practice repos.

## Architecture

```
                        fde.yaml (engagement manifest)
                        │
                        ▼
                        ┌──────────────┐
                        │  build_app() │
                        └──────┬───────┘
                               ▼
                          Application
 ────────────────────────────────────────────────────────────────
  corpus ──► RBAC ──► packet ──► model ──► contract ──┐
                                                     ├──► findings
  rules ──────────────────────────────────────────────┘
                                                     │
                                                     ▼
                                                     grounding
                                                     │
                                                     ▼
                                                     HITL gate
                                                     │
                                                     ▼
                                                     RunRecord
                                                     │          │
                                                     ▼          ▼
                                                     scorecard  export
```

Dependencies point one way - `engagement` imports `domain` imports `core`:

```
engagement  ──►  domain  ──►  core
(manifest,       (FHIR,       (kernel +
 corpus,          GRC,         bricks)
 prompt,          margin,
 golden set)      ops)
```

Every arrow is a protocol boundary: `CorpusSource`, `PacketBuilder`,
`ModelClient`, `OutputContract`, `Rule`, `Grounder`, `Gate`, `Exporter`.
Details in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## An app is a manifest

```yaml
name: example-audit
domain: grc
request: Reconcile the corpus and report material contradictions.
corpus: { source: directory, path: data/corpus }
model: { provider: offline, fixture: fixtures/offline_audit.json }
prompt: { template: prompts/audit.md }
rules:
  - ref: fde_kit.rules.builtin:CrossDocumentNumberRule
    options: { label: retained, title: Retention }
gate: { confidence_below: 0.8 }
evals: { golden: evals/golden.json, metrics: [recall, precision, citation_grounding] }
```

`build_app("engagements/example-audit")` resolves the paths, loads the corpus,
instantiates the bricks and returns a runnable `Application`. No fork, no
settings module, no copy of the pipeline.

## Bricks shipped in v0.1

| Brick | Status |
| --- | --- |
| Kernel contracts, manifest, registry, plugin refs | done |
| Model gateway: Savant, OpenAI-compatible, offline scripted | done |
| Context: directory corpus, RBAC filter, full-context packet, budget, chunked-RAG baseline | done |
| Output contract: JSON findings, malformed output surfaced | done |
| Grounding: normalized verbatim verifier + per-role downgrade policy | done |
| Rules: engine with error capture, 2 generic rules, Decimal money | done |
| HITL: fail-closed gate, review queue state machine | done |
| Evals: golden set matcher, recall/precision/grounding/F1, scorecard | done |
| Synth: retention corpus, scaled filler corpus | done |
| Delivery: Markdown/JSON exporters, 4 FDE templates | done |
| Console: FastAPI + static HITL UI, trace view, workflow tabs, token auth | done |
| Persistence: JSON run store and review queue (atomic, locked, quarantined) | done |
| Adoption report from runs and review state | done |
| Model routing, MCP tools, multi-user reviewer identity | next |

## Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) - how the bricks compose and how failures behave
- [`docs/BRICKS.md`](docs/BRICKS.md) - the catalog, with the practice precedent for each brick
- [`docs/MANIFEST.md`](docs/MANIFEST.md) - every manifest field
- [`docs/ROADMAP.md`](docs/ROADMAP.md) - migration plan from the eight practice repos
- [`engagements/example-audit/README.md`](engagements/example-audit/README.md) - the worked example

## Standards

See [`AGENTS.md`](AGENTS.md). In short: deterministic core, abstention over
hallucination, citation grounding, offline mode first-class, fail-closed gates,
and no engagement-specific code in the kernel.
