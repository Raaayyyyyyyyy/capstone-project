"""Lists models your key can use: python -m tests.list_models"""
import requests

from src import config


def main() -> None:
    if not config.LLM_API_KEY:
        print("Put your key in .env first (LLM_API_KEY=...).")
        return
    resp = requests.get(
        "https://generativelanguage.googleapis.com/v1beta/models",
        headers={"x-goog-api-key": config.LLM_API_KEY},
        params={"pageSize": 200},
        timeout=30,
    )
    if resp.status_code != 200:
        print("HTTP", resp.status_code, resp.text[:300])
        return
    names = sorted(
        m["name"].removeprefix("models/")
        for m in resp.json().get("models", [])
        if "generateContent" in m.get("supportedGenerationMethods", [])
    )
    flash = [n for n in names if "flash" in n]
    print("Models with 'flash' (fast, good for free tier):")
    print("\n".join(f"  {n}" for n in flash) or "  (none found)")
    print(f"\nAll {len(names)} models that support generateContent:")
    print("\n".join(f"  {n}" for n in names))


if __name__ == "__main__":
    main()
