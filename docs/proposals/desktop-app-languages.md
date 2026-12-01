# Propuesta: planos2md en inglés y español

> **Estado: terminada.** Las cuatro fases están implementadas (2026-12-01):
>
> 1. La ventana (`planos2md-gui`). Notas en §10.
> 2. La consola (`planos2md`, `planos2md-recorte`). Notas en §11.
> 3. El idioma del `.md` generado. Notas en §12.
> 4. Documentación, scripts de Windows y opciones en inglés. Notas en §13.
>
> **Cómo leer este documento.** §1 a §7 y §9 son la propuesta original, escrita antes de empezar y pensada para la fase 1:
> se conservan como registro de lo que se analizó. Lo vigente son las decisiones de §8 y las notas de implementación de
> §10 a §13, que dicen en qué cambió cada fase respecto del plan. El resumen de cómo quedó está en §14.

## 1. ¿Es posible?

**Sí, y sin dependencias nuevas.** La ventana es Tkinter puro ([gui.py](../../planos2md/gui.py), ~400 líneas) y todos sus textos
están escritos en un solo lugar (`_construir`, `_dibujar_zona`, `_procesar`…). Cambiarlos de idioma, incluso con la ventana
abierta, es directo.

El único punto con más trabajo: **parte de lo que se ve en la ventana no lo escribe la ventana**, sino el motor de conversión.
En la captura [ventana.png](../img/ventana.png):

| Texto en pantalla | De dónde sale |
|---|---|
| "Arrastra aquí tus PDFs…", "Elegir PDFs…", "Estado", "Listo. Se creó…" | `gui.py` |
| "4 texto, 1 plano, 1 escaneada" (columna Contenido) | `TipoPagina.etiqueta` en [modelo.py](../../planos2md/modelo.py) + `tipos_texto` en [lote.py](../../planos2md/lote.py) |
| "⚠ Texto por OCR, verificar cifras: p. 1" (columna Estado) | advertencias de [conversor.py](../../planos2md/conversor.py) |
| "✖ No se pudo abrir «x.pdf»: el archivo está dañado…" | `ErrorConversion` en `conversor.py` |
| "La carpeta «…» no contiene PDFs." (ventana de aviso) | `buscar_trabajos` en `lote.py` |
| "Tesseract no instalado…", "Faltan los idiomas de OCR…" | [ocr.py](../../planos2md/ocr.py) |
| "INDICE.md" | nombre fijo en `lote.py` |

Si solo se traduce `gui.py`, la ventana en inglés mostraría la columna *Status* con mensajes en español. Por eso la fase 1
incluye los **mensajes del motor que llegan a la ventana**, pero **no** el contenido del `.md` (encabezados "Página", "Cajetín",
etc.), que es una decisión aparte (ver §7).

Inventario aproximado: ~45 textos en `gui.py`, ~15 mensajes del motor (errores, avisos y etiquetas de tipo de página) y ~5 de
`ocr.py`. Unos **65 textos** en total.

## 2. Cómo se vería

- Al abrir por primera vez: **inglés**.
- Arriba a la derecha, una lista pequeña: `English ▾` / `Español ▾`.
- Al cambiarlo, **toda la ventana cambia al instante**, sin reiniciar y sin perder la tabla: títulos, botones, encabezados de
  columna, la zona de arrastre y también los estados de los archivos ya convertidos.
- La elección se recuerda para la próxima vez.

```
┌──────────────────────────────────────────────────────────────┐
│ Convert PDFs to Markdown for Claude               English ▾ │
│ Drawings, calculation reports and specs. Everything runs ... │
│ ┌ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┐ │
│      Drop your PDFs or folders here                          │
│      or click to choose them · the .md is ready for Claude   │
│ └ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┘ │
│ [Choose PDFs…] [Choose folder…]                              │
│ Save the .md: (•) next to each PDF ( ) in another folder     │
│ [x] Read scans and SHX drawings with OCR (slower)            │
│ File          Pages  Content              Tokens ≈  Status   │
│ mixto.pdf         6  4 text, 1 drawing…        962  ⚠ OCR…  │
└──────────────────────────────────────────────────────────────┘
```

