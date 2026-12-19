---
doc_id: QBR-2026-Q2
title: QBR Deck Q2 2026
date: 2026-06-30
access_level: seller
parties: Meridian Global Logistics (MGL) and Helix Cloud Solutions
owner: Account Team
---

# Quarterly Business Review - Q2 2026

**Client:** Meridian Global Logistics
**Date:** June 30, 2026
**Attendees:** A. Okafor (MGL Procurement), R. Iyer (MGL Security), P. Raman (Helix Delivery), D. Whitfield (Helix Sales), M. Chen (Helix Deal Desk)

## Slide 1 - Agenda

1. Platform performance
2. Commercial health
3. Expansion pipeline
4. Risks and decisions

## Slide 2 - Platform Performance

- 99.96% average availability in Q2, above the MSA commitment.
- Three Sev-2 incidents, all closed within SLA.
- DR failover test completed in May, RTO 42 minutes.
- Data migration platform stable; 4 TB migrated and reconciled.

## Slide 3 - Support Consumption

- 380 support hours consumed in Q2.
- The client believes 1,150 support hours remain unused from the prior contract year.
- Helix position: included hours expire at the contract anniversary under MSA Section 10.2.

## Slide 4 - Expansion Architecture

MGL has asked for multi-region active-active topology for the expansion. Our solution architect estimates that this would require approximately $400,000 in unbudgeted infrastructure, including cross-region replication, a second production cluster, and active-active load balancing. This is not included in the current platform budget.

## Slide 5 - Security and Onboarding

- VPC access for the last project was delayed by MGL security approvals.
- MGL's security team has 14 review gates for production access.
- Subprocessor approvals average 45 days.
- Recommendation: start security onboarding at award, not at kickoff.

## Slide 6 - Availability Target

We are targeting 99.99% availability for the expansion. This is an executive commitment discussed with MGL's CIO office and is above the 99.95% MSA commitment. Engineering has not yet confirmed the cost of the additional nines or the 24x7 staffing model.

## Slide 7 - Commercial Health

- Current annual run-rate: $6.2M.
- Gross margin on the account: 38%, below the 40% plan.
- Outstanding SLA credits: $124,000.
- The 2026 MSA CPI escalator is 5%; the client's procurement team continues to reference a 2% cap from 2024.

## Slide 8 - Expansion Pipeline

- MGL expects a 60-day go-live for the expansion.
- Target award: September 2026.
- Target 3-year value: $7.4M at list.
- Client has asked for a 30% discount and a fixed fee.

## Slide 9 - Risks

| Risk | Severity | Owner |
| --- | --- | --- |
| Security approval lead time | High | P. Raman |
| Multi-region infrastructure gap | High | Solution Architecture |
| Uptime commitment above MSA | Medium | Sales / Delivery |
| Support-hour rollover dispute | Medium | Deal Desk |
| Rate escalation disagreement | High | Deal Desk |

## Slide 10 - Decisions Requested

1. Approve a security pre-onboarding workstream for the expansion.
2. Authorize architecture to price the multi-region option.
3. Align the uptime commitment with the MSA before proposal submission.
4. Resolve the support-hour rollover position in writing.

## Slide 11 - Client Sentiment

Executive sponsor satisfaction: 8/10. Delivery satisfaction: 7/10. Procurement sentiment: cautious, citing cost pressure and the 2024 rate cap discussion.

## Slide 12 - Next Steps

- Architecture to deliver multi-region estimate by July 15.
- Deal Desk to review expansion pricing by August 1.
- Security to schedule a pre-onboarding workshop.
