# GRC Contradiction Auditor

Migrated from `grc-contradiction-auditor` into FDE Kit. The ten-document board
corpus and the ten planted issues come from that app; decoy controls are kept
out of the fixture and the golden set.

## What is here

- **Corpus (10 documents):** bylaws, SOC 2 policy, SOX control matrix, vendor
  master agreement and addendum, internal audit report, board minutes, board
  deck, retention policy and incident response playbook.
- **Offline fixture:** the ten expected issues with their verbatim citations
  and the source app's mock confidences. This is a golden replay, not model
  evidence.
- **Golden set:** the ten issues, matched by a unique title keyword plus the
  first cited document.
- **Rule:** `ForbiddenPatternRule` on "without a documented CISO exception".
  It fires on the internal audit report and cites the exact sentence.

## Access map

`internal` by default; `confidential` for vendor agreements and the internal
audit report; `restricted` for board minutes and the board deck.

## Scorecard

Model findings only:

| Metric | Value |
| --- | --- |
| recall | 1.000 |
| precision | 1.000 |
| citation grounding | 1.000 |
| F1 | 1.000 |

Perfect by construction: the fixture is the golden labels. The lesson is in
the corpus and the wiring, not the number. Run it live before drawing any
conclusion about the model.