## 3. Herramienta de traducción: catálogo propio en Python (recomendado)

| Opción | A favor | En contra |
|---|---|---|
| **Diccionarios Python** (`i18n.py` + `locales/en.py`, `locales/es.py`) | Cero dependencias, sin paso de compilación, funciona igual con `pip install -e` y con `empaquetar.ps1`, fácil de probar | No usa herramientas estándar de traductores (Poedit, Weblate) |
| `gettext` (stdlib, archivos `.po`/`.mo`) | Estándar de la industria | Hay que compilar `.mo` (necesita `msgfmt` o Babel), extraer cadenas, e incluir los `.mo` en el paquete; mucho andamiaje para 2 idiomas y ~65 textos |
| Babel / python-i18n | Formatos de número/fecha, plurales | Dependencia nueva; no aporta nada que hoy se necesite |

Con 2 idiomas, ~65 textos y un equipo que no traduce con herramientas externas, el diccionario es lo más simple y robusto.
Si algún día se suman más idiomas o traductores externos, los diccionarios se convierten a `.po` con un script corto.

### Forma propuesta

```python
# planos2md/i18n.py
IDIOMAS = {"en": "English", "es": "Español"}
POR_DEFECTO = "en"

def t(clave: str, **datos) -> str: ...      # t("estado.listo_indice", indice="INDICE.md", carpeta="gui")
def idioma() -> str: ...
def establecer(codigo: str) -> None: ...
```

```python
# planos2md/locales/en.py
TEXTOS = {
    "ventana.titulo": "Convert PDFs to Markdown for Claude",
    "estado.listo_indice": "Done. {indice} was created in “{carpeta}”.",
    "tipo.escaneado": "scanned",
    ...
}
```

- Claves con prefijo por zona (`ventana.`, `zona.`, `tabla.`, `estado.`, `aviso.`, `error.`, `tipo.`) para que sea fácil
  encontrar cada texto.
- Si falta una clave en español, se muestra la inglesa (nunca un error ni la clave cruda).
- Las comillas «» del español pasan a “ ” en inglés: van dentro del texto traducido, no en el código.
- Plurales: hoy solo hay "archivo(s)". Se resuelve con dos claves (`…_uno` / `…_varios`), sin librería.

## 4. Mensajes del motor: guardar *qué pasó*, traducir *al mostrarlo*

Hoy el motor guarda las advertencias como texto ya escrito (`"Texto por OCR, verificar cifras: p. 1"`). Si se tradujeran en
el momento de convertir, al cambiar de idioma los archivos ya convertidos seguirían en el idioma anterior.

Propuesta: una clase pequeña en `modelo.py`:

```python
@dataclass(frozen=True)
class Mensaje:
    clave: str             # "aviso.ocr_verificar"
    datos: dict            # {"paginas": "1-3"}
    def __str__(self): return t(self.clave, **self.datos)
```

- `ResultadoDocumento.advertencias`, `ResultadoPagina.advertencias`, `ErrorConversion` y los `problemas` de `buscar_trabajos`
  pasan a llevar `Mensaje` en vez de `str`.
- Como `Mensaje` tiene `__str__`, el código que hoy hace `"; ".join(...)` o `f"{error}"` sigue funcionando casi sin cambios.
- La ventana guarda el `Resumen` de cada fila y, al cambiar el idioma, vuelve a pintar la fila.
- `TipoPagina.etiqueta` pasa a usar `t("tipo.<valor>")`.

**El `.md` no cambia en la fase 1**: lo que se escribe dentro del `.md` (advertencias en la cabecera YAML, "Página", "Cajetín",
`INDICE.md`) se sigue generando en español, fijando el idioma al escribir. Así los `.md` existentes, la skill `planos2md` y el
agente `lector-planos` siguen funcionando igual.

## 5. Qué idioma se usa al abrir

Orden propuesto:

1. El que el usuario eligió la última vez, guardado en `%APPDATA%\planos2md\config.json` (`{"idioma": "es"}`).
2. Si no hay elección guardada: **inglés**.

