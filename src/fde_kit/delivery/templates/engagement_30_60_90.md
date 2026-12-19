# 30 / 60 / 90 day engagement plan - $engagement

## Days 0-30: discover and prove

- Discovery complete; one workflow selected; golden set of 20+ cases assembled.
- Context inventory approved; deployment profile written.
- Offline eval: decision accuracy, evidence recall, citation validity, against the
  customer's reviewers and against their current retrieval approach.
- **Exit:** reviewers can say, case by case, "I would have found that" or "I would have missed it."

## Days 31-60: shadow pilot

- Shadow mode: the model recommends, the human decides independently, nothing reaches
  the end user.
- Weekly adoption readout; every override classified (policy gap, context gap, model
  error, reviewer preference).
- Fix context gaps; re-run the golden set on every change as a regression gate.
- **Exit:** agreement and citation-validity thresholds met two weeks in a row.

## Days 61-90: assisted production

- Recommendations shown with evidence spans; human sign-off enforced for adverse or
  high-impact decisions.
- Add a second workflow reusing the same kernel and console.
- Hand-off: runbook, on-call path, cost dashboard, policy-refresh procedure.
- **Exit:** turnaround and reviewer-time targets met; the customer owns day-to-day operation.

## Standing rituals

- Weekly: adoption readout and override review.
- Every policy or corpus change: golden-set regression before it ships.
- Monthly: field notes back to the product team.
