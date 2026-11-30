# La marca en código

Todo lo visual sale de `brand/brand.json`. No hay plantillas de diseño: hay
valores, y las placas se dibujan con ellos.

## Paleta

| Token | Valor por defecto | Uso |
|---|---|---|
| `bg` | `#0C3C60` | fondo de todas las placas |
| `accent` | `#DADBE6` | filetes, antetítulos, subtítulos |
| `muted` | `#738CA3` | datos secundarios, filete del pie |
| `text` | `#FFFFFF` | titulares |

Se cambian los cuatro valores y todas las piezas cambian con ellos.

## Tipografías

| Rol | Archivo | Dónde se usa |
|---|---|---|
| `display` | `Montserrat-ExtraBold.ttf` | titulares, en mayúsculas |
| `label` | `Montserrat-SemiBold.ttf` | antetítulos y marca al pie |
| `body` | `OpenSans-Regular.ttf` | subtítulos de las placas |

`fonts_dir` es la lista de carpetas donde se buscan. Si una fuente no aparece,
el error dice exactamente qué archivo falta.

Los titulares se **autoajustan**: se prueba el tamaño de 112 px hacia abajo hasta
que todas las líneas entren en 920 px. Nunca se recorta texto ni se parte una
palabra.

## Retícula

- márgenes laterales de 72 px;
- filete superior de 96 px y filete inferior a 148 px del borde;
- el bloque de texto se centra verticalmente y entra deslizando 56 px con
  fundido de 0,42 s;
- el filete de acento crece de 0 a 150 px al entrar.

## Tiempos

| Placa | Segundos |
|---|---|
| gancho | 2,4 (en silencio) |
| cada cierre | 3,8 (con campana de dos notas) |

Con tres cierres, las placas ocupan 13,8 s de la pieza. Por eso el tope de 60 s
deja 46 s de contenido.

## Textos

| Campo | Qué es |
|---|---|
| `titulo` | 1–3 líneas, se parte por palabras |
| `bajada` | una línea que se lee bajo la tarjeta |
| `hook_titulo` | el gancho; conviene que sea una pregunta |
| `hook_sub` | 1–2 líneas de contexto |
| `cards[]` | las tres placas: comentario, seguir, compartir |

En los textos de las placas se pueden usar `{ig_tiktok}` y `{youtube}`: se
reemplazan por los handles de `social`.
