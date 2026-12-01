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
    # OCR setup
    "ocr.falta_tesseract": (
        "Tesseract (OCR) was not found: scanned pages and SHX drawings will have no text. "
        "Install it with: winget install UB-Mannheim.TesseractOCR"
    ),
    "ocr.faltan_idiomas": (
        "OCR languages {idiomas} are missing in {carpeta}. "
        "Download the .traineddata file from github.com/tesseract-ocr/tessdata_fast and copy it there."
    ),
}
