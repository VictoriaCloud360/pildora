#!/usr/bin/env bash
# setup.sh - prepara el entorno en macOS / Linux.
# Uso: bash setup.sh [--asr]
set -u
cd "$(dirname "$0")"
WITH_ASR=0
[ "${1:-}" = "--asr" ] && WITH_ASR=1

echo "== 0. Python"
if command -v python3 >/dev/null 2>&1; then echo "  OK  $(python3 --version)"; else echo "  !!  falta python3 3.10+"; fi

echo "== 1. FFmpeg"
if command -v ffmpeg >/dev/null 2>&1; then echo "  OK  $(command -v ffmpeg)"; else
  echo "  !!  falta ffmpeg: brew install ffmpeg   /   sudo apt install ffmpeg"
fi

echo "== 2. Dependencias de Python"
python3 -m pip install --user --upgrade pillow yt-dlp 2>&1 | tail -2

echo "== 3. Motor ffmpeg-skill"
if [ -f vendor/ffmpeg-skill/scripts/probe.py ]; then echo "  OK  ya esta en vendor/"
else
  mkdir -p vendor
  git clone --depth 1 https://github.com/kajisho5/ffmpeg-skill.git vendor/ffmpeg-skill \
    && echo "  OK  clonado" || echo "  !!  no se pudo clonar"
fi

echo "== 4. Tipografias"
mkdir -p brand/fonts
base="https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf"
for f in Montserrat-ExtraBold.ttf Montserrat-SemiBold.ttf; do
  if [ -f "brand/fonts/$f" ]; then echo "  OK  $f"; else
    curl -fsSL "$base/$f" -o "brand/fonts/$f" && echo "  OK  $f" || echo "  !!  falta $f"
  fi
done

if [ "$WITH_ASR" = "1" ]; then
  echo "== 5. Transcripcion local (faster-whisper)"
  if ! command -v uv >/dev/null 2>&1; then
    echo "  !!  falta uv: curl -LsSf https://astral.sh/uv/install.sh | sh"
  else
    [ -x tools/asr/bin/python ] || uv venv tools/asr --python 3.12 >/dev/null 2>&1
    uv pip install --python tools/asr/bin/python -r requirements-asr.txt 2>&1 | tail -2
    [ -x tools/asr/bin/python ] && echo "  OK  entorno ASR en tools/asr" || echo "  !!  no se pudo crear"
  fi
fi

echo "== 6. Doctor"
python3 -m pildora doctor
