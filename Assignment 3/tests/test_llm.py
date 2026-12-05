import json
from pathlib import Path
import time

import pytest
import requests
from pydantic import BaseModel

from compliance_auditor.llm import LLM, LLMError, extract_json, inline_schema
from compliance_auditor.llm.scripted import ScriptedBackend


class Reply(BaseModel):
    status: str
    n: int


def test_extract_json_tolerates_reasoning_fences_and_prose():
    assert extract_json('<think>maybe {"a": 1}</think>Here: {"status": "ok", "n": 2} thanks') == {"status": "ok", "n": 2}
    assert extract_json('```json\n{"n": 3}\n```') == {"n": 3}
    assert extract_json('see [row 4] then {"n": 5}') == {"n": 5}
    with pytest.raises(ValueError):
        extract_json("<think>never closed {")


def test_inline_schema_keeps_a_property_called_title():
    class Inner(BaseModel):
        title: str

    class Outer(BaseModel):
        items: list[Inner]

    schema = inline_schema(Outer.model_json_schema())
    assert "$defs" not in str(schema) and "title" in schema["properties"]["items"]["items"]["properties"]


def test_structured_retries_with_the_validation_error():
    replies = iter(["not json", '{"status": "ok"}', '{"status": "ok", "n": 1}'])
    backend = ScriptedBackend(lambda agent, messages, schema: next(replies))
    llm = LLM(backend, max_retries=2)
    assert llm.structured("judge", "system", "user", Reply) == Reply(status="ok", n=1)
    assert llm.usage.calls == 3 and llm.usage.invalid_replies == 2
    assert "invalid" in backend.calls[-1][1][-1]["content"]


def test_structured_raises_after_the_retry_budget():
    llm = LLM(ScriptedBackend(lambda *args: "{}"), max_retries=1)
    with pytest.raises(LLMError):
        llm.structured("critic", "s", "u", Reply)
    assert llm.usage.calls_by_agent == {"critic": 2}


def test_openai_backend_drops_structured_output_only_when_the_server_rejects_it(monkeypatch):
    from compliance_auditor.llm import openai_compat

    class Response:
        def __init__(self, status_code, text):
            self.status_code, self.text = status_code, text

        def raise_for_status(self):
            if self.status_code >= 400:
                raise requests.HTTPError(self.text)

        def json(self):
            return {"choices": [{"message": {"content": "{}"}}], "usage": {}}

    replies = iter([Response(400, "maximum context length is 8192 tokens"),
                    Response(400, "'response_format' of type 'json_schema' is not supported"), Response(200, "")])
    bodies = []
    monkeypatch.setattr(openai_compat.requests, "post", lambda url, json, headers, timeout: bodies.append(json) or next(replies))
    backend = openai_compat.OpenAICompatBackend("model", base_url="http://localhost:1", api_key="test")
    messages = [{"role": "user", "content": "hi"}]
    with pytest.raises(requests.HTTPError):
        backend.chat(messages, {"type": "object"}, think=False, agent="judge")
    assert bodies[-1]["response_format"]["type"] == "json_schema"  # a context-length error changes nothing
    backend.chat(messages, {"type": "object"}, think=False, agent="judge")
    assert bodies[-1]["response_format"] == {"type": "json_object"}


@pytest.fixture
def notebook_gemini_backend(monkeypatch):
    import ast
    import os

    notebook = json.loads(
        (Path(__file__).resolve().parents[1] / "notebooks" / "Experiment3_Gemini.ipynb").read_text(encoding="utf-8")
    )
    settings = {}
    source = next("".join(cell["source"]) for cell in notebook["cells"]
                  if 'LLM = "gemini:' in "".join(cell["source"]) and cell["cell_type"] == "code")
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in ("LLM", "GEMINI_RPM", "GEMINI_REASONING_EFFORT"):
                settings[name] = ast.literal_eval(node.value)
    source = next("".join(cell["source"]) for cell in notebook["cells"]
                  if "class GeminiBackend(" in "".join(cell["source"]))
    namespace = {**settings, "os": os, "requests": requests, "time": time}
    exec(compile(source.split("_ORIGINAL_CREATE_LLM =", 1)[0], "<Gemini notebook backend>", "exec"), namespace)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    return namespace["GeminiBackend"](settings["LLM"].split(":", 1)[1], rpm=0)


