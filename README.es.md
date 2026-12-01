# planos2md

[English](README.md) · **Español**

**Convierte PDFs de ingeniería civil a Markdown compacto, para que Claude los lea con menos tokens y sin perder lo importante.**

Funciona con planos (estructurales, viales, hidráulicos…), memorias de cálculo, especificaciones e informes, en cualquier idioma. Todo se procesa **en tu computadora**: ningún archivo se envía a internet.

## Qué hace

- **Planos:** reconstruye el cajetín (lámina, título, proyecto, escala, revisiones), las notas, las tablas (cuadros de armado, emisiones) y resume etiquetas y cotas. Las hojas leídas por OCR quedan marcadas.
- **Documentos:** texto limpio con sus tablas, sin encabezados ni pies de página repetidos.
- **Escaneos y planos con textos SHX:** los lee con OCR (Tesseract), en español e inglés.
- **Juegos de planos:** lo que se repite en todas las láminas aparece una sola vez.
- **Recortes:** si Claude necesita ver el dibujo, recorta solo esa zona (unos 1.500 tokens), legible aunque la hoja sea de gran formato.
- **Claude Code:** trae una skill y un agente que hacen todo esto solos cuando pides leer un PDF técnico.
- **Inglés y español:** la ventana, la consola y el `.md` generado funcionan en los dos idiomas (inglés por defecto).

## Inicio rápido

1. Instala **Python 3.13** desde [python.org](https://www.python.org) y marca «Add python.exe to PATH».
2. Haz doble clic en **`instalar.bat`**, en esta carpeta.
3. Clic derecho en un PDF → **Enviar a → PDF a Markdown**. El `.md` queda junto al PDF.
   (El instalador nombra el acceso en el idioma elegido en la ventana: en inglés, «PDF to Markdown». Ver [Instalación](docs/INSTALACION.md#opciones-del-instalador).)

Para usarlo con Claude, abre Claude Code en esta carpeta y pide, por ejemplo: *«Revisa C:\Obras\Puente\estructuras.pdf y dime el f'c de las losas»*.

## Documentación

| Guía | Contenido |
|---|---|
| [docs/INSTALACION.md](docs/INSTALACION.md) | Requisitos, instalación en cada computadora, cómo llevar el proyecto a otra PC, OCR, actualizar, desinstalar y solución de problemas. |
| [docs/USO.md](docs/USO.md) | La ventana, «Enviar a», la consola, los recortes, Claude Code y cómo leer el `.md` generado. |
| [docs/DESARROLLO.md](docs/DESARROLLO.md) | Arquitectura, decisiones técnicas, pruebas y cómo mantener el proyecto. |

Las guías también están en inglés: [INSTALL.md](docs/INSTALL.md), [USAGE.md](docs/USAGE.md) y [DEVELOPMENT.md](docs/DEVELOPMENT.md).

## Qué hay en esta carpeta

```
planos2md/
├── instalar.bat / desinstalar.bat   Instalar en esta PC / quitar los accesos de Windows
├── empaquetar.bat                   Crea un .zip para llevar el proyecto a otra PC
├── idioma.ps1                       Idioma de los scripts de Windows (inglés o español)
├── .claude/                         Skill y agente de Claude Code (viajan con el proyecto)
├── CLAUDE.md                        Instrucciones del proyecto para Claude Code
├── ocr/tessdata/                    Idiomas del OCR (español, inglés)
├── planos2md/                       Código del programa
├── tests/                           Pruebas automáticas
├── docs/                            Documentación
├── requisitos-probados.txt          Versiones exactas con las que se probó
└── pyproject.toml                   Definición del paquete de Python
```

Carpetas que se generan en cada computadora y **no** se copian: `.venv` (entorno de Python) y `pruebas_reales` (conversiones de planos de clientes).

## Licencias de terceros

Usa [MarkItDown](https://github.com/microsoft/markitdown) (MIT), [PyMuPDF](https://pymupdf.readthedocs.io) (AGPL-3.0 o licencia comercial de Artifex), [Tesseract](https://github.com/tesseract-ocr/tesseract) y sus modelos de idioma (Apache-2.0), [rich](https://github.com/Textualize/rich) (MIT) y [tkinterdnd2](https://github.com/Eliav2/tkinterdnd2) (MIT). Antes de distribuir planos2md fuera de tu organización, revisa la licencia AGPL de PyMuPDF.
