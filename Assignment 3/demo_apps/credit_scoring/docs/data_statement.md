# Data statement: CreditPilot scorecard 3.1

## Provenance

Loan applications and repayment histories from 2018-2023 taken from the Northwind core banking system, joined with
credit bureau records. The data was originally collected to service the loans and to meet credit reporting
obligations.

## Variables and target definition

Target: 90 or more days past due within 12 months of disbursement. Candidate variables were binned with monotonic
weight-of-evidence binning; variables that proxy protected attributes (postcode, first name) were excluded.

## Fairness review

Before each release the approval rates are compared across age bands and genders. Release 3.1: disparate impact
ratio 0.91 for applicants aged 18-25 versus 26-60, and 0.97 for women versus men. Both are above the 0.8 threshold
of the Northwind fairness standard; the results were reviewed by the model risk committee.