def test_notebook_gemini_request_supports_minimal_thinking(notebook_gemini_backend, monkeypatch):
    from compliance_auditor.llm import openai_compat

    bodies = []

    def post(url, *, json, headers, timeout):
        bodies.append(json)
        response = requests.Response()
        response.status_code = 200
        response._content = b'{"choices": [{"message": {"content": "OK"}}]}'
        return response

    monkeypatch.setattr(openai_compat.requests, "post", post)
    result = notebook_gemini_backend.chat(
        [{"role": "user", "content": "Reply OK."}], None, think=False, agent="probe", max_tokens=20,
    )
    assert result.text == "OK"
    assert bodies[0]["model"] == "gemini-3.5-flash-lite"
    assert bodies[0]["reasoning_effort"] == "minimal"
    assert bodies[0]["max_tokens"] >= 4096
    assert "temperature" not in bodies[0]
    assert "seed" not in bodies[0]
    backend_class = type(notebook_gemini_backend)
    assert "temperature" not in backend_class("gemini-4-hydrogen", rpm=0)._body([], None, 100, None)
    assert backend_class("gemini-2.5-flash-lite", rpm=0)._body([], None, 100, None)["temperature"] == 0.0


def test_notebook_gemini_404_explains_model_access_without_retry(notebook_gemini_backend, monkeypatch):
    from compliance_auditor.llm import openai_compat

    calls = []
    response = requests.Response()
    response.status_code = 404
    response._content = b'{"error": {"message": "Model is not available for this API key"}}'

    def post(*args, **kwargs):
        calls.append(kwargs["json"])
        return response

    monkeypatch.setattr(openai_compat.requests, "post", post)
    with pytest.raises(requests.HTTPError, match="Model is not available for this API key") as caught:
        notebook_gemini_backend.chat([{"role": "user", "content": "OK"}], None, think=False, agent="probe")
    assert len(calls) == 1
    assert caught.value.response is response
    assert "gemini-3.5-flash-lite" in str(caught.value)
    assert "section 0" in str(caught.value)


@pytest.fixture
def azure_notebook(monkeypatch):
    import os

    notebook = json.loads(
        (Path(__file__).resolve().parents[1] / "notebooks" / "Experiment3_Azure.ipynb").read_text(encoding="utf-8")
    )
    source = next("".join(cell["source"]) for cell in notebook["cells"] if "class FoundryBackend(" in "".join(cell["source"]))
    namespace = {"AZURE_RPM": 0, "os": os, "requests": requests, "time": time}
    exec(compile(source.split("_ORIGINAL_CREATE_LLM =", 1)[0], "<Azure notebook backend>", "exec"), namespace)
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("AZURE_OPENAI_BASE_URL", "https://res.services.ai.azure.com/openai/v1/responses")
    return namespace


def test_notebook_azure_accepts_the_portal_url_and_retries_rate_limits(azure_notebook, monkeypatch):
    from compliance_auditor.llm import openai_compat

    for url in ("https://res.services.ai.azure.com", "https://res.services.ai.azure.com/",
                "https://res.services.ai.azure.com/openai/v1", "https://res.services.ai.azure.com/openai/v1/responses"):
        assert azure_notebook["normalize_base_url"](url) == "https://res.services.ai.azure.com/openai/v1"

    def reply(status, content=b"{}"):
        response = requests.Response()
        response.status_code = status
        response.headers["retry-after"] = "0"
        response._content = content
        return response

    replies = iter([reply(429), reply(200, b'{"choices": [{"message": {"content": "OK"}}]}')])
    urls = []
    monkeypatch.setattr(openai_compat.requests, "post", lambda url, **kwargs: urls.append(url) or next(replies))
    monkeypatch.setattr(azure_notebook["time"], "sleep", lambda seconds: None)
    backend = azure_notebook["FoundryBackend"]("gpt-4.1-mini")
    assert backend.chat([{"role": "user", "content": "hi"}], None, think=False, agent="probe").text == "OK"
    assert urls == ["https://res.services.ai.azure.com/openai/v1/chat/completions"] * 2
    assert backend.headers == {"Authorization": "Bearer test-key"}


def test_notebook_azure_explains_a_missing_deployment_and_adapts_reasoning_models(azure_notebook, monkeypatch):
    from compliance_auditor.llm import openai_compat

    response = requests.Response()
    response.status_code = 404
    response._content = b'{"error": {"code": "DeploymentNotFound"}}'
    monkeypatch.setattr(openai_compat.requests, "post", lambda *args, **kwargs: response)
    with pytest.raises(requests.HTTPError, match="DeploymentNotFound") as caught:
        azure_notebook["FoundryBackend"]("typo").chat([{"role": "user", "content": "hi"}], None, think=False, agent="probe")
    assert "deployment name" in str(caught.value)

    body = azure_notebook["FoundryBackend"]("gpt-5-mini")._body([], None, 1536, None)
    assert body["max_completion_tokens"] >= 4096 and "max_tokens" not in body and "temperature" not in body
    assert azure_notebook["FoundryBackend"]("gpt-4.1-mini")._body([], None, 1536, None)["max_tokens"] == 1536


