"""CLI de pildora."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from . import cfg, pick, plates, render, source, transcript

DEFAULT_CARDS = [
    {"kicker": "PREGUNTA", "head": ["TE LEO EN", "LOS COMENTARIOS"], "sub": ["Respondé con una palabra."]},
    {"kicker": "SEGUINOS", "head": ["MÁS PÍLDORAS", "CADA SEMANA"], "sub": ["@tu-cuenta · IG y TikTok"]},
    {"kicker": "COMPARTILO", "head": ["PASÁSELO", "A ALGUIEN"], "sub": ["Que también le sirve."]},
]


def wrap_lines(text: str, max_chars: int = 18, max_lines: int = 3) -> list[str]:
    words = [w for w in text.split() if w]
    lines: list[str] = []
    for w in words:
        if not lines or len(lines[-1]) + 1 + len(w) > max_chars:
            lines.append(w)
        else:
            lines[-1] += " " + w
        if len(lines) == max_lines:
            break
    return lines or [text[:max_chars]]


def make_spec(brand: dict, args, window) -> dict:
    defaults = brand.get("defaults", {})
    start, end = window["start"], window["end"]
    title = args.title or pick.title_from(window["text"])
    hook = args.hook or title
    cards = json.loads(json.dumps(brand.get("cards") or DEFAULT_CARDS))
    for c in cards:
        c["sub"] = [s.replace("{ig_tiktok}", brand.get("social", {}).get("ig_tiktok", "@tu-cuenta"))
                     .replace("{youtube}", brand.get("social", {}).get("youtube", "@tu-canal"))
                    for s in c.get("sub", [])]
    return {
        "id": args.id or "01",
        "numero": args.numero or defaults.get("numero", "PÍLDORA"),
        "serie": brand.get("series", ""),
        "titulo": wrap_lines(title),
        "bajada": args.bajada or defaults.get("bajada", ""),
        "subtitulo": args.subtitulo or defaults.get("subtitulo", ""),
        "hook_kicker": defaults.get("hook_kicker", ""),
        "hook_titulo": wrap_lines(hook),
        "hook_sub": args.hook_sub.split("|") if args.hook_sub else [defaults.get("hook_sub", "")],
        "cards": cards,
        "fuente": str(args.source),
        "inicio": round(start, 2),
        "fin": round(end, 2),
    }


def cmd_doctor(args) -> int:
    ok = True
    for binary in ("ffmpeg", "ffprobe"):
        path = shutil.which(binary)
        print(("OK  " if path else "FALTA ") + binary + (f"  {path}" if path else ""))
        ok &= bool(path)
    try:
        import PIL  # noqa: F401
        print("OK   pillow")
    except ImportError:
        print("FALTA  pillow  (pip install pillow)")
        ok = False
    try:
        import yt_dlp  # noqa: F401
        print("OK   yt-dlp")
    except ImportError:
        print("AVISO  yt-dlp no instalado: sólo podrás usar archivos locales")
    try:
        skill = cfg.ffmpeg_skill()
        print(f"OK   ffmpeg-skill  {skill}")
    except cfg.PildoraError as exc:
        print(f"FALTA  {exc}")
        ok = False
    try:
        brand = cfg.load_brand(args.brand)
        st = plates.Style(brand)
        print(f"OK   marca  {brand.get('series', '')}  {st.w}x{st.h}")
    except cfg.PildoraError as exc:
        print(f"FALTA  {exc}")
        ok = False
    print("LISTO" if ok else "REVISAR lo marcado arriba")
    return 0 if ok else 1


def cmd_pick(args) -> int:
    brand = cfg.load_brand(args.brand)
    work = Path(args.out or "salida") / "src"
    video, subs = _resolve(args.source, work, args)
    units = transcript.sentences(subs)
    cands = pick.candidates(units)[: args.top]
    if not cands:
        print("sin candidatos")
        return 1
    for i, c in enumerate(cands, 1):
        print(f"{i:2d}. {_mmss(c['start'])}-{_mmss(c['end'])}  {c['duration']:.1f}s  score {c['score']}")
        print(f"    {c['text'][:150]}")
    print("\nElegí uno con:  pildora build \"URL\" --window 1:39-2:14")
    return 0


def _mmss(sec: float) -> str:
    sec = int(sec)
    return f"{sec // 60:02d}:{sec % 60:02d}"


def _resolve(src: str, work: Path, args):
    p = Path(src)
    if p.exists():
        return p, source.subtitles_for(p)
    if not args.max_minutes:
        raise cfg.PildoraError("falta --max-minutes")
    video = source.download(src, work, max_seconds=int(args.max_minutes * 60))
    return video, source.subtitles_for(video)


def cmd_build(args) -> int:
    brand = cfg.load_brand(args.brand)
    outroot = Path(args.out or "salida")
    slug = cfg.slugify(Path(args.source).stem if Path(args.source).exists() else args.id or "pildora")
    outdir = outroot / slug
    outdir.mkdir(parents=True, exist_ok=True)

    video, subs = _resolve(args.source, outdir / "src", args)
    units = transcript.sentences(subs)
    (outdir / "transcript.txt").write_text(transcript.as_text(units), encoding="utf-8")

    # la pieza entera no puede pasar de max_seconds: el contenido paga las placas
    plates_cfg = brand.get("plates", {})
    n_cards = len(brand.get("cards") or DEFAULT_CARDS)
    overhead = float(plates_cfg.get("hook_seconds", 2.4)) + n_cards * float(plates_cfg.get("card_seconds", 4.2))
    max_total = float(brand.get("output", {}).get("max_seconds", 60))
    content_max = max(20.0, max_total - overhead)
    content_min = min(32.0, content_max - 4)

    if args.window:
        start, end = source.parse_window(args.window)
        if end - start > content_max:
            limit = start + content_max
            fits = [u["end"] for u in units
                    if start + content_min <= u["end"] <= limit]
            end = max(fits) if fits else limit
            print(f"aviso: el tramo pedido era más largo; lo cierro en una oración "
                  f"({end - start:.1f}s) para que la pieza no pase de {max_total:.0f}s")
        chosen = next((c for c in pick.candidates(units, content_min, content_max)
                       if abs(c["start"] - start) < 1.5 and c["end"] <= start + content_max + 0.2), None)
        window = chosen or {"start": start, "end": end,
                            "text": transcript.as_text(units, start, end)}
    else:
        window = pick.best(units, content_min, content_max)

    print(f"tramo: {_mmss(window['start'])}-{_mmss(window['end'])}  ({window['end'] - window['start']:.1f}s)")
    print(f"cierre: ...{window['text'][-90:]}")

    spec = make_spec(brand, args, window)
    (outdir / "spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.dry_run:
        print(json.dumps(spec, ensure_ascii=False, indent=2))
        print("dry-run: no se renderizó nada")
        return 0

    result = render.build(video, spec, brand, outdir, keep_work=args.keep_work)
    (outdir / "run.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\nLISTO:", result["output"])
    print(f"{result['duration']}s · {result['width']}x{result['height']} · {result['fps']}fps · "
          f"{result['vcodec']}/{result['acodec']}")
    for platform, info in result["checks"].items():
        print(f"check {platform}: {'ok' if info['ok'] else 'FALLÓ'}  {len(info['failed'])} fallas")
    print(f"capturas: {outdir / 'frames.png'}")
    return 0


def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser(
        prog="pildora",
        description="De un video de 10 minutos a una píldora vertical de 60 segundos.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("source", help="URL de YouTube o ruta a un archivo local")
        p.add_argument("--brand", help="ruta a brand.json")
        p.add_argument("--out", help="carpeta de salida")
        p.add_argument("--max-minutes", type=float, default=10, help="duración máxima de la fuente")
        p.add_argument("--window", help="forzar tramo: 1:39-2:14")
        p.add_argument("--title", help="título de la píldora")
        p.add_argument("--hook", help="texto del gancho")
        p.add_argument("--hook-sub", help="subtítulo del gancho, separado por |")
        p.add_argument("--bajada", help="línea bajo el título")
        p.add_argument("--subtitulo", help="segunda línea bajo el título")
        p.add_argument("--numero", help='etiqueta, ej. "PÍLDORA 03"')
        p.add_argument("--id", help="identificador corto")
        p.add_argument("--keep-work", action="store_true", help="conservar intermedios")
        p.add_argument("--dry-run", action="store_true", help="escribir el spec y no renderizar")

    p_build = sub.add_parser("build", help="producir una píldora")
    common(p_build)
    p_build.set_defaults(func=cmd_build)

    p_pick = sub.add_parser("pick", help="listar candidatos sin cortar")
    common(p_pick)
    p_pick.add_argument("--top", type=int, default=5)
    p_pick.set_defaults(func=cmd_pick)

    p_doc = sub.add_parser("doctor", help="verificar el entorno")
    p_doc.add_argument("--brand")
    p_doc.set_defaults(func=cmd_doctor)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except cfg.PildoraError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
