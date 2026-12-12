# píldora

**De un video de 10 minutos a una píldora vertical de 60 segundos, con tu marca, desde la terminal.**

`https://github.com/VictoriaCloud360/pildora` · MIT

`pildora` toma una URL (YouTube, o un archivo local), se queda con un tramo que abre y cierra una idea, lo reencuadra a 9:16, le arma placas con tu identidad visual, le pone sonido de cierre y valida el archivo contra las especificaciones de Reels, TikTok y Shorts.

> **¿Primera vez?** Guía paso a paso, con los errores frecuentes: [docs/EMPEZAR.md](docs/EMPEZAR.md)
>
> **¿Llevarlo a otro equipo?** Versiones fijas, pack de configuración y verificación: [docs/LLEVAR-A-OTRO-EQUIPO.md](docs/LLEVAR-A-OTRO-EQUIPO.md)

No usa nube ni API keys de video. Todo corre en tu máquina.

```
   URL / archivo
        │  yt-dlp + probe            ingesta
        │  subtítulos → palabras     transcripción
        │  puntaje de tramos         selección
        │  cut → fit → tarjeta       montaje
        │  Pillow: placas + campana  marca
        │  loudnorm + check.py       entrega y validación
        ▼
   pildora.mp4  (1080×1920, 60 s, −14 LUFS)
```

---

## Requisitos

| | |
|---|---|
| **FFmpeg 6.1+ y ffprobe** | en el `PATH`. Conviene un build completo (Gyan en Windows, `ffmpeg-full` en macOS). |
| **Python 3.10+** | con `pillow` y, si vas a usar URLs, `yt-dlp`. |
| **[ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill)** | el motor de 42 herramientas que hace el trabajo pesado (MIT). |
| **Montserrat + Open Sans** | las tipografías del modelo. Montserrat no viene con Windows: se descarga de Google Fonts. |

Instalación rápida:

```powershell
# Windows
.\setup.ps1

# macOS / Linux
bash setup.sh
```

El setup verifica FFmpeg, instala las dependencias de Python y clona el motor en `vendor/ffmpeg-skill`.

---

## Uso

```bash
# 1. una píldora desde una URL (elige el tramo automáticamente)
pildora build "https://www.youtube.com/watch?v=XXXXXXXX" --out salida/

# 2. mirar los candidatos antes de cortar
pildora pick "https://www.youtube.com/watch?v=XXXXXXXX"

# 3. forzar un tramo y darle textos propios
pildora build "https://www.youtube.com/watch?v=XXXXXXXX" \
  --window 1:39-2:14 \
  --title "LAS CINCO ETAPAS DE LA COMPRA" \
  --hook "¿Dónde se pierde una venta?"

# 4. desde un archivo local con subtítulos al lado (video.srt o video.json3)
pildora build ./clase.mp4 --out salida/
```

Salida por pieza:

```
salida/<slug>/
├─ spec.json        el modelo de la píldora (editable y re-ejecutable)
├─ transcript.txt   lo que se leyó, con tiempos
├─ bg.png           fondo de marca con el título
├─ hook/ card1..3/  fotogramas de las placas (PNG)
├─ work/            intermedios (clip, tarjeta, audio, master)
├─ pildora.mp4      la pieza final
├─ frames.png       capturas de control para revisar
└─ run.json         qué se midió y qué se validó
```

---

## Qué hace exactamente

| Etapa | Qué pasa |
|---|---|
| **Ingesta** | descarga el video (máx. 720p) y sus subtítulos automáticos; rechaza fuentes de más de 10 minutos por defecto |
| **Transcripción** | convierte los subtítulos en palabras con tiempos y en un transcript legible |
| **Selección** | puntúa ventanas de 40–60 s que empiezan y terminan en pausa, premian el cierre en pregunta y castigan el corte a mitad de frase |
| **Montaje** | corta frame-exacto, reencuadra a 16:9 (1080×608) y lo coloca como tarjeta sobre el fondo de marca |
| **Marca** | genera en código el gancho (2,4 s) y tres placas de cierre (4,2 s): comentario, seguir, compartir |
| **Audio** | narración del tramo, silencio en el gancho y campana de dos notas en cada placa; normaliza a −14 LUFS / −1,5 dBTP |
| **Validación** | `check.py` contra Reels, TikTok y Shorts; si algo falla, no lo declara terminado |

