# Model card: HelpBot

Model version: helpbot-1.4.0
Base model: gpt-4o-mini (third-party model, accessed through the Acme LLM gateway)
Last updated: 2025-03-10

## Intended use

Answering customer questions about orders, deliveries and returns, grounded in the Acme FAQ corpus. Not intended
for legal, medical or financial advice, and never used to decide on refunds or account changes.

## Training data

HelpBot is not trained or fine-tuned by Acme. Answers are grounded in the FAQ corpus described in
`docs/datasheet_faq_corpus.md`.

## Performance

Offline evaluation on 600 real support questions (February 2025): answer correctness 91%, hallucination rate
2.3%, hand-over precision 0.95.

## Limitations

HelpBot can give outdated answers when the FAQ corpus is not refreshed and it only supports English and German.
