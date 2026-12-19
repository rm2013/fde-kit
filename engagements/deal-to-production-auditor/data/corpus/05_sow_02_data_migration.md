---
doc_id: SOW-02-MIGRATION
title: SOW-02 Data Migration
date: 2025-02-10
access_level: seller
parties: Meridian Global Logistics (MGL) and Helix Cloud Solutions
owner: Delivery
---

# Statement of Work 02 - Data Migration

**Client:** Meridian Global Logistics
**SOW Number:** SOW-02
**Effective Date:** February 10, 2025
**Total Value:** $1,800,000 (fixed fee)
**Term:** 12 months
**Delivery Lead:** J. Alvarez
**Account Executive:** D. Whitfield

## 1. Objective

Migrate MGL's shipment, billing, and carrier master data from the legacy warehouse into the Helix-managed platform, including four terabytes of structured data and three non-production environments.

## 2. Scope

- Source assessment and data profiling for the shipment and billing domains.
- Extract, transform, and load pipelines for 4 TB of structured data.
- Three environments: development, staging, production.
- Reconciliation reports and cutover runbooks.
- 1,200 hours of Data Engineer (Senior) effort included.
- Two cutover rehearsals and one production cutover.

## 3. Exclusions

- Historical data beyond 36 months.
- Unstructured documents and email archives.
- Application remediation in MGL's legacy systems.
- Net-new security tooling or 24x7 security staffing.

## 4. Commercials

- Fixed fee: $1,800,000, invoiced monthly against milestones.
- Included effort: 1,200 hours of Data Engineer (Senior).
- Overage hours will be invoiced at the rates set forth in the 2024 Rate Card.
- The 12% volume discount from the 2024 Rate Card is requested for overage hours.

## 5. Schedule

| Phase | Start | End |
| --- | --- | --- |
| Assessment | 2025-02-17 | 2025-03-14 |
| Pipeline build | 2025-03-17 | 2025-06-06 |
| Rehearsal 1 | 2025-06-09 | 2025-06-27 |
| Rehearsal 2 | 2025-07-14 | 2025-07-25 |
| Production cutover | 2025-08-08 | 2025-08-10 |

## 6. Client Dependencies

MGL must provision VPC access, service accounts, and security approvals before pipeline build. The schedule assumes production access by March 1, 2025. Any delay beyond ten business days may require schedule relief or additional standby effort.

## 7. Data Handling

All data is encrypted in transit and at rest. MGL retains ownership. Helix will delete migration copies within thirty days of acceptance.

## 8. Acceptance

Cutover is accepted when reconciliation variance is below 0.1% and the production runbook is signed off by MGL's data owner.
