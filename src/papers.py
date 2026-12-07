"""Split question-paper text into individual questions.

Designed for the common university layout:
    1. Attempt all questions in brief.        2 x 10 = 20
    a. ...
    b. ...
    2. Attempt any three of the following:   10 x 3 = 30
    a. ...
Each lettered part (1a, 1b, 2a ...) becomes one Question.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class Question:
    label: str          # "1a", "2c", ...
    text: str
    marks: int | None   # marks for this part, if the paper states them


MAIN_RE = re.compile(r"^\s*(?:Q(?:uestion)?\.?\s*)?(\d{1,2})\s*[.):]\s*(.*)$", re.I)
SUB_RE = re.compile(r"^\s*\(?([a-j])[.)](?:\s+(.*))?$")
SECTION_RE = re.compile(r"^\s*section\b", re.I)
INSTRUCTION_RE = re.compile(r"^(attempt|answer|note|solve|choose|any)\b", re.I)
MARKS_PAIR_RE = re.compile(r"(\d{1,3})\s*[x*]\s*\d{1,2}\s*=\s*\d{1,3}", re.I)
MARKS_INLINE_RE = re.compile(r"[\(\[]\s*(\d{1,3})\s*marks?\s*[\)\]]", re.I)


def split_questions(text: str) -> list[Question]:
    """Return every lettered part (or standalone numbered question) in order."""
    questions: list[Question] = []
    main: str | None = None   # current main number, e.g. "2"
    marks: int | None = None  # marks per part, from the main line
    label: str | None = None
    q_marks: int | None = None
    parts: list[str] = []

    def flush() -> None:
        nonlocal label, parts, q_marks
        if label and parts:
            body = re.sub(r"\s+", " ", " ".join(parts)).strip()
            mk = q_marks
            inline = MARKS_INLINE_RE.search(body)
            if inline:
                mk = int(inline.group(1))
                body = MARKS_INLINE_RE.sub("", body).strip()
            if body:
                questions.append(Question(label, body, mk))
        label, parts, q_marks = None, [], None

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if SECTION_RE.match(line):
            flush()
            continue

        m = MAIN_RE.match(line)
        if m:
            flush()
            main = m.group(1)
            rest = m.group(2).strip()
            pair = MARKS_PAIR_RE.search(rest)
            marks = int(pair.group(1)) if pair else None
            rest = MARKS_PAIR_RE.sub("", rest).strip(" .:-")
            if rest and not INSTRUCTION_RE.match(rest):
                label, parts, q_marks = main, [rest], marks  # the main line is itself a question
            continue

        if main is None:
            continue  # exam header lines (roll no, time, note...)

        s = SUB_RE.match(line)
        if s:
            flush()
            label, parts, q_marks = f"{main}{s.group(1)}", [s.group(2) or ""], marks
            continue

        if label is None:
            pair = MARKS_PAIR_RE.search(line)  # marks line printed on its own row
            if pair:
                marks = int(pair.group(1))
            continue

        parts.append(line)  # continuation of a wrapped question

    flush()
    return questions
