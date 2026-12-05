# Northwind Bank — Model Risk Management Standard (MRM-2025)

Scope: all scoring models used in retail lending. Each control has an identifier that findings must reference.

## A. Traceability

- **MRM-01** Each scoring outcome shall leave a durable trace recording when it was produced and by which scorecard release.
- **MRM-02** Decision traces shall be preserved for no less than half a year.

## B. Human control

- **MRM-03** Credit officers shall be able to overturn any automated outcome.
- **MRM-04** Operations staff shall be able to suspend automated scoring at short notice, falling back to manual underwriting.

## C. Model documentation

- **MRM-05** Model documentation shall describe the release that is currently in production.
- **MRM-06** Discrimination testing across protected groups shall be performed before each release and its results recorded.

## D. Technical safeguards

- **MRM-07** Credentials shall not be embedded in the codebase.
- **MRM-08** Workloads shall not execute with superuser privileges.
- **MRM-09** Customer identifiers in operational telemetry shall be pseudonymous.
- **MRM-10** Data stores holding customer information shall not accept connections from the open internet.
