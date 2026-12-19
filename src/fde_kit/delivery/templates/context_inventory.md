# Context inventory - $engagement

Decide what belongs in the context before measuring anything. One row per
source. "Why" must connect a source to a decision, not to a nice-to-have.

| Source | Location / format | Owner | Freshness | Sensitivity | Decision it affects | Include? |
| --- | --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |  |

## Rules of thumb

- Include every document a reviewer would open to defend the decision.
- Exclude documents that are only audit trail for something already decided.
- If two sources disagree, include both: the conflict is the signal.
- Never include a secret, credential or unrelated personal data. Redact at the source.
- Record the access level of each source; a finding inherits the strictest cited level.

## Size and cost

- Estimated tokens: run the context budget tool against the real corpus, not a sample.
- Stable prefix: which part is identical across requests and therefore cacheable?
- Output reserve: leave room for the answer; reasoning tokens share the cap.

## Open questions

- Which source is authoritative when they conflict?
- What happens when a source is missing: abstain, or proceed with a flag?
