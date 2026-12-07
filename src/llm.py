"""LLM access behind one tiny interface, so providers are swappable."""
from __future__ import annotations

import requests

from src import config


class LLMError(RuntimeError):
    """A failed LLM call, with a message safe and useful to show the user."""


class LLMProvider:
    model: str = ""

    def generate(self, prompt: str, system: str | None = None, temperature: float = 0.3) -> str:
        raise NotImplementedError


def _explain(resp: requests.Response) -> str:
    try:
        detail = resp.json()["error"]["message"][:200]
    except Exception:
        detail = resp.text[:200]
    hints = {
        400: "The request or model name was rejected.",
        401: "The API key was rejected.",
        403: "The API key was rejected or lacks access.",
        404: "Model not found. Run: python -m tests.list_models and set LLM_MODEL in .env.",
        429: "Rate limit or quota reached. Wait a minute and try again.",
    }
    hint = hints.get(resp.status_code, "The service returned an error.")
    return f"Gemini error {resp.status_code}: {hint} ({detail})"


class GeminiProvider(LLMProvider):
    BASE = "https://generativelanguage.googleapis.com/v1beta"

    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model

    def generate(self, prompt: str, system: str | None = None, temperature: float = 0.3) -> str:
        body: dict = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature},
        }
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        try:
            resp = requests.post(
                f"{self.BASE}/models/{self.model}:generateContent",
                headers={"x-goog-api-key": self.api_key, "Content-Type": "application/json"},
                json=body,
                timeout=90,
            )
        except requests.RequestException as e:
            raise LLMError(f"Network error talking to Gemini: {e}") from e
        if resp.status_code != 200:
            raise LLMError(_explain(resp))
        data = resp.json()
        try:
            parts = data["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts).strip()
        except (KeyError, IndexError):
            reason = data.get("promptFeedback", {}).get("blockReason", "no text returned")
            raise LLMError(f"Gemini returned no answer ({reason}).")


PROVIDERS = {"gemini": GeminiProvider}


def get_llm() -> LLMProvider:
    cls = PROVIDERS.get(config.LLM_PROVIDER)
    if cls is None:
        raise LLMError(f"Unknown LLM_PROVIDER '{config.LLM_PROVIDER}'. Options: {', '.join(PROVIDERS)}")
    if not config.LLM_API_KEY:
        raise LLMError("No API key. Put LLM_API_KEY=... in the .env file.")
    if not config.LLM_MODEL:
        raise LLMError("No model set. Run: python -m tests.list_models, then set LLM_MODEL in .env.")
    return cls(config.LLM_API_KEY, config.LLM_MODEL)
