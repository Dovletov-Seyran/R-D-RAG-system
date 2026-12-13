"""Эксперименты с поиском: меняем одну настройку за раз на том же корпусе и вопросах.

    python -m benchmark.experiments

E1 — лемматизация и стоп-слова, E2 — размер фрагмента, E3 — заголовок документа
в тексте фрагмента, E4 — параметры BM25 k1 и b, E5 — общий терм для С++ и Си.
Результат печатается и сохраняется в benchmark/results/<дата>_experiments.md.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

from benchmark.run import QUESTIONS_PATH, RESULTS_DIR, compute_metrics, run_benchmark
from search import config
from search.index import build_index

BASE = dict(
    k1=config.K1, b=config.B, chunk_chars=config.CHUNK_CHARS, add_title=config.ADD_TITLE,
    lemmatize=config.LEMMATIZE, remove_stopwords=config.REMOVE_STOPWORDS,
)

EXPERIMENTS = [
    ("База", {}),
    ("E1: без лемматизации", {"lemmatize": False}),
    ("E1: без удаления стоп-слов", {"remove_stopwords": False}),
    ("E1: без лемматизации, стоп-слова сохранены", {"lemmatize": False, "remove_stopwords": False}),
    ("E2: фрагменты 500 символов", {"chunk_chars": 500}),
    ("E2: фрагменты 1500 символов", {"chunk_chars": 1500}),
    ("E3: без заголовка документа", {"add_title": False}),
    ("E4: k1 = 2.0", {"k1": 2.0}),
    ("E4: b = 0 (без нормализации длины)", {"b": 0.0}),
    ("E4: b = 1", {"b": 1.0}),
    ("E5: С++ и Си как один терм", {"merge_cpp": True}),
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Сравнить настройки BM25 на одних и тех же вопросах")
    parser.add_argument("--questions", nargs="+", type=Path, default=[QUESTIONS_PATH], metavar="JSONL")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    lines = [
        f"# Эксперименты с поиском {datetime.now():%Y-%m-%d %H:%M}",
        "",
        "Корпус и вопросы одинаковые, меняется одна настройка. Режим retrieval, k = 5. "
        "CRR — доля ловушек, отклонённых порогом покрытия "
        f"{config.NO_CONTEXT_MIN_COVERAGE}.",
        "",
        "Файлы вопросов: " + ", ".join(path.name for path in args.questions) + ".",
        "",
    ]
    baseline = {}
    for name, change in EXPERIMENTS:
        params = {**BASE, **change}
        index = build_index(**params)
        rows = []
        for path in args.questions:
            result = run_benchmark(k=5, mode="retrieval", index=index, questions_path=path, save=False)
            rows.extend(result["questions"])
        metrics = compute_metrics(rows, "retrieval")
        recall = {r["id"]: r["recall"] for r in rows if r["type"] == "normal"}
        if not change:
            if len({r["id"] for r in rows}) != len(rows):
                parser.error("В файлах вопросов повторяются ID")
            baseline = recall
            lines.extend([
                f"Обычных вопросов: {len(recall)}, ловушек: {len(rows) - len(recall)}.",
                "",
                "| Вариант | Recall@5 | MRR@5 | CRR (порог) | Recall@5 Q08 | Фрагментов | Изменение Recall по вопросам |",
                "| --- | --- | --- | --- | --- | --- | --- |",
            ])
        differences = [
            f"{qid} {value - baseline[qid]:+.3f}"
            for qid, value in recall.items() if value != baseline[qid]
        ]
        values = [metrics["recall_at_k"], metrics["mrr_at_k"], metrics["correct_rejection_rate"], recall.get("Q08")]
        scores = " | ".join("—" if value is None else f"{value:.3f}" for value in values)
        lines.append(f"| {name} | {scores} | {len(index.chunks)} | {', '.join(differences) or '—'} |")
        print(lines[-1], flush=True)
    RESULTS_DIR.mkdir(exist_ok=True)
    path = RESULTS_DIR / f"{datetime.now():%Y-%m-%dT%H-%M-%S}_experiments.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Сохранено: {path.relative_to(config.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
