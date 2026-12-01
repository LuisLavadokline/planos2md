"""English texts (default language). Every key must also exist in `es.py`."""

TEXTOS = {
    # Window
    "ventana.titulo_barra": "planos2md — PDF to Markdown",
    "ventana.titulo": "Convert PDFs to Markdown for Claude",
    "ventana.subtitulo": "Drawings, calculation reports and specifications. Everything is processed on this computer.",
    # Drop zone
    "zona.arrastrar": "Drop your PDFs or folders here",
    "zona.soltar": "Release to convert",
    "zona.clic": "or click to choose them · the .md will be ready for Claude",
    "zona.sin_arrastre": "Click to choose them (drag and drop unavailable: tkinterdnd2 is missing)",
    # Buttons and options
    "boton.elegir_pdfs": "Choose PDFs…",
    "boton.elegir_carpeta": "Choose folder…",
    "boton.abrir_md": "Open .md",
    "boton.abrir_carpeta": "Open folder",
    "boton.cancelar": "Cancel",
    "opcion.guardar": "Save the .md:",
    "opcion.junto": "next to each PDF",
    "opcion.otra_carpeta": "in another folder",
    "opcion.ocr": "Read scans and SHX drawings with OCR (slower)",
    "opcion.idioma_md": "Language of the .md:",
    "ocr.buscando": "Looking for Tesseract…",
    "ocr.listo": "Tesseract ready ({idiomas})",
    "ocr.no_instalado": "Tesseract not installed: scans will be left with a warning",
    # Results table
    "tabla.archivo": "File",
    "tabla.paginas": "Pages",
    "tabla.contenido": "Content",
    "tabla.tokens": "Tokens ≈",
    "tabla.estado": "Status",
    "fila.en_cola": "Queued",
    "fila.convirtiendo": "Converting…",
    "fila.pagina": "Page {hechas} of {total}",
    "fila.cancelado": "Cancelled",
    "fila.listo": "Done",
    # Status bar
    "estado.inicio": "Drop PDFs to get started.",
    "estado.pendientes_uno": "1 file to convert…",
    "estado.pendientes_varios": "{n} files to convert…",
    "estado.cancelando": "Cancelling: it will stop after the current file.",
    "estado.convirtiendo": "Converting {nombre}…",
    "estado.listo_indice": "Done. {indice} was created in “{carpeta}”.",
    "estado.listo": "Done. Double-click a file to open its .md.",
    # Dialogs
    "dialogo.elegir_pdfs": "Choose PDFs",
    "dialogo.todos_los_archivos": "All files",
    "dialogo.elegir_carpeta": "Choose a folder with PDFs",
    "dialogo.carpeta_salida": "Folder to save the .md files",
    "dialogo.problemas": "Some files can't be converted",
    # Page types
    "tipo.texto": "Text",
    "tipo.plano": "Drawing",
    "tipo.plano_sin_texto": "Drawing without text layer",
    "tipo.escaneado": "Scanned",
    "tipo.vacia": "Blank",
    # Conversion warnings
    "aviso.escaneada_sin_texto": "Scanned page (image) with no text layer. OCR required.",
    "aviso.plano_shx_sin_texto": (
        "Drawing whose texts were converted to lines (AutoCAD SHX fonts); "
        "there is no text to extract. OCR required."
    ),
    "aviso.ocr_vacio": "OCR found no readable text on this page.",
    "aviso.ocr_fallo": "OCR failed on this page: {detalle}",
    "aviso.ocr_verificar": "OCR text, verify figures: p. {paginas}",
    "aviso.sin_texto": "No text (OCR required): p. {paginas}",
    # Conversion errors
    "error.rango_invalido": "Invalid page range: “{rango}”. Correct example: 1-3,7",
    "error.rango_vacio": "The range “{rango}” includes no pages (the PDF has {total}).",
    "error.danado": "Could not open “{nombre}”: the file is damaged or is not a PDF.",
    "error.no_es_pdf": "“{nombre}” is not a PDF.",
    "error.contrasena": (
        "“{nombre}” is password-protected. Open it in your PDF viewer, "
        "save it without a password and try again."
    ),
    "error.sin_paginas": "“{nombre}” has no pages.",
    "error.inesperado": "Unexpected error: {detalle}",
    # Batch problems
    "problema.carpeta_sin_pdfs": "The folder “{carpeta}” contains no PDFs.",
    "problema.no_es_pdf": "“{ruta}” is not a PDF.",
    "problema.no_existe": "“{ruta}” does not exist.",
    # Command line: argparse sections (its own error messages stay in English)
    "argparse.uso": "usage: ",
    "argparse.posicionales": "positional arguments",
    "argparse.opciones": "options",
    "argparse.ayuda": "show this help and exit",
    "argparse.version": "show the version and exit",
    "argparse.idioma": "language of the messages: en (English) or es (Spanish); also with the {variable} variable",
    "argparse.idioma_md": "language of the generated .md: en (English) or es (Spanish); also with the {variable} variable",
    # planos2md command
    "cli.descripcion": (
        "Converts civil engineering PDFs (calculation reports, specifications and drawings) "
        "into compact Markdown for Claude."
    ),
    "cli.ejemplos": (
        "Examples:\n"
        "  planos2md report.pdf\n"
        "  planos2md C:\\Projects\\Bridge -o C:\\Projects\\Bridge_md\n"
        "  planos2md drawings.pdf --pages 1-3,7 --mode drawing"
    ),
    "cli.metavar_entradas": "PDF_OR_FOLDER",
    "cli.metavar_carpeta": "FOLDER",
    "cli.metavar_rango": "RANGE",
    "cli.metavar_idiomas": "LANGUAGES",
    "cli.valores_modo": "auto,document,drawing",
    "cli.modo_invalido": "invalid mode: “{valor}” (choose from {opciones})",
    "cli.ayuda_entradas": "PDF files or folders (subfolders included)",
    "cli.ayuda_salida": "folder to save the .md files in (default: next to each PDF)",
    "cli.ayuda_modo": (
        "auto: detects each page (recommended); document/drawing: forces how pages with text are treated"
    ),
    "cli.ayuda_paginas": 'only these pages, e.g. "1-3,7" (useful for large PDFs)',
    "cli.ayuda_ocr": 'languages to read scans and SHX drawings, joined with "+" (default {defecto})',
    "cli.ayuda_sin_ocr": "do not apply OCR (faster; those pages are left with a warning)",
    "cli.ayuda_dpi": "OCR resolution (default {defecto}); raise it if the texts are very small",
    "cli.ayuda_solo_nuevos": "do not convert again the PDFs whose .md already exists and is newer than the PDF",
    "cli.sin_pdfs": "No PDFs to convert.",
    "cli.sin_cambios": "Unchanged: {ruta}",
    "cli.paginas": "pages",
    "cli.tabla_titulo": "Conversion results",
    "cli.col_texto_pdf": "PDF text ≈",
    "cli.nota_tokens": (
        "Estimated tokens (≈4 characters per token). “PDF text” is the raw text in the PDF, not counting "
        "the page images Claude processes when it reads a PDF directly."
    ),
    "cli.indice": "Batch index:",
    # planos2md-recorte command
    "recorte.descripcion": "Crops an area of a PDF drawing as a PNG image, to see the geometry the Markdown leaves out.",
    "recorte.ejemplos": (
        "Examples:\n"
        '  planos2md-recorte drawings.pdf --page 9 --search "STAIR A"\n'
        "  planos2md-recorte drawings.pdf --page 9 --zone B2\n"
        "  planos2md-recorte drawings.pdf --page 9 --zone titleblock\n"
        "Zone grid: columns A-D from left to right, rows 1-3 from top to bottom."
    ),
    "recorte.ayuda_pagina": "page number (as in “## Page N” or “## Página N” in the .md)",
    "recorte.ayuda_zona": 'cell A1…D3, "titleblock" or fractions "x0,y0,x1,y1"',
    "recorte.metavar_texto": "TEXT",
    "recorte.metavar_zona": "ZONE",
    "recorte.metavar_margen": "FRACTION",
    "recorte.ayuda_buscar": "crops around each occurrence of the text (max. {maximo})",
    "recorte.ayuda_margen": "margin around the searched text, as a fraction of the sheet's short side (default {defecto})",
    "recorte.ayuda_max_px": "longest side of the image in pixels (default {defecto})",
    "recorte.ayuda_salida": "folder for the images (default: the temporary folder)",
    "recorte.pagina": "page {pagina}",
    "recorte.desc_zona": "zone {zona}",
    "recorte.desc_texto": "“{texto}”",
    "recorte.no_abre": "Could not open “{nombre}”.",
    "recorte.contrasena": "“{nombre}” is password-protected.",
    "recorte.sin_cajetin": "No title block was found on this page; try a zone such as D3.",
    "recorte.fracciones": "Fractions go from 0 to 1 and in order: x0,y0,x1,y1 (e.g. 0.5,0,1,0.5).",
    "recorte.zona_invalida": (
        "Invalid zone: “{zona}”. Use a cell from A1 to D3 (columns A-D from left to right, "
        "rows 1-3 from top to bottom), “titleblock” or fractions x0,y0,x1,y1."
    ),
    "recorte.zona_o_buscar": "Give either a zone (--zone) or a text to search for (--search), one of the two.",
    "recorte.pagina_no_existe": "Page {pagina} does not exist: “{nombre}” has {total}.",
    "recorte.falta_pagina": "To crop a zone, give the page (--page).",
    "recorte.no_encontrado_pagina": "“{texto}” was not found on page {pagina}.",
    "recorte.no_encontrado_pdf": "“{texto}” was not found in the PDF.",
    # OCR setup
    "ocr.falta_tesseract": (
        "Tesseract (OCR) was not found: scanned pages and SHX drawings will have no text. "
        "Install it with: winget install UB-Mannheim.TesseractOCR"
    ),
    "ocr.faltan_idiomas": (
        "OCR languages {idiomas} are missing in {carpeta}. "
        "Download the .traineddata file from github.com/tesseract-ocr/tessdata_fast and copy it there."
    ),
    # Generated .md (language chosen with --idioma-md or in the window, separate from the interface)
    "md.pagina": "Page {numero}",
    "md.formato_hoja": "Sheet size: {formato}",
    "md.pagina_blanco": "_(blank page)_",
    "md.aviso": "> **Warning:** {texto}",
    "md.comun_titulo": "Common to all sheets",
    "md.comun_nota": "_Data repeated on the sheets of this set; shown only once._",
    "md.cajetin": "Title block",
    "md.campo": "Field",
    "md.valor": "Value",
    "md.titulo": "Title",
    "md.otros_textos": "Other texts: {textos}",
    "md.titulos_vistas": "View titles",
    "md.notas": "Notes and texts",
    "md.tablas": "Tables",
    "md.etiquetas": "Labels ({distintas} distinct)",
    "md.cotas": "Dimensions and values ({total} total, {distintos} distinct)",
    "md.valores_mas": "+{n} more values",
    "md.yaml_fuente": "source",
    "md.yaml_paginas": "pages",
    "md.yaml_convertidas": "pages_converted",
    "md.yaml_tipos": "types",
    "md.yaml_planos": "drawings",
    "md.yaml_omitidos": "omitted_headers_and_footers",
    "md.yaml_advertencias": "warnings",
    "md.yaml_generado": "generated",
    "md.generado": "{fecha} with planos2md {version}",
    "md.yaml_tipo_texto": "text",
    "md.yaml_tipo_plano": "drawing",
    "md.yaml_tipo_plano_sin_texto": "drawing_without_text",
    "md.yaml_tipo_escaneado": "scanned",
    "md.yaml_tipo_vacia": "blank",
    "md.indice_titulo": "# Index of converted documents",
    "md.indice_cabecera": "| Document | Pages | Content | Drawings | Tokens ≈ | Warnings |",
    "md.indice_error": "Error: {detalle}",
}
