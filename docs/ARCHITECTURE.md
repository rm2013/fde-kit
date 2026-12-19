# Architecture

FDE Kit is a kernel of contracts, a set of bricks that satisfy them, and one
assembler that reads a manifest and wires the chosen bricks into an
`Application`.

```
                       fde.yaml
                            │
                            ▼
                     ┌─────────────┐
                     │ build_app() │  resolves paths, instantiates bricks
                     └──────┬──────┘
                            ▼
  ┌──────────────────────────────────────────────────────────────────┐
  │ Application                                                      │
  │                                                                  │
  │  CorpusSource ──► RBAC filter ──► PacketBuilder ──► ModelClient  │
  │       │                                │                 │       │
  │       │                                ▼                 ▼       │
  │       │                          BuiltContext       Completion    │
  │       │                        (units for quotes)        │       │
  │       │                                                  ▼       │
  │       │                                          OutputContract  │
  │       │                                                  │       │
  │       ▼                                                  ▼       │
  │  RuleEngine ────────────────────────────────────────► Finding[]  │
  │                                                          │       │
  │                                                          ▼       │
  │                                                     Grounder     │
  │                                                          │       │
  │                                                          ▼       │
  │                                                     Gate ──► RunRecord
  │                                                                  │
  │  EvalSample ◄── RunRecord ──► Metric[] ──► Scorecard              │
  │  RunRecord ──► Exporter ──► delivery artifact                     │
  └──────────────────────────────────────────────────────────────────┘
```

## The three tiers

| Tier | Location | Rule |
| --- | --- | --- |
| Core | `src/fde_kit` | Two projects need it. Versioned, engagement-agnostic. |
| Domain | `domains/` | Two customers in one vertical need it. |
| Engagement | `engagements/<name>/` | Only this customer needs it. |

Dependencies point one way: engagement -> domain -> core. The kernel never
imports a domain, and a domain never imports an engagement.

## The protocols

Every brick is any object satisfying one of the protocols in
`fde_kit/kernel/contracts.py`. No inheritance is required, so a brick can be a
class in the platform, a function in a customer repo, or an adapter around an
existing engine.

| Protocol | Contract |
| --- | --- |
| `CorpusSource` | `load() -> list[Document]` |
| `PacketBuilder` | `build(documents, request, order=) -> BuiltContext` |
| `ModelClient` | `complete(messages, max_tokens=) -> Completion` |
| `OutputContract` | `parse(text) -> list[Finding]` |
| `Rule` | `rule_id`; `evaluate(documents, findings) -> list[Finding]` |
| `Grounder` | `verify(findings, units) -> GroundingReport` |
| `Gate` | `route(finding, grounding=) -> GateDecision` |
| `Exporter` | `name`; `render(record) -> str` |

## Composition mechanisms

1. **Manifest** (`kernel/manifest.py`): declarative selection. All paths resolve
   relative to the manifest, so an engagement folder is portable.
2. **Registry** (`kernel/registry.py`): named built-ins (`recall`, `markdown`).
   A manifest names them; unknown names fail with the available list.
3. **Dotted refs** (`kernel/plugins.py`): `package.module:Factory` with an
   `options` mapping. This is how one generic rule serves many engagements
   without a new class.

## Failure semantics

The platform prefers a visible failure over a quiet success:

- **Malformed model finding** -> a `MALFORMED-*` finding with zero confidence,
  no citations, and the raw payload in metadata. The gate routes it to review.
- **Bad citation** -> recorded in `GroundingReport.issues`; the finding is kept
  and gated, never repaired or deleted.
- **Rule exception** -> recorded in `RunRecord.rule_errors`; every finding gets
  a `rule_error` gate reason. A broken rule cannot produce an auto-clearable run.
- **Missing confidence** -> `missing_confidence`; review is required.
- **No metric applicable** -> `None`, rendered `n/a`, never `0.0`.

## What the kernel deliberately does not own

- Domain schemas and decision logic (put them in `domains/`).
- Persistence: the queue and run record serialize to plain JSON; storage is an
  engagement choice.
- The web console: planned as a brick over `RunRecord` and `ReviewQueue`.
- Model routing policy: a gateway concern, configured per engagement.

## Versioning

`fde_kit` follows semver. The protocols, the manifest schema and the finding
JSON are the public surface. An engagement pins a version and its golden set is
the regression gate for upgrades.
