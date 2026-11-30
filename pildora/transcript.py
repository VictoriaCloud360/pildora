"""Transcripción: subtítulos (json3 / srt) -> palabras y oraciones con tiempos."""
from __future__ import annotations

import json
import re
from pathlib import Path

from .cfg import PildoraError


def _fmt(ms: int) -> str:
    ms = max(0, ms)
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, x = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{x:03d}"


def _mmss(sec: float) -> str:
    sec = int(sec)
    return f"{sec // 60:02d}:{sec % 60:02d}"


def _words_from_json3(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    words: list[dict] = []
    for ev in data.get("events", []):
        t0 = ev.get("tStartMs")
        if t0 is None:
            continue
        for seg in ev.get("segs") or []:
            text = (seg.get("utf8") or "").strip()
            if not text or text == "\n":
                continue
            words.append({"start": (t0 + (seg.get("tOffsetMs") or 0)) / 1000.0, "text": text})
    words.sort(key=lambda w: w["start"])
    for i, w in enumerate(words):
        nxt = words[i + 1]["start"] if i + 1 < len(words) else w["start"] + 0.4
        w["end"] = min(nxt, w["start"] + 1.2)
    return words


def _words_from_srt(path: Path) -> list[dict]:
    raw = path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    words: list[dict] = []
    for block in re.split(r"\n\s*\n", raw):
        lines = [l for l in block.split("\n") if l.strip()]
        stamp = next((l for l in lines if "-->" in l), None)
        if not stamp:
            continue
        a, b = [x.strip() for x in stamp.split("-->")[:2]]

        def secs(v: str) -> float:
            v = v.replace(",", ".")
            h, m, s = v.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)

        start, end = secs(a), secs(b)
        text = re.sub(r"<[^>]+>", "", " ".join(lines[lines.index(stamp) + 1:]))
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            continue
        parts = text.split()
        step = (end - start) / max(len(parts), 1)
        for i, w in enumerate(parts):
            words.append({"start": start + i * step, "end": start + (i + 1) * step, "text": w})
    return words


def words(path: Path) -> list[dict]:
    suffix = path.suffix.lower()
    if suffix == ".json3":
        w = _words_from_json3(path)
    elif suffix in (".srt", ".vtt"):
        w = _words_from_srt(path)
    else:
        raise PildoraError(f"formato de subtítulos no soportado: {suffix}")
    if not w:
        raise PildoraError("los subtítulos no tienen texto utilizable")
    return w


def sentences(path: Path, min_s: float = 1.0, max_s: float = 14.0) -> list[dict]:
    """Agrupa palabras en oraciones usando puntuación; corta las que no la tienen."""
    words_ = words(path)
    out: list[dict] = []
    cur: list[dict] = []
    for i, w in enumerate(words_):
        cur.append(w)
        end_of_sentence = bool(re.search(r"[.?!…]$", w["text"]))
        dur = w["end"] - cur[0]["start"]
        if (end_of_sentence and dur >= min_s) or (dur >= max_s and len(cur) > 3):
            out.append({
                "start": round(cur[0]["start"], 2),
                "end": round(cur[-1]["end"], 2),
                "text": " ".join(x["text"] for x in cur),
            })
            cur = []
    if cur:
        out.append({
            "start": round(cur[0]["start"], 2),
            "end": round(cur[-1]["end"], 2),
            "text": " ".join(x["text"] for x in cur),
        })
    return out


def as_text(units: list[dict], start: float | None = None, end: float | None = None) -> str:
    rows = []
    for c in units:
        if start is not None and c["end"] <= start:
            continue
        if end is not None and c["start"] >= end:
            continue
        rows.append(f"[{_mmss(c['start'])}] {c['text']}")
    return "\n".join(rows)


def as_srt(units: list[dict]) -> str:
    blocks = []
    for i, c in enumerate(units, 1):
        blocks.append(f"{i}\n{_fmt(int(c['start'] * 1000))} --> {_fmt(int(c['end'] * 1000))}\n{c['text']}")
    return "\n\n".join(blocks) + "\n"
