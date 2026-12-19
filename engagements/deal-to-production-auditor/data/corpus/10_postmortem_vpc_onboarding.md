---
doc_id: PM-VPC-2025
title: Postmortem - VPC Onboarding Delay
date: 2025-05-20
access_level: seller
parties: Meridian Global Logistics (MGL) and Helix Cloud Solutions
owner: Delivery
---

# Postmortem - VPC Onboarding Delay

**Project:** SOW-02 Data Migration
**Incident:** Production VPC access delayed by client security approvals
**Date:** May 20, 2025
**Author:** J. Alvarez (Delivery Lead)
**Reviewers:** P. Raman, R. Iyer (MGL Security)

## 1. Summary

The SOW-02 pipeline build started on schedule, but production VPC access was not granted until April 12, 2025. VPC access approval took 90 days from request to production access. The delay pushed the first cutover rehearsal by six weeks and consumed 240 hours of standby effort.

## 2. Timeline

| Date | Event |
| --- | --- |
| 2025-01-12 | VPC access request submitted |
| 2025-01-20 | Security questionnaire returned (first round) |
| 2025-02-03 | Subprocessor review opened |
| 2025-02-27 | Subprocessor approval (45 days after request) |
| 2025-03-10 | Network diagram rejected, revised |
| 2025-03-28 | Firewall rule review opened |
| 2025-04-02 | Production access ticket approved for staging only |
| 2025-04-12 | Production VPC access granted |

## 3. Root Causes

1. **Fourteen security review gates.** Each gate required a separate artifact and approver. Several gates were sequential rather than parallel.
2. **Subprocessor review.** MGL's average review cycle for subprocessor approval is 45 days, and the migration used two new subprocessors.
3. **No pre-award security workstream.** Security onboarding started at kickoff instead of at contract signature.
4. **Incomplete initial network diagram.** One revision cycle added three weeks.

## 4. Impact

- Six-week schedule slip.
- 240 standby hours at the MSA support rate.
- Client escalation to the CIO office.
- Delivery margin on SOW-02 reduced by approximately 3 points.

## 5. What Went Well

- The MGL security team was responsive once a named approver was assigned.
- Parallelizing the firewall review with the subprocessor review saved two weeks.
- Daily stand-ups during the final two weeks kept the ticket moving.

## 6. Recommendations

1. Plan for a minimum of 120 days for VPC and security approval on any new environment.
2. Assign a named MGL security approver at award.
3. Start subprocessor review at contract signature.
4. Include a security onboarding milestone in every SOW with a client dependency.
5. Do not commit to a go-live date that assumes production access in less than 90 days.

## 7. Follow-Up

The VPC onboarding checklist has been added to the delivery playbook. A pre-award security workshop is scheduled for the next expansion.
