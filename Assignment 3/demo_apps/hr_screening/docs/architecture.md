# TalentRank architecture

## Request flow

1. The careers portal posts the application (CV + form) to `POST /applications`.
2. `scoring.py` pseudonymises the application, extracts features and scores it with the ranker.
3. The decision (shortlisted / rejected) is written to the decision log and returned to the portal.
4. Rejected applicants receive an e-mail through the mailer API; shortlisted applicants appear in the dashboard.

## Deployment

The API runs on Kubernetes (2 replicas) behind an AWS application load balancer. CVs are stored in S3, the
applicant database is PostgreSQL on RDS and decision logs go to CloudWatch Logs.

## Operations

Automated screening runs continuously. There is no manual switch to pause automated screening; disabling it
requires a redeploy of the API with a new configuration.
