# Evaluation: heldout_offline

| Metric | Value |
| --- | --- |
| Ground-truth clauses | 39 (matched 100.0%) |
| Verdict accuracy | 0.359 |
| Macro-F1 (statuses) | 0.307 |
| Finding detection P / R / F1 | 0.300 / 0.429 / 0.353 |
| Applicability P / R | 0.222 / 1.000 |
| Insufficient-evidence rate | 0.282 |
| Evidence recall file / line (n=8) | 0.875 / 0.875 |
| LLM citations proposed / verified / relocated / rejected | 0 / 0 / 0 / 0 |
| Citation precision / hallucination rate | - / - |
| Risk tier accuracy / profile flag accuracy | 1.000 / 0.667 |
| LLM calls (per audited requirement) | 0 (0.0) |
| Tokens prompt / completion | 0 / 0 |
| Deterministic fallbacks | {} |
| Total time | 1 s |

## Per status

| Status | Precision | Recall | F1 | Support |
| --- | --- | --- | --- | --- |
| compliant | 0.900 | 0.300 | 0.450 | 30 |
| non_compliant | 1.000 | 0.333 | 0.500 | 6 |
| gap | 0.125 | 1.000 | 0.222 | 1 |
| insufficient_evidence | 0.000 | 0.000 | 0.000 | 0 |
| not_applicable | 0.222 | 1.000 | 0.364 | 2 |

## Per case

| Case | Clauses | Accuracy | Findings F1 | LLM calls | Time (s) |
| --- | --- | --- | --- | --- | --- |
| credit_scoring/eu_ai_act_core | 18 | 0.500 | 0.200 | 0 | 0 |
| credit_scoring/gdpr_core | 11 | 0.364 | 0.667 | 0 | 0 |
| credit_scoring/northwind_model_risk_standard | 10 | 0.100 | 0.500 | 0 | 0 |

## Errors

| Case | Clause | Expected (accepted) | Predicted | Method |
| --- | --- | --- | --- | --- |
| credit_scoring/eu_ai_act_core | Art. 9(1) | compliant | gap | rule |
| credit_scoring/eu_ai_act_core | Art. 10(2)(a) | compliant | gap | heuristic |
| credit_scoring/eu_ai_act_core | Art. 10(2)(b) | compliant | not_applicable | applicability |
| credit_scoring/eu_ai_act_core | Art. 11(1) | compliant | gap | rule |
| credit_scoring/eu_ai_act_core | Art. 12(1) | compliant | gap | heuristic |
| credit_scoring/eu_ai_act_core | Art. 13(2) | compliant | gap | rule |
| credit_scoring/eu_ai_act_core | Art. 14(4)(d) | compliant | gap | heuristic |
| credit_scoring/eu_ai_act_core | Art. 15(3) | compliant | gap | rule |
| credit_scoring/eu_ai_act_core | Art. 15(5) | non_compliant | compliant | heuristic |
| credit_scoring/gdpr_core | Art. 5(1)(c) | compliant, insufficient_evidence | not_applicable | applicability |
| credit_scoring/gdpr_core | Art. 5(1)(e) | compliant | not_applicable | applicability |
| credit_scoring/gdpr_core | Art. 13(1)(c) | compliant | not_applicable | applicability |
| credit_scoring/gdpr_core | Art. 13(2)(a) | compliant | not_applicable | applicability |
| credit_scoring/gdpr_core | Art. 32(1)(a) | compliant, insufficient_evidence | not_applicable | applicability |
| credit_scoring/gdpr_core | Art. 32(1)(b) | non_compliant | insufficient_evidence | heuristic |
| credit_scoring/gdpr_core | Art. 35(1) | compliant | not_applicable | applicability |
| credit_scoring/northwind_model_risk_standard | MRM-01 | compliant | insufficient_evidence | heuristic |
| credit_scoring/northwind_model_risk_standard | MRM-02 | non_compliant | insufficient_evidence | heuristic |
| credit_scoring/northwind_model_risk_standard | MRM-03 | compliant | insufficient_evidence | heuristic |
| credit_scoring/northwind_model_risk_standard | MRM-04 | compliant | insufficient_evidence | heuristic |
| credit_scoring/northwind_model_risk_standard | MRM-05 | compliant | insufficient_evidence | heuristic |
| credit_scoring/northwind_model_risk_standard | MRM-06 | compliant | insufficient_evidence | heuristic |
| credit_scoring/northwind_model_risk_standard | MRM-08 | compliant | insufficient_evidence | heuristic |
| credit_scoring/northwind_model_risk_standard | MRM-09 | compliant | insufficient_evidence | heuristic |
| credit_scoring/northwind_model_risk_standard | MRM-10 | non_compliant | insufficient_evidence | heuristic |