@pytest.fixture
def zai_backend_class(monkeypatch):
    import os

    notebook = json.loads(
        (Path(__file__).resolve().parents[1] / "notebooks" / "Experiment3_ZAI_GLM47Flash_Lean_Kaggle.ipynb").read_text(
            encoding="utf-8")
    )
    source = next("".join(cell["source"]) for cell in notebook["cells"] if "class ZaiBackend(" in "".join(cell["source"]))
    namespace = {"ZAI_RPM": 0, "os": os, "requests": requests, "time": time}
    exec(compile(source.split("_ORIGINAL_CREATE_LLM =", 1)[0], "<Z AI notebook backend>", "exec"), namespace)
    monkeypatch.setenv("ZAI_API_KEY", "test-key")
    monkeypatch.delenv("ZAI_BASE_URL", raising=False)
    monkeypatch.setattr(namespace["time"], "sleep", lambda seconds: None)
    return namespace["ZaiBackend"]


def test_notebook_zai_request_disables_thinking_and_uses_json_mode(zai_backend_class, monkeypatch):
    from compliance_auditor.llm import openai_compat

    sent = []

    def post(url, *, json, headers, timeout):
        sent.append((url, json, headers))
        response = requests.Response()
        response.status_code = 200
        response._content = b'{"choices": [{"message": {"content": "{}"}}]}'
        return response

    monkeypatch.setattr(openai_compat.requests, "post", post)
    backend = zai_backend_class("glm-4.7-flash")
    messages = [{"role": "system", "content": "You judge."}, {"role": "user", "content": "x"}]
    backend.chat(messages, {"type": "object"}, think=False, agent="judge")
    backend.chat(messages, {"type": "object"}, think=False, agent="judge", temperature=0.4)
    (url, greedy, headers), (_, sampled, _) = sent
    assert url == "https://api.z.ai/api/paas/v4/chat/completions"
    assert headers["Authorization"] == "Bearer test-key" and headers["Accept-Language"] == "en-US,en"
    assert greedy["thinking"] == {"type": "disabled"} and greedy["response_format"] == {"type": "json_object"}
    assert greedy["do_sample"] is False and "temperature" not in greedy and "seed" not in greedy
    assert sampled["temperature"] == 0.4 and "do_sample" not in sampled
    assert "JSON Schema" in greedy["messages"][0]["content"] and "JSON Schema" not in messages[0]["content"]


def test_notebook_zai_retries_busy_answers_and_gives_up_cleanly(zai_backend_class, monkeypatch):
    from compliance_auditor.llm import openai_compat

    def reply(status, content=b"{}"):
        response = requests.Response()
        response.status_code = status
        response._content = content
        return response

    answers = iter([reply(429), reply(200, b'{"choices": [{"message": {"content": "OK"}}]}')])
    monkeypatch.setattr(openai_compat.requests, "post", lambda url, **kwargs: next(answers))
    backend = zai_backend_class("glm-4.7-flash")
    assert backend.chat([{"role": "user", "content": "x"}], None, think=False, agent="probe").text == "OK"

    calls = []
    monkeypatch.setattr(openai_compat.requests, "post", lambda url, **kwargs: calls.append(1) or reply(429))
    with pytest.raises(requests.HTTPError):
        backend.chat([{"role": "user", "content": "x"}], None, think=False, agent="probe")
    assert len(calls) == 6 and backend.quota_exhausted  # the notebook then discards the run
    with pytest.raises(RuntimeError, match="not answering"):
        backend.chat([{"role": "user", "content": "x"}], None, think=False, agent="probe")

    monkeypatch.setattr(openai_compat.requests, "post", lambda url, **kwargs: reply(404, b'{"error": "unknown model"}'))
    with pytest.raises(requests.HTTPError, match="unknown model") as caught:
        zai_backend_class("typo").chat([{"role": "user", "content": "x"}], None, think=False, agent="probe")
    assert "ZAI_API_KEY" in str(caught.value)


