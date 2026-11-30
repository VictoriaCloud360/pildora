"""Ingesta: descarga de una URL o usa un archivo local, y mide con probe."""
from __future__ import annotations

import re
from pathlib import Path

from .cfg import PildoraError, require, run, tool_json


def probe(path: Path) -> dict:
    return tool_json("probe", [str(path)])


def duration(path: Path) -> float:
    return float(probe(path)["duration"])


def download(url: str, workdir: Path, max_seconds: int = 600, max_height: int = 720) -> Path:
    """Baja un video corto con yt-dlp y devuelve la ruta del archivo."""
    require("yt-dlp")
    workdir.mkdir(parents=True, exist_ok=True)
    template = str(workdir / "fuente.%(ext)s")
    args = [
        "yt-dlp",
        "-f", f"bv*[height<={max_height}]+ba/b[height<={max_height}]/b",
        "--write-auto-subs", "--sub-langs", "es.*,es,en.*",
        "--sub-format", "json3/srt/vtt", "--convert-subs", "srt",
        "--no-playlist", "--no-progress", "--no-warnings",
        "-o", template, url,
    ]
    run(args)
    files = sorted(workdir.glob("fuente.*"))
    videos = [f for f in files if f.suffix.lower() in {".mp4", ".webm", ".mkv", ".mov", ".m4v"}]
    if not videos:
        raise PildoraError("yt-dlp no dejó ningún video utilizable (¿URL privada o formato raro?)")
    video = videos[0]
    info = probe(video)
    if info["duration"] > max_seconds + 1:
        raise PildoraError(
            f"el video dura {info['duration'] / 60:.1f} min; el máximo configurado es "
            f"{max_seconds / 60:.0f} min (usá --max-minutes para cambiarlo)"
        )
    return video


def subtitles_for(video: Path) -> Path:
    """Devuelve el archivo de subtítulos que acompaña al video."""
    stem = video.with_suffix("")
    for ext in (".json3", ".srt", ".vtt"):
        cand = Path(str(stem) + ext)
        if cand.exists():
            return cand
    found = list(video.parent.glob("*.json3")) + list(video.parent.glob("*.srt"))
    if found:
        # prefiere español, y descarta los "-orig" (duplicados del original)
        def rank(p: Path) -> tuple[int, int]:
            name = p.name.lower()
            return (0 if ".es" in name else 1, 1 if "orig" in name else 0)
        return sorted(found, key=rank)[0]
    raise PildoraError(
        "no hay subtítulos junto al video. Esta versión usa los subtítulos existentes "
        "(YouTube los genera solo). Para audio propio hace falta ASR, todavía no incluido."
    )


def parse_window(text: str) -> tuple[float, float]:
    """'1:39-2:14' -> (99.0, 134.0). Acepta mm:ss y segundos."""
    m = re.match(r"^\s*(\d+(?::\d+)?(?:\.\d+)?)\s*-\s*(\d+(?::\d+)?(?:\.\d+)?)\s*$", text)
    if not m:
        raise PildoraError("ventana inválida: usá 'm:ss-m:ss' o 'inicio-fin' en segundos")

    def secs(v: str) -> float:
        if ":" in v:
            mm, ss = v.split(":")[:2]
            return int(mm) * 60 + float(ss)
        return float(v)

    start, end = secs(m.group(1)), secs(m.group(2))
    if end <= start:
        raise PildoraError("la ventana termina antes de empezar")
    return start, end
