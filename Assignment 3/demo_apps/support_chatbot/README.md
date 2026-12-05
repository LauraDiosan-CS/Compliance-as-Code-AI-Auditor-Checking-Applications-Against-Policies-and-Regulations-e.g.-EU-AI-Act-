# HelpBot — customer support assistant

HelpBot answers customer questions about orders, deliveries and returns in the chat widget of the Acme web shop.
It is backed by a large language model (accessed through the Acme LLM gateway) with retrieval over the FAQ
corpus. When HelpBot cannot help, or when the customer asks for it, the conversation is handed over to a human
support agent.

HelpBot does not take decisions about customers: refunds, returns and account changes are always handled by
human agents.

## Components

- `src/helpbot/server.py` — chat API used by the web shop widget
- `src/helpbot/llm.py` — calls to the LLM gateway, retrieval over the FAQ corpus
- `src/helpbot/interaction_log.py` — interaction log with personal data redacted
- `src/helpbot/templates/chat.html` — chat widget
- `config/helpbot.yaml` — runtime configuration (including the AI answers switch)
- `infra/` — AWS infrastructure (Terraform), `k8s/` — Kubernetes deployment
