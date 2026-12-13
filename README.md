# RAG-ассистент кафедры ИУ-5

Русскоязычный чат-помощник по учебно-методической документации кафедры ИУ-5 МГТУ им. Н. Э. Баумана: поиск фрагментов методичек через BM25 и ответ локальной LLM со ссылкой на источник.

![Экран чата](docs/images/chat.png)

## Тема и пользователь

**Тема НИРС:** исследование эффективности RAG-системы для поиска и обработки учебно-методической документации кафедры ИУ-5.

**Пользователь:** студент кафедры, которому нужно быстро найти требования к лабораторной работе, курсовому проекту или дисциплине и проверить ответ по исходной методичке. Дополнительно — преподаватель, который хочет понять, что ассистент отвечает студентам.

Пример задачи: «Какие разделы должны быть в отчёте по лабораторной работе №3?». Студент входит в систему, задаёт вопрос, получает краткий ответ и видит источник: название методички и страницу.

## Что готово

| Материал | Статус |
| --- | --- |
| Продуктовые и технические спецификации | Подготовлены, см. [spec/](spec/) |
| Интерфейс | Вход, чат на реальном API с источниками и выделенным отказом, история диалогов, экран Benchmark, адаптивная вёрстка — [frontend/](frontend/) |
| API | `POST /api/chat`, `GET /api/health`, запуск benchmark — [spec/tech/api.md](spec/tech/api.md) |
| Корпус | 30 документов `D01…D30` (1 курс, 1 семестр), извлечённый текст — [corpus/](corpus/) |
| BM25-поиск | Собственный индекс, лемматизация, отказ без контекста — [search/](search/), 26 тестов вместе с benchmark |
| Benchmark | Основной набор (10 вопросов + 5 ловушек) и контрольный (6 + 3), вместе покрывают все 30 документов; запуск в рантайме из консоли и через API; эксперименты E1–E5 — [benchmark/](benchmark/) |
| Backend, LLM | FastAPI + Ollama (`qwen3:4b-instruct`): чат с источниками, двухуровневый отказ, уточнения в диалоге, студенческие сокращения («матан», «начерталка»), прогрев модели, benchmark через API с выбором набора — [backend/](backend/), 50 тестов |
| Отчёт по НИРС | Корпус, предобработка, BM25, отказ, методика, результаты, ошибки, вывод о ранжировании — [docs/report.md](docs/report.md) |

**Итоговые результаты** (прогоны `full` 2026-12-13, MacBook Pro M3, 8 ГБ):

| Набор | Recall@5 | MRR@5 | Accuracy | Correct Rejection Rate |
| --- | --- | --- | --- | --- |
| Основной, 15 вопросов — [отчёт](benchmark/results/2026-12-13T13-14-20_full.md) | 0.960 | 1.000 | 0.900 | 1.000 |
| Контрольный, 9 вопросов — [отчёт](benchmark/results/2026-12-13T13-16-27_full.md) | 0.769 | 1.000 | 0.000 | 1.000 |

