# CreditPilot

CreditPilot pre-assesses consumer loan applications for Northwind Bank branches. For every application it
computes a creditworthiness score with a points-based scorecard (version 3.1) from income, existing debt,
repayment history and credit bureau data.

Applications at or above the cut-off are pre-approved; all others are referred to an underwriter, who takes the
final decision. Credit officers see the score, the main reasons and the referral queue in the branch portal.

Code lives in `app/`, configuration in `settings/`, infrastructure (Azure) in `deploy/terraform/` and the Helm
chart values in `deploy/helm/`. Documentation for credit officers is in `docs/underwriter_guide.md`.
