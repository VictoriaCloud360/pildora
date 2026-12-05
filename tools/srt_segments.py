"""SRT para un corte de varios segmentos (jump cuts), rebasado al nuevo timeline.

Uso:
  srt_segments.py words.json "3781.9-3785.75,3789.75-3798.05" salida.srt [max_palabras]

- words.json: lista de {start, end, text} en MILISEGUNDOS (absolutos).
- Cada segmento se recorta y se desplaza por la duración acumulada de los anteriores.
"""
from __future__ import annotations

import json
import sys


def fmt(ms: float) -> str:
    ms = max(0, int(ms))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, x = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{x:03d}"


def main() -> int:
    words = json.load(open(sys.argv[1], encoding="utf-8"))
    segs = []
    for part in sys.argv[2].split(","):
        a, b = part.split("-")
        segs.append((float(a) * 1000.0, float(b) * 1000.0))
    out = sys.argv[3]
    max_words = int(sys.argv[4]) if len(sys.argv) > 4 else 5

    cues: list[tuple[float, float, str]] = []
    shift = 0.0
    for a, b in segs:
        win = [w for w in words if w["start"] >= a - 120 and w["end"] <= b + 120]
        cur: list[dict] = []
        for w in win:
            if cur and (len(cur) >= max_words or w["start"] - cur[-1]["end"] > 350):
                cues.append((cur[0]["start"] - a + shift, cur[-1]["end"] - a + shift,
                             " ".join(x["text"] for x in cur)))
                cur = []
            cur.append(w)
        if cur:
            cues.append((cur[0]["start"] - a + shift, cur[-1]["end"] - a + shift,
                         " ".join(x["text"] for x in cur)))
        shift += b - a

    with open(out, "w", encoding="utf-8") as f:
        for i, (s, e, text) in enumerate(cues, 1):
            t = text.strip()
            t = t[:1].upper() + t[1:] if t else t
            f.write(f"{i}\n{fmt(s)} --> {fmt(e)}\n{t}\n\n")
    print(f"cues={len(cues)} segmentos={len(segs)} total={shift / 1000:.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
