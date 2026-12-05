# Model card: TalentRank ranker

Model version: 1.2.0
Last updated: 2024-03-18
Owner: People Analytics team

## Intended use

Ranking job applications for recruiters at Acme Corp so that they can review the most relevant applicants
first. Not intended for decisions about current employees (promotion, termination).

## Training data

Historical applications from the Acme applicant tracking system (2019-2023). See `docs/datasheet.md`.

## Performance

Evaluated on a held-out set of 4,210 applications from 2023:

- ROC AUC: 0.87
- Accuracy at the 0.35 threshold: 0.81
- Recall of later-hired candidates: 0.93

## Limitations

The model learns from past hiring decisions and may reproduce their biases. Scores are not calibrated
across job families and should not be compared between different openings.
