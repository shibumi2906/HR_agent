import re
import asyncio
import openai
from typing import Tuple
from app.core.prompts import SYSTEM_PROMPT, build_user_prompt
from app.core.scoring import normalize_score
from app.core.postprocess import clean_explanation
from app.config.settings import settings
import logging

logger = logging.getLogger("app.evaluator")

CYRILLIC_RE = re.compile(r"[А-Яа-яЁё]")

# Global semaphore to limit concurrent OpenAI calls
_openai_semaphore = asyncio.Semaphore(settings.OPENAI_MAX_CONCURRENCY)

def detect_language_from_vacancy(vacancy: dict) -> str:
    text = " ".join([
        str(vacancy.get("title", "")),
        str(vacancy.get("description", "")),
        " ".join(vacancy.get("skills", []) if isinstance(vacancy.get("skills"), list) else [])
    ])
    return "ru" if CYRILLIC_RE.search(text) else "en"

def parse_score_and_explanation(raw: str) -> Tuple[int, str]:
    lines = [l.strip() for l in raw.splitlines() if l.strip()]
    score = 0
    explanation_lines = []
    for i, l in enumerate(lines):
        if l.lower().startswith("score:"):
            try:
                score = int(re.sub(r"[^\d]", "", l.split(":", 1)[1]))
            except Exception:
                score = 0
            explanation_lines = lines[i+1:]
            break
    if not explanation_lines:
        explanation_lines = lines
    explanation = "\n".join(explanation_lines)
    return normalize_score(score), clean_explanation(explanation)

async def _openai_chat_completion(client: openai.AsyncOpenAI, user_prompt: str):
    # Retry with exponential backoff on 429/5xx
    delay = settings.OPENAI_RETRY_BASE_DELAY
    for attempt in range(1, settings.OPENAI_MAX_RETRIES + 1):
        try:
            async with _openai_semaphore:
                logger.debug("openai.call", extra={"attempt": attempt})
                return await client.chat.completions.create(
                    model=settings.MODEL_NAME,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt}
                    ],
                    max_tokens=settings.MAX_TOKENS,
                    temperature=0.2,
                )
        except openai.APIStatusError as e:  # 5xx
            logger.warning("openai.5xx", extra={"attempt": attempt, "status": getattr(e, "status_code", None)})
            if attempt == settings.OPENAI_MAX_RETRIES:
                logger.error("openai.failed", extra={"attempts": attempt})
                raise
            await asyncio.sleep(delay)
            delay *= 2
        except openai.RateLimitError:
            logger.warning("openai.429", extra={"attempt": attempt})
            if attempt == settings.OPENAI_MAX_RETRIES:
                logger.error("openai.failed", extra={"attempts": attempt})
                raise
            await asyncio.sleep(delay)
            delay *= 2

async def evaluate_resume(vacancy: dict, resume: dict) -> dict:
    lang = detect_language_from_vacancy(vacancy)

    # Fallback: no API key, return simple heuristic to keep tests and local runs working
    if not settings.OPENAI_API_KEY:
        vac_sk = set((vacancy.get("skills") or []))
        res_sk = set((resume.get("skills") or []))
        overlap = len(vac_sk & res_sk)
        total = max(1, len(vac_sk))
        base = int(100 * overlap / total)
        logger.info("evaluate.fallback", extra={"overlap": overlap, "total": total, "score": base, "lang": lang})
        if lang == "ru":
            explanation = f"Explanation: У совпадают навыки: {list(vac_sk & res_sk)}. Примерный скор без LLM."
        else:
            explanation = f"Explanation: Overlapping skills: {list(vac_sk & res_sk)}. Approximate score without LLM."
        _, cleaned = parse_score_and_explanation(f"Score: {base}\n{explanation}")
        return {"score": base, "explanation": cleaned}

    client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    user_prompt = build_user_prompt(vacancy, resume, lang_hint=lang)
    logger.info("evaluate.llm", extra={"lang": lang})

    resp = await _openai_chat_completion(client, user_prompt)
    content = resp.choices[0].message.content or ""
    score, explanation = parse_score_and_explanation(content)
    logger.debug("evaluate.result", extra={"score": score})
    return {"score": score, "explanation": explanation}
