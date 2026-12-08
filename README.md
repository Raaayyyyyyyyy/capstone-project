# AI-Powered Intelligent Study Companion

Upload your syllabus, previous-year papers and notes. Get topic analysis,
coverage gaps, a RAG study assistant, quizzes and a personalized exam plan.

## Features
| Page | What it does | Needs API key |
|---|---|---|
| Syllabus | Parses a syllabus PDF into subjects, units and topics | No |
| Papers | Splits papers into questions and matches each to a topic | No |
| Importance | Ranks topics by marks, recurrence and question count | No |
| Notes | Shows which topics your notes cover, partly cover or miss | No |
| Assistant | Answers questions from your notes, citing file and page | Yes |
| Plan | Builds a day-by-day study plan | No |
| Quiz | Generates multiple choice questions and marks them | Yes |

## How it works
1. PyMuPDF extracts text page by page.
2. Rule-based parsers read the syllabus and question papers.
3. `all-MiniLM-L6-v2` (runs locally) turns topics, questions and note chunks into
   vectors; similarity between vectors is used for matching and retrieval.
4. SQLite stores everything in `data/`.
5. Gemini writes assistant answers and quizzes. Answers use only retrieved note
   excerpts, and the relevant excerpts are sent to the Gemini API.

## Setup (Windows PowerShell)
    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    Copy-Item .env.example .env
    # add LLM_API_KEY to .env, then pick a model:
    python -m tests.list_models
    streamlit run app.py

The first run downloads the embedding model, so it needs an internet connection.

## Checks
    python -m tests.try_rag          # assistant logic (no model or API key needed)
    python -m tests.try_resyllabus   # re-upload keeps papers and notes
    python -m tests.try_rag_scores   # real similarity scores for your saved notes

## Limitations
- Scanned or handwritten PDFs are not supported (no OCR).
- The syllabus and paper parsers expect the layout they were written for.
- Matching and coverage are similarity estimates and can be wrong.
