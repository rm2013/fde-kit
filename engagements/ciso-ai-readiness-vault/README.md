# CISO AI Readiness Vault

Migrated from `ciso-ai-readiness-vault` into FDE Kit. The corpus and the
recorded model answer come from that app; the manifest, prompt and access map
are the FDE Kit wiring.

## What is here

- **Corpus (10 documents):** the audited agent's own system prompt, the
  architecture ADR, MCP tool manifest, IAM role, security review notes,
  red-team log, ZDR policy, NIST AI RMF checklist and vendor DPA.
- **Offline fixture:** a replay of the source app's deterministic mock
  findings (3), including its citations. This is a plumbing fixture, not model
  evidence.
- **Golden set:** the source app's five golden vulnerabilities. The mock finds
  three of them, which is why recall is 0.6 rather than 1.0.
- **Rule:** `ForbiddenPatternRule` on `"requiresApproval": false`, which fires
  twice on the MCP manifest and cites the exact lines.

## Access map

`internal` by default; `confidential` for the IAM role, MCP manifest, review
notes and vendor DPA; `restricted` for the red-team log. Try:

```bash
fde run engagements/ciso-ai-readiness-vault --access internal
```

and watch the packet shrink. A finding inherits the strictest access of anything
it cites (`strictest_access`), so this engagement is where that matters most.

## Scorecard

Model findings only (`evals.sources: [model]`):

| Metric | Value |
| --- | --- |
| recall | 0.600 |
| precision | 1.000 |
| citation grounding | 1.000 |
| F1 | 0.750 |

## Make it live

```bash
export SUBQ_API_KEY=...
# in fde.yaml: model.provider: savant
fde run engagements/ciso-ai-readiness-vault --export markdown
```

Then replace the fixture-derived golden hints with the customer's own labels:
the five source cases are a starting point, not a validated golden set.