Opción a decidir (§8): en el paso 2, detectar el idioma de Windows y abrir en español si Windows está en español. Es más
amable para usuarios hispanohablantes, pero contradice "inglés como idioma principal" en la primera apertura.
*Decidido en §8: no se detecta el idioma de Windows. En la fase 2 se sumó la variable `PLANOS2MD_LANG` (§11).*

También se puede forzar desde la línea de comandos para pruebas o accesos directos: `planos2md-gui --idioma es`.

Si el archivo de configuración no se puede leer o escribir (permisos, carpeta bloqueada), la ventana abre en inglés y sigue
funcionando: la preferencia nunca impide convertir.

## 6. Cambios por archivo

| Archivo | Cambio |
|---|---|
| `planos2md/i18n.py` (nuevo) | `t()`, idioma actual, suscripción a cambios, lectura/escritura de `config.json` |
| `planos2md/locales/en.py`, `es.py` (nuevos) | Los catálogos |
| `planos2md/gui.py` | Textos con `t()`. Los widgets con texto se registran y un método `_aplicar_idioma()` los actualiza; la zona de arrastre ya se redibuja sola. Selector de idioma arriba a la derecha. La tabla guarda el `Resumen` por fila para repintarla. Títulos de los diálogos de archivo traducidos |
| `planos2md/modelo.py` | Clase `Mensaje`; `TipoPagina.etiqueta` con `t()` |
| `planos2md/conversor.py`, `lote.py`, `ocr.py` | Avisos y errores como `Mensaje`; el `.md` y el `INDICE.md` se escriben en español fijo |
| `planos2md/cli.py` | Sin cambios visibles en la fase 1 (sigue en español), pero imprime `str(mensaje)` |
| `tests/` | `conftest.py` fija el idioma por prueba. Las pruebas de la ventana que comparan textos ("✔ Listo", "dañado") se ajustan. Pruebas nuevas: ambos catálogos tienen las mismas claves y los mismos `{marcadores}`; cambiar de idioma con la ventana abierta repinta títulos y filas; config corrupta ⇒ inglés |
| `docs/` | `DESARROLLO.md`: cómo agregar o cambiar un texto. `USO.md`: el selector de idioma. Nueva captura en inglés |

Límites conocidos, propios de Windows y no del proyecto:

- Los botones de los cuadros de diálogo del sistema (Aceptar/Cancelar en `messagebox` y en el selector de archivos) salen en
  el idioma de Windows, no en el de la aplicación. Los títulos y mensajes sí se traducen.
- El nombre del acceso "Enviar a > PDF a Markdown (planos2md)" lo crea `instalar.ps1`; se trata en la fase de instaladores.
  *Hecho en la fase 4 (§13): el acceso se llama según el idioma.*

## 7. Fases siguientes (para tenerlas a la vista)

1. **Ventana** ← esta propuesta. *Hecha (§10).*
2. **Línea de comandos**: `--help`, tabla de resultados y avisos con el mismo catálogo; opción `--idioma` y variable
   `PLANOS2MD_LANG`. *Hecha (§11).*
3. **Idioma del `.md` generado**: encabezados ("Page 3 · Drawing", "Title block"), cabecera YAML e `INDICE.md`/`INDEX.md`.
   Decisión clave: ¿lo define el idioma de la interfaz o una opción aparte? Recomiendo **opción aparte**, porque el `.md` lo lee
   Claude, no el usuario, y cambiarlo afecta a la skill `planos2md`, al agente `lector-planos` y a las búsquedas de "Página N".
   *Nota*: las palabras clave que reconocen los cajetines en `ruta_plano.py` (PLANO, LÁMINA, SHEET, DRAWING…) ya reconocen
   ambos idiomas y no se tocan: dependen del idioma del PDF, no del de la aplicación. *Hecha, con opción aparte (§12).*
