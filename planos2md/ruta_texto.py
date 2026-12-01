"""Ruta A: páginas de documento (memorias, especificaciones, informes) con MarkItDown."""

import io

import pymupdf
from markitdown import MarkItDown, StreamInfo

_markitdown = MarkItDown(enable_plugins=False)
_INFO_PDF = StreamInfo(extension=".pdf", mimetype="application/pdf")


def convertir_pagina(doc: pymupdf.Document, indice: int) -> str:
    """Convierte una sola página con MarkItDown.

    MarkItDown procesa el PDF entero de una vez y no marca dónde empieza cada
    página; al pasarle las páginas de a una conservamos esa referencia y
    podemos mandar los planos por otra ruta.
    """
    hoja = pymupdf.open()
    try:
        hoja.insert_pdf(doc, from_page=indice, to_page=indice)
        datos = hoja.tobytes()
    finally:
        hoja.close()
    resultado = _markitdown.convert_stream(io.BytesIO(datos), stream_info=_INFO_PDF)
    return resultado.markdown.strip()
