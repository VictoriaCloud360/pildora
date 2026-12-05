# Empezar de cero

Guía para alguien que nunca vio el repo. Diez minutos, una píldora.

---

## 0. Antes de empezar

| Necesitás | Cómo saber si lo tenés |
|---|---|
| **FFmpeg y ffprobe** | `ffmpeg -version` responde |
| **Python 3.10+** | `python --version` (en macOS/Linux a veces es `python3`) |
| **git** | `git --version` |
| **Un video de hasta 10 minutos** | una URL de YouTube, o un archivo `.mp4` |

En Windows, `python` tiene que ser el de python.org o Microsoft Store; si no
aparece, reinstalalo marcando "Add Python to PATH".

---

## 1. Instalar FFmpeg

**Windows**

```powershell
winget install --id Gyan.FFmpeg -e
```

Después **cerrá y abrí la terminal** (el PATH cambia) y comprobá con `ffmpeg -version`.

**macOS**

```bash
brew install ffmpeg
```

**Linux (Debian/Ubuntu)**

```bash
sudo apt install ffmpeg
```

---

## 2. Bajar el repo

```bash
git clone https://github.com/VictoriaCloud360/pildora.git
cd pildora
```

---

## 3. Preparar (una sola vez)

**Windows**

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

**macOS / Linux**

```bash
bash setup.sh
```

Esto hace cuatro cosas y termina con el diagnóstico:

1. instala `pillow` y `yt-dlp` con pip;
2. clona el motor `ffmpeg-skill` en `vendor/` (**~117 MB**, la primera vez tarda);
3. baja las tipografías Montserrat a `brand/fonts/`;
4. corre `doctor`.

Lo que tenés que ver al final:

```
OK  ffmpeg    OK  ffprobe    OK  pillow    OK  yt-dlp    OK  ffmpeg-skill    OK  marca
LISTO
```

Si algo dice `FALTA`, el mensaje dice exactamente qué hacer. Nada más.

### 3-bis. Transcripción local (opcional, para videos sin subtítulos)

Si el material no es de YouTube (una mesa, una defensa, un Zoom), hace falta transcribir:

```bash
uv venv tools/asr --python 3.12
uv pip install --python tools/asr/Scripts/python.exe faster-whisper "av>=14" "huggingface_hub<2"
```

En macOS/Linux el intérprete es `tools/asr/bin/python`. El modelo se baja solo la primera vez. El procedimiento completo está en [TESTIMONIOS.md](TESTIMONIOS.md).

---

## 4. Poner tu marca (dos minutos, opcional)

Abrí `brand/brand.json` y cambiá cuatro cosas:

```json
"series": "TU MARCA · SERIE",
"footer": "TU MARCA · LO QUE SEA",
"social": { "ig_tiktok": "@tu-cuenta", "youtube": "@tu-canal" },
"colors": { "bg": "#0C3C60", "accent": "#DADBE6", "muted": "#738CA3", "text": "#FFFFFF" }
```

Si no lo tocás, las placas salen con la identidad de ejemplo.

---

## 5. Ver qué tramo conviene cortar

```bash
python -m pildora pick "https://www.youtube.com/watch?v=XXXXXXXX"
```

Salida real (los números cambian con cada video):

```
 1. 02:16-03:02  45.2s  score 9.0
    Mirá. Acá vemos seis orientaciones y hoy conviven empresas con cada una...
 2. 02:13-02:58  45.1s  score 9.0
    Ahora, ¿cómo fue cambiando la forma de vender? ...
```

Cada línea trae el tramo, la duración, un puntaje y el texto. **El puntaje es una
ayuda, no un veredicto**: el que elige sos vos.

---

## 6. Producir

```bash
python -m pildora build "https://www.youtube.com/watch?v=XXXXXXXX"
```

O forzando tramo y textos:

```bash
python -m pildora build "https://www.youtube.com/watch?v=XXXXXXXX" \
  --window 2:16-3:02 \
  --title "LAS SEIS ORIENTACIONES DEL MARKETING" \
  --hook "¿De dónde parte tu empresa?"
```

Tarda **un par de minutos**: descarga, transcribe, corta, compone, normaliza y valida.

Salida esperada:

```
tramo: 02:16-03:02  (45.2s)
LISTO: salida/<slug>/pildora.mp4
58.9s · 1080x1920 · 30.0fps · h264/aac
check reels: ok   check tiktok: ok   check shorts: ok
capturas: salida/<slug>/frames.png
```

---

## 7. Revisar antes de publicar

Abrí `salida/<slug>/frames.png`: son cinco capturas (gancho, contenido y las tres
placas de cierre). Mirá tres cosas:

1. que el gancho se lea en el primer segundo;
2. que las placas no pisen la zona de la interfaz de TikTok/Reels;
3. que el cierre tenga sentido con lo que se dice.

Si algo no te gusta, **no hace falta volver a empezar**: editá `salida/<slug>/spec.json`
o cambiá los flags y volvé a correr (el video ya está bajado).

---

## 8. Publicar

El `pildora.mp4` va tal cual a TikTok, Reels y Shorts: 9:16, 1080×1920, ≤60 s,
−14 LUFS. El copy y el primer comentario los escribís vos (o los pedís aparte).

---

## Si algo falla

| Mensaje | Qué hacer |
|---|---|
| `no encuentro ffmpeg-skill` | corré `setup` o definí `PILDORA_FFMPEG_SKILL` con la ruta del motor |
| `falta la tipografía Montserrat-ExtraBold.ttf` | corré `setup` (la descarga) o poné el TTF en `brand/fonts/` |
| `no hay subtítulos junto al video` | usá una URL de YouTube, o poné el `.srt`/`.json3` al lado del archivo |
| `el video dura 23.4 min; el máximo es 10` | `--max-minutes 25` (y elegí bien el tramo) |
| `no encontré ventanas de esa duración` | `--window 2:16-3:02` a mano |
| `El archivo no está firmado digitalmente` (Windows) | corré con `powershell -ExecutionPolicy Bypass -File .\setup.ps1` |
| `yt-dlp` falla con LinkedIn/Instagram | bajá el video a mano y usá `python -m pildora build .\video.mp4` |

---

## Cuánto ocupa y cuánto tarda

| | |
|---|---|
| Repo + motor + fuentes | ~118 MB (el motor se clona en `setup`) |
| Preparación | 1–3 min la primera vez |
| Cada píldora | ~2 min de cómputo |
| Disco por píldora | ~35 MB con intermedios (usá `--keep-work` sólo si los querés) |

---

## Lo que el repo **no** hace

- **No transcribe audio propio**: usa subtítulos existentes. Una grabación sin
  subtítulos necesita ASR, que todavía no está incluido.
- **No publica**: entrega el archivo validado; subirlo es manual.
- **No decide por vos**: ordena candidatos y explica por qué; el tramo lo aprobás vos.
