"""Textos en español. Cada clave debe existir también en `en.py`."""

TEXTOS = {
    # Ventana
    "ventana.titulo_barra": "planos2md — PDF a Markdown",
    "ventana.titulo": "Convertir PDFs a Markdown para Claude",
    "ventana.subtitulo": "Planos, memorias de cálculo y especificaciones. Todo se procesa en esta computadora.",
    # Zona para soltar
    "zona.arrastrar": "Arrastra aquí tus PDFs o carpetas",
    "zona.soltar": "Suelta aquí para convertir",
    "zona.clic": "o haz clic para elegirlos · el .md queda listo para Claude",
    "zona.sin_arrastre": "Haz clic para elegirlos (arrastrar no está disponible: falta tkinterdnd2)",
    # Botones y opciones
    "boton.elegir_pdfs": "Elegir PDFs…",
    "boton.elegir_carpeta": "Elegir carpeta…",
    "boton.abrir_md": "Abrir .md",
    "boton.abrir_carpeta": "Abrir carpeta",
    "boton.cancelar": "Cancelar",
    "opcion.guardar": "Guardar el .md:",
    "opcion.junto": "junto a cada PDF",
    "opcion.otra_carpeta": "en otra carpeta",
    "opcion.ocr": "Leer escaneos y planos SHX con OCR (más lento)",
    "ocr.buscando": "Buscando Tesseract…",
    "ocr.listo": "Tesseract listo ({idiomas})",
    "ocr.no_instalado": "Tesseract no instalado: los escaneos quedarán con un aviso",
    # Tabla de resultados
    "tabla.archivo": "Archivo",
    "tabla.paginas": "Páginas",
    "tabla.contenido": "Contenido",
    "tabla.tokens": "Tokens ≈",
    "tabla.estado": "Estado",
    "fila.en_cola": "En cola",
    "fila.convirtiendo": "Convirtiendo…",
    "fila.pagina": "Página {hechas} de {total}",
    "fila.cancelado": "Cancelado",
    "fila.listo": "Listo",
    # Barra de estado
    "estado.inicio": "Arrastra PDFs para empezar.",
    "estado.pendientes_uno": "1 archivo por convertir…",
    "estado.pendientes_varios": "{n} archivos por convertir…",
    "estado.cancelando": "Cancelando: se detendrá al terminar el archivo actual.",
    "estado.convirtiendo": "Convirtiendo {nombre}…",
    "estado.listo_indice": "Listo. Se creó {indice} en «{carpeta}».",
    "estado.listo": "Listo. Doble clic en un archivo para abrir su .md.",
    # Cuadros de diálogo
    "dialogo.elegir_pdfs": "Elegir PDFs",
    "dialogo.todos_los_archivos": "Todos los archivos",
    "dialogo.elegir_carpeta": "Elegir carpeta con PDFs",
    "dialogo.carpeta_salida": "Carpeta donde guardar los .md",
    "dialogo.problemas": "Algunos archivos no se pueden convertir",
    # Tipos de página
    "tipo.texto": "Texto",
    "tipo.plano": "Plano",
    "tipo.plano_sin_texto": "Plano sin capa de texto",
    "tipo.escaneado": "Escaneada",
    "tipo.vacia": "Vacía",
    # Avisos de la conversión
    "aviso.escaneada_sin_texto": "Página escaneada (imagen) sin capa de texto. Requiere OCR.",
    "aviso.plano_shx_sin_texto": (
        "Plano con textos convertidos en líneas (fuentes SHX de AutoCAD); "
        "no hay texto que extraer. Requiere OCR."
    ),
    "aviso.ocr_vacio": "El OCR no encontró texto legible en esta página.",
    "aviso.ocr_fallo": "Falló el OCR de esta página: {detalle}",
    "aviso.ocr_verificar": "Texto por OCR, verificar cifras: p. {paginas}",
    "aviso.sin_texto": "Sin texto (requiere OCR): p. {paginas}",
    # Errores de la conversión
    "error.rango_invalido": "Rango de páginas no válido: «{rango}». Ejemplo correcto: 1-3,7",
    "error.rango_vacio": "El rango «{rango}» no incluye ninguna página (el PDF tiene {total}).",
    "error.danado": "No se pudo abrir «{nombre}»: el archivo está dañado o no es un PDF.",
    "error.no_es_pdf": "«{nombre}» no es un PDF.",
    "error.contrasena": (
        "«{nombre}» está protegido con contraseña. Ábrelo en tu visor de PDF, "
        "guárdalo sin contraseña y vuelve a intentarlo."
    ),
    "error.sin_paginas": "«{nombre}» no tiene páginas.",
    "error.inesperado": "Error inesperado: {detalle}",
    # Problemas del lote
    "problema.carpeta_sin_pdfs": "La carpeta «{carpeta}» no contiene PDFs.",
    "problema.no_es_pdf": "«{ruta}» no es un PDF.",
    "problema.no_existe": "No existe «{ruta}».",
    # Preparación del OCR
    "ocr.falta_tesseract": (
        "No se encontró Tesseract (OCR): las páginas escaneadas y los planos SHX quedarán sin texto. "
        "Instálalo con: winget install UB-Mannheim.TesseractOCR"
    ),
    "ocr.faltan_idiomas": (
        "Faltan los idiomas de OCR {idiomas} en {carpeta}. "
        "Descarga el archivo .traineddata de github.com/tesseract-ocr/tessdata_fast y cópialo ahí."
    ),
}
