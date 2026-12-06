"""Rule-based syllabus parser.

Turns the raw text of a university syllabus PDF into:
    Subject (code, name) -> Topic (unit, title, subtopics)

Rules first, LLM later: this format is regular enough for plain Python,
which makes it free, instant and identical on every run.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class Topic:
    unit: str        # roman numeral, e.g. "II"
    title: str       # heading, e.g. "Stacks"
    subtopics: str   # the rest of the line(s), e.g. "Abstract Data Type, Push & Pop, ..."


@dataclass
class Subject:
    code: str
    name: str
    is_lab: bool = False
    topics: list[Topic] = field(default_factory=list)


ROMAN = r"(?:IX|IV|VI{0,3}|I{1,3}|X)"
SUBJECT_RE = re.compile(r"^\s*([A-Z]{2,5}-?\d{3,4}[A-Z]?)\b[\s:.\-\u2013\u2014]*(.*)$")
MARKER_RE = re.compile(r"course outcome|list of experiments", re.I)
LAB_RE = re.compile(r"\blab\b|workshop", re.I)
UNIT_RE = re.compile(r"^\s*(?:(?i:unit)\s*[-:\u2013]?\s*)?(" + ROMAN + r")\s*[:.\-\u2013]?\s*$")
HOURS_RE = re.compile(r"^\s*\d{1,2}\s*$")
END_RE = re.compile(
    r"^\s*(?:text\s*books?\b|reference\s*books?\b|references?\s*:?\s*$)", re.I
)
HEADING_RE = re.compile(r"^([A-Z][A-Za-z0-9&/()\- ]{1,45}?):\s*(.*)$")
HOURS_TITLE_RE = re.compile(r"^(.{3,80}?)\s*\(\d{1,2}\)\s*$")
CONNECTORS = {"of", "and", "or", "in", "the", "to", "for", "with", "on",
              "a", "an", "using", "by", "from", "as"}


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _continues(prev: str) -> bool:
    """True if the previous line is an unfinished sentence."""
    p = prev.rstrip()
    if p.endswith(","):
        return True
    return p.split()[-1].lower() in CONNECTORS


def _find_subject_headers(lines: list[str]) -> list[tuple[int, str, str, bool]]:
    """Return (line_index, code, name, is_lab) for each real subject header."""
    headers = []
    seen = set()
    for i, line in enumerate(lines):
        m = SUBJECT_RE.match(line)
        if not m:
            continue
        code, rest = m.group(1), m.group(2).strip()
        following = [l.strip() for l in lines[i + 1:i + 15] if l.strip()][:6]
        window = " ".join(following)
        if not MARKER_RE.search(window) or code in seen:
            continue
        name = rest
        if not name and following and not MARKER_RE.search(following[0]):
            name = following[0]
        name = name.strip(" :-\u2013\u2014.")
        if name.isupper():
            name = " ".join(w.lower() if (i and w.lower() in CONNECTORS) else w.capitalize()
                            for i, w in enumerate(name.split()))
        is_lab = bool(re.search(r"list of experiments", window, re.I)) or bool(LAB_RE.search(name))
        seen.add(code)
        headers.append((i, code, name or code, is_lab))
    return headers


def _merge_wrapped_heading(lines: list[str]) -> list[str]:
    """Join a heading wrapped over short lines.

    ['Memory', 'Management:', 'Basic', ...] -> ['Memory Management:', 'Basic', ...]
    """
    for n in range(1, 4):
        head = lines[:n]
        if len(head) < n:
            break
        if head[-1].endswith(":"):
            if n > 1 and all(
                len(h.split()) <= 3 and h[:1].isupper() and not re.search(r"[.,;:()]", h)
                for h in head[:-1]
            ):
                return [" ".join(head)] + lines[n:]
            return lines
    return lines


def _split_topics(unit: str, lines: list[str]) -> list[Topic]:
    """Split one unit's lines into topics using 'Heading: ...' lines."""
    lines = [l.strip() for l in lines if l.strip()]
    lines = _merge_wrapped_heading(lines)
    if lines:
        m0 = HOURS_TITLE_RE.match(lines[0])
        if m0:  # "Some Title (8)": whole unit is one topic with that title
            return [Topic(unit, _clean(m0.group(1)), _clean(" ".join(lines[1:])))]
    segments: list[tuple[str | None, list[str]]] = [(None, [])]
    prev = None
    for line in lines:
        m = HEADING_RE.match(line)
        is_heading = (
            m is not None
            and len(m.group(1).split()) <= 6
            and (prev is None or (prev.rstrip().endswith((".", ")", "]", ";"))
                                  and not _continues(prev)))
        )
        if is_heading:
            segments.append((m.group(1).strip(), [m.group(2)]))
        else:
            segments[-1][1].append(line)
        prev = line

    preamble = " ".join(segments[0][1])
    topics = [Topic(unit, title, _clean(" ".join(body))) for title, body in segments[1:]]
    if not topics and preamble:
        topics.append(Topic(unit, f"Unit {unit}", _clean(preamble)))
    elif preamble and topics:
        topics[0].subtopics = _clean(preamble + " " + topics[0].subtopics)
    return topics


def _parse_units(block: list[str]) -> list[Topic]:
    for i, line in enumerate(block):
        if re.search(r"detailed syllabus", line, re.I):
            block = block[i + 1:]
            break

    topics: list[Topic] = []
    unit: str | None = None
    buf: list[str] = []

    def flush() -> None:
        if unit and buf:
            topics.extend(_split_topics(unit, buf))

    for line in block:
        if END_RE.match(line):
            flush()
            unit, buf = None, []
            break
        m = UNIT_RE.match(line)
        if m:
            flush()
            unit, buf = m.group(1), []
            continue
        if unit is not None and HOURS_RE.match(line):
            flush()
            unit, buf = None, []
            continue
        if unit is not None:
            buf.append(line)
    flush()
    return topics


def parse_syllabus(text: str) -> list[Subject]:
    """Parse full syllabus text into subjects with their topics."""
    start = re.search(r"^\s*SYLLABUS\s*$", text, re.M)
    if start:
        text = text[start.start():]
    lines = text.splitlines()
    headers = _find_subject_headers(lines)

    subjects: list[Subject] = []
    for idx, (i, code, name, is_lab) in enumerate(headers):
        end = headers[idx + 1][0] if idx + 1 < len(headers) else len(lines)
        topics = [] if is_lab else _parse_units(lines[i + 1:end])
        subjects.append(Subject(code=code, name=name, is_lab=is_lab, topics=topics))
    return subjects
