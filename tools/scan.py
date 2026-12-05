"""Barrido: transcribe ventanas sueltas de un video largo con un solo modelo cargado.

Uso:
  scan.py entrada.mp4 salida/ --offsets 480,720,960 --window 60 --model small

Deja salida/scan.txt con [mm:ss] por ventana, para buscar a mano o con grep.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np


def extract(src: Path, dst: Path, start: float, dur: float) -> None:
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-ss", str(start), "-i", str(src), "-t", str(dur),
        "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(dst),
    ], check=True)


def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        frames = w.readframes(w.getnframes())
        ch = w.getnchannels()
    data = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    return data


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("outdir")
    ap.add_argument("--offsets", required=True, help="segundos separados por coma")
    ap.add_argument("--window", type=float, default=60)
    ap.add_argument("--model", default="small")
    ap.add_argument("--lang", default="es")
    args = ap.parse_args()

    from faster_whisper import WhisperModel

    src = Path(args.input)
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    offsets = [float(x) for x in args.offsets.split(",") if x.strip()]

    model = WhisperModel(args.model, device="cpu", compute_type="int8",
                         download_root=os.environ.get("HF_HOME"))
    lines: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        for off in offsets:
            extract(src, wav, off, args.window)
            segments, _ = model.transcribe(read_wav(wav), language=args.lang,
                                           vad_filter=False, word_timestamps=False)
            for seg in segments:
                t = off + seg.start
                lines.append(f"[{int(t // 60):02d}:{int(t % 60):02d}] {seg.text.strip()}")
            lines.append("")
    (out / "scan.txt").write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(offsets)} ventanas · {args.window:.0f}s c/u -> {out / 'scan.txt'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
