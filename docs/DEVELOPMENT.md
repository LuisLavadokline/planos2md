# Development

**English** · [Español](DESARROLLO.md)

Guide for maintaining or extending planos2md.

The code, its comments and identifiers are in Spanish (`convertir_pdf`, `ruta_plano`, `TipoPagina`…). The tables below give the meaning of each name.

## Flow of a conversion

```
PDF ─► conversor.convertir_pdf
        │  for each page:
        ├─ clasificador.medir_pagina + clasificar ─► text | drawing | drawing without text | scanned | blank
        ├─ text             ─► ruta_texto  (MarkItDown on that single page)
        ├─ drawing          ─► ruta_plano  (position of each text: title block, notes, tables, labels, dimensions)
        ├─ no text + OCR    ─► ocr.reconocer ─► ruta_plano (drawings) or clean text (documents)
        │
        ├─ optimizador.quitar_repetidos   headers and footers that repeat (text pages)
        ├─ optimizador.extraer_comunes    what repeats on 3 or more sheets (drawings)
        └─ assemble: YAML header + "Common to all sheets" + "## Page N" …
```

## Modules (`planos2md/`)

| Module | Responsibility |
|---|---|
| `modelo.py` | Shared types: `TipoPagina` (page type), `MetricasPagina`, `ResultadoPagina`, `ResultadoDocumento`, `ErrorConversion` (messages for the end user). |
| `i18n.py` | Interface languages (English by default, Spanish): `t("key")`, `Mensaje` (warnings and errors translated when shown) and the language saved in `%APPDATA%\planos2md\config.json`. Also the language of the `.md` (`idioma_md()`, `elegir_idioma_md`), which is separate, and the two names of each console option (`opcion("--salida", "--output")`). |
| `locales/` | Text catalogs: `en.py` and `es.py`, with the same keys. |
| `clasificador.py` | Measures each page (characters, strokes, image coverage, sheet size) and decides its type. |
| `ruta_texto.py` | Document pages ("text route"): MarkItDown, one page at a time to keep the page number. |
| `ruta_plano.py` | Drawings ("drawing route"): text lines built from words, title block (*cajetín*: fields, text tables, unlabeled title), drawn tables, notes (with hanging indent), labels and dimensions. |
| `ocr.py` | Finds Tesseract and the languages; recognizes a page with `tesseract.exe` (or, if it is not there, with PyMuPDF's engine). |
| `optimizador.py` | Token reduction: repeats, whitespace, compact tables, broken paragraphs, data shared between sheets, token estimate. |
| `conversor.py` | Orchestrates a conversion and assembles the final Markdown. |
| `lote.py` | Batches (*lote*): which PDFs to convert, where to save, `INDEX.md`/`INDICE.md`, `--only-new`. Used by the console and the window. |
| `cli.py` | The `planos2md` command. Messages in the language from `i18n.elegir_idioma` (`--language`, `PLANOS2MD_LANG`, the window's preference, English). |
| `gui.py` | The `planos2md-gui` window (Tkinter + tkinterdnd2). Converts in a separate thread and notifies the window through a queue. Switches language instantly: it keeps the key of each text and the state of each row to repaint them. |
| `recorte.py` | The `planos2md-recorte` command (*recorte* = crop): PNG of a zone or around a text. |

Windows scripts at the root: `instalar.ps1` (install), `desinstalar.ps1` (uninstall), `empaquetar.ps1` (package) and `idioma.ps1`, shared by the three: it picks the language of the messages and the name of the shortcuts in each language.

Claude Code integration: `.claude/skills/planos2md/SKILL.md` (procedure), `.claude/agents/lector-planos.md` (agent for large reads) and `CLAUDE.md` (project context). They are written in Spanish and understand `.md` files in both languages.

## Technical decisions and why

Each one came from testing with real drawings; avoid reverting them without testing again.

| Decision | Reason |
|---|---|
| MarkItDown only for text pages, one at a time | MarkItDown processes the whole PDF without marking pages, and on drawings it produces a "soup" of dimensions without context. |
| `find_tables(use_layout=False)` | With `pymupdf_layout` installed (MarkItDown brings it), `find_tables` runs an AI page-layout model that takes ~28 s per drawing and is useless for technical drawings. Requires PyMuPDF 2.x. |
| Discard tables > 25 % of the sheet or < 100×40 pt | Without the model, the sheet border is detected as a giant table, and the grid bubbles as tiny tables. |
| Cell text by the center of each word | `table.extract()` and `get_textbox()` mix letters from the neighboring row ("Z-1" came out as "Z 1 -"). |
| Lines built from words, split at large gaps | OCR joins in one line texts that only share their height, at opposite ends of the sheet. |
| `tesseract.exe --psm 11` for drawings and `--psm 3` for documents | The OCR built into PyMuPDF (document mode) discards boxed areas: the title block and the tables were lost. |
| "Visible" coordinates (with `rotation_matrix`) | Many AutoCAD PDFs come with the sheet rotated 90°. `get_text`/`search_for` give unrotated coordinates; `find_tables` and `get_pixmap(clip=…)` use the visible ones. |
| Text tables in the title block found by a `NO. … DATE` header | Issue and revision logs often have no drawn lines. |
| Unlabeled sheet title: the lowest large text in the title block | Several offices do not write "SHEET TITLE"; the project name usually goes above. |
| Common data by paragraph and by field row | In a drawing set the title block and the consultants repeat identically on each sheet. |
| Crops ≤ 1568 px and ≤ 1.15 MP | It is what Claude can use: more resolution does not improve reading and only costs more. |
| OCR languages in `ocr/tessdata` | They travel with the project: no need to download them on each computer. |
| Pinned versions in `requisitos-probados.txt` | PyMuPDF changes its API between major versions (e.g. `use_layout`). |
| The `.md` language is passed as an argument (`convertir_pdf(..., idioma=)`) | The window can show one language and write the `.md` in another; the engine never uses the interface language for the `.md`. |

## Tests

```bash
.venv\Scripts\python.exe -m pytest
```

- About 130 tests, about 30 s. The OCR tests are skipped if Tesseract is missing, and the window tests if there is no display.
- `tests/muestras.py` (*muestras* = samples) generates synthetic PDFs that reproduce the problems found in real drawings:
  - a report with headers and footers;
  - an A1 drawing with a border, title block, notes with hanging indent, a rebar table and a "PROJECT NUMBER" style label;
  - the same drawing rotated;
  - a set of 3 sheets;
  - a scan;
  - an SHX drawing (texts converted to strokes);
  - a mixed document and a password-protected PDF.
- **Every failure found in a real PDF becomes a sample or a test**, so it does not come back.
- `tests/conftest.py` sets Spanish for the interface and the `.md`, and uses a temporary `config.json`, so tests never change the user's real preference.

To look at the samples:

```bash
.venv\Scripts\python.exe -m tests.muestras muestras
```

## Testing with real PDFs

Convert into `pruebas_reales/`, without writing next to the originals:

```bash
.venv\Scripts\planos2md.exe "C:\path\set.pdf" -o pruebas_reales
```

Compare the `.md` with the drawing; a crop (`planos2md-recorte`) helps to see each zone. `pruebas_reales/` holds client data: `empaquetar.bat` leaves it out.

## Common tasks

**Updating dependencies.** Install the new versions in `.venv` and run the tests; if they pass, regenerate the versions file:

```bash
.venv\Scripts\python.exe -m pip freeze --exclude-editable > requisitos-probados.txt
```

Then delete the `planos2md` line if it appears and put back the initial comment.

**Adding an OCR language.** Copy `xxx.traineddata` from [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) to `ocr/tessdata/`. To make it the default, change `IDIOMAS_POR_DEFECTO` in `ocr.py`.

**Recognizing more title block labels.** Add the keyword (uppercase, without accents) to `_CLAVES_CAJETIN` in `ruta_plano.py`. If it can appear in the middle of the label ("HKS PROJECT NUMBER"), also add it to `_RE_CLAVE_INTERNA`.

**Adding or changing an interface text.** Add the key to `planos2md/locales/en.py` and to `es.py`, with the same `{placeholders}`, and use it with `t("key", data=value)`.
- In the console, the help is built with `i18n.crear_parser()` after `i18n.preparar_consola(argv)`, so it comes out in the chosen language. Help texts cannot contain `%` (argparse interprets it).
- A new option gets both names with `*i18n.opcion("--spanish-name", "--english-name")` and an explicit `dest`.
- Engine warnings and errors are created as `Mensaje("key", data=value)`: they are translated only when shown, and in the `.md` they are written with `mensaje.texto(idioma)`.
- Texts that go inside the `.md` have the `md.` prefix and are requested with `traducir("md.key", idioma, data)`, with the `idioma` that `convertir_pdf` receives (never with `t()`, which uses the interface language).
- `tests/test_i18n.py` checks that both catalogs have the same keys and that every key used in the code exists.

**Changing a message of the Windows scripts.** Each message is written in both languages: `M "English text" "Texto en español"`. The `.ps1` files are saved as UTF-8 **with BOM**: without it, PowerShell 5.1 reads them as ANSI and breaks the accents.

**Changing the skill.** Edit `.claude/skills/planos2md/SKILL.md`. Use paths relative to the project (`./.venv/Scripts/…`): the installer turns them into absolute paths only for the global copy (`-GlobalSkill`).

## Known pending work

- Tables written as text inside the notes (covers): they come out broken apart.
- Two-column notes: the order can get mixed.
- Drawn tables on SHX drawings (with OCR) are not recognized.
- Converting large sets: it could be parallelized by page (today about 4 s per sheet).
- Still to test with real reports, scans and drawings in Spanish.
