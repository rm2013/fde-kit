---
doc_id: MGL-SEC-2026-v3
title: Client Security Requirements
date: 2026-02-01
access_level: seller
parties: Meridian Global Logistics (MGL)
owner: MGL Security
---

# MGL Security Requirements for Vendors (v3)

**Document:** MGL-SEC-2026-v3
**Effective:** February 1, 2026
**Owner:** R. Iyer, Director of Security, Meridian Global Logistics
**Applies to:** All production service providers and subcontractors

## 1. Certifications

- SOC 2 Type II report, current within 12 months.
- ISO 27001 certification or equivalent.
- Annual penetration test by an approved third party.

## 2. Data Protection

- AES-256 encryption at rest; TLS 1.2 or higher in transit.
- Production data residency in the United States.
- Data retention and deletion schedule approved by MGL.
- Breach notification within 24 hours of confirmation.

## 3. Operations

- MGL requires 24x7 security operations coverage for all production environments.
- Sev-1 incident response within 30 minutes.
- Named security contact and escalation path.
- Quarterly access reviews.

## 4. Subprocessors

All subprocessors must be approved in writing. MGL's average review cycle for subprocessor approval is 45 days. Requests must include the subprocessor's SOC 2 report, data flow diagram, and data processing agreement.

## 5. Production Access

Production access requests are reviewed through MGL's security workflow. The workflow has 14 gates, including network architecture, identity, logging, vulnerability management, and data handling. A named approver must be assigned for each gate.

## 6. Network and VPC

VPC peering requires a network diagram, firewall rule justification, and a data classification review. Changes to route tables require a change ticket and MGL network team approval.

## 7. Penetration Testing

An annual external penetration test is required. Additional testing may be requested after material changes. Findings rated critical must be remediated within 7 days; high findings within 30 days.

## 8. Contracting Notes

These requirements apply to all new production workloads. If a requirement is not included in the contracted scope, the vendor must raise a Change Order before onboarding. MGL will not waive requirements for go-live dates.

## 9. Exceptions

Exceptions require the CISO's written approval and compensating controls. Exceptions are valid for six months.
