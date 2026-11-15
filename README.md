# HR Agent - evidence-backed resume matching

An asynchronous FastAPI service that compares a vacancy with a resume and returns a structured assessment, a 0-100 score, and source quotes checked against the original input.

**Python / FastAPI / Pydantic / OpenAI / asyncio / Docker / GitHub Actions**

## Try it in three minutes

Python 3.12 or 3.13:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
# Copy .env.example to .env and set OPENAI_API_KEY
uvicorn app.main:create_app --factory --port 8000
```

Open [Swagger UI](http://localhost:8000/docs), or run:

```bash
curl http://localhost:8000/v1/evaluate -H "Content-Type: application/json" -H "Authorization: Bearer demo" --data-binary @examples/request.json
```

`OPENAI_API_KEY` is required at startup. Set it in the environment or `.env`. There is no keyless or heuristic scoring mode. Input resume data is sent to OpenAI; use synthetic data for public demonstrations.

Docker: copy `.env.example` to `.env`, then `docker compose up --build`.

## Why this project

The interesting engineering problem is turning a probabilistic model response into an explicit, testable API contract:

1. Pydantic parses the API input, including legacy `name`/`title` aliases and nested `jsonDataHH` resumes.
2. The full vacancy and resume are serialized as source documents. Description and additional fields are preserved.
3. The model receives a JSON schema generated from the same Pydantic model used to validate its output.
4. The server checks score ranges, types, the weighted score formula, and at least one exact source quote from each document.
5. Invalid JSON, fabricated quotes, inconsistent scores, refusals, and truncated responses produce an explicit `502`, never an invented zero score.

Calls use an async client, a concurrency semaphore, a 30-second provider timeout per attempt, and bounded exponential retries for HTTP 429/5xx. Other provider errors return `503`. SDK retries are disabled to avoid multiplied retries.

## Scoring and explanations

Every successful assessment includes three integer scores on a **0-100 scale**:

| Field | Meaning | Weight |
| --- | --- | --- |
| `formal_match` | Match to explicit requirements, responsibilities and skills | 60% |
| `spirit_match` | Match to explicitly stated seniority and working conditions | 40% |
| `overall_score` | Rounded weighted total, also returned as top-level `score` | 100% |

The server verifies the formula and rejects out-of-range or inconsistent scores. The response also includes a summary, strengths, gaps, concerns, verified source quotations, and an advisory recommendation: `proceed`, `maybe`, or `reject`. Recommendations have no server-enforced score thresholds. An 80-point score is a model assessment, not an 80% probability of success.

## API contract

`POST /v1/evaluate` accepts the request in [examples/request.json](examples/request.json).

A successful model response has this shape (illustrative mocked assessment, not a measured model result):

```json
{
  "score": 76,
  "explanation": "Relevant Python experience; FastAPI is not evidenced.",
  "analysis": {
    "overall_score": 76,
    "formal_match": 80,
    "spirit_match": 70,
    "summary": "Relevant Python experience; FastAPI is not evidenced.",
    "strengths": ["Python"],
    "gaps": ["FastAPI is not evidenced"],
    "concerns": [],
    "evidence": [
      {"source": "vacancy", "quote": "Python and FastAPI", "why_it_matters": "Required skills"},
      {"source": "resume", "quote": "Built Python APIs", "why_it_matters": "Relevant experience"}
    ],
    "recommendation": "maybe"
  },
  "vacancy_id": "v1",
  "resume_id": "r1"
}
```

`score` equals `analysis.overall_score`; `explanation` equals `analysis.summary`. The formula is `floor(0.6 * formal_match + 0.4 * spirit_match + 0.5)`. `spirit_match` is limited to explicitly stated seniority, responsibilities and working conditions. Missing evidence is not proof of missing ability.

| HTTP status | Meaning |
| --- | --- |
| `200` | Validated assessment |
| `401` | Missing or empty Bearer header, or incorrect header format |
| `422` | Invalid request body |
| `429` | Local per-token rate limit exceeded |
| `502` | Invalid, ungrounded or incomplete model output |
| `503` | Provider request failed |

`GET /health` returns service liveness, not provider readiness. Swagger exposes the full request and response schemas. Supplied IDs are preserved; absent IDs are generated.

## Verification

```bash
python -m pytest -q
```

Tests run offline with mocked provider responses. They cover the full HTTP request -> prompt -> model JSON -> validated API result path, description-only vacancies, nested resumes, provider errors/retries, malformed output, invalid types/ranges/formula and fabricated or wrong-source citations. The GitHub Actions workflow targets Python 3.12 and 3.13. These are contract tests, not evidence of real-world hiring accuracy.

## Configuration

See [.env.example](.env.example). Defaults: `MODEL_NAME=gpt-4o`, `MAX_TOKENS=2000`, `OPENAI_MAX_CONCURRENCY=5`, `OPENAI_MAX_RETRIES=3` (total attempts), `OPENAI_RETRY_BASE_DELAY=0.5`, `RATE_LIMIT=60`, `RATE_WINDOW_SECONDS=60`, `CORS_ORIGINS=*`, `LOG_LEVEL=INFO`.

## Scope and limitations

This is a portfolio demonstration and a decision-support prototype. Scores are heuristic model judgments, not calibrated probabilities or validated hiring predictions. Citation checks establish that a quote exists in its claimed source; they do not establish that the explanation logically follows from it. Prompt injection mitigations are instructions, not a security boundary. Language detection supports Russian/English only.

The Bearer header is a demo format check, not authentication. Rate limits are in memory and per token, per process. Before a public deployment, add real authentication, request size limits, shared rate limiting, restricted CORS, retention/privacy controls and operational monitoring. Do not use this prototype for automatic hiring decisions. Request bodies and model answers are not logged by the application.

The old `/admin/prompt` stub is not registered: it did not change the evaluator prompt. Prompt changes are reviewed as source changes.
