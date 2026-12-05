# CreditPilot system card

Scorecard release: 3.1
Owner: Retail Credit Analytics, Northwind Bank

## Intended purpose

Pre-assessment of consumer loan applications (amounts up to EUR 50,000) at Northwind Bank branches. The outcome
is a recommendation: pre-approval or referral to an underwriter. It is not used for mortgages or business loans.

## Inputs

Net income, debt-to-income ratio, months at current employer, repayment history with Northwind and the credit
bureau score. No variable encodes age, gender, nationality or postcode.

## Performance

On the 2024 out-of-time sample (31,000 applications): Gini 0.62, KS statistic 0.41, approval accuracy at the
cut-off 0.78, population stability index 0.04.

## Known limitations

Thin-file applicants (less than 12 months of credit history) receive less reliable scores and are always
referred to an underwriter.
