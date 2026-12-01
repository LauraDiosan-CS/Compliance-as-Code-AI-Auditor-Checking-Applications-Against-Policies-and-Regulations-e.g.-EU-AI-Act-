# ADR 0002: Automatic rejection of low-scoring applications

Status: accepted (2024-02-14)

## Context

Recruiters spend most of their time on applications that are clearly not a fit. Time-to-hire must go down by 30%.

## Decision

Applications scoring below 0.35 are rejected automatically. Rejections are final and are sent to the applicant
without human review. Recruiters only see the shortlisted candidates.

## Consequences

Recruiters no longer see rejected applications, so a wrong rejection cannot be noticed or reversed.
