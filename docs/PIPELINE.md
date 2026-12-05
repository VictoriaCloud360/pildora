# El pipeline, comando por comando

`pildora build` hace esto, en orden. Cada paso lo ejecuta una herramienta de
[ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) (MIT).

| # | Paso | Comando |
|---|---|---|
| 1 | medir la fuente | `probe.py fuente.webm --json-brief` |
| 2 | cortar el tramo | `cut.py fuente.webm --start 325 --end 370 --accurate` |
| 3 | tarjeta 16:9 | `fit.py clip.mp4 --aspect 16:9 --width 1080` |
| 4 | fondo de marca | `insert.py bg.png --duration 45` |
| 5 | componer | `overlay.py bg.mp4 --video card.mp4 --position center --scale 1080` |
| 6 | audio del tramo | `audio.py clip.mp4 -o narr.wav` |
| 7 | pegar audio | `audio.py visual.mp4 --replace narr.wav` |
| 8 | placas animadas | `sequence.py --dir plates/card1 --pattern frame_%04d.png --fps 30` |
| 9 | sonido de placa | `audio.py card1.mp4 --replace chime.wav` |
| 10 | unir todo | `join.py hook.mp4 content.mp4 card1.mp4 card2.mp4 card3.mp4 --transition none` |
| 11 | normalizar | `loudness.py master.mp4 --lufs=-14 --tp=-1.5` |
| 12 | validar | `check.py pildora.mp4 --platform reels --json-brief` |
| 13 | capturas | `look.py pildora.mp4 --at 1.2 --at 30 --at 55` |

## Cómo se elige el tramo

1. Se agrupan las palabras (de los subtítulos) en **oraciones**, cortando en `.?!
   y en silencios largos.
2. Se prueban todas las ventanas de oraciones consecutivas que duren entre el
   mínimo y el máximo permitido.
3. Cada ventana recibe un puntaje: cierre en pregunta (+3), cierre en punto (+1),
   duración ideal (+2), ritmo pareado (+1), arranque de oración (+1), dato con
   número (+0,5), y castigos por muletillas o por arrancar a mitad de frase.
4. Gana la mejor; empate, la más cercana a 50 s.

El tope de duración se calcula así: `max_seconds − (gancho + placas × 3,8 s)`.
Con 60 s de tope, el contenido puede durar como máximo 46 s.

## Cortes en varios segmentos (testimonios)

Cuando hay que saltear una frase en el medio (por ejemplo, una muestra de inseguridad
que no conviene publicar), `cut.py` acepta una lista:

```bash
python $S/cut.py fuente.mp4 \
  --segments "3781.90-3785.75,3789.75-3798.05,3802.60-3808.20" \
  --accurate -o clip.mp4
```

Los subtítulos se recalculan para el nuevo timeline con `tools/srt_segments.py`.
El procedimiento completo, con las reglas de corte y el checklist, está en
[TESTIMONIOS.md](TESTIMONIOS.md).

## Re-ejecutar sin volver a descargar

El `spec.json` que queda en la carpeta de salida es todo lo que hace falta:

```bash
pildora build ./fuente.webm --out salida --window 5:25-6:10 --title "..." --dry-run
```

`--dry-run` escribe el spec y no renderiza. Cambiar un titular y volver a correr
no obliga a recortar de nuevo.
