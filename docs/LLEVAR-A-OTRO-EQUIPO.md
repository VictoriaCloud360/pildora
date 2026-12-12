# Llevar esto a otro equipo

Guía para reproducir **exactamente** esta configuración en otra máquina: misma versión del motor, mismas tipografías, mismos ajustes, mismos resultados.

La idea: el repo público trae **la herramienta**; el *pack* trae **tu configuración** (specs, marca, scripts de producción). Sin los dos, en el otro equipo funciona "algo parecido", no esto.

---

## 0. Qué viaja y qué se reinstala

| | Viaja en el pack | Se reinstala | Nunca se copia |
|---|---|---|---|
| Repo `pildora` | — | `git clone` | — |
| `brand/brand.json` | ✅ si el proyecto lo usa | — | — |
| Paleta y tipografías del proyecto | ✅ (en `scripts/build_brand.py` o en `brand.json`) | — | — |
| `brand/fonts/*.ttf` | ✅ (1 MB) | — | — |
| `pildoras/*.json` (specs) | ✅ | — | — |
| `scripts/*.py`, `*.ps1` | ✅ | — | — |
| Notas de selección (`02_seleccion/*.md`) | ✅ con `-IncludeSeleccion` | — | — |
| Motor `ffmpeg-skill` | — | `setup` (clona en `vendor/`) | ✅ |
| FFmpeg, Python, uv | — | instalador del SO | — |
| Venv ASR (`tools/asr`) | — | `setup -Asr` | ✅ (rutas absolutas) |
| Modelo Whisper | — | se baja solo | ✅ |
| Videos, transcripts, masters, entregas | — | — | ✅ |

---

## 1. En el equipo actual: generar el pack

```powershell
cd D:\VIDEOS\pildora
powershell -ExecutionPolicy Bypass -File tools\export-pack.ps1 `
  -Project D:\VIDEOS\ISIV-video-redes `
  -Out D:\VIDEOS\_export `
  -IncludeSeleccion
```

Produce `D:\VIDEOS\_export\pildora-produccion-AAAAMMDD-HHmm.zip` (~2 MB) con la configuración y un `VERSIONES.txt` que registra qué versión de cada cosa había en esta máquina.

Se copia ese zip al equipo destino (USB, Drive, lo que sea) y se descomprime donde vaya a vivir el proyecto.

---

## 2. En el equipo destino: base del sistema

| Componente | Windows | macOS | Linux |
|---|---|---|---|
| FFmpeg 6.1+ | `winget install --id Gyan.FFmpeg -e` | `brew install ffmpeg` | `sudo apt install ffmpeg` |
| Python 3.10+ | python.org (marcar *Add to PATH*) | `brew install python` | `sudo apt install python3 python3-pip` |
| git | `winget install --id Git.Git -e` | `xcode-select --install` | `sudo apt install git` |
| uv (para ASR) | `winget install --id astral-sh.uv -e` | `brew install uv` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

Cerrar y abrir la terminal después de instalar FFmpeg, y comprobar:

```bash
ffmpeg -version     # tiene que responder
python --version    # 3.10 o más
```

> **Windows:** el build de FFmpeg tiene que ser **completo** (Gyan full). Un FFmpeg "pelado" no trae `libass`, `zscale` ni `loudnorm` y las placas o la normalización fallan.

---

## 3. Clonar la herramienta y prepararla

```bash
git clone https://github.com/VictoriaCloud360/pildora.git pildora
cd pildora
```

```powershell
# Windows
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```
```bash
# macOS / Linux
bash setup.sh
```

Si el proyecto va a procesar **videos sin subtítulos** (mesas, Zoom, defensas), agregar la transcripción local:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1 -Asr
```
```bash
bash setup.sh --asr
```

Eso crea `tools/asr` con las versiones fijas de `requirements-asr.txt` (ver §6: no son opcionales).

Al final tiene que decir:

```
OK  ffmpeg   OK  ffprobe   OK  pillow   OK  yt-dlp   OK  ffmpeg-skill   OK  marca
LISTO
```

---

## 4. Restaurar tu configuración

Descomprimir el pack **al lado** del repo (no adentro):

```
D:\VIDEOS\
├─ pildora\                 ← la herramienta (repo)
└─ ISIV-video-redes\        ← tu configuración (del pack)
   ├─ pildoras\  brand\  scripts\  VERSIONES.txt
```

Si el proyecto tiene otra ruta, no hay problema: los scripts usan rutas relativas al proyecto y el repo no las conoce.

Revisar `VERSIONES.txt` y comparar con lo instalado. Diferencias aceptables: parche de FFmpeg, versión de Python. Diferencias que rompen: `av` < 14, `huggingface_hub` ≥ 2.

---

## 5. Verificación (esto es lo que confirma que quedó igual)

**a. Diagnóstico**

```bash
cd pildora
python -m pildora doctor
```
Esperado: `LISTO`.

