# TalentRank — AI-assisted candidate screening

TalentRank screens and ranks job applications for recruiters at Acme Corp. Applicants upload a CV through the
careers portal; a gradient-boosting model scores every application against the job profile and the ranked
shortlist is shown to recruiters in the TalentRank dashboard.

Applications that score below the rejection threshold (0.35) are rejected automatically and the applicant
receives a rejection e-mail.

## Components

- `src/talentrank/api.py` — REST API used by the careers portal and the recruiter dashboard
- `src/talentrank/scoring.py` — feature extraction and model scoring
- `src/talentrank/audit_log.py` — decision log
- `src/talentrank/notifications.py` — e-mails to applicants
- `infra/` — AWS infrastructure (Terraform)
- `k8s/` — Kubernetes deployment

## Data

CVs and application forms contain personal data (name, e-mail address, phone number, work history,
education). See `PRIVACY.md` and `docs/datasheet.md`.

## Running locally

    pip install -r requirements.txt
    uvicorn talentrank.api:app --reload
