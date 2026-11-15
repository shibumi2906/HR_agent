import re
import asyncio
import openai
from app.api.schemas import ModelEvaluation
from app.core.prompts import SYSTEM_PROMPT, build_user_prompt
from app.config.settings import settings
import logging

logger = logging.getLogger("app.evaluator")

CYRILLIC_RE = re.compile(r"[А-Яа-яЁё]")

# Global semaphore to limit concurrent OpenAI calls
_openai_semaphore = asyncio.Semaphore(settings.OPENAI_MAX_CONCURRENCY)

def detect_language_from_vacancy(vacancy: dict) -> str:
    text = " ".join(string_values({key: value for key, value in vacancy.items() if key != "id"}))
    return "ru" if CYRILLIC_RE.search(text) else "en"

class InvalidModelResponse(ValueError):
    """The provider returned an unusable or ungrounded evaluation."""


def string_values(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from string_values(child)
    elif isinstance(value, list):
        for child in value:
            yield from string_values(child)


def parse_evaluation(raw: str, vacancy: dict, resume: dict) -> ModelEvaluation:
    try:
        result = ModelEvaluation.model_validate_json(raw)
        sources = {"vacancy": vacancy, "resume": resume}
        for item in result.evidence:
            if not item.quote.strip() or not any(item.quote in text for text in string_values(sources[item.source])):
                raise ValueError("Quote not present in claimed source")
        if {item.source for item in result.evidence} != {"vacancy", "resume"}:
            raise ValueError("Both sources require evidence")
        expected = (6 * result.formal_match + 4 * result.spirit_match + 5) // 10
        if result.overall_score != expected:
            raise ValueError("Inconsistent score")
        return result
    except (ValueError, TypeError) as exc:
        raise InvalidModelResponse("Invalid structured evaluation") from exc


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
                    response_format={"type": "json_object"},
                )
        except openai.APIStatusError as e:  # 5xx
            logger.warning("openai.status_error", extra={"attempt": attempt, "status": getattr(e, "status_code", None)})
            if e.status_code != 429 and e.status_code < 500:
                raise
            if attempt == settings.OPENAI_MAX_RETRIES:
                logger.error("openai.failed", extra={"attempts": attempt})
                raise
            await asyncio.sleep(delay)
            delay *= 2

async def evaluate_resume(vacancy: dict, resume: dict) -> dict:
    lang = detect_language_from_vacancy(vacancy)

    user_prompt = build_user_prompt(vacancy, resume, lang_hint=lang)
    async with openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY, max_retries=0, timeout=30.0) as client:
        resp = await _openai_chat_completion(client, user_prompt)
    if not resp.choices or resp.choices[0].finish_reason != "stop":
        raise InvalidModelResponse("Incomplete model response")
    result = parse_evaluation(resp.choices[0].message.content or "", vacancy, resume)
    return {"score": result.overall_score, "explanation": result.summary,
            "analysis": result.model_dump()}