Первый найденный документ релевантен на всех 16 обычных вопросах. На длинных разговорных вопросах контрольного набора порог отказа, подобранный на основном наборе, даёт ложные отказы — разбор в [отчёте](docs/report.md#вывод-о-качестве-ранжирования) и [benchmark/README.md](benchmark/README.md#итоговые-результаты-точка-3).

**Третья контрольная точка — итоговая защита.** Задачи, контракты и чек-лист — [ТЗ точки 3](docs/checkpoint-3.md); текст слайдов — [бриф презентации](docs/presentation.md); живое демо и подготовка стенда — [сценарий показа](docs/demo-script.md).

## Запуск системы

Нужны Python 3.12+ и [Ollama](https://ollama.com/). Все команды — из корня репозитория.

**1. Зависимости и индекс** (один раз):

```bash
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
python -m search.build             # BM25-индекс из corpus/processed (~1 с)
```

**2. Модель** (один раз, ~2.5 ГБ):

```bash
ollama pull qwen3:4b-instruct
```

**3. Запуск** — в трёх окнах терминала:

```bash
ollama serve                                   # если Ollama не запущена как приложение
uvicorn backend.app.main:app --port 8000       # backend
python3 -m http.server 8080 --directory frontend   # интерфейс: http://localhost:8080
```

Проверка готовности: http://localhost:8000/api/health — `"status": "ok"`, `"index_loaded": true`, `"llm": "available"`, `"warmup": "ready"` (модель загружена в память при старте backend). Документация API в браузере — http://localhost:8000/docs.

**4. Интерфейс:** открыть http://localhost:8080 и войти с демо-учётной записью **admin / admin**. История диалогов хранится в `localStorage` браузера. Без backend интерфейс открывается, но на вопрос покажет ошибку соединения.

| Вход | Новый диалог |
| --- | --- |
| ![Вход](docs/images/login.png) | ![Новый диалог](docs/images/welcome.png) |

Вопрос из консоли:

```bash
curl -s localhost:8000/api/chat -H 'Content-Type: application/json' -d '{"message": "Что такое дополнительный код?"}'
```

Модель и адреса меняются переменными окружения: `OLLAMA_MODEL`, `OLLAMA_URL`, `OLLAMA_TIMEOUT`, `OLLAMA_WARMUP`, `OLLAMA_KEEP_ALIVE`, `CORS_ORIGINS` — см. [backend/README.md](backend/README.md).

## Повтор проверки (benchmark)

```bash
python -m benchmark.run                                        # только поиск: Recall@5, MRR@5 — секунды
python -m benchmark.run --mode full --api http://localhost:8000    # с ответами LLM: все 4 метрики, ~2 мин
python -m benchmark.run --questions benchmark/questions_holdout.jsonl   # контрольный набор
python -m pytest                                               # тесты поиска, benchmark и API
```

Тот же прогон через API — так benchmark запускается на защите:

```bash
curl -s -X POST localhost:8000/api/benchmark/run -H 'Content-Type: application/json' -d '{"k": 5, "mode": "full", "question_set": "holdout"}'
curl -s localhost:8000/api/benchmark/runs/<run_id>             # статус, прогресс, затем метрики
```

Результаты сохраняются в `benchmark/results/`. Подробности — [benchmark/README.md](benchmark/README.md), [search/README.md](search/README.md), [corpus/README.md](corpus/README.md).

## Архитектура рабочей версии

| Сервис | Технология | Назначение |
| --- | --- | --- |
| frontend | HTML, CSS, JavaScript без сборки | Вход, чат, история, источники, отказ, экран Benchmark |
| backend | Python 3.12, FastAPI | API чата, сборка контекста, вызов поиска и LLM |
| search | Python, собственный BM25, pymorphy3 | Индекс фрагментов, BM25-поиск, порог отказа |
| llm | Ollama, `qwen3:4b-instruct` | Генерация ответа по найденным фрагментам |
| corpus | PDF/DOCX → текст по страницам → фрагменты + metadata | 30 документов 1 семестра `D01…D30` |

Путь запроса: браузер → backend (раскрытие сокращений) → BM25-поиск → backend (prompt) → LLM → backend → браузер с ответом и источниками. Подробнее — [spec/tech/architecture.md](spec/tech/architecture.md).

```mermaid
flowchart LR
    U["Студент в браузере"] --> F["frontend"]
    F -->|POST /api/chat| B["backend: FastAPI"]
    B --> S["search: BM25"]
    S --> I["Индекс фрагментов методичек"]
    B --> L["LLM: Ollama"]
    B -->|ответ + источники| F
```

## Структура репозитория

```text
.
├── README.md               описание проекта и запуск
├── CONTRIBUTING.md         правила проекта: ветки, Pull Request, review
├── CHANGE_HISTORY.md       журнал значимых изменений
├── frontend/               статический прототип интерфейса
├── backend/                FastAPI: чат, вызов поиска и LLM, запуск benchmark
├── search/                 собственный BM25, токенизатор, фрагменты
├── corpus/                 30 документов: manifest и извлечённый текст
├── benchmark/              вопросы, прогон и 4 метрики, сохранённые результаты
├── tests/                  pytest: поиск, benchmark, API
├── spec/
│   ├── product/            продукт, сценарии, интерфейс
│   ├── tech/               архитектура, API, RAG, проверка
│   ├── team.md             команда и зоны ответственности
│   ├── plan.md             план и контрольные точки
│   └── decisions.md        журнал решений
├── docs/                   отчёт по НИРС, ТЗ точек, бриф презентации, сценарий показа, проверка
├── scripts/check_docs.py   проверка структуры и ссылок документации
└── .github/                шаблон PR и workflow проверки документации
```

Подробнее — [docs/repository-structure.md](docs/repository-structure.md).

## Документация

| Раздел | Документ |
| --- | --- |
| Продукт | [Спецификация продукта](spec/product/product.md) · [Сценарии](spec/product/scenarios.md) · [Интерфейс](spec/product/interface.md) |
| Техника | [Архитектура](spec/tech/architecture.md) · [API](spec/tech/api.md) · [RAG и BM25](spec/tech/rag.md) · [Способ проверки](spec/tech/testing.md) |
| Организация | [Команда](spec/team.md) · [План](spec/plan.md) · [Решения](spec/decisions.md) · [Правила работы](CONTRIBUTING.md) |
| Исследование | [Отчёт по НИРС](docs/report.md) · [Benchmark и эксперименты](benchmark/README.md) |
| Контрольные точки | [Точка 1](docs/checkpoint-1.md) · [Точка 2](docs/checkpoint-2.md) · [Точка 3](docs/checkpoint-3.md) · [Бриф презентации](docs/presentation.md) · [Сценарий показа](docs/demo-script.md) · [Проверка](docs/verification.md) · [Источники](docs/sources.md) |

## Проверка документации

```bash
python3 scripts/check_docs.py
```

Скрипт проверяет наличие обязательных файлов и что все локальные ссылки в Markdown ведут на существующие файлы. На каждый push в `main` и Pull Request GitHub Actions запускает этот скрипт, проверку синтаксиса JavaScript, сборку индекса и все тесты `pytest` (без LLM).

## Команда

| Участник | GitHub | Зона ответственности |
| --- | --- | --- |
| Сейран Довлетов | [@Dovletov-Seyran](https://github.com/Dovletov-Seyran) | Backend и интеграция |
| Темирлан Ашкеров | [@ashkerov](https://github.com/ashkerov) | RAG: корпус, BM25, benchmark |
| Анна Гремина | [@Creature547](https://github.com/Creature547) | Frontend и интерфейс |

Подробное распределение — [spec/team.md](spec/team.md).
