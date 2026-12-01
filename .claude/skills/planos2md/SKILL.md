---
name: planos2md
description: Lee PDFs de ingeniería civil (planos, memorias de cálculo, especificaciones, informes de obra) convirtiéndolos a Markdown compacto con planos2md en lugar de abrir el PDF, y recorta zonas del plano como imagen solo cuando hace falta ver la geometría. Úsala siempre que el usuario pida leer, revisar, resumir, comparar o buscar algo en un PDF técnico de un proyecto o en una carpeta de PDFs de planos.
---

# Leer PDFs de ingeniería con planos2md

Herramientas locales (no envían nada a internet):

- Conversor: `./.venv/Scripts/planos2md.exe`
- Recortes de imagen: `./.venv/Scripts/planos2md-recorte.exe`

Las rutas son relativas a la carpeta del proyecto planos2md (la que contiene esta carpeta `.claude`), que es donde se abre Claude Code. Funcionan igual en PowerShell y en Bash. Si el directorio actual es otro, antepón la ruta del proyecto. Si el `.exe` no existe, el proyecto no está instalado en esta computadora: pide al usuario que ejecute `instalar.bat` (ver `docs/INSTALACION.md`).

## 1. No abras el PDF directamente

Leer el PDF con Read cuesta tokens de imagen en cada página, y en un plano de gran formato las cotas y notas no se alcanzan a leer. Conviértelo primero.

## 2. Convierte (si ya está convertido, es instantáneo)

```
./.venv/Scripts/planos2md.exe "<ruta del PDF o de la carpeta>" --solo-nuevos
```

- El `.md` queda junto al PDF con el mismo nombre (`planos.pdf` → `planos.md`). Si ya estaba al día, la salida dice `Unchanged: <ruta del .md>` (o `Sin cambios:` si la consola está en español) y no se reconvierte; si no, muestra una tabla con el resultado.
- Con una carpeta se crea además `INDEX.md` (o `INDICE.md` si el `.md` está en español): léelo primero y abre solo los `.md` que hagan falta.
- Tarda unos 4 s por lámina (más con OCR). Si el PDF tiene muchas láminas y el usuario pregunta por algunas, usa `--paginas 3-5,9`; si igual va a tardar más de 2 minutos, ejecútalo en segundo plano.
- Otras opciones: `--modo documento|plano` si la detección automática se equivoca; `--sin-ocr` para ir más rápido.
- **Idioma del `.md`:** inglés por defecto, o el que el usuario eligió en la ventana (`--idioma-md es` lo fuerza). No cambies el idioma que el usuario configuró. Si un `.md` existente está en otro idioma, `--solo-nuevos` lo vuelve a convertir.

## 3. Lee el `.md` con criterio

El `.md` puede estar en inglés o en español; mira la primera clave del encabezado (`source:` o `fuente:`). Los textos del plano (notas, cajetín, etiquetas) salen siempre tal como están en el PDF.

| En inglés | En español |
|---|---|
| `drawings:` · `warnings:` | `planos:` · `advertencias:` |
| `## Page 9 · Drawing` | `## Página 9 · Plano` |
| `## Common to all sheets` | `## Común a todas las láminas` |
| Title block · View titles · Notes and texts · Tables · Labels · Dimensions and values | Cajetín · Títulos de vistas · Notas y textos · Tablas · Etiquetas · Cotas y valores |

- **Encabezado YAML:** la lista de láminas (`drawings:` / `planos:`) con `p.N: NÚMERO — TÍTULO`, y los avisos (`warnings:` / `advertencias:`). Úsalo para saber en qué página está lo que buscas.
- **Ve directo a lo que necesitas** con Grep: sobre `^## (Page|Página) 9 ` o sobre el número de lámina (`S202`), un elemento (`A1B-21`) o una palabra de las notas. Lee solo ese tramo con Read y `offset`/`limit`; no hace falta el archivo entero.
- **Lo común a todas las láminas:** el cajetín y los textos que se repiten en todo el juego (propietario, consultores, emisiones), una sola vez.
- **Cada página trae:** cajetín · títulos de vistas · notas y textos · tablas · etiquetas (`C-1 (×88)` = aparece 88 veces) · cotas y valores (valores únicos con su conteo, **sin posición**).
- Las páginas de documento (memorias, especificaciones) son texto corrido con sus tablas.

## 4. Si necesitas ver el dibujo, recorta solo esa zona

Úsalo para ubicar un elemento, ver cómo se relacionan dos piezas, leer un detalle o comprobar una cifra dudosa.

```
./.venv/Scripts/planos2md-recorte.exe "<PDF>" --pagina <N> --buscar "<texto del .md, p. ej. una viga o una nota>"
./.venv/Scripts/planos2md-recorte.exe "<PDF>" --pagina <N> --zona B2
./.venv/Scripts/planos2md-recorte.exe "<PDF>" --pagina <N> --zona cajetin
```

- `--buscar` recorta alrededor de un texto que aparece en el `.md`; sin `--pagina` busca en todo el PDF (máximo 6 recortes).
- El margen por defecto (`0.08`) muestra el elemento y su entorno inmediato, pero normalmente no las burbujas de los ejes. Para ubicar algo respecto de la retícula usa `--margen 0.25`, o una `--zona` que llegue al borde donde están las burbujas.
- `--zona`: cuadrícula de columnas A–D (izquierda a derecha) y filas 1–3 (arriba abajo), `cajetin`, o fracciones `x0,y0,x1,y1` (p. ej. `0.5,0.6,1,1`).
- Imprime la ruta de cada PNG (por defecto en `%TEMP%\planos2md\recortes`): ábrelo con Read. Cada recorte cuesta unos 1.000–1.600 tokens: pide solo los que necesites.
- **Verifica con un recorte** antes de responder si el dato sale de una tabla pequeña escrita como texto dentro de una nota (recubrimientos, empalmes, cargas). En el `.md` esas tablas suelen salir desarmadas: los valores sin sus rótulos, y los rótulos («SLABS: TOP:») en Etiquetas.

## 5. Al responder

- Cita la página y la lámina de donde sale cada dato (`S202, p. 9`).
- Si la página dice `(OCR)` o hay un aviso «verify figures» / «verificar cifras», dilo, y verifica con un recorte las cifras críticas antes de darlas por buenas.
- Las cotas del `.md` no dicen a qué elemento pertenecen: no lo deduzcas sin mirar un recorte.

## Limitaciones conocidas

- Las notas a dos columnas pueden salir en otro orden, y una nota con sub-lista puede aparecer separada del resto (están todas: búscalas por su número con Grep).
- Las tablas pequeñas escritas como texto dentro de las notas salen desarmadas (ver el punto 4).
- Con OCR el símbolo Ø suele leerse mal (`8016` puede ser `8Ø16`).
- Un PDF con contraseña no se puede convertir: pide al usuario una copia sin contraseña.
