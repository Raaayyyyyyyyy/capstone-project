"""Manual check: python -m tests.try_rag  (no model download or API key needed)"""
import numpy as np

from src import rag
from src.note_store import SourcedChunk

WORDS = ["stack", "queue", "tree"]


def fake_embed(texts):
    v = np.array([[float(w in t.lower()) for w in WORDS] for t in texts])
    return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)


class FakeLLM:
    def __init__(self, reply):
        self.reply, self.calls = reply, []

    def generate(self, prompt, system=None, temperature=0.3):
        self.calls.append(prompt)
        return self.reply


def main() -> None:
    rag.embed = fake_embed
    chunks = [SourcedChunk(page=i, text=f"About the {w}.", source="n.pdf")
              for i, w in enumerate(WORDS, 1)]
    vecs = fake_embed([c.text for c in chunks])

    llm = FakeLLM("A stack is LIFO [1].")
    got = rag.answer("What is a stack?", chunks, vecs, llm=llm)
    assert [s.page for s in got.sources] == [1] and "[1] (n.pdf, page 1)" in llm.calls[0]

    follow = rag.retrieve("explain it more", chunks, vecs, previous="What is a queue?")
    assert [s.page for s in follow] == [2], "follow-up should use the previous question"

    llm = FakeLLM("unused")
    got = rag.answer("What is photosynthesis?", chunks, vecs, llm=llm)
    assert got.text == rag.NOT_FOUND and not llm.calls, "should not call the LLM"

    got = rag.answer("stack?", chunks, vecs, llm=FakeLLM(rag.NOT_FOUND))
    assert not got.sources, "a not-found reply shows no sources"
    assert rag.retrieve("stack", [], vecs) == []
    print("All checks passed.")


if __name__ == "__main__":
    main()
