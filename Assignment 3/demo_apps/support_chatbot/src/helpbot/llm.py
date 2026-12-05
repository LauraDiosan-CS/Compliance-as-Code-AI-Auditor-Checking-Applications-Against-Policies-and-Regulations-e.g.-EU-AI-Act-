"""Calls to the Acme LLM gateway with retrieval over the FAQ corpus."""
import requests

from .config import load_config
from .retrieval import top_faq_passages

SYSTEM_PROMPT = (
    "You are HelpBot, the AI assistant of the Acme web shop. Answer only questions about orders, deliveries and "
    "returns, using the FAQ passages provided. Never claim to be a human. If you are unsure, offer a human agent."
)


def answer_question(question: str, api_key: str) -> str:
    config = load_config()
    passages = top_faq_passages(question, k=4)
    response = requests.post(
        f"{config['llm_gateway_url']}/chat/completions",
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "model": "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT + "\n\nFAQ:\n" + "\n".join(passages)},
                {"role": "user", "content": question},
            ],
            "temperature": 0.2,
        },
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]
