# AGENTS.md

Instrucciones para cualquier agente que trabaje en este repositorio.

## Regla principal: el repo se mantiene al día

Todo cambio de código, de modelo o de criterio **se documenta y se publica en el mismo turno**:

1. si cambia el comportamiento, actualizar `README.md` y el doc de `docs/` que corresponda;
2. si se agrega una herramienta, sumarla a `tools/` o `pildora/` y nombrarla en el README;
3. commit con mensaje en imperativo y push a `main` antes de responder;
4. verificar que `git status` quede limpio y que el remoto tenga el commit.

Un cambio sin documentar o sin push se considera incompleto.

## Antes de tocar el pipeline

```bash
python -m pildora doctor        # ffmpeg, ffmpeg-skill, pillow, fuentes
```

Si `doctor` falla por fuentes o por el motor, correr `setup.ps1` / `setup.sh` antes de seguir.

## Reglas del proyecto

- **No commitear material de terceros**: videos, grabaciones de clase, audios o frames con personas reales.
- **No commitear rutas absolutas** de una máquina (`D:\...`, `/Users/...`): usar rutas relativas o variables.
- **No commitear secretos** ni tokens; `brand/brand.json` es configuración, no credenciales.
- Las tipografías se descargan en `setup`, no se versionan (`brand/fonts/*.ttf` está en `.gitignore`).
- El motor `ffmpeg-skill` se clona en `vendor/`, tampoco se versiona.

## Criterio editorial (no negociable)

- **No se reescribe el texto de los subtítulos.** Se corta, no se edita la voz de nadie.
- **No se inventan citas.** Las placas citan textual lo que dice el video.
- **No se publican testimonios sin autorización** de la persona.
- En testimonios, se descartan las frases que restan capacidad ("no me siento capaz"); ver `docs/TESTIMONIOS.md`.

## Verificación esperada

Antes de decir "listo":

- `check.py <archivo> --platform reels|tiktok|shorts` sin fallas;
- duración dentro del tope (60 s en píldoras, 20–40 s en testimonios);
- capturas de control generadas (`look.py`) y revisadas por una persona.
