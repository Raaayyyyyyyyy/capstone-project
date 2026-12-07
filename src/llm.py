"""LLM access behind one tiny interface, so providers are swappable.

Gemini calls retry on temporary errors (overload, rate limit, timeout) and
fall back to other models if the main one keeps failing.
"""
from __future__ import annotations

import time

import requests

from src import config

ATTEMPTS = 2                      # tries per model
TIMEOUT = 30                      # seconds to wait for one reply
RETRYABLE = {429, 500, 502, 503, 504}


class LLMError(RuntimeError):
    """A failed LLM call, with a message safe and useful to show the user."""


class LLMProvider:
    model: str = ""
    used_model: str = ""

    def generate(self, prompt: str, system: str | None = None, temperature: float = 0.3) -> str:
        raise NotImplementedError


def _explain(resp: requests.Response) -> str:
    try:
        detail = resp.json()["error"]["message"][:160]
    except Exception:
        detail = resp.text[:160]
    hints = {
        400: "The request or model name was rejected.",
        401: "The API key was rejected.",
        403: "The API key was rejected or lacks access.",
        404: "Model not found or not available to this key.",
        429: "Rate limit or quota reached.",
        503: "The model is overloaded right now.",
    }
    hint = hints.get(resp.status_code, "The service returned an error.")
    return f"Gemini error {resp.status_code}: {hint} ({detail})"


class GeminiProvider(LLMProvider):
    BASE = "https://generativelanguage.googleapis.com/v1beta"

    def __init__(self, api_key: str, model: str, fallbacks: list[str] | None = None):
        self.api_key = api_key
        self.model = model
        self.fallbacks = [m for m in (fallbacks or []) if m != model]

    @staticmethod
    def _text(data: dict) -> str:
        try:
            parts = data["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts).strip()
        except (KeyError, IndexError):
            reason = data.get("promptFeedback", {}).get("blockReason", "no text returned")
            raise LLMError(f"Gemini returned no answer ({reason}).")

    def generate(self, prompt: str, system: str | None = None, temperature: float = 0.3) -> str:
        body: dict = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature},
        }
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        headers = {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}

        last = "No attempt was made."
        for model in [self.model, *self.fallbacks]:
            for attempt in range(ATTEMPTS):
                try:
                    resp = requests.post(f"{self.BASE}/models/{model}:generateContent",
                                         headers=headers, json=body, timeout=TIMEOUT)
                except requests.RequestException as e:
                    last = f"Network problem talking to Gemini ({type(e).__name__}) on {model}."
                else:
                    if resp.status_code == 200:
                        self.used_model = model
                        return self._text(resp.json())
                    last = _explain(resp)
                    if resp.status_code == 404:
                        break                      # model unavailable: try the next one
                    if resp.status_code not in RETRYABLE:
                        raise LLMError(last)       # bad key/request: retrying won't help
                if attempt < ATTEMPTS - 1:
                    time.sleep(2 * (attempt + 1))  # brief pause, then retry
        raise LLMError(f"{last} Tried: {', '.join([self.model, *self.fallbacks])}.")


PROVIDERS = {"gemini": GeminiProvider}


def get_llm() -> LLMProvider:
    cls = PROVIDERS.get(config.LLM_PROVIDER)
    if cls is None:
        raise LLMError(f"Unknown LLM_PROVIDER '{config.LLM_PROVIDER}'. Options: {', '.join(PROVIDERS)}")
    if not config.LLM_API_KEY:
        raise LLMError("No API key. Put LLM_API_KEY=... in the .env file.")
    if not config.LLM_MODEL:
        raise LLMError("No model set. Run: python -m tests.list_models, then set LLM_MODEL in .env.")
    return cls(config.LLM_API_KEY, config.LLM_MODEL, config.LLM_FALLBACK_MODELS)
