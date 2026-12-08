"""Quiz generation (LLM) and answer evaluation (exact, no LLM)."""
from __future__ import annotations

import json
import random
from dataclasses import dataclass

import numpy as np

from src.embeddings import embed
from src.llm import LLMError, LLMProvider, get_llm
from src.matching import topic_text

MAX_MATERIAL = 6000     # characters of study material sent to the model
MIN_SCORE = 0.45        # note chunks below this similarity are not used as material

SYSTEM = ("You write university exam practice questions. "
          "Reply with ONLY a valid JSON array and nothing else.")
PROMPT = """Topic: {topic}

Study material:
{material}

Write {n} multiple choice questions about this topic, based on the material above.
Rules:
- Each question has exactly 4 options and exactly one correct option.
- Make the wrong options plausible, not silly.
- Mix recall questions and understanding questions.
Return ONLY a JSON array. Each item must look like:
{{"question": "...", "options": ["...", "...", "...", "..."], "answer": 0, "explanation": "..."}}
where "answer" is the index (0 to 3) of the correct option."""


@dataclass
class QuizQuestion:
    question: str
    options: list[str]
    answer: int           # index into options
    explanation: str


def parse_quiz(raw: str, rng: random.Random | None = None) -> list[QuizQuestion]:
    """Turn the model's reply into validated questions (options shuffled)."""
    rng = rng or random.Random()
    items = json.loads(raw[raw.find("["): raw.rfind("]") + 1])   # ValueError if not JSON
    out: list[QuizQuestion] = []
    for it in items if isinstance(items, list) else []:
        try:
            question = str(it["question"]).strip()
            options = [str(o).strip() for o in it["options"]]
            answer = int(it["answer"])
            explanation = str(it.get("explanation", "")).strip()
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
        if (not question or len(options) != 4 or any(not o for o in options)
                or len(set(options)) != 4 or not 0 <= answer < 4):
            continue
        correct = options[answer]
        rng.shuffle(options)
        out.append(QuizQuestion(question, options, options.index(correct), explanation))
    return out


def generate_quiz(material: str, topic: str, n: int = 5, llm: LLMProvider | None = None,
                  rng: random.Random | None = None) -> list[QuizQuestion]:
    llm = llm or get_llm()
    prompt = PROMPT.format(topic=topic, material=material[:MAX_MATERIAL], n=n)
    for attempt in range(2):
        text = prompt if attempt == 0 else (
            prompt + "\n\nYour previous reply was not valid. Reply with ONLY the JSON array.")
        raw = llm.generate(text, system=SYSTEM, temperature=0.4)
        try:
            quiz = parse_quiz(raw, rng)
        except ValueError:
            quiz = []
        if quiz:
            return quiz[:n]
    raise LLMError("The model did not return a usable quiz. Please try again.")


def grade(quiz: list[QuizQuestion], answers: list[int | None]) -> dict:
    """Exact marking. An unanswered question (None) counts as wrong."""
    details = []
    for q, a in zip(quiz, answers):
        details.append({
            "question": q.question,
            "your": None if a is None else q.options[a],
            "correct": q.options[q.answer],
            "ok": a == q.answer,
            "explanation": q.explanation,
        })
    return {"score": sum(d["ok"] for d in details), "total": len(quiz), "details": details}


def material_for_topic(topic: dict, chunks: list, vecs: np.ndarray,
                       min_score: float = MIN_SCORE) -> tuple[str, str]:
    """Best study material for a topic: matching note chunks if any, else the syllabus text."""
    query = topic_text(topic)
    if len(chunks):
        sims = (embed([query]) @ vecs.T)[0]
        picked = [chunks[i].text for i in np.argsort(-sims)[:4] if sims[i] >= min_score]
        if picked:
            return "\n\n".join(picked), "your notes"
    return query, "the syllabus topic list"
