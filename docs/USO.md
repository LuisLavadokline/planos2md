# Uso

[English](USAGE.md) · **Español**

Hay cuatro formas de usar planos2md, de la más simple a la más completa:

1. [«Enviar a» de Windows](#1-enviar-a-de-windows): clic derecho en los PDFs.
2. [La ventana](#2-la-ventana): arrastrar y soltar.
3. [La consola](#3-la-consola): para lotes y opciones avanzadas.
4. [Claude Code](#4-con-claude-code): pedirle a Claude que lea los PDFs; él usa planos2md por su cuenta.

Al final: [cómo leer el `.md`](#cómo-leer-el-md-generado), [recortes de imagen](#recortes-de-imagen) y [buenas prácticas y límites](#buenas-prácticas-y-límites).

---

## 1. «Enviar a» de Windows

1. En el Explorador, selecciona uno o varios PDFs, o una carpeta.
2. Clic derecho → **Enviar a → PDF a Markdown** (en inglés, *PDF to Markdown*; el instalador lo nombra en el idioma elegido).
3. Se abre la ventana y empieza a convertir sola.

Cada `.md` queda **junto a su PDF**, con el mismo nombre: `estructuras.pdf` → `estructuras.md`.

## 2. La ventana

Ábrela desde **Menú Inicio → PDF a Markdown** (o con «Enviar a»).

![La ventana de planos2md después de convertir varios PDFs de prueba](img/ventana.png)

| Parte | Para qué sirve |
|---|---|
| **Idioma** (arriba a la derecha) | *English* (por defecto) o *Español*. Cambia toda la ventana al instante, también los resultados ya convertidos, y se recuerda para la próxima vez. No cambia el idioma del `.md`. |
| **Zona punteada** | Arrastra aquí PDFs o carpetas (las subcarpetas también se recorren). También puedes hacer clic en ella, o usar **Elegir PDFs…** y **Elegir carpeta…**. |
| **Guardar el .md** | *Junto a cada PDF* (por defecto) o *en otra carpeta*. |
| **Leer escaneos y planos SHX con OCR** | Activado por defecto. Desactívalo para ir más rápido si sabes que no hay escaneos. Al lado se ve si Tesseract está listo. |
| **Idioma del .md** | *English* (por defecto) o *Español*: el idioma de los encabezados y avisos que se escriben dentro del `.md` (los textos del plano quedan tal como están en el PDF). Va aparte del idioma de la ventana, se aplica a los PDFs que agregues después y se recuerda para la próxima vez. |
| **Tabla** | Un renglón por PDF: páginas, contenido (texto, plano, escaneada), tokens estimados y estado. |
| **Estado** | `En cola` → `Página 12 de 41` → **✔ Listo**, **⚠ aviso** (p. ej. «Texto por OCR, verificar cifras») o **✖ error** con la causa. |
| **Abrir .md / Abrir carpeta** | Abren el archivo o la carpeta del renglón elegido. **Doble clic** en un renglón también abre su `.md`. |
| **Cancelar** | Detiene el lote al terminar el archivo en curso. |

- Puedes soltar más archivos mientras convierte: se agregan a la cola.
- Si conviertes varios PDFs a la vez, se crea además un **`INDEX.md`** (o `INDICE.md` si el `.md` está en español) en la carpeta común, con un renglón por documento.

## 3. La consola

En la carpeta del proyecto:

```bash
.venv\Scripts\planos2md.exe "C:\Obras\Puente\estructuras.pdf"
```

```bash
.venv\Scripts\planos2md.exe "C:\Obras\Puente" -o "C:\Obras\Puente_md" --solo-nuevos
```

| Opción | Efecto |
|---|---|
| `PDF_O_CARPETA …` | Uno o varios PDFs o carpetas (se recorren las subcarpetas). |
| `-o CARPETA`, `--salida CARPETA` | Guarda los `.md` en esa carpeta (por defecto, junto a cada PDF). |
| `--paginas 1-3,7` | Solo esas páginas. Útil para juegos grandes. |
| `--modo documento` / `--modo plano` | Fuerza el tratamiento si la detección automática se equivoca (por defecto, `auto`). |
| `--solo-nuevos` | Salta los PDFs cuyo `.md` ya existe, es más reciente que el PDF y está en el idioma pedido. |
| `--ocr spa+eng+por` | Idiomas del OCR (deben estar en `ocr\tessdata`). |
| `--sin-ocr` | No aplica OCR: más rápido; las páginas sin texto quedan con un aviso. |
| `--dpi 400` | Más resolución para el OCR, si hay textos muy chicos (por defecto, 300). |
| `--idioma en` / `--idioma es` | Idioma de los mensajes (ver abajo). |
| `--idioma-md en` / `--idioma-md es` | Idioma del `.md` generado (ver abajo). |
| `--version` | Muestra la versión. |

Al terminar muestra una tabla con páginas, contenido, tokens del texto bruto frente a los del Markdown, y avisos. El código de salida es 0 si todo salió bien y 1 si hubo errores.

**Idioma de los mensajes.** La consola (`planos2md` y `planos2md-recorte`) habla inglés o español, y lo decide en este orden:

1. `--idioma es` (o `en`) en el comando.
2. La variable de entorno `PLANOS2MD_LANG` (`es`, `en`; también acepta `es_ES` o `es-MX`). Por ejemplo, en PowerShell: `$env:PLANOS2MD_LANG = "es"`.
3. El idioma elegido en la ventana.
4. Si no hay nada de lo anterior, inglés.

Cada opción tiene también nombre en inglés, y los dos funcionan siempre: `--output`, `--pages`, `--mode document|drawing`, `--only-new`, `--no-ocr`, `--language`, `--md-language`. La ayuda (`--help`) pone primero el nombre del idioma actual. Los mensajes de error propios de argparse (p. ej. cuando falta un argumento) salen siempre en inglés.

**Idioma del `.md`.** Va aparte del de los mensajes, porque el `.md` lo lee Claude. Se decide en este orden:

1. `--idioma-md es` (o `en`) en el comando.
2. La variable de entorno `PLANOS2MD_MD_LANG`.
3. El idioma del `.md` elegido en la ventana.
4. Si no hay nada de lo anterior, inglés.

Solo cambian los encabezados, la cabecera YAML, los avisos y el índice; los textos del plano quedan tal como están en el PDF. Con `--solo-nuevos`, un `.md` que está en otro idioma se vuelve a convertir.

## 4. Con Claude Code

Abre Claude Code **en la carpeta del proyecto** (ver [Instalación](INSTALACION.md#usar-claude-code-con-el-proyecto)) y pide lo que necesites en lenguaje normal. Por ejemplo:

- *«Lee C:\Obras\Torre\estructuras.pdf y haz un resumen de las notas generales.»*
- *«En la lámina S202, ¿qué recubrimiento tienen las losas?»*
- *«Compara las láminas S111A y S112A: ¿cambia el armado de las vigas de borde?»*
- *«Revisa la carpeta C:\Obras\Hospital\Planos y dime qué láminas tienen revisión posterior a junio.»*

Claude usa dos piezas que vienen en el proyecto:

| Pieza | Archivo | Qué hace |
|---|---|---|
| **Skill `planos2md`** | `.claude/skills/planos2md/SKILL.md` | Le indica a Claude que **no abra el PDF**, que lo convierta (o reutilice el `.md`), que vaya directo a la lámina que importa y que recorte el dibujo solo cuando haga falta. Cita lámina y página, y advierte los datos que vienen de OCR. |
| **Agente `lector-planos`** | `.claude/agents/lector-planos.md` | Para juegos grandes o carpetas: hace la lectura por separado y devuelve solo la respuesta con sus citas, sin llenar la conversación principal. Puedes pedirlo: *«usa el agente lector-planos para…»*. |

Cuánto se ahorra, en un juego real de 41 láminas: leer el PDF directamente costaría el texto más una imagen por página, y en hojas ARCH E esas imágenes no dejan leer las cotas. Con planos2md, Claude lee solo el tramo del `.md` de la lámina que necesita, unos pocos miles de tokens, y un recorte nítido de ~1.500 tokens si hace falta ver el dibujo.

## Cómo leer el `.md` generado

El ejemplo está en español (`--idioma-md es`). En inglés, que es el valor por defecto, la estructura es la misma y cambian los nombres:

| Español | Inglés |
|---|---|
| `fuente`, `paginas`, `tipos`, `planos`, `advertencias`, `generado` | `source`, `pages`, `types`, `drawings`, `warnings`, `generated` |
| `## Página 9 · Plano` | `## Page 9 · Drawing` |
| `## Común a todas las láminas` | `## Common to all sheets` |
| Cajetín · Títulos de vistas · Notas y textos · Tablas · Etiquetas · Cotas y valores | Title block · View titles · Notes and texts · Tables · Labels · Dimensions and values |
| `INDICE.md` | `INDEX.md` |

```markdown
---
fuente: "estructuras.pdf"
paginas: 41
tipos: {plano: 41}
planos:
  - "p.9: S202 — A - 1st Floor Framing Plan"
advertencias:
  - "Texto por OCR, verificar cifras: p. 40"
---

## Común a todas las láminas
| Campo | Valor |
| OWNER / DEVELOPER | … |
**STRUCTURAL ENGINEER** …

## Página 9 · Plano · S202 — A - 1st Floor Framing Plan
### Cajetín
| DRAWING NO. | S202 |
| Título | A - 1st Floor Framing Plan |
**Revisions**
| NO. |  | DATE |
| 2 | IFC SET | 10/24/25 |
### Títulos de vistas
### Notas y textos
**PLAN NOTES:**
1. SEE ARCHITECTURAL DRAWINGS FOR …
### Tablas
### Etiquetas (157 distintas)
S501 (×12) · A1B-21 (12x16) · …
### Cotas y valores (210 en total, 70 distintos)
5'-0" (×45) · 12" (×25) · …
```

| Sección | Qué contiene |
|---|---|
| **Encabezado** (entre `---`) | Archivo, páginas, tipos de página, **lista de láminas** (`p.N: NÚMERO — TÍTULO`), encabezados omitidos y **advertencias**. |
| **Común a todas las láminas** | Solo en juegos de 3 o más láminas: lo que se repite (cajetín, consultores, emisiones), una sola vez. |
| **Página N** | Una sección por página. Páginas de texto: el contenido limpio. Planos: las subsecciones de abajo. |
| Cajetín | Campos (lámina, título, escala, fecha…), tablas de emisiones y revisiones, otros textos del rótulo. |
| Títulos de vistas | Los títulos grandes de cada vista o corte. |
| Notas y textos | Notas generales y específicas, con sus números. Una nota repetida en varias partes del plano aparece una vez con `(×N)`. |
| Tablas | Tablas dibujadas: cuadros de armado, de columnas, de cargas. |
| Etiquetas | Textos cortos (ejes, elementos, secciones) con su conteo: `C-1 (×88)` aparece 88 veces. |
| Cotas y valores | Medidas, niveles, diámetros y cargas **sin repetir**, con su conteo. **No dicen a qué elemento corresponden.** |

Páginas especiales:

- `(OCR)` en el título: el texto se leyó por OCR. Verifica las cifras críticas.
- `Sin texto (requiere OCR)`: escaneo o plano SHX sin OCR disponible.
- `_(página en blanco)_`: página vacía.

## Recortes de imagen

El `.md` trae el texto, no el dibujo. Para ver una zona de un plano:

```bash
.venv\Scripts\planos2md-recorte.exe "C:\Obras\estructuras.pdf" --pagina 9 --buscar "STAIR A-S1"
```

```bash
.venv\Scripts\planos2md-recorte.exe "C:\Obras\estructuras.pdf" --pagina 9 --zona D3
```

| Opción | Efecto |
|---|---|
| `--buscar TEXTO` | Recorta alrededor de cada aparición del texto (máximo 6). Sin `--pagina`, busca en todo el PDF. |
| `--zona` | `A1`…`D3` (cuadrícula de 4 columnas A–D de izquierda a derecha, y 3 filas 1–3 de arriba abajo), `cajetin` (o `titleblock`), o fracciones `x0,y0,x1,y1` (p. ej. `0.5,0.6,1,1`). |
| `--margen 0.25` | Más contexto alrededor del texto buscado (por defecto 0.08 del lado corto de la hoja). Útil para que entren las burbujas de los ejes. |
| `--max-px 1568` | Lado mayor de la imagen. |
| `--salida CARPETA` | Dónde guardar los PNG (por defecto, `%TEMP%\planos2md\recortes`). |

También funcionan los nombres en inglés: `--page`, `--search`, `--zone`, `--margin`, `--output`.

Cada imagen se ajusta a lo que Claude aprovecha (≤1568 px por lado y ≤1,15 megapíxeles), así que cuesta unos 1.000–1.600 tokens. La salida muestra la ruta, el tamaño y los tokens estimados de cada recorte.

## Buenas prácticas y límites

- **Revisa los datos críticos.** planos2md reduce tokens, pero un dato que va a una decisión de diseño o de obra se verifica en el plano original, o al menos con un recorte.
- **Cotas sin posición.** La lista de cotas no dice a qué elemento corresponde cada valor. Para eso, recorte.
- **Tablas escritas como texto dentro de las notas** (recubrimientos, empalmes): pueden salir desarmadas. Verifícalas con un recorte.
- **Notas a dos columnas:** pueden aparecer en otro orden (están todas).
- **OCR:** el símbolo Ø suele leerse mal (`8016` puede ser `8Ø16`). Los textos verticales y las letras de los ejes suelen perderse. En planos SHX todavía no se reconocen las tablas dibujadas.
- **Velocidad:** unos 4 s por lámina vectorial y 6–10 s por lámina con OCR. Para juegos grandes usa `--solo-nuevos` o `--paginas`.
- **Probado con:** planos estructurales reales de EE. UU. (inglés) y documentos sintéticos en español. Todavía no con memorias, escaneos ni planos reales en español.
- **Privacidad:** nada sale de la computadora. Los `.md` contienen la información del proyecto: trátalos con la misma confidencialidad que los PDFs.
