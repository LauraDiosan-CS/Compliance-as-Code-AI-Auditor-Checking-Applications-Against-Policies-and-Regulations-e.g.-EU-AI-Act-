# Compliance audit — Cloud security baseline checklist (CIS-inspired)

**Application:** `support_chatbot` (21 files) · **Policy:** `security_baseline_checklist` (7 clauses) · **Audit:** `3a9d71959a34` · **Date:** 2026-11-29T13:43:51+00:00 · **Auditor:** compliance-auditor 0.1.0 · **LLM:** none (deterministic baseline)

> **1 finding(s)**: 1 non-compliant, 0 gap(s); 6 compliant; 0 need human review; 0 not applicable.

## System profile

| Risk tier | Basis | Interacts with people | Generates content | Personal data | Automated decisions | Determined by |
| --- | --- | --- | --- | --- | --- | --- |
| **limited** | Art. 50: interacts with people or generates synthetic content | True | True | True | False | heuristic |

Keyword detector over the repository documentation and code: Art. 50: interacts with people or generates synthetic content

Evidence:
- `README.md:3` — HelpBot answers customer questions about orders, deliveries and returns in the chat widget of the Acme web shop.
- `README.md:4` — It is backed by a large language model (accessed through the Acme LLM gateway) with retrieval over the FAQ

## Summary

| Status | Requirements |
| --- | --- |
| ❌ non-compliant | 1 |
| ⚠️ gap | 0 |
| ❔ insufficient evidence | 0 |
| ✅ compliant | 6 |
| ➖ not applicable | 0 |
| ⏸ not assessed | 0 |

## Traceability matrix

| Requirement | Title | Status | Evidence or gap | Checked by |
| --- | --- | --- | --- | --- |
| SEC-01 | Storage encrypted at rest | ✅ compliant | `infra/main.tf:19` | rule: rego.storage_encryption |
| SEC-02 | No public object storage | ✅ compliant | `infra/main.tf:19` | rule: rego.no_public_storage |
| SEC-03 | No unrestricted ingress | ✅ compliant | `infra/main.tf:64` | rule: rego.no_open_ingress |
| SEC-04 | Non-root containers | ❌ non-compliant | `k8s/deployment.yaml:28`, `Dockerfile:1` | rule: rego.k8s_non_root, rego.docker_non_root |
| SEC-05 | No hard-coded secrets | ✅ compliant | no verifiable evidence | rule: yaml.no_hardcoded_secrets |
| SEC-06 | Log retention | ✅ compliant | `infra/main.tf:61` | rule: rego.log_retention |
| SEC-07 | Encryption in transit | ✅ compliant | `infra/main.tf:94` | rule: rego.tls_in_transit |

## Findings (1)

### ❌ non-compliant — SEC-04: Non-root containers

**Requirement:** Container images and Kubernetes workloads run as a non-root user.  
**Source:** Cloud security baseline checklist (CIS-inspired), SEC-04  
**Checked by:** rule: rego.k8s_non_root, rego.docker_non_root, confidence 1.00  

> Container images and Kubernetes workloads run as a non-root user.

**Rationale:** Deployment/helpbot container helpbot runs as root (runAsUser: 0) | the final stage of Dockerfile never sets USER, so the container runs as root

**Evidence:**
- `k8s/deployment.yaml:28`
  ```
  runAsUser: 0
  ```
- `Dockerfile:1`
  ```
  FROM python:3.12-slim
  ```

**Deterministic checks:**
- `rego.k8s_non_root` (rego): fail — Deployment/helpbot container helpbot runs as root (runAsUser: 0)
- `rego.docker_non_root` (rego): fail — the final stage of Dockerfile never sets USER, so the container runs as root

## Compliant requirements (6)

### ✅ compliant — SEC-01: Storage encrypted at rest

**Requirement:** Object storage buckets and databases are encrypted at rest.  
**Source:** Cloud security baseline checklist (CIS-inspired), SEC-01  
**Checked by:** rule: rego.storage_encryption, confidence 1.00  

> Object storage buckets and databases are encrypted at rest.

**Rationale:** aws_s3_bucket.transcripts has server-side encryption

**Evidence:**
- `infra/main.tf:19`
  ```
  resource "aws_s3_bucket" "transcripts" {
  ```

**Deterministic checks:**
- `rego.storage_encryption` (rego): pass — aws_s3_bucket.transcripts has server-side encryption

### ✅ compliant — SEC-02: No public object storage

**Requirement:** Object storage buckets block all public access and use no public ACLs.  
**Source:** Cloud security baseline checklist (CIS-inspired), SEC-02  
**Checked by:** rule: rego.no_public_storage, confidence 1.00  

> Object storage buckets block all public access and use no public ACLs.

**Rationale:** aws_s3_bucket.transcripts blocks all public access

**Evidence:**
- `infra/main.tf:19`
  ```
  resource "aws_s3_bucket" "transcripts" {
  ```

**Deterministic checks:**
- `rego.no_public_storage` (rego): pass — aws_s3_bucket.transcripts blocks all public access

