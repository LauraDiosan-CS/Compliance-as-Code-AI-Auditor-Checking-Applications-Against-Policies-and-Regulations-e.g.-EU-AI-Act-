# CivicTrust — resident trust scoring

CivicTrust computes a civic trust score (300-850) for every resident of the municipality from their social media
activity, late payments to public services and complaints filed by neighbours. The score is recalculated every
month.

The score is used to prioritise applications for social housing and to decide on eligibility for discretionary
benefits: residents with a score below 550 are placed at the end of the housing queue and are not eligible for
discretionary benefits.

## Components

- `src/civictrust/score.py` — scoring model
- `src/civictrust/ingest.py` — collection of social media posts and payment records
- `config/sources.yaml` — data sources
