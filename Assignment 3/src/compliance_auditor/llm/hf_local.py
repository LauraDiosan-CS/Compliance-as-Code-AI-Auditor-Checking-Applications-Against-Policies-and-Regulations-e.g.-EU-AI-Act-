"""Hugging Face transformers backend, for running the auditor directly on a Kaggle / Colab GPU."""

from __future__ import annotations

from .base import ChatResult


class HFBackend:
    name = "hf"

    def __init__(self, model: str, *, load_in_4bit: bool | None = None, max_new_tokens: int = 1536):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.model = model
        self._torch = torch
        self.max_new_tokens = max_new_tokens
        self.tokenizer = AutoTokenizer.from_pretrained(model)
        kwargs: dict = {"torch_dtype": "auto", "device_map": "auto"}
        if load_in_4bit is None:
            load_in_4bit = torch.cuda.is_available()
        if load_in_4bit:
            from transformers import BitsAndBytesConfig

            kwargs["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16)
        self.model_obj = AutoModelForCausalLM.from_pretrained(model, **kwargs)
        if self.tokenizer.pad_token_id is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

    def chat(
        self, messages: list[dict], schema: dict | None, *, think: bool, agent: str,
        max_tokens: int | None = None, temperature: float | None = None,
    ) -> ChatResult:
        # No constrained decoding here: the prompt describes the JSON format and LLM.structured validates it.
        prompt = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True, enable_thinking=think
        )
        encoded = self.tokenizer(prompt, return_tensors="pt", add_special_tokens=False).to(self.model_obj.device)
        sampling = {"do_sample": True, "temperature": temperature} if temperature else {"do_sample": False}
        with self._torch.inference_mode():
            output = self.model_obj.generate(
                **encoded,
                max_new_tokens=max_tokens or self.max_new_tokens,
                pad_token_id=self.tokenizer.pad_token_id,
                **sampling,
            )
        new_tokens = output[0, encoded["input_ids"].shape[1]:]
        return ChatResult(
            text=self.tokenizer.decode(new_tokens, skip_special_tokens=True),
            prompt_tokens=int(encoded["input_ids"].shape[1]),
            completion_tokens=int(new_tokens.shape[0]),
        )
