# Vacancy-Resume Evaluator (Async)

Асинхронный сервис (FastAPI, ASGI) для оценки соответствия резюме и вакансии с использованием OpenAI GPT‑4o. Принимает JSON с данными вакансии и резюме, возвращает оценку 0–100 и объяснение на языке вакансии (ru/en). Готов к запуску в Docker и тестированию. Есть безопасная заглушка (эвристика) на случай отсутствия ключа OpenAI.

- Python **3.12.9**
- FastAPI + httpx + OpenAI GPT‑4o (async)
- Контейнеризация: `docker-compose up --build`
- Полностью JSON-ввод/вывод
- Правило языка: объяснение = язык текста вакансии

## Содержание
- Аннотация
- Файловая структура
- API спецификация (эндпоинты, запросы/ответы, ошибки)
- Конфигурация и переменные окружения
- Запуск (локально и в Docker)
- Тестирование
- Замечания по безопасности и интеграции (CORS)
- Масштабирование и лимиты
- Логирование

---

## Аннотация проекта
Сервис предоставляет публичное API для анализа пары «вакансия–резюме». Анализ производится с помощью OpenAI GPT‑4o в асинхронном режиме. Если ключ OpenAI отсутствует, включается эвристическая заглушка, считающая процент совпадения навыков между вакансияй и резюме, что позволяет тестировать интеграцию без внешнего API.

Ключевые особенности:
- Автоопределение языка вакансии (ru/en) и генерация объяснения на том же языке.
- Простое API для партнёров (с поддержкой CORS), авторизация через Bearer-токен на уровне заголовка.
- Админ‑эндпоинт для просмотра/замены системного промта (без БД).

---

## Файловая структура
```
project_root/
├─ app/
│  ├─ __init__.py
│  ├─ main.py                    # Создание FastAPI приложения, CORS, logging middleware
│  ├─ api/
│  │  ├─ __init__.py
│  │  ├─ deps.py                 # Authorization + rate limit
│  │  ├─ schemas.py              # Pydantic‑схемы запросов/ответов
│  │  └─ routers/
│  │     ├─ evaluate.py          # POST /v1/evaluate
│  │     ├─ health.py            # GET /health
│  │     └─ admin.py             # GET/POST /admin/prompt
│  ├─ core/
│  │  ├─ prompts.py              # SYSTEM_PROMPT и сборка user‑prompt
│  │  ├─ evaluator.py            # GPT‑логика, concurrency, retries, logging, fallback
│  │  ├─ scoring.py              # Нормализация оценок
│  │  └─ postprocess.py          # Очистка объяснения
│  └─ config/
│     └─ settings.py             # Настройки через pydantic‑settings (вкл. логирование)
├─ data/
│  ├─ vacancy.sample.json
│  └─ resume.sample.json
├─ tests/
│  ├─ test_api_evaluate.py
│  └─ test_core_evaluator.py
├─ .dockerignore
├─ Dockerfile
├─ docker-compose.yml
├─ requirements.txt
└─ README.md
```

---

## API спецификация
Базовый URL: `http(s)://<host>:8000`

Аутентификация: заголовок `Authorization: Bearer <token>` обязателен (простая проверка формата; содержимое токена не валидируется в рамках демо).

### Healthcheck
- Метод: `GET /health`
- Ответ:
```json
{"status":"ok"}
```

### Оценка соответствия резюме и вакансии
- Метод: `POST /v1/evaluate`
- Заголовки:
  - `Content-Type: application/json`
  - `Authorization: Bearer <token>`
- Тело запроса:
```json
{
  "vacancy": {
    "id": "v1",
    "title": "Backend Developer",
    "description": "We need Python developer with FastAPI",
    "skills": ["Python", "FastAPI"]
  },
  "resume": {
    "id": "r1",
    "name": "John Doe",
    "experience": "3 years",
    "skills": ["Python", "Django"]
  }
}
```
- Успешный ответ:
```json
{
  "score": 0,
  "explanation": "string in the vacancy language",
  "vacancy_id": "v1",
  "resume_id": "r1"
}
```
  - `score`: целое число 0–100
  - `explanation`: текст объяснения на языке вакансии (ru/en)

- Ошибки:
  - `401 Unauthorized` — отсутствует корректный `Authorization` заголовок
  - `422 Unprocessable Entity` — невалидный JSON или отсутствуют обязательные поля
  - `429 Too Many Requests` — превышен лимит запросов с одного токена в окно времени

