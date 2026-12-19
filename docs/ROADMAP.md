# Roadmap

## v0.1 - the kernel and the reference bricks (done)

Runnable offline: manifest -> packet -> scripted model -> rules -> grounding ->
gate -> run record -> scorecard -> export. 49 tests, ruff and mypy clean.

## v0.2 - bring the first three engagements across (in progress)

The three audit consoles (`ciso-ai-readiness-vault`, `deal-to-production-auditor`,
`grc-contradiction-auditor`) are the closest siblings and the highest duplication.

| Source repo | Bricks it validates | Engagement-specific remainder |
| --- | --- | --- |
| `grc-contradiction-auditor` | packet builder, grounder, gate, eval runner, JSON contract | GRC corpus, controls, prompt, golden set |
| `deal-to-production-auditor` | RBAC inheritance, margin rules, RAG baseline, impact gate | account vault, pricing rules, roles |
| `ciso-ai-readiness-vault` | policy-as-code rules, red-team runner, remediation export | dossier, OWASP/ATLAS/NIST mappings |

Done in this milestone:

- `context/rag.py`: TF-IDF chunk retrieval behind the same `PacketBuilder`
  protocol, grounding still against the full source documents.
- `grounding/policy.py`: per-role downgrade, with `Citation.role` and a
  `gate.grounding_policy: any | per_role` manifest switch.
- `evals.sources`: score model findings separately from deterministic rules.
- Three engagement folders with their real corpora, prompts, access maps,
  golden sets and replayed offline fixtures.

Remaining:

- Wire the impact gate through the deal engagement (margin guardrails as a
  `domains/commercial` brick).
- Add the red-team runner and remediation export bricks for the CISO dossier.

## v0.3 - the HITL workbench (started)

From `enterprise-fde-workflows` (`hitl_console/workflows.py`) plus
`supplychain-contextmax` (`src/hitl.py`) and `fde-health-loop` (`hitl_app.py`):

Done:

- `hitl/console.py`: adapter registry (`seed_cases`, `run`, `resolve`); adding a
  workflow is one adapter, no server or UI change. Ships the engagement workflow
  and the RAG-baseline A/B workflow.
- `hitl/store.py`: JSON persistence for runs and the review queue - atomic
  writes, POSIX advisory lock, corrupt-file quarantine.
- `console/`: FastAPI shell plus a no-build static UI - runs, findings, evidence,
  review lane (approve/reject/needs info), scorecard, trace view, workflow tabs.
- Console auth: loopback-only by default, token (`CONSOLE_API_TOKEN`) for remote.
- `delivery/adoption.py` and `fde adoption`: runs, workflows, verdicts, cost.
- `fde console <engagement>` and a `make console` target.

Remaining:

- Reviewer identity from auth (the queue currently takes a free-text reviewer).
- Multi-run review keys (the queue is keyed by finding id across runs).
- Trace detail per finding, not just per pipeline step.

## v0.4 - evals and ablation depth

From `fde-health-loop` and `healthcare-subq-app`:

- `evals/ablation.py`: arms, perturbations, repeats, agreement/kappa, PPV/FPR.
- `evals/metrics.py`: evidence recall, citation validity, Brier, HITL
  false-clear rate, ID precision/recall.
- `synth/golden.py`: traps and decoys with expected ids.

## v0.5 - vertical domain packs

| Domain pack | Sources |
| --- | --- |
| `domains/healthcare` | `healthcare-subq-app` (FHIR, X12 278, C-CDA, resolvers), `fde-health-loop` (span policy, replay) |
| `domains/ontology` | `asterism` (schema discovery, extraction, review, graph export) |
| `domains/supplychain` | `supplychain-contextmax` (ops dataset, bounded agent tools, grounding) |
| `domains/grc` | the three audit apps + `enterprise-fde-workflows` |

## Standing principles for every release

- No engagement-specific code in the kernel.
- Every new brick ships with boundary tests and a manifest option.
- Prompt or contract changes bump the engagement's prompt version and re-run
  its golden set.
- Offline mode keeps working for every engagement, forever.
