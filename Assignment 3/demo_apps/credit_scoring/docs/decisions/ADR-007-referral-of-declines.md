# ADR-007: No automatic declines

Date: 2024-09-12. Status: accepted.

## Context

Declining a loan has a significant effect on the applicant. Regulators expect a person to be involved.

## Decision

CreditPilot never declines an application on its own. Applications below the cut-off are referred to an
underwriter, who takes the decision and can overturn any automated outcome.

## Consequences

Underwriters handle about 35% of the applications; pre-approvals remain fully automated.
