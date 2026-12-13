# API чата

Контракт между frontend и backend. Реализация — `backend/app/main.py`, тесты — `tests/test_api.py`. Интерактивная документация запущенного сервиса — http://localhost:8000/docs.

## `POST /api/chat`

Задать вопрос ассистенту.

**Запрос**

```json
{
  "message": "Какие разделы должны быть в отчёте по ЛР3?",
  "history": [
    { "role": "user", "text": "Привет", "createdAt": 1760000000000 },
    { "role": "assistant", "text": "Здравствуйте! ...", "createdAt": 1760000001000 }
  ]
}
```

| Поле | Тип | Обязательно | Описание |
| --- | --- | --- | --- |
| `message` | string | да | Вопрос, 1–2000 символов |
| `history` | array | нет | Предыдущие сообщения диалога `{role, text}` (лишние поля вроде `createdAt` игнорируются); в LLM передаются последние 6, прошлый вопрос пользователя помогает искать по уточнению |

**Ответ 200**

```json
{
  "text": "Отчёт по ЛР3 должен содержать: титульный лист, цель работы, ...",
  "sources": ["Методичка ЛР3, стр. 4"],
  "finish_reason": "ok"
}
```

| Поле | Тип | Описание |
| --- | --- | --- |
| `text` | string | Ответ на русском |
| `sources` | string[] | Использованные источники в формате «Документ, стр. N» |
| `finish_reason` | string | `ok` — ответ по материалам; `no_context` — в материалах нет ответа |

При `no_context` поле `text` равно «В документах нет этой информации.», `sources` пустой. Отказ возникает в двух случаях: поиск не нашёл фрагмента с достаточным покрытием вопроса (LLM не вызывается) или LLM ответила, что во фрагментах ответа нет.

**Ошибки**

| Код | Когда | Тело |
| --- | --- | --- |
| 400 | Пустой или слишком длинный `message` | `{ "error": "message_invalid" }` |
| 503 | Ollama недоступна или не ответила за `OLLAMA_TIMEOUT`; индекс не собран | `{ "error": "service_unavailable", "detail": "…" }` |
| 500 | Внутренняя ошибка | `{ "error": "internal" }` |

При любой ошибке frontend показывает «Не удалось получить ответ. Проверьте подключение к серверу.».

## `GET /api/health`

Проверка готовности для показа и CI.

```json
{ "status": "ok", "index_loaded": true, "documents": 30, "chunks": 1832, "llm": "available", "model": "qwen3:4b-instruct", "warmup": "ready" }
```

`status` — `ok`, если индекс загружен и модель доступна, иначе `degraded`. `llm` — `available`, `model_missing` (Ollama запущена, модель не скачана) или `unavailable`. `warmup` — загрузка модели в память при старте backend (решение D20): `loading`, `ready`, `failed` (Ollama была недоступна при старте) или `off` (`OLLAMA_WARMUP=0`). Перед показом нужен `ready`.

## `POST /api/benchmark/run`

Запуск benchmark в рантайме (требование точки 2). Прогон идёт в фоне, ответ возвращается сразу.

**Запрос**

```json
{ "k": 5, "mode": "full", "question_set": "holdout" }
```

| Поле | Тип | Описание |
| --- | --- | --- |
| `k` | int | Глубина поиска для метрик, по умолчанию 5 |
| `mode` | string | `retrieval` — только поиск (Recall, MRR); `full` — поиск и ответ LLM (все 4 метрики) |
| `question_set` | string | `main` (по умолчанию) — `benchmark/questions.jsonl`, 15 вопросов; `holdout` — `benchmark/questions_holdout.jsonl`, 9 вопросов (контракт C6, решение D21) |

**Ответ 202:** `{ "run_id": "2026-11-25T14-03-12", "status": "running" }`.

| Код | Когда |
| --- | --- |
| 400 | `mode` не `retrieval`/`full`, `question_set` не `main`/`holdout` или `k` вне 1–20 — `{ "error": "request_invalid" }` |
| 409 | Прогон уже идёт — `{ "error": "benchmark_running" }` |
| 503 | Индекс не собран; для `full` — Ollama или модель недоступны |

## `GET /api/benchmark/runs/{run_id}`

Статус и результат прогона: `status` (`running` / `done` / `error`), `progress` (`done`, `total`), а после завершения — `params`, `metrics`, `questions`, `saved_to` (файлы отчёта в `benchmark/results/`). В `params` есть `question_set` и имя файла вопросов `questions`. При `error` — поле `error` с причиной. Прогоны хранятся в памяти процесса до перезапуска backend. Полный формат — контракт C3 в [ТЗ точки 2](../../docs/checkpoint-2.md#c3-запуск-benchmark-из-кода). Неизвестный `run_id` — 404.

## Расширения следующих этапов

- `GET /api/sources/{chunk_id}` — текст найденного фрагмента для просмотра источника.
- Потоковый ответ через Server-Sent Events.
- `POST /api/login` вместо демо-авторизации на стороне браузера.
