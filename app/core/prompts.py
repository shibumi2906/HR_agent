# app/core/prompts.py
from __future__ import annotations
import re
from typing import Optional

SYSTEM_PROMPT = """You are an HR evaluator. Compare a RESUME with a VACANCY and produce a single JSON object.

Scoring:
- formal_match: 0–100 — how well the resume satisfies explicit requirements/responsibilities/skills.
- spirit_match: 0–100 — alignment with the role’s spirit: seniority fit, ownership, culture/tone, work conditions, intent/motivation, pace, ambiguity tolerance, collaboration style.
- overall_score: round(0.6*formal_match + 0.4*spirit_match).

Output policy:
- Output ONLY valid JSON (no markdown, no extra text).
- All free-text fields MUST be in the VACANCY language.
- Cite short verbatim quotes from inputs as evidence (anti-hallucination). Use only information present in the inputs.

JSON schema (shape to follow; values must be valid JSON types):
{
  "overall_score": 0-100,
  "formal_match": 0-100,
  "spirit_match": 0-100,
  "summary": "brief rationale",
  "strengths": ["bullet_point", "..."],
  "gaps": ["missing/weak points vs vacancy"],
  "concerns": ["red flags / risks if any"],
  "evidence": [
    {"source": "vacancy", "quote": "...", "why_it_matters": "..."},
    {"source": "resume",  "quote": "...", "why_it_matters": "..."}
  ],
  "recommendation": "proceed" | "maybe" | "reject"
}
"""

def _strip_html(text: Optional[str]) -> str:
    if not text:
        return ""
    clean = re.sub(r"<[^>]+>", " ", text)
    clean = clean.replace("&nbsp;", " ")
    return re.sub(r"\s+", " ", clean).strip()

def build_user_prompt(vacancy: dict, resume: dict, lang_hint: Optional[str] = None) -> str:
    title = vacancy.get("name") or vacancy.get("title") or ""
    vacancy_block = (
        "[VACANCY]\n"
        f"Title: {title}\n"
        f"Company: {(vacancy.get('company') or {}).get('name', '')}\n"
        f"Salary: {vacancy.get('salary','')} {vacancy.get('currency','')} per {vacancy.get('period','')}\n"
        f"Requirements: {_strip_html(vacancy.get('requirements'))}\n"
        f"Responsibilities: {_strip_html(vacancy.get('responsibilities'))}\n"
        f"WorkTerms: {_strip_html(vacancy.get('workTerms'))}\n"
    )

    r = resume.get("jsonDataHH") or resume
    resume_block = (
        "[RESUME]\n"
        f"Title: {r.get('title','')}\n"
        f"Experience: {r.get('experience','')}\n"
        f"Skills: {r.get('skill_set', r.get('skills',''))}\n"
        f"Summary: {r.get('skills','')}\n"
    )

    instr = (
        f"\nInstruction: Ответь строго JSON по указанной схеме. Язык — {lang_hint}."
        if lang_hint else
        "\nInstruction: Ответь строго JSON по указанной схеме. Язык — как в вакансии."
    )
    return vacancy_block + "\n" + resume_block + instr