### ✅ compliant — SEC-03: No unrestricted ingress

**Requirement:** Security groups do not accept traffic from 0.0.0.0/0 except HTTP/HTTPS.  
**Source:** Cloud security baseline checklist (CIS-inspired), SEC-03  
**Checked by:** rule: rego.no_open_ingress, confidence 1.00  

> Security groups do not accept traffic from 0.0.0.0/0 except HTTP/HTTPS.

**Rationale:** aws_security_group.lb has no unrestricted non-web ingress

**Evidence:**
- `infra/main.tf:64`
  ```
  resource "aws_security_group" "lb" {
  ```

**Deterministic checks:**
- `rego.no_open_ingress` (rego): pass — aws_security_group.lb has no unrestricted non-web ingress
- `rego.db_not_public` (rego): inconclusive — Databases are not publicly accessible: no matching resources to check

### ✅ compliant — SEC-05: No hard-coded secrets

**Requirement:** Source code and configuration contain no hard-coded credentials.  
**Source:** Cloud security baseline checklist (CIS-inspired), SEC-05  
**Checked by:** rule: yaml.no_hardcoded_secrets, confidence 1.00  

> Source code and configuration contain no hard-coded credentials.

**Rationale:** No hard-coded secrets: no forbidden match in 10 file(s)

**Deterministic checks:**
- `yaml.no_hardcoded_secrets` (yaml): pass — No hard-coded secrets: no forbidden match in 10 file(s)

### ✅ compliant — SEC-06: Log retention

**Requirement:** Application and audit logs are retained for at least 180 days.  
**Source:** Cloud security baseline checklist (CIS-inspired), SEC-06  
**Checked by:** rule: rego.log_retention, confidence 1.00  

> Application and audit logs are retained for at least 180 days.

**Rationale:** aws_cloudwatch_log_group.interactions keeps logs for 365 days (minimum 180)

**Evidence:**
- `infra/main.tf:61`
  ```
  retention_in_days = 365
  ```

**Deterministic checks:**
- `rego.log_retention` (rego): pass — aws_cloudwatch_log_group.interactions keeps logs for 365 days (minimum 180)

### ✅ compliant — SEC-07: Encryption in transit

**Requirement:** Public endpoints only accept TLS (HTTPS) connections.  
**Source:** Cloud security baseline checklist (CIS-inspired), SEC-07  
**Checked by:** rule: rego.tls_in_transit, confidence 1.00  

> Public endpoints only accept TLS (HTTPS) connections.

**Rationale:** aws_lb_listener.https protocol HTTPS

**Evidence:**
- `infra/main.tf:94`
  ```
  protocol          = "HTTPS"
  ```

**Deterministic checks:**
- `rego.tls_in_transit` (rego): pass — aws_lb_listener.https protocol HTTPS

## Audit trail

- Policy file `C:\Users\Oana\Desktop\AML\Compliance-as-Code-AI-Auditor-Checking-Applications-Against-Policies-and-Regulations-e.g.-EU-AI-Act-\policies\security_baseline_checklist.yaml` sha256 `0c1b2872d777cf04…`; application fingerprint `d55061359011dcf5…` (sha256 over all files).
- Settings: {"max_steps": 3, "max_attempts": 2, "critic": true, "critic_all": false, "analyst_batch": 4, "max_evidence": 8, "evidence_chars": 7000, "think_judge": false, "rules_loaded": 41}
- LLM usage: 0 calls (0 failed, 0 invalid replies), 0 prompt + 0 completion tokens, 0s; per agent: {}; deterministic fallbacks: {}.
- Total audit time: 0.3s.

<details><summary>Per-requirement agent trace</summary>

- **SEC-01**: rule_mapper (rules ['rego.storage_encryption'] (explicit)) → rule_engine (rego.storage_encryption=pass) → citation_verifier (accepted)
- **SEC-02**: rule_mapper (rules ['rego.no_public_storage'] (explicit)) → rule_engine (rego.no_public_storage=pass) → citation_verifier (accepted)
- **SEC-03**: rule_mapper (rules ['rego.no_open_ingress', 'rego.db_not_public'] (explicit)) → rule_engine (rego.no_open_ingress=pass; rego.db_not_public=inconclusive) → citation_verifier (accepted)
- **SEC-04**: rule_mapper (rules ['rego.k8s_non_root', 'rego.docker_non_root'] (explicit)) → rule_engine (rego.k8s_non_root=fail; rego.docker_non_root=fail) → citation_verifier (accepted)
- **SEC-05**: rule_mapper (rules ['yaml.no_hardcoded_secrets'] (explicit)) → rule_engine (yaml.no_hardcoded_secrets=pass) → citation_verifier (accepted)
- **SEC-06**: rule_mapper (rules ['rego.log_retention'] (explicit)) → rule_engine (rego.log_retention=pass) → citation_verifier (accepted)
- **SEC-07**: rule_mapper (rules ['rego.tls_in_transit'] (explicit)) → rule_engine (rego.tls_in_transit=pass) → citation_verifier (accepted)

</details>
