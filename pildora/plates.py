"""Placas de marca: gancho, tres cierres y fondo del contenido (Pillow)."""
from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .cfg import PildoraError, find_font, hex_rgb

FPS = 30


class Style:
    def __init__(self, brand: dict):
        self.brand = brand
        c = brand["colors"]
        self.bg = hex_rgb(c["bg"])
        self.accent = hex_rgb(c["accent"])
        self.muted = hex_rgb(c["muted"])
        self.text = hex_rgb(c["text"])
        out = brand.get("output", {})
        self.w = int(out.get("width", 1080))
        self.h = int(out.get("height", 1920))
        self.f_display = find_font(brand["fonts"]["display"], brand)
        self.f_label = find_font(brand["fonts"]["label"], brand)
        self.f_body = find_font(brand["fonts"]["body"], brand)
        self.footer = brand.get("footer", "")
        self.series = brand.get("series", "")

    def font(self, path: Path, size: int) -> ImageFont.FreeTypeFont:
        return ImageFont.truetype(str(path), size)

    def fit(self, path: Path, lines: list[str], max_w: int, start: int, floor: int = 56):
        size = start
        while size > floor:
            f = self.font(path, size)
            if all(f.getbbox(l)[2] - f.getbbox(l)[0] <= max_w for l in lines):
                return f
            size -= 4
        return self.font(path, floor)


def _canvas(st: Style) -> Image.Image:
    img = Image.new("RGB", (st.w, st.h), st.bg)
    d = ImageDraw.Draw(img)
    d.rectangle([72, 74, 72 + 96, 78], fill=st.accent)
    d.text((72, 100), st.series, font=st.font(st.f_label, 30), fill=st.accent)
    d.rectangle([72, st.h - 150, st.w - 72, st.h - 148], fill=st.muted)
    d.text((72, st.h - 128), st.footer, font=st.font(st.f_label, 24), fill=st.muted)
    return img


def card_frames(st: Style, outdir: Path, kicker: str, head: list[str], sub: list[str], dur: float):
    outdir.mkdir(parents=True, exist_ok=True)
    n = int(dur * FPS)
    head_f = st.fit(st.f_display, head, 920, 112)
    kick_f = st.font(st.f_label, 32)
    sub_f = st.font(st.f_body, 42)
    line_h = int(head_f.size * 1.06)

    block_h = 46 + 26 + line_h * len(head) + 40 + 26 + len(sub) * 58
    top = int((st.h - block_h) / 2) - 40

    for i in range(n):
        t = i / FPS
        e = min(1.0, t / 0.42)
        e = 1 - (1 - e) ** 3
        a_k = max(0.0, min(1.0, (t - 0.05) / 0.30))
        a_s = max(0.0, min(1.0, (t - 0.22) / 0.40))

        img = _canvas(st)
        layer = Image.new("RGBA", (st.w, st.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)

        y = top + int((1 - e) * 56)
        d.text((72, y), kicker, font=kick_f, fill=(*st.accent, int(255 * a_k)))
        y += 46 + 26
        for ln in head:
            d.text((72, y), ln, font=head_f, fill=(*st.text, int(255 * e)))
            y += line_h
        bw = int(150 * e)
        if bw > 2:
            d.rectangle([72, y + 18, 72 + bw, y + 26], fill=(*st.accent, int(255 * e)))
        y += 40 + 26
        for ln in sub:
            d.text((72, y), ln, font=sub_f, fill=(*st.accent, int(255 * a_s)))
            y += 58

        Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB").save(
            outdir / f"frame_{i:04d}.png"
        )


def content_bg(st: Style, spec: dict, outdir: Path):
    img = _canvas(st)
    d = ImageDraw.Draw(img)
    d.text((72, 250), spec.get("numero", ""), font=st.font(st.f_label, 34), fill=st.muted)
    head = spec["titulo"]
    f = st.fit(st.f_display, head, 936, 96, 64)
    y = 306
    for ln in head:
        d.text((72, y), ln, font=f, fill=st.text)
        y += int(f.size * 1.04)
    d.rectangle([72, y + 20, 72 + 150, y + 28], fill=st.accent)
    d.text((72, 1350), spec.get("bajada", ""), font=st.font(st.f_body, 46), fill=st.accent)
    d.text((72, 1420), spec.get("subtitulo", ""), font=st.font(st.f_label, 30), fill=st.muted)
    img.save(outdir / "bg.png")


def render(spec: dict, brand: dict, outdir: Path) -> dict:
    st = Style(brand)
    plates = brand.get("plates", {})
    hook_dur = float(plates.get("hook_seconds", 2.4))
    card_dur = float(plates.get("card_seconds", 4.2))
    outdir.mkdir(parents=True, exist_ok=True)

    card_frames(st, outdir / "hook", spec.get("hook_kicker", spec.get("numero", "")),
                spec["hook_titulo"], spec["hook_sub"], hook_dur)
    for i, c in enumerate(spec["cards"], 1):
        card_frames(st, outdir / f"card{i}", c["kicker"], c["head"], c["sub"], card_dur)
    content_bg(st, spec, outdir)
    return {"hook_seconds": hook_dur, "card_seconds": card_dur, "cards": len(spec["cards"]), "style": st}


def _chime(path: Path, dur: float, amp: float = 0.16):
    sr = 48000
    n = int(dur * sr)
    buf = [0.0] * n
    for freq, delay in ((1046.5, 0.0), (1318.5, 0.09)):
        start = int(delay * sr)
        for k in range(int(0.55 * sr)):
            if start + k >= n:
                break
            t = k / sr
            env = math.exp(-7.0 * t) * min(1.0, t / 0.004)
            buf[start + k] += amp * env * (
                math.sin(2 * math.pi * freq * t) * 0.7
                + math.sin(2 * math.pi * freq * 2 * t) * 0.2
            )
    frames = bytearray()
    for v in buf:
        s = max(-1.0, min(1.0, v))
        packed = struct.pack("<h", int(s * 32767))
        frames += packed + packed
    _write_wav(path, sr, frames)


def _silence(path: Path, dur: float):
    sr = 48000
    _write_wav(path, sr, b"\x00\x00\x00\x00" * int(dur * sr))


def _write_wav(path: Path, sr: int, frames: bytes):
    with wave.open(str(path), "w") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(bytes(frames))


def audio_cues(outdir: Path, brand: dict) -> dict:
    plates = brand.get("plates", {})
    hook_dur = float(plates.get("hook_seconds", 2.4))
    card_dur = float(plates.get("card_seconds", 4.2))
    outdir.mkdir(parents=True, exist_ok=True)
    _chime(outdir / "chime.wav", card_dur)
    _silence(outdir / "silence.wav", hook_dur)
    return {"chime": str(outdir / "chime.wav"), "silence": str(outdir / "silence.wav")}