4. **Documentación e instaladores**: README y `docs/` en inglés con versión en español (`README.es.md`), mensajes de
   `instalar.ps1`/`desinstalar.ps1`, nombre del acceso directo. Pasar comentarios y nombres del código a inglés sería una fase
   aparte y opcional: es un cambio grande (todo el código usa nombres en español) que no aporta nada al usuario final.
   *Hecha, con alias en inglés para las opciones de la consola (§13). El código sigue en español.*

## 8. Decisiones tomadas (2026-12-01)

1. **Primera apertura**: siempre **inglés**, sin detectar el idioma de Windows. Después se usa el idioma guardado.
2. **Selector**: **lista desplegable** arriba a la derecha (`English ▾` / `Español ▾`).
3. **Mensajes del motor en la ventana**: **se traducen en la fase 1**, con `Mensaje` (§4), para que la columna Estado y los
   avisos sigan el idioma elegido.
4. **Vocabulario técnico en inglés**:

   | Español | Inglés |
   |---|---|
   | plano | drawing |
   | memoria de cálculo | calculation report |
   | especificaciones | specifications |
   | cajetín | title block |
   | escaneada | scanned |
   | plano sin capa de texto | drawing without text layer |
   | texto | text |
   | vacía | blank |

## 9. Estimación

Fase 1 completa (catálogos, ventana, mensajes del motor, pruebas y documentación): un cambio mediano, del orden de
400–600 líneas entre código nuevo, catálogos y pruebas, sin dependencias nuevas y sin cambiar el `.md` que se genera.

*Resultado: las cuatro fases sumaron unas 1.500 líneas nuevas en el código y las pruebas (`planos2md/` y `tests/`), más la
documentación en inglés, sin dependencias nuevas. Las pruebas pasaron de unas 90 a 129.*

## 10. Notas de la implementación (fase 1)

- Código: [i18n.py](../../planos2md/i18n.py), [locales/en.py](../../planos2md/locales/en.py),
  [locales/es.py](../../planos2md/locales/es.py); cambios en `gui.py`, `modelo.py`, `conversor.py`, `lote.py`, `ocr.py` y `cli.py`.
- Capturas: [window-en.png](../img/window-en.png) y [ventana.png](../img/ventana.png).
- Cambios respecto a la propuesta:
  - Sin el globo 🌐 en el selector: Tk 8.6 en Windows no dibuja bien los emojis fuera del plano básico de Unicode.
    Cada opción se escribe en su propio idioma ("English", "Español"), así se reconoce sin leer el otro.
  - Sin `al_cambiar()`: la ventana cambia el idioma y se repinta ella misma (`Aplicacion.cambiar_idioma`).
    Una suscripción global dejaba referencias a ventanas ya cerradas.
  - En inglés, el aviso de OCR quedó en *"OCR text, verify figures: p. N"*, más corto, para que entre en la columna *Status*.
  - `ErrorConversion` acepta un `Mensaje` o un texto simple (desde la fase 2, todo el código usa `Mensaje`).
- La consola fija el español al empezar (`cli.py`) hasta la fase 2. El `.md` y el `INDICE.md` se escriben en español
  (`conversor.IDIOMA_MARKDOWN`) hasta decidir la fase 3.
- Pruebas nuevas en `tests/test_i18n.py` y `tests/test_gui.py`. Las pruebas fijan el español y usan un `config.json`
  temporal (`tests/conftest.py`), así nunca cambian la preferencia real del usuario.

## 11. Notas de la implementación (fase 2: consola)

- `planos2md` y `planos2md-recorte` traducen la ayuda (`--help`), el progreso, la tabla de resultados, los avisos,
  los errores y la salida de los recortes. Las claves van con prefijo `cli.`, `recorte.` y `argparse.`.
- **Idioma al arrancar** (`i18n.elegir_idioma`), igual para la ventana y la consola:
  `--idioma` → variable `PLANOS2MD_LANG` → preferencia guardada desde la ventana → inglés.
  La variable acepta `es_ES` o `es-MX`; un código desconocido se ignora. En la consola, `--idioma fr` es un error de uso.
  Ni `--idioma` ni la variable se guardan como preferencia.
