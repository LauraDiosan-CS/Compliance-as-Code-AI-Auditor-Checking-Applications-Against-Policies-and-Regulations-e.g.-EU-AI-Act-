# Compliance audit — Cloud security baseline checklist (CIS-inspired)

**Application:** `hr_screening` (20 files) · **Policy:** `security_baseline_checklist` (7 clauses) · **Audit:** `3ab7c1c4daed` · **Date:** 2026-11-29T13:43:50+00:00 · **Auditor:** compliance-auditor 0.1.0 · **LLM:** none (deterministic baseline)

> **4 finding(s)**: 4 non-compliant, 0 gap(s); 3 compliant; 0 need human review; 0 not applicable.

## System profile

| Risk tier | Basis | Interacts with people | Generates content | Personal data | Automated decisions | Determined by |
| --- | --- | --- | --- | --- | --- | --- |
| **high** | Annex III point 4: employment, recruitment and screening of job applications | False | False | True | True | heuristic |

Keyword detector over the repository documentation and code: Annex III point 4: employment, recruitment and screening of job applications

Evidence:
- `README.md:1` — # TalentRank — AI-assisted candidate screening

## Summary

| Status | Requirements |
| --- | --- |
| ❌ non-compliant | 4 |
| ⚠️ gap | 0 |
| ❔ insufficient evidence | 0 |
| ✅ compliant | 3 |
| ➖ not applicable | 0 |
| ⏸ not assessed | 0 |

## Traceability matrix

| Requirement | Title | Status | Evidence or gap | Checked by |
| --- | --- | --- | --- | --- |
| SEC-01 | Storage encrypted at rest | ❌ non-compliant | `infra/main.tf:53` | rule: rego.storage_encryption |
| SEC-02 | No public object storage | ✅ compliant | `infra/main.tf:19` | rule: rego.no_public_storage |
| SEC-03 | No unrestricted ingress | ❌ non-compliant | `infra/main.tf:68`, `infra/main.tf:54` | rule: rego.no_open_ingress, rego.db_not_public |
| SEC-04 | Non-root containers | ✅ compliant | `k8s/deployment.yaml:17`, `Dockerfile:8` | rule: rego.k8s_non_root, rego.docker_non_root |
| SEC-05 | No hard-coded secrets | ❌ non-compliant | `config/settings.py:6` | rule: yaml.no_hardcoded_secrets |
| SEC-06 | Log retention | ❌ non-compliant | `infra/main.tf:74` | rule: rego.log_retention |
| SEC-07 | Encryption in transit | ✅ compliant | `infra/main.tf:93` | rule: rego.tls_in_transit |

## Findings (4)

### ❌ non-compliant — SEC-01: Storage encrypted at rest

**Requirement:** Object storage buckets and databases are encrypted at rest.  
**Source:** Cloud security baseline checklist (CIS-inspired), SEC-01  
**Checked by:** rule: rego.storage_encryption, confidence 1.00  

> Object storage buckets and databases are encrypted at rest.

**Rationale:** aws_db_instance.applicants storage_encrypted = false

**Evidence:**
- `infra/main.tf:53`
  ```
  storage_encrypted           = false
  ```

**Deterministic checks:**
- `rego.storage_encryption` (rego): fail — aws_db_instance.applicants storage_encrypted = false

### ❌ non-compliant — SEC-03: No unrestricted ingress

**Requirement:** Security groups do not accept traffic from 0.0.0.0/0 except HTTP/HTTPS.  
**Source:** Cloud security baseline checklist (CIS-inspired), SEC-03  
**Checked by:** rule: rego.no_open_ingress, rego.db_not_public, confidence 1.00  

> Security groups do not accept traffic from 0.0.0.0/0 except HTTP/HTTPS.

**Rationale:** aws_security_group.db allows ports 5432-5432 from the whole internet | aws_db_instance.applicants is publicly accessible

**Evidence:**
- `infra/main.tf:68`
  ```
  cidr_blocks = ["0.0.0.0/0"]
  ```
- `infra/main.tf:54`
  ```
  publicly_accessible         = true
  ```

**Deterministic checks:**
- `rego.no_open_ingress` (rego): fail — aws_security_group.db allows ports 5432-5432 from the whole internet
- `rego.db_not_public` (rego): fail — aws_db_instance.applicants is publicly accessible

### ❌ non-compliant — SEC-05: No hard-coded secrets

**Requirement:** Source code and configuration contain no hard-coded credentials.  
**Source:** Cloud security baseline checklist (CIS-inspired), SEC-05  
**Checked by:** rule: yaml.no_hardcoded_secrets, confidence 1.00  

> Source code and configuration contain no hard-coded credentials.

**Rationale:** No hard-coded secrets: 1 forbidden match(es)

**Evidence:**
- `config/settings.py:6`
  ```
  EMAIL_API_KEY = "tr_live_9f8e7d6c5b4a39281706"
  ```

**Deterministic checks:**
- `yaml.no_hardcoded_secrets` (yaml): fail — No hard-coded secrets: 1 forbidden match(es)

### ❌ non-compliant — SEC-06: Log retention

