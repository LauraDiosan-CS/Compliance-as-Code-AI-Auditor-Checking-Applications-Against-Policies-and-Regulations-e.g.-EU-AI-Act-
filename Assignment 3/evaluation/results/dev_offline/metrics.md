# Evaluation: dev_offline

| Metric | Value |
| --- | --- |
| Ground-truth clauses | 118 (matched 100.0%) |
| Verdict accuracy | 0.966 |
| Macro-F1 (statuses) | 0.981 |
| Finding detection P / R / F1 | 0.939 / 0.939 / 0.939 |
| Applicability P / R | 1.000 / 1.000 |
| Insufficient-evidence rate | 0.000 |
| Evidence recall file / line (n=70) | 0.986 / 0.971 |
| LLM citations proposed / verified / relocated / rejected | 0 / 0 / 0 / 0 |
| Citation precision / hallucination rate | - / - |
| Risk tier accuracy / profile flag accuracy | 1.000 / 1.000 |
| LLM calls (per audited requirement) | 0 (0.0) |
| Tokens prompt / completion | 0 / 0 |
| Deterministic fallbacks | {} |
| Total time | 2 s |

## Per status

| Status | Precision | Recall | F1 | Support |
| --- | --- | --- | --- | --- |
| compliant | 0.961 | 0.961 | 0.961 | 51 |
| non_compliant | 0.926 | 0.926 | 0.926 | 27 |
| gap | 1.000 | 1.000 | 1.000 | 6 |
| insufficient_evidence | 1.000 | 1.000 | 1.000 | 1 |
| not_applicable | 1.000 | 1.000 | 1.000 | 18 |
| not_assessed | 1.000 | 1.000 | 1.000 | 15 |

## Per case

| Case | Clauses | Accuracy | Findings F1 | LLM calls | Time (s) |
| --- | --- | --- | --- | --- | --- |
| hr_screening/eu_ai_act_core | 18 | 1.000 | 1.000 | 0 | 0 |
| hr_screening/gdpr_core | 11 | 0.909 | 0.941 | 0 | 0 |
| hr_screening/internal_responsible_ai | 14 | 0.786 | 0.824 | 0 | 0 |
| hr_screening/security_baseline_checklist | 7 | 1.000 | 1.000 | 0 | 0 |
| support_chatbot/eu_ai_act_core | 18 | 1.000 | 0.000 | 0 | 0 |
| support_chatbot/gdpr_core | 11 | 1.000 | 0.000 | 0 | 0 |
| support_chatbot/internal_responsible_ai | 14 | 1.000 | 1.000 | 0 | 0 |
| support_chatbot/security_baseline_checklist | 7 | 1.000 | 1.000 | 0 | 0 |
| citizen_score/eu_ai_act_core | 18 | 1.000 | 1.000 | 0 | 0 |

## Errors

| Case | Clause | Expected (accepted) | Predicted | Method |
| --- | --- | --- | --- | --- |
| hr_screening/gdpr_core | Art. 25(1) | compliant, insufficient_evidence | non_compliant | heuristic |
| hr_screening/internal_responsible_ai | RAI-01 | compliant | non_compliant | rule |
| hr_screening/internal_responsible_ai | RAI-09 | gap, non_compliant | compliant | rule |
| hr_screening/internal_responsible_ai | RAI-13 | non_compliant | compliant | heuristic |