- La ayuda se arma después de fijar el idioma (`i18n.preparar_consola`), con `i18n.crear_parser`: traduce
  "usage:", los títulos de sección, `-h` y `--version`, y los nombres de valor (`FOLDER`/`CARPETA`, `RANGE`/`RANGO`…).
- **Sin cambiar a propósito:**
  - Los nombres de las opciones (`--salida`, `--solo-nuevos`, `--modo documento|plano`…), porque los usan la skill,
    el agente y la documentación. Agregar alias en inglés (`--output`, `--only-new`) queda como decisión para la fase 4.
  - Los mensajes de error propios de argparse ("the following arguments are required…") siguen en inglés:
    argparse no trae traducción al español y parchearlo sería frágil.
- `planos2md-recorte --zona` acepta también `titleblock` (además de `cajetin`).
- La skill `planos2md` dice ahora que la salida puede decir `Unchanged:` o `Sin cambios:`.
- Pruebas nuevas en `tests/test_i18n.py` (orden de elección, ayuda en los dos idiomas, consola con la variable)
  y `tests/test_recorte.py` (recortes en inglés por defecto).

## 12. Notas de la implementación (fase 3: idioma del `.md`)

- **Opción aparte** del idioma de la interfaz, como se recomendó en §7: el `.md` lo lee Claude, no la persona.
  Orden (`i18n.elegir_idioma_md`): `--idioma-md` → variable `PLANOS2MD_MD_LANG` → preferencia de la ventana
  (clave `idioma_md` en `config.json`) → **inglés**.
- **Ventana:** lista *Idioma del .md* en las opciones. Se aplica a los PDFs que se agregan después (cada lote guarda
  su idioma al encolarse) y se recuerda aparte del idioma de la ventana.
- **Qué se traduce:** cabecera YAML (claves y tipos de página: `source`, `types: {text: 4, drawing: 1}`, `drawings`,
  `warnings`…), títulos de página (`## Page 9 · Drawing`), secciones del plano (Title block, View titles, Notes and texts,
  Tables, Labels, Dimensions and values), la tabla de campos del cajetín (`| Field | Value |`), avisos
  (`> **Warning:** …`), "Sheet size", "blank page", "Common to all sheets" y el índice, que en inglés se llama `INDEX.md`.
  Las claves del catálogo llevan prefijo `md.` y se piden con `traducir(clave, idioma)`: el motor recibe el idioma
  como argumento (`convertir_pdf(..., idioma=)`), así la ventana puede convertir en un idioma y mostrarse en otro.
- **No se traduce** el texto que viene del PDF (notas, campos del cajetín, etiquetas), ni las palabras clave que
  reconocen los cajetines en `ruta_plano.py`.
- **`--solo-nuevos`** vuelve a convertir un `.md` que está en otro idioma (`lote.idioma_de_md` mira la primera clave
  de la cabecera: `source:` o `fuente:`). Un `.md` que no es de planos2md no se toca por esto.
- **Consecuencia del inglés por defecto:** los `.md` que ya existen en español siguen sirviendo, pero la primera vez
  que se convierta con `--solo-nuevos` en inglés se regeneran. La skill `planos2md` y el agente `lector-planos`
  ahora reconocen los dos idiomas (`^## (Page|Página) N`, `drawings:`/`planos:`, `INDEX.md`/`INDICE.md`).
- Pruebas nuevas en `tests/test_i18n.py` (`.md` en inglés, sección común, orden de elección, `INDEX.md`,
  `--solo-nuevos` con otro idioma) y `tests/test_gui.py` (idioma del `.md` aparte del de la ventana).
  `tests/conftest.py` fija el `.md` en español para las pruebas que ya existían.

## 13. Notas de la implementación (fase 4: documentación, scripts de Windows y opciones en inglés)

Decisiones (2026-12-01): alias en inglés para las opciones, y documentación con el inglés como principal y el español aparte.