---

## El modelo es un JSON

Cada píldora se describe con un archivo (`spec.json`), y el render es reproducible:

```json
{
  "id": "03",
  "numero": "PÍLDORA 03",
  "titulo": ["LAS SEIS", "ORIENTACIONES", "DEL MARKETING"],
  "bajada": "No todas parten del mismo lugar.",
  "hook_titulo": ["¿DE DÓNDE", "PARTE TU", "EMPRESA?"],
  "hook_sub": ["Tres parten de la empresa.", "Tres, del cliente."],
  "cards": [
    { "kicker": "PREGUNTA",   "head": ["¿DÓNDE ESTÁ", "TU EMPRESA?"], "sub": ["Te leo en los comentarios."] },
    { "kicker": "SEGUINOS",   "head": ["MÁS PÍLDORAS", "CADA SEMANA"], "sub": ["@tu-cuenta · IG y TikTok"] },
    { "kicker": "COMPARTILO", "head": ["PASÁSELO", "A ALGUIEN"], "sub": ["Que también vende algo."] }
  ],
  "fuente": "00_fuente/clase.webm",
  "inicio": 137.9,
  "fin": 175.85
}
```

Editar el JSON y volver a correr es el flujo normal: cambiar un titular no obliga a recortar de nuevo.

---

## La marca vive en `brand/brand.json`

Paleta, tipografías, handles y tiempos de las placas. Cambiás cuatro valores y todas las piezas cambian con vos:

```json
{
  "colors": { "bg": "#0C3C60", "accent": "#DADBE6", "muted": "#738CA3", "text": "#FFFFFF" },
  "social": { "ig_tiktok": "@tu-cuenta", "youtube": "@tu-canal" },
  "plates": { "hook_seconds": 2.4, "card_seconds": 4.2 }
}
```

---

## Testimonios (segundo formato)

El mismo motor sirve para sacar **testimonios** de una mesa, una defensa de proyecto o una entrevista: 20–40 segundos, con la voz de una persona real, subtítulos quemados y una placa con su nombre y carrera.

La diferencia está en el criterio: no se busca "una idea que abre y cierra", se busca a alguien contando un antes y un después concreto — y se descartan las frases que restan ("no me siento capaz", "no sé si sirvo"), porque en 20 segundos se leen como "no aprendí".

Requiere transcripción local (`faster-whisper`) y cortes en varios segmentos (jump cuts). El procedimiento completo, con las reglas de corte y el checklist, está en **[docs/TESTIMONIOS.md](docs/TESTIMONIOS.md)**. Las herramientas viven en `tools/`: `asr.py`, `scan.py` y `srt_segments.py`.

---

## Qué **no** hace (todavía)

- **No transcribe solo.** Para videos de YouTube usa los subtítulos que ya existen; para grabaciones propias hay ASR local opcional (ver `docs/TESTIMONIOS.md`), que hay que instalar aparte.
- **No publica.** Entrega archivos validados; subirlos a las redes es otro paso.
- **No decide por vos en temas de criterio.** La selección automática es una heurística: ordena candidatos y explica el puntaje, pero un tramo se aprueba mirando.
- **No hace seguimiento de sujeto** para el recorte: usa tarjeta sobre fondo de marca justamente para no perder el 68 % del cuadro.

---

## Licencia

MIT. El motor ([ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill)) también es MIT. Montserrat y Open Sans son SIL OFL.

Los ejemplos no incluyen material de clases ni datos de terceros: son capturas y specs con datos de muestra.