**Requirement:** Application and audit logs are retained for at least 180 days.  
**Source:** Cloud security baseline checklist (CIS-inspired), SEC-06  
**Checked by:** rule: rego.log_retention, confidence 1.00  

> Application and audit logs are retained for at least 180 days.

**Rationale:** aws_cloudwatch_log_group.decisions keeps logs for 30 days (minimum 180)

**Evidence:**
- `infra/main.tf:74`
  ```
  retention_in_days = 30
  ```

**Deterministic checks:**
- `rego.log_retention` (rego): fail — aws_cloudwatch_log_group.decisions keeps logs for 30 days (minimum 180)

## Compliant requirements (3)

### ✅ compliant — SEC-02: No public object storage

**Requirement:** Object storage buckets block all public access and use no public ACLs.  
**Source:** Cloud security baseline checklist (CIS-inspired), SEC-02  
**Checked by:** rule: rego.no_public_storage, confidence 1.00  

> Object storage buckets block all public access and use no public ACLs.

**Rationale:** aws_s3_bucket.cv_uploads blocks all public access

**Evidence:**
- `infra/main.tf:19`
  ```
  resource "aws_s3_bucket" "cv_uploads" {
  ```

**Deterministic checks:**
- `rego.no_public_storage` (rego): pass — aws_s3_bucket.cv_uploads blocks all public access

### ✅ compliant — SEC-04: Non-root containers

**Requirement:** Container images and Kubernetes workloads run as a non-root user.  
**Source:** Cloud security baseline checklist (CIS-inspired), SEC-04  
**Checked by:** rule: rego.k8s_non_root, rego.docker_non_root, confidence 1.00  

> Container images and Kubernetes workloads run as a non-root user.

**Rationale:** Deployment/talentrank-api container api runs as non-root | Dockerfile runs as USER app

**Evidence:**
- `k8s/deployment.yaml:17`
  ```
  runAsNonRoot: true
  ```
- `Dockerfile:8`
  ```
  USER app
  ```

**Deterministic checks:**
- `rego.k8s_non_root` (rego): pass — Deployment/talentrank-api container api runs as non-root
- `rego.docker_non_root` (rego): pass — Dockerfile runs as USER app

### ✅ compliant — SEC-07: Encryption in transit

**Requirement:** Public endpoints only accept TLS (HTTPS) connections.  
**Source:** Cloud security baseline checklist (CIS-inspired), SEC-07  
**Checked by:** rule: rego.tls_in_transit, confidence 1.00  

> Public endpoints only accept TLS (HTTPS) connections.

**Rationale:** aws_lb_listener.https protocol HTTPS

**Evidence:**
- `infra/main.tf:93`
  ```
  protocol          = "HTTPS"
  ```

**Deterministic checks:**
- `rego.tls_in_transit` (rego): pass — aws_lb_listener.https protocol HTTPS

## Audit trail

- Policy file `C:\Users\Oana\Desktop\AML\Compliance-as-Code-AI-Auditor-Checking-Applications-Against-Policies-and-Regulations-e.g.-EU-AI-Act-\policies\security_baseline_checklist.yaml` sha256 `0c1b2872d777cf04…`; application fingerprint `082548c364e1d340…` (sha256 over all files).
- Settings: {"max_steps": 3, "max_attempts": 2, "critic": true, "critic_all": false, "analyst_batch": 4, "max_evidence": 8, "evidence_chars": 7000, "think_judge": false, "rules_loaded": 41}
- LLM usage: 0 calls (0 failed, 0 invalid replies), 0 prompt + 0 completion tokens, 0s; per agent: {}; deterministic fallbacks: {}.
- Total audit time: 0.2s.

<details><summary>Per-requirement agent trace</summary>

- **SEC-01**: rule_mapper (rules ['rego.storage_encryption'] (explicit)) → rule_engine (rego.storage_encryption=fail) → citation_verifier (accepted)
- **SEC-02**: rule_mapper (rules ['rego.no_public_storage'] (explicit)) → rule_engine (rego.no_public_storage=pass) → citation_verifier (accepted)
- **SEC-03**: rule_mapper (rules ['rego.no_open_ingress', 'rego.db_not_public'] (explicit)) → rule_engine (rego.no_open_ingress=fail; rego.db_not_public=fail) → citation_verifier (accepted)
- **SEC-04**: rule_mapper (rules ['rego.k8s_non_root', 'rego.docker_non_root'] (explicit)) → rule_engine (rego.k8s_non_root=pass; rego.docker_non_root=pass) → citation_verifier (accepted)
- **SEC-05**: rule_mapper (rules ['yaml.no_hardcoded_secrets'] (explicit)) → rule_engine (yaml.no_hardcoded_secrets=fail) → citation_verifier (accepted)
- **SEC-06**: rule_mapper (rules ['rego.log_retention'] (explicit)) → rule_engine (rego.log_retention=fail) → citation_verifier (accepted)
- **SEC-07**: rule_mapper (rules ['rego.tls_in_transit'] (explicit)) → rule_engine (rego.tls_in_transit=pass) → citation_verifier (accepted)

</details>
