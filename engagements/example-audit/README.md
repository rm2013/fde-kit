# Example audit engagement

A worked example that exercises every brick in v0.1 without a key or network.

## What it shows

- A three-document corpus with a planted retention divergence and an
  auto-approval line.
- A scripted model answer with three findings: two grounded, one with a
  fabricated quote.
- Two configured generic rules: `CrossDocumentNumberRule` (configured with
  `label: retained`) and `ForbiddenPatternRule` (`auto-approved`).
- Grounding: 7 citations, 6 valid, 1 hallucinated quote caught.
- HITL gate: the 0.62-confidence finding and the ungrounded finding require
  review; the rest is auto-clear eligible.
- Scorecard: recall 1.0, precision 0.6, citation grounding 0.857, F1 0.75.

Precision is 0.6 on purpose. The run produces a duplicate rule finding for the
same retention issue and one hallucinated finding, so the scorecard penalizes
both. A platform that always scores 1.0 on its own demo is not measuring
anything.

## Run

```bash
fde run engagements/example-audit --export markdown
fde eval engagements/example-audit
```

Or from the repo root: `make demo` and `make score`.

## Change it

| Experiment | Change |
| --- | --- |
| Different rule label | edit `rules[0].options.label` in `fde.yaml` |
| Add a document | drop a `.md` file in `data/corpus/` (order is path order) |
| Different access policy | run with `--access internal` and watch the packet shrink |
| Model behavior | replace `fixtures/offline_audit.json` with another recorded answer |
| Live model | set `model.provider: savant` and export `SUBQ_API_KEY` |

The fixture is a recorded answer, not model evidence. Replacing it with a live
call is the only way to make claims about the model.
