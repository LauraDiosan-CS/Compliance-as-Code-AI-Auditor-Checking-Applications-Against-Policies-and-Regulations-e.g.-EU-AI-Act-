# Model risk assessment — CreditPilot 3.1

## Identified risks

1. Unfair outcomes for groups under-represented in the historical data.
2. Score drift when the economic situation changes.
3. Over-reliance of credit officers on the recommendation.

## Controls and mitigations

Fairness review before each release (see `docs/data_statement.md`), monthly population stability monitoring,
mandatory referral of thin-file applicants and of every application below the cut-off.

## Review cadence

The assessment is reviewed quarterly by the model risk committee and whenever a new scorecard release is planned.

## Data protection impact assessment

A data protection impact assessment of the scoring was carried out with the Data Protection Officer on
2025-01-20 and is reviewed together with this assessment.
