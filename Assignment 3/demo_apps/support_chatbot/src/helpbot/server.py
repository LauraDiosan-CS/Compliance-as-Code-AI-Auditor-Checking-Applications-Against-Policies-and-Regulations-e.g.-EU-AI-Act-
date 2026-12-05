"""HelpBot chat API (Flask)."""
import os
import uuid

from flask import Flask, jsonify, request

from .config import load_config
from .interaction_log import log_interaction
from .llm import answer_question

app = Flask(__name__)
config = load_config()
LLM_API_KEY = os.environ["LLM_GATEWAY_API_KEY"]


@app.post("/chat")
def chat():
    payload = request.get_json()
    session_id = payload.get("session_id") or str(uuid.uuid4())
    if not config["ai_answers_enabled"]:
        return jsonify({"handover": True, "message": "Connecting you to a support agent."})
    answer = answer_question(payload["message"], api_key=LLM_API_KEY)
    log_interaction(session_id, payload["message"], answer, config["version"])
    response = jsonify({"answer": answer, "ai_generated": True, "model_version": config["version"]})
    response.headers["X-AI-Generated"] = "true"
    return response


@app.post("/handover")
def handover():
    payload = request.get_json()
    return jsonify({"handover": True, "queue": "human-support", "session_id": payload["session_id"]})
