# Domain bricks

Vertical packages shared by every engagement in one industry. A domain brick is
allowed to import the kernel and forbidden from importing an engagement.

```
domains/
  healthcare/    # FHIR, X12, C-CDA, clinical resolvers, PHI handling
  grc/           # control matrices, OWASP / ATLAS / NIST mappings
  commercial/    # rate cards, margin guardrails, deal desk math
  supplychain/   # operations datasets, inventory tools, bounded agents
  ontology/      # schema discovery, extraction, graph export
```

Promotion rule: a brick moves from `engagements/<name>/` to `domains/` when a
second customer in the same vertical needs it, and from `domains/` to
`src/fde_kit/` when a second vertical needs it.

None of these packages exist yet; see `docs/ROADMAP.md` for the order they are
extracted in.
