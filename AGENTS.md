# Engineering standards for FDE Kit

These apply to every contribution, human or agent.

1. **Deterministic core, agentic edge.** Never use a model for arithmetic, unit
   conversion, money, RBAC filtering or state transitions. Those are pure
   Python (`decimal.Decimal`, `pydantic>=2`) behind a protocol.
2. **Abstention over hallucination.** Missing data is never guessed. Emit an
   explicit flag or a request for information and route the finding to review.
3. **Citation grounding.** Every model finding carries `doc_id` + verbatim
   `quote`, and every quote is verified against the exact unit it names before
   anything downstream trusts it.
4. **Offline is first-class.** Every engagement must run end to end with no
   key, no network and no sensitive data. Offline results are plumbing checks,
   never model evidence, and the scorecard says so.
5. **Fail-closed gates.** A missing confidence, a failed citation, a broken
   rule or an unknown status routes to a human. Auto-clear must be earned by
   positive evidence, not by absence of complaints.
6. **Never silently drop output.** Malformed model findings become flagged
   findings; rule exceptions are recorded and gate the run; invalid metrics are
   `None`, not `0.0`.
7. **Contracts before implementations.** A brick satisfies a protocol in
   `kernel/contracts.py`. Domain packages may not import engagement code, and
   the kernel may not import a domain or an engagement.
8. **Every brick has boundary tests.** Nulls, empty corpora, malformed output,
   quote mismatches, threshold edges, duplicate submissions, terminal states.
9. **No engagement specifics in core.** Customer names, corpus text, prompt
   wording, thresholds and golden data live under `engagements/`.
10. **Prompt and contract changes are breaking changes.** Bump the engagement's
    prompt version and re-run its golden set before shipping.

## Local loop

```bash
make test         # .venv/bin/pytest -q
make lint         # .venv/bin/ruff check .
make typecheck    # .venv/bin/mypy src/fde_kit
```

Do not finish a change with a failing test, lint error or type error.
