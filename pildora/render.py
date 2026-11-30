"""Render: corta, encuadra, compone marca, une y valida."""
from __future__ import annotations

from pathlib import Path

from . import plates
from .cfg import PildoraError, tool, tool_json


def _sum(res: dict) -> dict:
    return res.get("summary", {}) or {}


def build(source: Path, spec: dict, brand: dict, outdir: Path, keep_work: bool = True) -> dict:
    """Produce la píldora y devuelve las mediciones."""
    outdir.mkdir(parents=True, exist_ok=True)
    work = outdir / "work"
    work.mkdir(parents=True, exist_ok=True)
    out_mp4 = outdir / "pildora.mp4"

    start, end = float(spec["inicio"]), float(spec["fin"])
    dur = round(end - start, 2)
    if dur <= 2:
        raise PildoraError("el tramo es demasiado corto")

    meta = plates.render(spec, brand, outdir)
    cues = plates.audio_cues(work, brand)
    width = int(brand.get("output", {}).get("width", 1080))
    lufs = float(brand.get("output", {}).get("lufs", -14))
    tp = float(brand.get("output", {}).get("tp", -1.5))

    # 1. tramo y tarjeta
    clip = work / "clip.mp4"
    tool("cut", [str(source), "--start", f"{start}", "--end", f"{end}", "--accurate",
                 "-o", str(clip), "--overwrite"])
    card = work / "card.mp4"
    tool("fit", [str(clip), "--aspect", "16:9", "--width", str(width), "-o", str(card), "--overwrite"])

    # 2. fondo de marca + composición
    bg = work / "bg.mp4"
    tool("insert", [str(outdir / "bg.png"), "--duration", f"{dur}", "-o", str(bg), "--overwrite"])
    visual = work / "visual.mp4"
    tool("overlay", [str(bg), "--video", str(card), "--position", "center",
                     "--scale", str(width), "-o", str(visual), "--overwrite"])

    # 3. audio del contenido
    narr = work / "narr.wav"
    tool("audio", [str(clip), "-o", str(narr), "--overwrite"])
    content = work / "content.mp4"
    tool("audio", [str(visual), "--replace", str(narr), "-o", str(content), "--overwrite"])

    # 4. placas animadas (video) con su audio
    parts: list[Path] = []
    for i, name in enumerate(["hook", "card1", "card2", "card3"]):
        if not (outdir / name).exists():
            continue
        raw = work / f"{name}.mp4"
        tool("sequence", ["--dir", str(outdir / name), "--pattern", "frame_%04d.png",
                          "--fps", "30", "-o", str(raw), "--overwrite"])
        full = work / f"{name}_full.mp4"
        cue = cues["silence"] if name == "hook" else cues["chime"]
        tool("audio", [str(raw), "--replace", cue, "-o", str(full), "--overwrite"])
        parts.append(full)

    # 5. unión y normalización
    master = work / "master.mp4"
    tool("join", [str(parts[0]), str(content)] + [str(p) for p in parts[1:]]
         + ["--transition", "none", "-o", str(master), "--overwrite"])
    tool("loudness", [str(master), f"--lufs={lufs}", f"--tp={tp}", "-o", str(out_mp4), "--overwrite"])

    # 6. validación por plataforma
    checks = {}
    for platform in ("reels", "tiktok", "shorts"):
        res = tool_json("check", [str(out_mp4), "--platform", platform])
        checks[platform] = {
            "ok": res.get("ok"),
            "failed": [c for c in res.get("checks", []) if c.get("status") == "FAIL"],
        }

    # 7. capturas de control
    times = [1.2, round(meta["hook_seconds"] + dur / 2, 1),
             round(meta["hook_seconds"] + dur + 2.0, 1),
             round(meta["hook_seconds"] + dur + 6.2, 1),
             round(meta["hook_seconds"] + dur + 10.4, 1)]
    look_args: list[str] = [str(out_mp4)]
    for t in times:
        look_args += ["--at", str(t)]
    look_args += ["-o", str(outdir / "frames.png"), "--overwrite"]
    try:
        tool("look", look_args)
    except PildoraError:
        pass  # las capturas son para revisar, no bloquean

    info = tool_json("probe", [str(out_mp4)])
    if not keep_work:
        for f in work.glob("*"):
            try:
                f.unlink()
            except OSError:
                pass

    return {
        "output": str(out_mp4),
        "duration": round(float(info["duration"]), 2),
        "width": info["video"]["width"],
        "height": info["video"]["height"],
        "fps": info["video"]["fps"],
        "vcodec": info["video"]["codec"],
        "acodec": info["audio"]["codec"],
        "checks": checks,
        "spec": spec,
    }
