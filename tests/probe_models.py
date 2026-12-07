"""Tries several models with a short timeout: python -m tests.probe_models"""
import time

import requests

from src import config

BASE = "https://generativelanguage.googleapis.com/v1beta"
HEADERS = {"x-goog-api-key": config.LLM_API_KEY, "Content-Type": "application/json"}
SKIP = ("image", "tts", "live", "audio", "embedding", "robotics", "computer")


def main() -> None:
    try:
        r = requests.get(f"{BASE}/models", headers=HEADERS, params={"pageSize": 200}, timeout=30)
    except requests.RequestException as e:
        print("Could not even list models:", type(e).__name__)
        return
    if r.status_code != 200:
        print("List models failed: HTTP", r.status_code)
        return
    names = sorted(
        m["name"].removeprefix("models/")
        for m in r.json().get("models", [])
        if "generateContent" in m.get("supportedGenerationMethods", [])
    )
    candidates = [n for n in names if "flash" in n and not any(s in n for s in SKIP)][:6]
    print(f"Testing {len(candidates)} models (30 s limit each)...\n")
    for name in candidates:
        start = time.time()
        body = {"contents": [{"parts": [{"text": "Reply with one word: ready"}]}]}
        try:
            resp = requests.post(f"{BASE}/models/{name}:generateContent",
                                 headers=HEADERS, json=body, timeout=30)
            note = f"HTTP {resp.status_code}"
            if resp.status_code == 200:
                try:
                    note += "  " + resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()[:20]
                except (KeyError, IndexError):
                    note += "  (no text)"
        except requests.RequestException as e:
            note = type(e).__name__
        print(f"{name:42} {time.time() - start:5.1f}s  {note}")


if __name__ == "__main__":
    main()
