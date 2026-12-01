# planos2md

**English** · [Español](README.es.md)

**Converts civil engineering PDFs into compact Markdown, so Claude can read them with fewer tokens without losing what matters.**

It works with drawings (structural, roads, hydraulic…), calculation reports, specifications and reports, in any language. Everything is processed **on your computer**: no file is sent to the internet.

## What it does

- **Drawings:** rebuilds the title block (sheet, title, project, scale, revisions), the notes and the tables (rebar schedules, issue logs), and summarizes labels and dimensions. Sheets read with OCR are marked.
- **Documents:** clean text with its tables, without repeated headers and footers.
- **Scans and drawings with SHX texts:** reads them with OCR (Tesseract), in English and Spanish.
- **Drawing sets:** whatever repeats on every sheet appears only once.
- **Crops:** if Claude needs to see the drawing, it crops just that area (about 1,500 tokens), readable even on large-format sheets.
- **Claude Code:** includes a skill and an agent that do all of this on their own when you ask Claude to read a technical PDF.
- **English and Spanish:** the window, the console and the generated `.md` work in either language (English by default).

## Quick start

1. Install **Python 3.13** from [python.org](https://www.python.org) and check "Add python.exe to PATH".
2. Double-click **`instalar.bat`** in this folder.
3. Right-click a PDF → **Send to → PDF to Markdown**. The `.md` is saved next to the PDF.

To use it with Claude, open Claude Code in this folder and ask, for example: *"Review C:\Jobs\Bridge\structural.pdf and tell me the f'c of the slabs."*

## Documentation

| Guide | Contents |
|---|---|
| [docs/INSTALL.md](docs/INSTALL.md) | Requirements, installing on each computer, moving the project to another PC, OCR, updating, uninstalling and troubleshooting. |
| [docs/USAGE.md](docs/USAGE.md) | The window, "Send to", the console, crops, Claude Code and how to read the generated `.md`. |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) | Architecture, technical decisions, tests and how to maintain the project. |

The guides are also available in Spanish: [INSTALACION.md](docs/INSTALACION.md), [USO.md](docs/USO.md) and [DESARROLLO.md](docs/DESARROLLO.md).

## What's in this folder

```
planos2md/
├── instalar.bat / desinstalar.bat   Install on this PC / remove the Windows shortcuts
├── empaquetar.bat                   Creates a .zip to take the project to another PC
├── idioma.ps1                       Language of the Windows scripts (English or Spanish)
├── .claude/                         Claude Code skill and agent (they travel with the project)
├── CLAUDE.md                        Project instructions for Claude Code
├── ocr/tessdata/                    OCR languages (Spanish, English)
├── planos2md/                       Program code
├── tests/                           Automated tests
├── docs/                            Documentation
├── requisitos-probados.txt          Exact versions it was tested with
└── pyproject.toml                   Python package definition
```

Folders created on each computer that are **not** copied: `.venv` (Python environment) and `pruebas_reales` (conversions of client drawings).

The program's code, its comments and file names are in Spanish; the interface and this documentation are in English and Spanish.

## Third-party licenses

It uses [MarkItDown](https://github.com/microsoft/markitdown) (MIT), [PyMuPDF](https://pymupdf.readthedocs.io) (AGPL-3.0 or a commercial license from Artifex), [Tesseract](https://github.com/tesseract-ocr/tesseract) and its language models (Apache-2.0), [rich](https://github.com/Textualize/rich) (MIT) and [tkinterdnd2](https://github.com/Eliav2/tkinterdnd2) (MIT). Before distributing planos2md outside your organization, review PyMuPDF's AGPL license.
