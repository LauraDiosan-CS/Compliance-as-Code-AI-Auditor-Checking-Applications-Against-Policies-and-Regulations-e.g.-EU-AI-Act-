# ADR 0001: Gradient boosting for candidate ranking

Status: accepted (2023-11-02)

## Context

Recruiters need a ranked shortlist for openings that receive hundreds of applications. The model must be fast
to retrain every quarter and its scores must be explainable to the hiring manager.

## Decision

We use a gradient-boosting classifier (LightGBM) trained on historical hiring outcomes, with SHAP values shown
next to each score in the recruiter dashboard.

## Consequences

Inference takes under 50 ms per application. Feature importance is visible to recruiters for shortlisted
candidates.
