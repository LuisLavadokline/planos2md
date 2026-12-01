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
    "opcion.idioma_md": "Idioma del .md:",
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
    # Línea de comandos: secciones de argparse (sus propios mensajes de error siguen en inglés)
    "argparse.uso": "uso: ",
    "argparse.posicionales": "argumentos",
    "argparse.opciones": "opciones",
    "argparse.ayuda": "muestra esta ayuda y termina",
    "argparse.version": "muestra la versión y termina",
    "argparse.idioma": "idioma de los mensajes: en (inglés) o es (español); también con la variable {variable}",
    "argparse.idioma_md": "idioma del .md generado: en (inglés) o es (español); también con la variable {variable}",
    # Comando planos2md
    "cli.descripcion": (
        "Convierte PDFs de ingeniería civil (memorias, especificaciones y planos) a Markdown compacto para Claude."
    ),
    "cli.ejemplos": (
        "Ejemplos:\n"
        "  planos2md memoria.pdf\n"
        "  planos2md C:\\Proyectos\\Puente -o C:\\Proyectos\\Puente_md\n"
        "  planos2md planos.pdf --paginas 1-3,7 --modo plano"
    ),
    "cli.metavar_entradas": "PDF_O_CARPETA",
    "cli.metavar_carpeta": "CARPETA",
    "cli.metavar_rango": "RANGO",
    "cli.metavar_idiomas": "IDIOMAS",
    "cli.valores_modo": "auto,documento,plano",
    "cli.modo_invalido": "modo no válido: «{valor}» (elige entre {opciones})",
    "cli.ayuda_entradas": "archivos PDF o carpetas (se recorren subcarpetas)",
    "cli.ayuda_salida": "carpeta donde guardar los .md (por defecto, junto a cada PDF)",
    "cli.ayuda_modo": (
        "auto: detecta cada página (recomendado); documento/plano: fuerza el tratamiento de las páginas con texto"
    ),
    "cli.ayuda_paginas": 'solo estas páginas, p. ej. "1-3,7" (útil para PDFs grandes)',
    "cli.ayuda_ocr": 'idiomas para leer escaneos y planos SHX, unidos con "+" (por defecto {defecto})',
    "cli.ayuda_sin_ocr": "no aplicar OCR (más rápido; esas páginas quedan con un aviso)",
    "cli.ayuda_dpi": "resolución del OCR (por defecto {defecto}); súbela si hay textos muy chicos",
    "cli.ayuda_solo_nuevos": "no volver a convertir los PDFs cuyo .md ya existe y es más reciente que el PDF",
    "cli.sin_pdfs": "No hay PDFs para convertir.",
    "cli.sin_cambios": "Sin cambios: {ruta}",
    "cli.paginas": "páginas",
    "cli.tabla_titulo": "Resultado de la conversión",
    "cli.col_texto_pdf": "Texto PDF ≈",
    "cli.nota_tokens": (
        "Tokens estimados (≈4 caracteres por token). «Texto PDF» es el texto bruto que trae el PDF, sin contar "
        "las imágenes de página que Claude procesa al leer un PDF directamente."
    ),
    "cli.indice": "Índice del lote:",
    # Comando planos2md-recorte
    "recorte.descripcion": "Recorta una zona de un plano PDF como imagen PNG, para ver la geometría que el Markdown no trae.",
    "recorte.ejemplos": (
        "Ejemplos:\n"
        '  planos2md-recorte planos.pdf --pagina 9 --buscar "STAIR A"\n'
        "  planos2md-recorte planos.pdf --pagina 9 --zona B2\n"
        "  planos2md-recorte planos.pdf --pagina 9 --zona cajetin\n"
        "Cuadrícula de zonas: columnas A-D de izquierda a derecha, filas 1-3 de arriba abajo."
    ),
    "recorte.ayuda_pagina": "número de página (como en «## Página N» o «## Page N» del .md)",
    "recorte.ayuda_zona": 'celda A1…D3, "cajetin" o fracciones "x0,y0,x1,y1"',
    "recorte.metavar_texto": "TEXTO",
    "recorte.metavar_zona": "ZONA",
    "recorte.metavar_margen": "FRACCION",
    "recorte.ayuda_buscar": "recorta alrededor de cada aparición del texto (máx. {maximo})",
    "recorte.ayuda_margen": "margen alrededor del texto buscado, en fracción del lado corto de la hoja (por defecto {defecto})",
    "recorte.ayuda_max_px": "lado mayor de la imagen en píxeles (por defecto {defecto})",
    "recorte.ayuda_salida": "carpeta para las imágenes (por defecto, la carpeta temporal)",
    "recorte.pagina": "página {pagina}",
    "recorte.desc_zona": "zona {zona}",
    "recorte.desc_texto": "«{texto}»",
    "recorte.no_abre": "No se pudo abrir «{nombre}».",
    "recorte.contrasena": "«{nombre}» está protegido con contraseña.",
    "recorte.sin_cajetin": "No se encontró el cajetín en esta página; prueba con una zona como D3.",
    "recorte.fracciones": "Las fracciones van de 0 a 1 y en orden: x0,y0,x1,y1 (p. ej. 0.5,0,1,0.5).",
    "recorte.zona_invalida": (
        "Zona no válida: «{zona}». Usa una celda de A1 a D3 (columnas A-D de izquierda a derecha, "
        "filas 1-3 de arriba abajo), «cajetin» o fracciones x0,y0,x1,y1."
    ),
    "recorte.zona_o_buscar": "Indica una zona (--zona) o un texto a buscar (--buscar), uno de los dos.",
    "recorte.pagina_no_existe": "La página {pagina} no existe: «{nombre}» tiene {total}.",
    "recorte.falta_pagina": "Para recortar una zona indica la página (--pagina).",
    "recorte.no_encontrado_pagina": "No se encontró «{texto}» en la página {pagina}.",
    "recorte.no_encontrado_pdf": "No se encontró «{texto}» en el PDF.",
    # Preparación del OCR
    "ocr.falta_tesseract": (
        "No se encontró Tesseract (OCR): las páginas escaneadas y los planos SHX quedarán sin texto. "
        "Instálalo con: winget install UB-Mannheim.TesseractOCR"
    ),
    "ocr.faltan_idiomas": (
        "Faltan los idiomas de OCR {idiomas} en {carpeta}. "
        "Descarga el archivo .traineddata de github.com/tesseract-ocr/tessdata_fast y cópialo ahí."
    ),
    # .md generado (idioma elegido con --idioma-md o en la ventana, aparte del de la interfaz)
    "md.pagina": "Página {numero}",
    "md.formato_hoja": "Formato de hoja: {formato}",
    "md.pagina_blanco": "_(página en blanco)_",
    "md.aviso": "> **Aviso:** {texto}",
    "md.comun_titulo": "Común a todas las láminas",
    "md.comun_nota": "_Datos que se repiten en las láminas de este juego; se muestran una sola vez._",
    "md.cajetin": "Cajetín",
    "md.campo": "Campo",
    "md.valor": "Valor",
    "md.titulo": "Título",
    "md.otros_textos": "Otros textos: {textos}",
    "md.titulos_vistas": "Títulos de vistas",
    "md.notas": "Notas y textos",
    "md.tablas": "Tablas",
    "md.etiquetas": "Etiquetas ({distintas} distintas)",
    "md.cotas": "Cotas y valores ({total} en total, {distintos} distintos)",
    "md.valores_mas": "+{n} valores más",
    "md.yaml_fuente": "fuente",
    "md.yaml_paginas": "paginas",
    "md.yaml_convertidas": "paginas_convertidas",
    "md.yaml_tipos": "tipos",
    "md.yaml_planos": "planos",
    "md.yaml_omitidos": "encabezados_y_pies_omitidos",
    "md.yaml_advertencias": "advertencias",
    "md.yaml_generado": "generado",
    "md.generado": "{fecha} con planos2md {version}",
    "md.yaml_tipo_texto": "texto",
    "md.yaml_tipo_plano": "plano",
    "md.yaml_tipo_plano_sin_texto": "plano_sin_texto",
    "md.yaml_tipo_escaneado": "escaneado",
    "md.yaml_tipo_vacia": "vacia",
    "md.indice_titulo": "# Índice de documentos convertidos",
    "md.indice_cabecera": "| Documento | Páginas | Contenido | Planos | Tokens ≈ | Avisos |",
    "md.indice_error": "Error: {detalle}",
}