**b. Prueba de humo, sin descargar nada**

```bash
python -m pildora build "RUTA\A\UN\VIDEO.mp4" --window 0:30-1:15 --dry-run
```
Esperado: escribe `spec.json` y no renderiza. Si falla acá, el problema es entrada (subtítulos), no el motor.

**c. Prueba real, con un tramo conocido**

```bash
python -m pildora build "RUTA\A\UN\VIDEO.mp4" \
  --window 0:30-1:15 \
  --title "PRUEBA DE INSTALACION" \
  --hook "¿Quedó igual?"
```

Esperado, con un tramo de 45 s:

```
LISTO: salida\<slug>\pildora.mp4
60.0s · 1080x1920 · 30.0fps · h264/aac
check reels: ok   check tiktok: ok   check shorts: ok
```

Los números que **tienen** que coincidir:

| Medida | Valor esperado |
|---|---|
| Marco | 1080×1920 |
| fps | 30 |
| Duración | tramo + 2,4 s (gancho) + 3,8 s × placas |
| Loudness | −14,5 ± 0,5 LUFS |
| True peak | ≤ −1,4 dBTP |
| `check.py` | `ok: true` en reels, tiktok y shorts |

**d. Prueba de la transcripción (si se instaló ASR)**

```bash
tools/asr/Scripts/python.exe tools/asr.py VIDEO.mp4 salida/asr --start 300 --end 360 --model small
```
Esperado: `N segmentos · 60s de audio · modelo small` y un `asr.txt` legible.

---

## 6. Versiones probadas (y por qué están fijas)

| Componente | Versión que funciona |
|---|---|
| FFmpeg | 9.1 full build (Gyan) |
| Python (herramienta) | 3.15.0 (probado también en 3.12) |
| Pillow | 12.3.0 |
| yt-dlp | 2026.11.23 |
| ffmpeg-skill | clon de `main` (42 herramientas) |
| Montserrat / Open Sans | ExtraBold, SemiBold / Regular |
| faster-whisper | **1.2.1** |
| ctranslate2 | **4.9.1** |
| av | **19.0.2** (≥14 obligatorio) |
| huggingface_hub | **1.33.0** (<2 obligatorio) |
| tokenizers | 0.23.3 |
| numpy | 2.5.5 |
| uv | 0.12.0 |

Las tres fijas que no se negocian: `av>=14`, `huggingface_hub<2`, `faster-whisper==1.2.1`. Con otras combinaciones el transcriptor falla con `TypeError: open() got an unexpected keyword argument 'metadata_errors'` (av viejo) o `metadata_errors` en la descarga del modelo (hub 2.x).

---

## 7. Trampas conocidas (todas nos pasaron)

| Síntoma | Causa | Solución |
|---|---|---|
| `El archivo no está firmado digitalmente` | política de ejecución de Windows | `powershell -ExecutionPolicy Bypass -File .\setup.ps1` |
| El `.ps1` no parsea o muestra `Ã¡` | archivo UTF-8 **sin BOM** en PowerShell 5.1 | guardar con BOM o escribir el script en ASCII |
| `no encuentro ffmpeg-skill` | falta `vendor/` o la variable | correr `setup`, o `set PILDORA_FFMPEG_SKILL=...` |
| `falta la tipografía Montserrat-ExtraBold.ttf` | `brand/fonts` vacío | `setup` la baja, o copiarla a mano |
| FFmpeg falla con `Unknown filter 'subtitles'` | build sin libass | instalar el build completo (Gyan full / ffmpeg-full) |
| `Permission denied` en temporales | sandbox/antivirus bloqueando `%TEMP%` | apuntar `TEMP` y `TMP` a una carpeta del proyecto |
| `no hay subtítulos junto al video` | video local sin SRT | usar URL de YouTube, o instalar ASR (`-Asr`) |
| Corte que come una sílaba | se cortó dentro de la palabra | usar los tiempos de `asr.json` y cortar en borde de palabra |
| El SRT arranca en una palabra suelta | ventana mal alineada | mover 200 ms el inicio y regenerar |
| `check.py` falla en `true peak` | export normalizó dos veces | `loudness.py --tp -1.5` sobre el archivo final |

---

## 8. Checklist final del equipo nuevo

- [ ] `ffmpeg -version` responde y trae `libass` y `loudnorm`
- [ ] `python -m pildora doctor` → `LISTO`
- [ ] existe `brand/fonts/Montserrat-ExtraBold.ttf`
- [ ] existe `pildoras\` con los specs
- [ ] una prueba real da 1080×1920 y `check ok` en las tres plataformas
- [ ] (si aplica) `tools/asr.py` transcribe 60 s
- [ ] `VERSIONES.txt` del pack coincide en `av` y `huggingface_hub`

Cuando esos siete puntos están, el equipo nuevo produce lo mismo que este. Si alguno falla, el mensaje de error ya dice en qué paso está.
