"""Manual check: python -m tests.try_quiz   (add 'live' to also call Gemini)"""
import json
import random
import sys

from src.llm import LLMError
from src.quiz import generate_quiz, grade, parse_quiz

GOOD = [
    {"question": "Which principle does a stack follow?", "options": ["FIFO", "LIFO", "Random", "Priority"],
     "answer": 1, "explanation": "A stack removes the most recently added element first."},
    {"question": "Which operation adds an element to a stack?", "options": ["Pop", "Peek", "Push", "Dequeue"],
     "answer": 2, "explanation": "Push places an element on top."},
    {"question": "What happens when pop is called on an empty stack?",
     "options": ["Overflow", "Underflow", "Nothing", "Sorting"], "answer": 1,
     "explanation": "Popping from an empty stack is called underflow."},
]
BAD = [
    {"question": "Only three options", "options": ["a", "b", "c"], "answer": 0, "explanation": ""},
    {"question": "Answer out of range", "options": ["a", "b", "c", "d"], "answer": 7, "explanation": ""},
    {"question": "Duplicate options", "options": ["a", "a", "c", "d"], "answer": 0, "explanation": ""},
    {"question": "Missing options", "answer": 0},
]
KEY = {g["question"]: g["options"][g["answer"]] for g in GOOD}


class FakeLLM:
    model = "fake"

    def __init__(self, *replies):
        self.replies, self.calls = list(replies), 0

    def generate(self, prompt, system=None, temperature=0.3):
        self.calls += 1
        return self.replies.pop(0)


def main() -> None:
    # 1) bad items are dropped, and shuffling keeps the right answer text
    quiz = parse_quiz(json.dumps(GOOD + BAD), random.Random(1))
    assert len(quiz) == 3, f"expected 3 valid questions, got {len(quiz)}"
    for q in quiz:
        assert q.options[q.answer] == KEY[q.question], "shuffle broke the answer key"
    print("1. validation and shuffle: ok (4 bad items dropped, 3 kept)")

    # 2) chatter and code fences around the JSON
    wrapped = "Sure! Here is your quiz:\n```json\n" + json.dumps(GOOD) + "\n```\nGood luck!"
    assert len(parse_quiz(wrapped)) == 3
    print("2. JSON inside chatter and fences: ok")

    # 3) one garbage reply, then a good one: retry works
    llm = FakeLLM("this is not json", json.dumps(GOOD))
    assert len(generate_quiz("material", "Stacks", 3, llm=llm)) == 3 and llm.calls == 2
    print("3. retry after a bad reply: ok (2 calls)")

    # 4) two garbage replies: a clear error
    try:
        generate_quiz("material", "Stacks", 3, llm=FakeLLM("garbage", "garbage"))
        raise AssertionError("should have raised")
    except LLMError:
        print("4. two bad replies raise LLMError: ok")

    # 5) grading: right, wrong, unanswered
    answers = [quiz[0].answer, (quiz[1].answer + 1) % 4, None]
    res = grade(quiz, answers)
    assert (res["score"], res["total"]) == (1, 3)
    assert res["details"][2]["your"] is None and not res["details"][1]["ok"]
    print(f"5. grading: ok (score {res['score']}/{res['total']})")

    if "live" in sys.argv:
        from src.pdf_reader import extract_pdf
        material = extract_pdf("data/samples/notes_sample.pdf").pages[2].text   # the Stacks page
        live = generate_quiz(material, "Stacks", 3)
        print(f"\nLIVE: {len(live)} questions from Gemini")
        for q in live:
            print(f"  {q.question}\n    options: {q.options}\n    correct: {q.options[q.answer]}")

    print("\nAll checks passed.")


if __name__ == "__main__":
    main()