### Админ: работа с системным промтом
- Метод: `GET /admin/prompt`
  - Ответ: `{ "prompt": "..." }`
- Метод: `POST /admin/prompt`
  - Тело: `{ "prompt": "новый текст" }`
  - Ответ: `{ "status": "updated", "prompt": "новый текст" }`

---

## Конфигурация и переменные окружения
Используется `pydantic-settings` с файлом `.env` (необязателен). Пример значений:
```
OPENAI_API_KEY=sk-...         # при пустом значении включится эвристическая заглушка
MODEL_NAME=gpt-4o             # опционально
MAX_TOKENS=500                # опционально
CORS_ORIGINS=https://partner-site.com,https://your-frontend.com  # по умолчанию: *
RATE_LIMIT=60                  # запросов на токен за окно
RATE_WINDOW_SECONDS=60         # размер окна (сек)
OPENAI_MAX_CONCURRENCY=5       # параллельные вызовы к OpenAI
OPENAI_MAX_RETRIES=3           # число повторов при ошибках 429/5xx
OPENAI_RETRY_BASE_DELAY=0.5    # базовая задержка перед повтором (сек)
LOG_LEVEL=INFO                 # уровень логирования (DEBUG/INFO/WARN/ERROR)
```

---

## Запуск

### Docker (рекомендуется)
```bash
docker-compose up --build
```
Приложение поднимется на `http://localhost:8000`.

### Локально (без Docker)
```bash
python -m venv .venv
. .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:create_app --host 0.0.0.0 --port 8000
```

---

## Примеры запросов

curl:
```bash
curl -X POST http://localhost:8000/v1/evaluate \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer test" \
  -d '{"vacancy": {"id":"v1","title":"Backend Developer","description":"We need Python developer with FastAPI","skills":["Python","FastAPI"]}, "resume": {"id":"r1","name":"John Doe","experience":"3 years","skills":["Python","Django"]}}'
```

fetch (браузер/Frontend):
```javascript
fetch("https://api.your-domain.com/v1/evaluate", {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    "Authorization": "Bearer PARTNER_TOKEN"
  },
  body: JSON.stringify({
    vacancy: { id: "v1", title: "Разработчик Python", skills: ["Python","FastAPI"] },
    resume: { id: "r1", name: "Иван", skills: ["Python","Django"] }
  })
}).then(r => r.json()).then(console.log).catch(console.error);
```

---

## Тестирование
Запуск тестов (при локальной установке зависимостей):
```bash
pytest -q
```
Что проверяется:
- `tests/test_core_evaluator.py`: нормализация оценки в диапазоне 0–100
- `tests/test_api_evaluate.py`: успешный вызов `/v1/evaluate` (c Bearer‑заголовком) и наличие ключей `score` и `explanation` в ответе

Примечание: при отсутствии `OPENAI_API_KEY` используется заглушка — это позволяет тестировать API и интеграцию без внешнего доступа к OpenAI.

---

## Замечания по безопасности и интеграции
- Авторизация простая (только формат заголовка). Для продакшена добавьте валидацию токенов/ключей.
- Настройте `CORS_ORIGINS` на список доменов партнёров.
- Хранить ключи только в секретах окружения и секрет‑хранилищах, а не в репозитории.

---

## Масштабирование и лимиты
- Нагрузка 1000 запросов за 5 часов (~0.055 rps) не представляет проблемы для текущего стека.
- При пиках:
  - встроенный rate‑limit вернёт `429` при превышении `RATE_LIMIT` в окно `RATE_WINDOW_SECONDS` для одного токена;
  - вызовы к OpenAI ограничены семафором `OPENAI_MAX_CONCURRENCY`; на 429/5xx выполняются повторные попытки с экспоненциальной задержкой;
  - для больших бурстов можно добавить очередь и горизонтально масштабировать сервис (несколько инстансов за reverse‑proxy).

---

## Логирование
- Уровень задаётся `LOG_LEVEL` (по умолчанию `INFO`).
- Middleware логирует каждую HTTP‑заявку: метод, путь, статус, время обработки, IP клиента. Тела запросов/ответов не логируются.
- Модуль `app.core.evaluator` пишет события: режим (fallback/LLM), попытки вызова OpenAI, 429/5xx с ретраями, итоговый score.
- В продакшене для access‑логов uvicorn можно запустить сервер так:
  ```bash
  uvicorn app.main:create_app --host 0.0.0.0 --port 8000 --access-log
  ```
