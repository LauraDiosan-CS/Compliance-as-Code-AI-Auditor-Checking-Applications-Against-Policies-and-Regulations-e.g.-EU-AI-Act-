# Acme Corp — Responsible AI and Engineering Policy (v2.1)

Applies to every AI-enabled product built or operated by Acme Corp. Owner: AI Governance Board.
Each requirement has an identifier that audits and exceptions must refer to.

## 1. Record keeping

- **RAI-01** Every automated decision made by an AI model must be written to an audit log that records the timestamp, the model version and the decision.
- **RAI-02** Audit logs must be retained for at least 180 days.

## 2. Human oversight

- **RAI-03** A designated human reviewer must be able to override or reverse any individual automated decision made by an AI model.
- **RAI-04** Every production AI service must have a kill switch (feature flag or configuration setting) that disables automated decisions or AI answers without a redeploy.

## 3. Transparency

- **RAI-05** User-facing AI features must tell users that they are interacting with an AI system.
- **RAI-06** AI-generated content returned by an API must carry a machine-readable marker, for example an `ai_generated` field or an `X-AI-Generated` header.

## 4. Documentation

- **RAI-07** Each model must have a model card with the sections Intended use, Limitations, Training data and Performance.
- **RAI-08** The model card must match the model version deployed in production.
- **RAI-09** Every dataset used to train or ground a model must be described by a datasheet that documents its origin, its collection process and its known biases.

## 5. Security and privacy

- **RAI-10** Secrets (API keys, passwords, tokens) must never be hard-coded in source code or configuration; they must come from a secret store or from environment variables.
- **RAI-11** Containers must not run as root.
- **RAI-12** Storage holding personal data must be encrypted at rest.
- **RAI-13** Personal data (names, e-mail addresses, phone numbers) must not be written to application logs in clear text.
- **RAI-14** Databases must not be reachable from the public internet.
