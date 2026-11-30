"""Selección de la píldora: ventanas de oraciones que abren y cierran una idea."""
from __future__ import annotations

import re

FILLERS = {"eh", "ehh", "este", "bueno", "entonces", "digamos", "mmm"}
CONTINUATIONS = ("y ", "pero ", "que ", "porque ", "aunque ", "cuando ", "si ", "o ")
QUESTION_WORDS = ("qué", "cómo", "por qué", "cuál", "quién", "dónde", "cuándo")


def _words(text: str) -> list[str]:
    return [w for w in re.split(r"\s+", text.strip()) if w]


def _score(units: list[dict], dur: float) -> tuple[float, list[str]]:
    text = " ".join(u["text"] for u in units).strip()
    last, first = units[-1]["text"].strip(), units[0]["text"].strip()
    words = _words(text)
    score, why = 0.0, []

    if last.endswith("?"):
        score += 3
        why.append("cierra en pregunta")
    elif last.endswith("."):
        score += 1
        why.append("cierra en punto")

    if 42 <= dur <= 58:
        score += 2
        why.append("duración ideal")
    elif 35 <= dur <= 65:
        score += 1

    density = len(words) / max(dur, 1)
    if 2.0 <= density <= 3.6:
        score += 1
        why.append("ritmo parejo")
    elif density < 1.2:
        score -= 1
        why.append("mucho silencio")

    if not first.lower().startswith(CONTINUATIONS):
        score += 1
    else:
        score -= 2
        why.append("arranca a mitad de frase")

    if re.search(r"\d", text):
        score += 0.5
        why.append("tiene un dato concreto")

    fillers = sum(1 for w in words if w.strip(".,¿?").lower() in FILLERS)
    if fillers / max(len(words), 1) > 0.06:
        score -= 1
        why.append("muchas muletillas")

    low = text.lower()
    if any(f" {q} " in f" {low} " for q in QUESTION_WORDS):
        score += 0.5
        why.append("plantea una pregunta")

    score += min(1.0, len(units) / 12.0)
    return score, why


def candidates(units: list[dict], min_s: float = 32, max_s: float = 46) -> list[dict]:
    out = []
    n = len(units)
    for i in range(n):
        for j in range(i + 1, n):
            dur = units[j]["end"] - units[i]["start"]
            if dur < min_s:
                continue
            if dur > max_s:
                break
            score, why = _score(units[i:j + 1], dur)
            out.append({
                "start": round(units[i]["start"], 2),
                "end": round(units[j]["end"], 2),
                "duration": round(dur, 2),
                "score": round(score, 2),
                "reasons": why,
                "text": " ".join(u["text"] for u in units[i:j + 1]),
            })
    out.sort(key=lambda x: (-x["score"], abs(x["duration"] - 50)))
    return out


def best(units: list[dict], min_s: float = 32, max_s: float = 46) -> dict:
    cands = candidates(units, min_s, max_s)
    if not cands:
        raise SystemExit("no encontré ventanas de esa duración; probá --window a mano")
    return cands[0]


def title_from(text: str, words: int = 6) -> str:
    parts = _words(re.sub(r"[¿?¡!.,;:()]", "", text))
    return " ".join(parts[:words]).upper()
