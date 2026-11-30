"""Configuración, marca y utilidades de proceso."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BRAND = ROOT / "brand" / "brand.json"


class PildoraError(RuntimeError):
    pass


def load_brand(path: str | None = None) -> dict:
    p = Path(path) if path else DEFAULT_BRAND
    if not p.exists():
        raise PildoraError(f"no encuentro la marca: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def hex_rgb(value: str) -> tuple[int, int, int]:
    v = value.lstrip("#")
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))


def find_font(name: str, brand: dict) -> Path:
    """Busca una tipografía en brand/fonts (o en las carpetas del sistema)."""
    candidates = []
    local = ROOT / "brand" / "fonts" / name
    if local.exists():
        return local
    dirs = brand.get("fonts_dir") or []
    for d in dirs:
        candidates.append(Path(d) / name)
    for c in candidates:
        if c.exists():
            return c
    raise PildoraError(
        f"falta la tipografía {name}. Ponela en brand/fonts/ o ajustá 'fonts_dir' en brand.json"
    )


def ffmpeg_skill() -> Path:
    """Ubica el motor ffmpeg-skill."""
    env = os.environ.get("PILDORA_FFMPEG_SKILL")
    options = []
    if env:
        options.append(Path(env))
    options += [
        ROOT / "vendor" / "ffmpeg-skill",
        Path.home() / ".dsh" / "skills" / "ffmpeg-skill",
        Path.home() / ".claude" / "skills" / "ffmpeg-skill",
    ]
    for o in options:
        if (o / "scripts" / "probe.py").exists():
            return o
    raise PildoraError(
        "no encuentro ffmpeg-skill. Corré setup.ps1/setup.sh o definí PILDORA_FFMPEG_SKILL"
    )


def require(binary: str) -> str:
    p = shutil.which(binary)
    if not p:
        raise PildoraError(f"falta {binary} en el PATH")
    return p


def run(cmd: list[str], cwd: Path | None = None) -> str:
    """Ejecuta y devuelve stdout; en error, levanta con la cola de stderr."""
    proc = subprocess.run(
        [str(c) for c in cmd],
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-6:]
        raise PildoraError("falló: " + " ".join(str(c) for c in cmd[:3]) + "\n" + "\n".join(tail))
    return proc.stdout


def tool(name: str, args: list[str]) -> str:
    """Ejecuta una herramienta del motor con el intérprete actual."""
    script = ffmpeg_skill() / "scripts" / f"{name}.py"
    if not script.exists():
        raise PildoraError(f"el motor no tiene {name}.py")
    return run([sys.executable, str(script)] + args)


def tool_json(name: str, args: list[str]) -> dict:
    out = tool(name, args + ["--json-brief"])
    out = out.strip()
    start = out.find("{")
    if start < 0:
        raise PildoraError(f"{name} no devolvió JSON")
    try:
        return json.loads(out[start:])
    except json.JSONDecodeError as exc:  # pragma: no cover
        raise PildoraError(f"{name} devolvió JSON inválido: {exc}") from exc


def slugify(text: str, fallback: str = "pildora") -> str:
    keep = []
    for ch in text.lower():
        if ch.isalnum():
            keep.append(ch)
        elif ch in " -_":
            keep.append("-")
    slug = "".join(keep).strip("-")
    while "--" in slug:
        slug = slug.replace("--", "-")
    return (slug[:60] or fallback)
