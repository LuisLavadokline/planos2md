# Usage

**English** · [Español](USO.md)

There are four ways to use planos2md, from the simplest to the most complete:

1. [Windows "Send to"](#1-windows-send-to): right-click the PDFs.
2. [The window](#2-the-window): drag and drop.
3. [The console](#3-the-console): for batches and advanced options.
4. [Claude Code](#4-with-claude-code): ask Claude to read the PDFs; it uses planos2md on its own.

At the end: [how to read the `.md`](#how-to-read-the-generated-md), [image crops](#image-crops) and [good practices and limits](#good-practices-and-limits).

---

## 1. Windows "Send to"

1. In Explorer, select one or more PDFs, or a folder.
2. Right-click → **Send to → PDF to Markdown** (in Spanish, *PDF a Markdown*).
3. The window opens and starts converting on its own.

Each `.md` is saved **next to its PDF**, with the same name: `structural.pdf` → `structural.md`.

## 2. The window

Open it from **Start menu → PDF to Markdown** (or with "Send to").

![The planos2md window after converting several test PDFs](img/window-en.png)

| Part | What it is for |
|---|---|
| **Language** (top right) | *English* (default) or *Español*. Switches the whole window at once, including results already converted, and is remembered for next time. It does not change the language of the `.md`. |
| **Dotted area** | Drop PDFs or folders here (subfolders are included). You can also click it, or use **Choose PDFs…** and **Choose folder…**. |
| **Save the .md** | *Next to each PDF* (default) or *in another folder*. |
| **Read scans and SHX drawings with OCR** | On by default. Turn it off to go faster if you know there are no scans. Next to it you can see whether Tesseract is ready. |
| **Language of the .md** | *English* (default) or *Español*: the language of the headings and warnings written inside the `.md` (the drawing's texts stay as they are in the PDF). Separate from the window's language; it applies to the PDFs you add afterwards and is remembered for next time. |
| **Table** | One row per PDF: pages, content (text, drawing, scanned), estimated tokens and status. |
| **Status** | `Queued` → `Page 12 of 41` → **✔ Done**, **⚠ warning** (e.g. "OCR text, verify figures") or **✖ error** with the cause. |
| **Open .md / Open folder** | Open the file or the folder of the selected row. **Double-clicking** a row also opens its `.md`. |
| **Cancel** | Stops the batch after the current file. |

- You can drop more files while it converts: they are added to the queue.
- If you convert several PDFs at once, an **`INDEX.md`** (or `INDICE.md` if the `.md` is in Spanish) is also created in the common folder, with one row per document.

## 3. The console

In the project folder:

```bash
.venv\Scripts\planos2md.exe "C:\Jobs\Bridge\structural.pdf"
```

```bash
.venv\Scripts\planos2md.exe "C:\Jobs\Bridge" -o "C:\Jobs\Bridge_md" --only-new
```

| Option | Effect |
|---|---|
| `PDF_OR_FOLDER …` | One or more PDFs or folders (subfolders are included). |
| `-o FOLDER`, `--output FOLDER` | Saves the `.md` files in that folder (default: next to each PDF). |
| `--pages 1-3,7` | Only those pages. Useful for large sets. |
| `--mode document` / `--mode drawing` | Forces how pages are treated if the automatic detection gets it wrong (default: `auto`). |
| `--only-new` | Skips the PDFs whose `.md` already exists, is newer than the PDF and is in the requested language. |
| `--ocr spa+eng+por` | OCR languages (they must be in `ocr\tessdata`). |
| `--no-ocr` | Does not apply OCR: faster; pages without text are left with a warning. |
| `--dpi 400` | Higher OCR resolution, if there are very small texts (default 300). |
| `--language en` / `--language es` | Language of the messages (see below). |
| `--md-language en` / `--md-language es` | Language of the generated `.md` (see below). |
| `--version` | Shows the version. |

Every option also has a Spanish name, and both always work: `--salida`, `--paginas`, `--modo documento|plano`, `--solo-nuevos`, `--sin-ocr`, `--idioma`, `--idioma-md`. The help (`--help`) lists the name in the current language first.

When it finishes it shows a table with pages, content, the tokens of the raw text versus those of the Markdown, and warnings. The exit code is 0 if everything went well and 1 if there were errors.

**Language of the messages.** The console (`planos2md` and `planos2md-recorte`) speaks English or Spanish, decided in this order:

1. `--language es` (or `en`) in the command.
2. The `PLANOS2MD_LANG` environment variable (`es`, `en`; it also accepts `es_ES` or `es-MX`). For example, in PowerShell: `$env:PLANOS2MD_LANG = "es"`.
3. The language chosen in the window.
4. English, if none of the above is set.

argparse's own error messages (e.g. when an argument is missing) are always in English.

**Language of the `.md`.** It is separate from the messages' language, because Claude reads the `.md`. It is decided in this order:

1. `--md-language es` (or `en`) in the command.
2. The `PLANOS2MD_MD_LANG` environment variable.
3. The `.md` language chosen in the window.
4. English, if none of the above is set.

Only the headings, the YAML header, the warnings and the index change; the drawing's texts stay as they are in the PDF. With `--only-new`, a `.md` in another language is converted again.

## 4. With Claude Code

Open Claude Code **in the project folder** (see [Installation](INSTALL.md#using-claude-code-with-the-project)) and ask for what you need in plain language. For example:

- *"Read C:\Jobs\Tower\structural.pdf and summarize the general notes."*
- *"On sheet S202, what cover do the slabs have?"*
- *"Compare sheets S111A and S112A: does the reinforcement of the edge beams change?"*
- *"Go through the folder C:\Jobs\Hospital\Drawings and tell me which sheets have a revision after June."*

Claude uses two pieces that come with the project:

| Piece | File | What it does |
|---|---|---|
| **`planos2md` skill** | `.claude/skills/planos2md/SKILL.md` | Tells Claude **not to open the PDF**, to convert it (or reuse the `.md`), to go straight to the sheet that matters and to crop the drawing only when needed. It cites sheet and page, and flags data that comes from OCR. |
| **`lector-planos` agent** | `.claude/agents/lector-planos.md` | For large sets or folders: does the reading separately and returns only the answer with its citations, without filling the main conversation. You can ask for it: *"use the lector-planos agent to…"*. |

How much it saves, on a real set of 41 sheets: reading the PDF directly would cost the text plus one image per page, and on ARCH E sheets those images are too small to read the dimensions. With planos2md, Claude reads only the part of the `.md` for the sheet it needs, a few thousand tokens, plus a sharp crop of ~1,500 tokens if it needs to see the drawing.

## How to read the generated `.md`

```markdown
---
source: "structural.pdf"
pages: 41
types: {drawing: 41}
drawings:
  - "p.9: S202 — A - 1st Floor Framing Plan"
warnings:
  - "OCR text, verify figures: p. 40"
---

## Common to all sheets
| Field | Value |
| OWNER / DEVELOPER | … |
**STRUCTURAL ENGINEER** …

## Page 9 · Drawing · S202 — A - 1st Floor Framing Plan
### Title block
| DRAWING NO. | S202 |
| Title | A - 1st Floor Framing Plan |
**Revisions**
| NO. |  | DATE |
| 2 | IFC SET | 10/24/25 |
### View titles
### Notes and texts
**PLAN NOTES:**
1. SEE ARCHITECTURAL DRAWINGS FOR …
### Tables
### Labels (157 distinct)
S501 (×12) · A1B-21 (12x16) · …
### Dimensions and values (210 total, 70 distinct)
5'-0" (×45) · 12" (×25) · …
```

| Section | What it contains |
|---|---|
| **Header** (between `---`) | File, pages, page types, **list of sheets** (`p.N: NUMBER — TITLE`), omitted headers and footers, and **warnings**. |
| **Common to all sheets** | Only in sets of 3 or more sheets: what repeats (title block, consultants, issues), only once. |
| **Page N** | One section per page. Text pages: the clean content. Drawings: the subsections below. |
| Title block | Fields (sheet, title, scale, date…), issue and revision tables, other texts of the title block. |
| View titles | The large titles of each view or section. |
| Notes and texts | General and specific notes, with their numbers. A note repeated in several places of the drawing appears once with `(×N)`. |
| Tables | Drawn tables: rebar, column and load schedules. |
| Labels | Short texts (grids, elements, sections) with their count: `C-1 (×88)` appears 88 times. |
| Dimensions and values | Dimensions, levels, diameters and loads **without repeats**, with their count. **They do not say which element they belong to.** |

Special pages:

- `(OCR)` in the title: the text was read with OCR. Verify the critical figures.
- `No text (OCR required)`: a scan or SHX drawing without OCR available.
- `_(blank page)_`: an empty page.

With `--md-language es` the structure is the same and the names change: `fuente`, `paginas`, `tipos`, `planos`, `advertencias`; `## Página 9 · Plano`; `## Común a todas las láminas`; Cajetín, Títulos de vistas, Notas y textos, Tablas, Etiquetas, Cotas y valores; and the index is called `INDICE.md`.

## Image crops

The `.md` has the text, not the drawing. To see an area of a drawing:

```bash
.venv\Scripts\planos2md-recorte.exe "C:\Jobs\structural.pdf" --page 9 --search "STAIR A-S1"
```

```bash
.venv\Scripts\planos2md-recorte.exe "C:\Jobs\structural.pdf" --page 9 --zone D3
```

| Option | Effect |
|---|---|
| `--search TEXT` | Crops around each occurrence of the text (at most 6). Without `--page`, it searches the whole PDF. |
| `--zone` | `A1`…`D3` (a grid of 4 columns A–D from left to right, and 3 rows 1–3 from top to bottom), `titleblock` (or `cajetin`), or fractions `x0,y0,x1,y1` (e.g. `0.5,0.6,1,1`). |
| `--margin 0.25` | More context around the searched text (default 0.08 of the sheet's short side). Useful to include the grid bubbles. |
| `--max-px 1568` | Longest side of the image. |
| `--output FOLDER` | Where to save the PNGs (default: `%TEMP%\planos2md\recortes`). |

The Spanish names also work: `--pagina`, `--buscar`, `--zona`, `--margen`, `--salida`.

Each image is sized to what Claude can use (≤1568 px per side and ≤1.15 megapixels), so it costs about 1,000–1,600 tokens. The output shows the path, the size and the estimated tokens of each crop.

## Good practices and limits

- **Check critical data.** planos2md reduces tokens, but a figure that feeds a design or construction decision should be checked on the original drawing, or at least with a crop.
- **Dimensions without position.** The list of dimensions does not say which element each value belongs to. For that, use a crop.
- **Tables written as text inside the notes** (covers, laps): they can come out broken apart. Check them with a crop.
- **Two-column notes:** they can appear in a different order (they are all there).
- **OCR:** the Ø symbol is often misread (`8016` may be `8Ø16`). Vertical texts and grid letters are often lost. Drawn tables on SHX drawings are not recognized yet.
- **Speed:** about 4 s per vector sheet and 6–10 s per sheet with OCR. For large sets use `--only-new` or `--pages`.
- **Tested with:** real US structural drawings (English) and synthetic documents in Spanish. Not yet with real reports, scans or drawings in Spanish.
- **Privacy:** nothing leaves the computer. The `.md` files contain the project's information: treat them as confidentially as the PDFs.
