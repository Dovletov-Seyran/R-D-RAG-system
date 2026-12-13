"""Настройки backend. Значения по умолчанию — для ноутбука защиты; меняются переменными окружения."""

import os
import re

# LLM (Ollama)
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:4b-instruct")
OLLAMA_TIMEOUT = float(os.getenv("OLLAMA_TIMEOUT", "180"))
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.1"))
LLM_NUM_CTX = int(os.getenv("LLM_NUM_CTX", "8192"))  # фрагменты top-5 ≈ 5000 символов + история
# Сколько модель держится в памяти после запроса; по умолчанию Ollama выгружает её через 5 минут
OLLAMA_KEEP_ALIVE = os.getenv("OLLAMA_KEEP_ALIVE", "30m")
# Загрузить модель в память при старте backend, чтобы первый вопрос не ждал ~30 с
OLLAMA_WARMUP = os.getenv("OLLAMA_WARMUP", "1").lower() not in ("0", "false", "no", "off")

# Frontend: адреса, которым разрешены запросы (CORS), через запятую
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:8080,http://127.0.0.1:8080,http://localhost:5500,http://127.0.0.1:5500").split(",")
    if origin.strip()
]

# Чат
MAX_MESSAGE_CHARS = 2000
# Уточнение к прошлому вопросу (решение D18): не больше 3 значимых слов или слово-отсылка.
# Ловушки benchmark содержат 4–10 значимых слов, поэтому в диалоге они отклоняются без LLM.
FOLLOW_UP_MAX_TERMS = 3
FOLLOW_UP_WORDS = re.compile(
    r"(?<!\w)(это|этот|эта|эти|этого|этому|тогда|его|ее|её|их|него|нее|неё|них|он|она|оно|они|подробнее|еще|ещё)(?!\w)|^\s*а\s+если",
    re.IGNORECASE,
)
HISTORY_MESSAGES = 6           # сколько последних сообщений диалога передаётся в LLM
FRAGMENT_MAX_CHARS = 1500      # обрезка одного фрагмента в prompt

# Ровно эту фразу LLM должна вернуть, если ответа во фрагментах нет (см. prompt в rag.py)
NO_CONTEXT_TEXT = "В документах нет этой информации."
