# Testimonios

Cómo convertir una mesa, una defensa de proyecto o una entrevista en piezas de 20–40 segundos con la voz de una persona real.

Es un formato distinto al de las píldoras: no se busca "una idea que abre y cierra", se busca **alguien contando un antes y un después concreto**. Y el criterio editorial es más delicado, porque se edita la voz de una persona.

---

## 1. Qué se necesita

| | |
|---|---|
| Video | mesa, panel, defensa o entrevista (sin límite de duración) |
| Audio | el del propio video: **no hace falta que traiga subtítulos** |
| Transcripción local | `faster-whisper` (se instala aparte, ver abajo) |
| Autorización | permiso de la persona para publicar su testimonio |

### Instalar la transcripción (una vez)

```bash
uv venv tools/asr --python 3.12
uv pip install --python tools/asr/Scripts/python.exe faster-whisper "av>=14" "huggingface_hub<2"
```

En macOS/Linux el intérprete es `tools/asr/bin/python`. El modelo se descarga solo la primera vez (~500 MB con `small`).

---

## 2. Mapear el material

No se transcribe una hora entera para empezar. Se barren ventanas de un minuto:

```bash
tools/asr/bin/python tools/scan.py mesa.mp4 salida/ --offsets 420,900,1380,1860,2340 \
  --window 60 --model small
```

Deja `salida/scan.txt` con `[mm:ss] texto` de cada ventana. Con eso se localiza dónde habla cada persona y qué dice, sin procesar todo.

---

## 3. Elegir el testimonio

Se busca, en este orden:

| Señal | Ejemplo |
|---|---|
| **Primera persona** | "yo trabajo en…", "mi caso fue…", "aprendí…" |
| **Antes y después** | "antes lo hacía en planillas, ahora…", "no sabía X y hoy…" |
| **Resultado concreto** | un número, un puesto, un proyecto que usa hoy |
| **Emoción contenida** | orgullo, sorpresa, alivio; no queja ni autodesprecio |
| **Cierre propio** | la última frase se sostiene sola |

### Lo que se descarta (regla de la casa)

- **Frases que restan capacidad**: "no me siento programador", "no sé si sirvo para esto", "no sé si voy a dedicarme". Aunque sean honestas, en 20 segundos se leen como "no aprendí".
- **Muletillas y dudas** que no aportan: "no sé si…", "creo que tal vez…".
- **Contexto que necesita otra pieza**: referencias a un compañero, a una lámina o a algo dicho antes.

La edición **nunca inventa ni reescribe**: se sacan segmentos completos y se conserva el resto tal cual. Si una frase no se puede sacar sin romper el sentido, no se usa ese testimonio.

---

## 4. Transcribir el tramo elegido

```bash
tools/asr/bin/python tools/asr.py mesa.mp4 salida/ --start 3780 --end 3830 --model small
```

Deja `asr.json` (palabras con tiempos), `asr.srt` y `asr.txt`. Los tiempos por palabra son lo que permite cortar en el borde exacto.

---

## 5. Cortar en varios segmentos (jump cuts)

Cuando hay que saltear una frase en el medio, el corte es una lista de segmentos:

```
3781.90-3785.75,3789.75-3798.05,3802.60-3808.20
```

Reglas de corte:

- empezar y terminar **en el borde de una palabra**, nunca en el medio;
- dejar 100–200 ms de aire antes de la primera y después de la última;
- no dejar la conjunción colgando ("…y", "…que") al final de un segmento;
- verificar que el texto resultante se lea como una sola idea.

Los subtítulos se recalculan para el nuevo timeline:

```bash
python tools/srt_segments.py salida/palabras.json "3781.90-3785.75,3789.75-3798.05" \
  salida/testimonio.srt 5
```

`palabras.json` es una lista plana `{start, end, text}` **en milisegundos** (se arma desde `asr.json`).

---

## 6. Armar la pieza

Mismo motor que las píldoras (`ffmpeg-skill`), con dos diferencias: los subtítulos van **quemados** y hay **una sola placa de cierre**.

```bash
S=~/.dsh/skills/ffmpeg-skill/scripts

python $S/cut.py mesa.mp4 --segments "3781.90-3785.75,3789.75-3798.05,3802.60-3808.20" \
  --accurate -o clip.mp4
python $S/fit.py clip.mp4 --aspect 16:9 --width 1080 -o card.mp4
python $S/insert.py bg.png --duration 17.95 -o bg.mp4
python $S/overlay.py bg.mp4 --video card.mp4 --position center --scale 1080 -o visual.mp4
python $S/audio.py clip.mp4 -o narr.wav
python $S/audio.py visual.mp4 --replace narr.wav -o av.mp4
python $S/caption.py av.mp4 --srt testimonio.srt --platform tiktok -o cap.mp4
python $S/loudness.py cap.mp4 --lufs=-14 --tp=-1.5 -o final.mp4
```

Después se unen la placa de entrada (2,4 s), el contenido y la placa de cierre (3,8 s), y se valida:

```bash
python $S/check.py final.mp4 --platform reels
```

---

## 7. Las placas

| | |
|---|---|
| Entrada | la **cita que sí queda**, no la que se descartó + nombre del espacio curricular |
| Fondo | título corto (2 líneas), "TESTIMONIO NN" y el nombre de la carrera |
| Cierre | una sola: "Más historias como esta" + handles |

Si hay nombre y carrera, van en la placa:

```
JENNY BOLAÑO
Análisis de Sistemas · 3.º año
```

Nunca se pone un nombre que no se pueda confirmar: si no se sabe quién habla, se rotula con el espacio curricular.

---

## 8. Checklist antes de publicar

- [ ] el SRT **no** contiene las frases descartadas (buscar "no me siento", "no sé si");
- [ ] ninguna palabra queda cortada en el borde de un segmento;
- [ ] el testimonio se entiende sin haber visto la mesa;
- [ ] los subtítulos se leen sin sonido y no pisan la interfaz;
- [ ] hay autorización de la persona;
- [ ] `check.py` pasa en las tres plataformas.

---

## 9. Errores frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `TypeError: open() got an unexpected keyword argument` | `av` viejo | `uv pip install "av>=14"` |
| El SRT arranca en una palabra suelta | segmento mal alineado | mover el inicio 200 ms y regenerar |
| Voz entrecortada en el corte | se cortó dentro de la sílaba | usar el borde de palabra del `asr.json` |
| El testimonio "no dice nada" | se eligió una frase técnica | volver al paso 3: buscar primera persona + resultado |
