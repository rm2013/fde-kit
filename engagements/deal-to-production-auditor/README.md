# Deal-to-Production Auditor

Migrated from `deal-to-production-auditor` into FDE Kit. The 12-document
account vault and the ten planted commercial traps come from that app.

## What is here

- **Corpus (12 documents):** MSA, legacy rate card, email addendum, two SOWs,
  change order, QBR deck, SLA breach log, margin guidelines, postmortem,
  client security requirements and the expansion RFP.
- **Offline fixture:** the ten trap findings with their verbatim citations and
  the source app's mock confidences. Decoy controls are deliberately not
  reported. This is a golden replay, not model evidence.
- **Golden set:** the ten traps, matched by a unique title keyword plus the
  first cited document.
- **No rules:** not every engagement needs every brick. The deal math in the
  source app lives in domain-specific margin guardrails, which are a
  `domains/commercial` brick, not a kernel rule.

## Access map

Taken from the vault frontmatter: seller documents are `internal`, deal-desk
documents (legacy rate card, rate-cap addendum, SLA log, margin guidelines)
are `confidential`.

This engagement sets `gate.grounding_policy: per_role`: a single fabricated
non-load-bearing quote does not block a finding whose load-bearing evidence is
verified. With the default `any` policy, any bad quote gates the finding.

## Scorecard

Model findings only:

| Metric | Value |
| --- | --- |
| recall | 1.000 |
| precision | 1.000 |
| citation grounding | 1.000 |
| F1 | 1.000 |

Perfect by construction: the fixture is the golden labels. It proves the
pipeline runs on the real vault; only a live run measures the model.
