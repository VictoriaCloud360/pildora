#!/usr/bin/env bash
# setup.sh - prepara el entorno en macOS / Linux
set -u
cd "$(dirname "$0")"

echo "== 1. FFmpeg"
if command -v ffmpeg >/dev/null 2>&1; then echo "  OK  $(command -v ffmpeg)"; else
  echo "  !!  falta ffmpeg: brew install ffmpeg   /   sudo apt install ffmpeg"
fi

echo "== 2. Dependencias de Python"
python3 -m pip install --user --upgrade pillow yt-dlp 2>&1 | tail -2

echo "== 3. Motor ffmpeg-skill"
if [ -f vendor/ffmpeg-skill/scripts/probe.py ]; then echo "  OK  ya está en vendor/"
else
  mkdir -p vendor
  git clone --depth 1 https://github.com/kajisho5/ffmpeg-skill.git vendor/ffmpeg-skill \
    && echo "  OK  clonado" || echo "  !!  no se pudo clonar"
fi

echo "== 4. Tipografías"
mkdir -p brand/fonts
base="https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf"
for f in Montserrat-ExtraBold.ttf Montserrat-SemiBold.ttf; do
  if [ -f "brand/fonts/$f" ]; then echo "  OK  $f"; else
    curl -fsSL "$base/$f" -o "brand/fonts/$f" && echo "  OK  $f" || echo "  !!  falta $f"
  fi
done

echo "== 5. Doctor"
python3 -m pildora doctor
