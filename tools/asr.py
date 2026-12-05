"""Transcribe local con faster-whisper y deja SRT + texto + palabras.

Uso:
  asr.py entrada.mp4 salida/ [--start 300 --end 480] [--model small]

Requiere el venv de ASR (tools/asr) o faster-whisper instalado en el intérprete.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path


def fmt(t: float) -> str:
    ms = int(round(t * 1000))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, x = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{x:03d}"


def extract_wav(src: Path, dst: Path, start: float | None, end: float | None) -> None:
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    if start is not None:
        cmd += ["-ss", str(start)]
    cmd += ["-i", str(src)]
    if end is not None:
        cmd += ["-t", str(max(0.1, end - (start or 0)))]
    cmd += ["-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(dst)]
    subprocess.run(cmd, check=True)


def read_wav(path: Path):
    import numpy as np
    with wave.open(str(path), "rb") as w:
        frames = w.readframes(w.getnframes())
        channels = w.getnchannels()
    data = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    return data


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("outdir")
    ap.add_argument("--start", type=float)
    ap.add_argument("--end", type=float)
    ap.add_argument("--model", default=os.environ.get("ASR_MODEL", "small"))
    ap.add_argument("--lang", default="es")
    args = ap.parse_args()

    from faster_whisper import WhisperModel

    src = Path(args.input)
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    offset = args.start or 0.0

    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "audio.wav"
        extract_wav(src, wav, args.start, args.end)
        model = WhisperModel(
            args.model, device="cpu", compute_type="int8",
            download_root=os.environ.get("HF_HOME"),
        )
        audio = read_wav(wav)
        segments, info = model.transcribe(
            audio, language=args.lang, vad_filter=False, word_timestamps=True,
        )
        rows = []
        for seg in segments:
            rows.append({
                "start": round(seg.start + offset, 2),
                "end": round(seg.end + offset, 2),
                "text": seg.text.strip(),
                "words": [
                    {"start": round(w.start + offset, 2), "end": round(w.end + offset, 2),
                     "text": w.word.strip()}
                    for w in (seg.words or [])
                ],
            })

    (out / "asr.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    with (out / "asr.srt").open("w", encoding="utf-8") as f:
        for i, r in enumerate(rows, 1):
            f.write(f"{i}\n{fmt(r['start'])} --> {fmt(r['end'])}\n{r['text']}\n\n")
    with (out / "asr.txt").open("w", encoding="utf-8") as f:
        for r in rows:
            m, s = divmod(int(r["start"]), 60)
            f.write(f"[{m:02d}:{s:02d}] {r['text']}\n")
    print(f"{len(rows)} segmentos · {info.duration:.0f}s de audio · modelo {args.model}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