- **Opciones de la consola con dos nombres** (`i18n.opcion`): `--output`/`--salida`, `--pages`/`--paginas`,
  `--mode document|drawing`/`--modo documento|plano`, `--only-new`/`--solo-nuevos`, `--no-ocr`/`--sin-ocr`,
  `--language`/`--idioma`, `--md-language`/`--idioma-md`; en los recortes, `--page`, `--zone`, `--search`, `--margin`,
  `--output`. Los dos funcionan siempre; la ayuda pone primero el del idioma actual. La skill sigue usando los nombres en
  español, que no cambian. `planos2md-gui` acepta también `--language`.
- **Documentación:** `README.md`, `docs/INSTALL.md`, `docs/USAGE.md` y `docs/DEVELOPMENT.md` en inglés; el español queda en
  `README.es.md` y en `docs/INSTALACION.md`, `USO.md` y `DESARROLLO.md`, con un enlace arriba al otro idioma. Las propuestas,
  `CLAUDE.md`, la skill y el agente siguen en español (los lee Claude o el equipo, y el código está en español).
- **Scripts de Windows:** `instalar.ps1`, `desinstalar.ps1` y `empaquetar.ps1` hablan inglés o español con el mismo orden
  que el programa (`-Idioma`/`-Language`, `PLANOS2MD_LANG`, preferencia de la ventana, inglés), con la lógica común en
  `idioma.ps1`. Las opciones del instalador tienen alias en inglés (`-NoPrompt`, `-NoShortcuts`, `-GlobalSkill`).
- **Accesos:** se llaman *PDF to Markdown (planos2md)* en inglés y *PDF a Markdown (planos2md)* en español. El instalador
  quita el del otro idioma antes de crear el suyo, y el desinstalador quita los dos.
- `pyproject.toml`: descripción en inglés.
- **Sin cambiar:** el código, sus comentarios y sus nombres siguen en español (§7: pasarlos a inglés sería otra fase, opcional).
- Pruebas nuevas en `tests/test_i18n.py` (opciones en inglés y español, `--language`, orden de la ayuda, recortes con
  opciones en inglés). Los scripts de Windows se probaron a mano: instalación con `-Language en` y con `-Idioma es`.

## 14. Cómo quedó

| Parte | Inglés y español | Cómo se elige el idioma |
|---|---|---|
| Ventana | Todos los textos, también los avisos y errores del motor; cambia al instante | Lista arriba a la derecha (se recuerda); `--language`/`--idioma`; `PLANOS2MD_LANG` |
| Consola | Ayuda, progreso, tabla de resultados, avisos, errores y recortes | `--language`/`--idioma` → `PLANOS2MD_LANG` → lo elegido en la ventana → inglés |
| Opciones de la consola | Cada una con nombre en inglés y en español; los dos funcionan siempre | — |
| `.md` generado | Cabecera YAML, encabezados, avisos e índice (`INDEX.md`/`INDICE.md`); el texto del PDF no se toca | `--md-language`/`--idioma-md` → `PLANOS2MD_MD_LANG` → lo elegido en la ventana → inglés |
| Scripts de Windows | Mensajes del instalador, desinstalador y empaquetador, y nombre de los accesos | `-Language`/`-Idioma` → `PLANOS2MD_LANG` → lo elegido en la ventana → inglés |
| Documentación | `README.md` y `docs/INSTALL.md`, `USAGE.md`, `DEVELOPMENT.md`; en español, `README.es.md`, `INSTALACION.md`, `USO.md`, `DESARROLLO.md` | Enlace arriba de cada guía |

**Sigue en español a propósito:** el código, sus comentarios y nombres; `CLAUDE.md`, la skill `planos2md`, el agente
`lector-planos` y estas propuestas. La skill y el agente leen `.md` en los dos idiomas.

**Límites conocidos** (no tienen arreglo razonable):

- Los mensajes de error propios de argparse (p. ej. cuando falta un argumento) salen siempre en inglés.
- Los botones de los cuadros de diálogo de Windows (Aceptar, Cancelar, el selector de archivos) salen en el idioma de Windows.

**Fuera del alcance:** pasar el código a inglés (ver §7). Si se hace algún día, conviene una propuesta aparte.
