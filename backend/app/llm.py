"""Вызов локальной LLM через Ollama: POST /api/chat без потоковой передачи."""

from __future__ import annotations

import logging
import re
import threading

import httpx

from backend.app import config

THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL)
log = logging.getLogger("backend")

# Состояние прогрева для /api/health: off — выключен, loading — модель грузится,
# ready — модель в памяти, failed — Ollama недоступна при старте
_warmup_state = "off"
_warmup_lock = threading.Lock()


class LLMUnavailable(Exception):
    """Ollama не запущена, модель не скачана или не уложилась в таймаут → HTTP 503."""


def chat(messages: list[dict], model: str | None = None) -> str:
    """Отправляет диалог в Ollama и возвращает текст ответа модели."""
    payload = {
        "model": model or config.OLLAMA_MODEL,
        "messages": messages,
        "stream": False,
        "keep_alive": config.OLLAMA_KEEP_ALIVE,
        "options": {"temperature": config.LLM_TEMPERATURE, "num_ctx": config.LLM_NUM_CTX},
    }
    try:
        response = httpx.post(f"{config.OLLAMA_URL}/api/chat", json=payload, timeout=config.OLLAMA_TIMEOUT)
    except httpx.TimeoutException as error:
        raise LLMUnavailable(f"Ollama не ответила за {config.OLLAMA_TIMEOUT:.0f} с") from error
    except httpx.HTTPError as error:
        raise LLMUnavailable(f"Ollama недоступна по адресу {config.OLLAMA_URL}: {error}") from error
    if response.status_code != 200:
        raise LLMUnavailable(f"Ollama вернула {response.status_code}: {response.text[:200]}")
    text = response.json().get("message", {}).get("content", "")
    # модели с режимом рассуждений (qwen3) могут вернуть блок <think> — пользователю он не нужен
    return THINK_BLOCK.sub("", text).strip()


def warmup(model: str | None = None) -> str:
    """Загружает модель в память Ollama: запрос с пустым prompt ничего не генерирует.

    Вызывается в фоне при старте backend. Возвращает итоговое состояние (ready / failed).
    """
    global _warmup_state
    with _warmup_lock:
        _warmup_state = "loading"
    payload = {"model": model or config.OLLAMA_MODEL, "prompt": "", "keep_alive": config.OLLAMA_KEEP_ALIVE}
    try:
        response = httpx.post(f"{config.OLLAMA_URL}/api/generate", json=payload, timeout=config.OLLAMA_TIMEOUT)
        state = "ready" if response.status_code == 200 else "failed"
    except httpx.HTTPError as error:
        log.warning("Прогрев модели не удался: %s", error)
        state = "failed"
    with _warmup_lock:
        _warmup_state = state
    log.info("Прогрев модели %s: %s", model or config.OLLAMA_MODEL, state)
    return state


def warmup_state() -> str:
    with _warmup_lock:
        return _warmup_state


def status(model: str | None = None) -> str:
    """Для /api/health: available, model_missing или unavailable."""
    model = model or config.OLLAMA_MODEL
    try:
        response = httpx.get(f"{config.OLLAMA_URL}/api/tags", timeout=3)
        response.raise_for_status()
    except httpx.HTTPError:
        return "unavailable"
    names = {m.get("name") for m in response.json().get("models", [])}
    if model in names or f"{model}:latest" in names:
        return "available"
    return "model_missing"