@pytest.fixture
def gemma_backend_class(monkeypatch):
    import ast
    import os

    notebook = json.loads(
        (Path(__file__).resolve().parents[1] / "notebooks" / "Experiment3_Gemma4_Lean_Kaggle.ipynb").read_text(encoding="utf-8")
    )
    settings = {}
    source = next("".join(cell["source"]) for cell in notebook["cells"]
                  if cell["cell_type"] == "code" and 'LLM = "gemini:' in "".join(cell["source"]))
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in (
                "LLM", "GEMINI_RPM", "GEMINI_REASONING_EFFORT"):
            settings[node.targets[0].id] = ast.literal_eval(node.value)
    source = next("".join(cell["source"]) for cell in notebook["cells"] if "class GeminiBackend(" in "".join(cell["source"]))
    namespace = {**settings, "os": os, "requests": requests, "time": time}
    exec(compile(source.split("_ORIGINAL_CREATE_LLM =", 1)[0], "<Gemma notebook backend>", "exec"), namespace)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(namespace["time"], "sleep", lambda seconds: None)
    namespace["model"] = settings["LLM"].split(":", 1)[1]
    return namespace


def test_notebook_gemma_request_has_no_thinking_or_json_mode_and_carries_the_schema(gemma_backend_class, monkeypatch):
    from compliance_auditor.llm import openai_compat

    assert gemma_backend_class["model"].startswith("gemma-")
    sent = []

    def post(url, *, json, headers, timeout):
        sent.append(json)
        response = requests.Response()
        response.status_code = 200
        response._content = b'{"choices": [{"message": {"content": "{}"}}]}'
        return response

    monkeypatch.setattr(openai_compat.requests, "post", post)
    backend = gemma_backend_class["GeminiBackend"](gemma_backend_class["model"], rpm=0)
    messages = [{"role": "system", "content": "You judge."}, {"role": "user", "content": "x"}]
    backend.chat(messages, {"type": "object", "properties": {"status": {"type": "string"}}}, think=False, agent="judge")
    body = sent[0]
    assert "reasoning_effort" not in body and "response_format" not in body and body["max_tokens"] == 1536
    assert body["temperature"] == 0.0 and "seed" not in body
    assert '"status"' in body["messages"][0]["content"] and body["messages"][0]["content"].startswith("You judge.")
    assert messages[0]["content"] == "You judge."  # the caller's messages are not changed


def test_notebook_gemma_folds_the_system_role_when_the_endpoint_rejects_it(gemma_backend_class, monkeypatch):
    from compliance_auditor.llm import openai_compat

    bodies = []

    def post(url, *, json, headers, timeout):
        bodies.append(json)
        response = requests.Response()
        if len(bodies) == 1:
            response.status_code = 400
            response._content = b'{"error": {"message": "Developer instruction is not enabled for this model"}}'
        else:
            response.status_code = 200
            response._content = b'{"choices": [{"message": {"content": "OK"}}]}'
        return response

    monkeypatch.setattr(openai_compat.requests, "post", post)
    backend = gemma_backend_class["GeminiBackend"](gemma_backend_class["model"], rpm=0)
    messages = [{"role": "system", "content": "You judge."}, {"role": "user", "content": "question"}]
    assert backend.chat(messages, None, think=False, agent="judge").text == "OK"
    assert [m["role"] for m in bodies[0]["messages"]] == ["system", "user"]
    assert [m["role"] for m in bodies[1]["messages"]] == ["user"]
    assert bodies[1]["messages"][0]["content"] == "You judge.\n\nquestion"


def test_ollama_backend_keeps_the_schema_order_of_properties(monkeypatch):
    # Ollama generates properties alphabetically; position prefixes make that the schema order (verdict before citations).
    from compliance_auditor.llm import ollama

    class Response:
        status_code, text = 200, ""

        def raise_for_status(self):
            pass

        def json(self):
            return {"message": {"content": '{"00_status": "gap", "01_citations": [{"00_quote": "x", "01_line": 2}]}'}}

    bodies = []
    monkeypatch.setattr(ollama.requests, "post", lambda url, json, timeout: bodies.append(json) or Response())
    citation = {"type": "object", "properties": {"quote": {"type": "string"}, "line": {"type": "integer"}}, "required": ["quote", "line"]}
    schema = {"type": "object", "properties": {"status": {"type": "string"}, "citations": {"type": "array", "items": citation}},
              "required": ["status", "citations"]}
    result = ollama.OllamaBackend("m", host="http://localhost:1").chat(
        [{"role": "user", "content": "hi"}], schema, think=False, agent="judge")
    sent = bodies[0]["format"]
    assert list(sent["properties"]) == sent["required"] == ["00_status", "01_citations"]
    assert list(sent["properties"]["01_citations"]["items"]["properties"]) == ["00_quote", "01_line"]
    assert json.loads(result.text) == {"status": "gap", "citations": [{"quote": "x", "line": 2}]}
