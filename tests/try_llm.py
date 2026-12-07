"""Smoke test: python -m tests.try_llm"""
from src.llm import LLMError, get_llm


def main() -> None:
    try:
        llm = get_llm()
        print("Main model:", llm.model, "| fallbacks:", getattr(llm, "fallbacks", []))
        print("Reply:", llm.generate("Reply with exactly one word: ready"))
        print("Answered by:", llm.used_model)
    except LLMError as e:
        print("LLM ERROR:", e)


if __name__ == "__main__":
    main()
