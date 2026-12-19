---
doc_id: SOW-01-CORE
title: SOW-01 Core Platform
date: 2024-03-01
access_level: seller
parties: Meridian Global Logistics (MGL) and Helix Cloud Solutions
owner: Delivery
---

# Statement of Work 01 - Core Platform

**Client:** Meridian Global Logistics
**SOW Number:** SOW-01
**Effective Date:** March 1, 2024
**Total Value:** $2,400,000 (fixed fee)
**Term:** 18 months from Effective Date
**Delivery Lead:** P. Raman
**Account Executive:** D. Whitfield

## 1. Scope

Helix will design, build, and operate MGL's core logistics platform in two environments (production and disaster recovery). Scope includes:

- Landing zone design and infrastructure-as-code for the primary region.
- Platform build for the shipment visibility and carrier settlement modules.
- Managed operations for production, 24x7 monitoring, and business-hours support.
- Two disaster-recovery failover tests per year.

## 2. Exclusions

- Client-side network configuration, VPC peering approval, and firewall changes.
- Historical data older than 36 months.
- Third-party license fees.
- 24x7 dedicated security operations staffing.

VPC connectivity is delivered as "client-managed networking": MGL's security team owns the approval of peering, route tables, and production access.

## 3. Commercials

- Fixed fee: $2,400,000, invoiced in eight equal quarterly installments.
- SOW-01 includes 500 support hours per contract year.
- Additional support hours are billed at the then-current Rate Card.
- Expenses are reimbursed at cost with pre-approval.

## 4. Service Levels

Helix targets 99.95% monthly availability. Sev-1 response is 30 minutes, 24x7. Sev-2 response is two business hours. Credits follow the master agreement.

## 5. Milestones

| Milestone | Date | Payment |
| --- | --- | --- |
| Landing zone ready | 2024-04-15 | 12.5% |
| Production cutover | 2024-08-30 | 25% |
| DR failover test 1 | 2024-11-15 | 12.5% |
| Operations stabilization | 2025-02-28 | 25% |
| Final acceptance | 2025-08-31 | 25% |

## 6. Client Responsibilities

MGL will provide a named security approver, complete security questionnaires within ten business days, and grant access to the production network. Delays in client approvals are handled through the governance process and may require a Change Order for schedule relief.

## 7. Assumptions

- MGL's security review of new subprocessors takes no more than 30 days.
- Production access is granted within 14 days of request.
- The platform operates in one primary region with a warm DR standby.

## 8. Acceptance

Acceptance is deemed upon successful completion of the acceptance criteria in Exhibit A or fifteen business days after delivery without written objection.
