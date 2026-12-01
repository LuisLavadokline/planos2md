"""Decide qué tipo de página es cada hoja del PDF (texto, plano, escaneo...)."""

import pymupdf

from planos2md.modelo import MetricasPagina, TipoPagina

# Formatos de hoja habituales, en puntos (lado corto, lado largo).
_FORMATOS: dict[str, tuple[float, float]] = {
    "A4": (595, 842),
    "A3": (842, 1191),
    "A2": (1191, 1684),
    "A1": (1684, 2384),
    "A0": (2384, 3370),
    "Carta": (612, 792),
    "Oficio": (612, 1008),
    "ANSI B": (792, 1224),
    "ANSI C": (1224, 1584),
    "ANSI D": (1584, 2448),
    "ANSI E": (2448, 3168),
    "ARCH C": (1296, 1728),
    "ARCH D": (1728, 2592),
    "ARCH E1": (2160, 3024),
    "ARCH E": (2592, 3456),
}

# A partir de A3 / ANSI B se considera gran formato (hoja de plano).
LADO_LARGO_GRAN_FORMATO = 1150

MIN_CARACTERES_CON_TEXTO = 25


def formato_hoja(ancho: float, alto: float) -> str:
    corto, largo = sorted((ancho, alto))
    for nombre, (c, l) in _FORMATOS.items():
        if abs(corto - c) / c < 0.03 and abs(largo - l) / l < 0.03:
            return nombre
    mm = 25.4 / 72
    return f"{round(corto * mm)}×{round(largo * mm)} mm"


def medir_pagina(page: pymupdf.Page) -> MetricasPagina:
    rect = page.rect
    palabras = page.get_text("words")
    caracteres = sum(len(p[4]) for p in palabras)

    area = rect.width * rect.height or 1
    area_imagen = 0.0
    # Las cajas de imagen vienen en coordenadas de la página sin rotar.
    sin_rotar = rect * page.derotation_matrix
    for info in page.get_image_info():
        caja = pymupdf.Rect(info["bbox"]) & sin_rotar
        if not caja.is_empty:
            area_imagen += caja.width * caja.height

    return MetricasPagina(
        numero=page.number + 1,
        ancho=rect.width,
        alto=rect.height,
        caracteres=caracteres,
        palabras=len(palabras),
        trazos=len(page.get_cdrawings()),
        cobertura_imagen=min(area_imagen / area, 1.0),
        formato=formato_hoja(rect.width, rect.height),
    )


def clasificar(m: MetricasPagina) -> TipoPagina:
    if m.caracteres < MIN_CARACTERES_CON_TEXTO:
        if m.cobertura_imagen >= 0.4:
            return TipoPagina.ESCANEADO
        if m.trazos >= 200:
            return TipoPagina.PLANO_SIN_TEXTO
        if m.cobertura_imagen > 0:
            return TipoPagina.ESCANEADO
        return TipoPagina.VACIA

    gran_formato = max(m.ancho, m.alto) >= LADO_LARGO_GRAN_FORMATO
    if gran_formato and m.trazos >= 50:
        return TipoPagina.PLANO
    # Hoja chica pero dominada por dibujo (p. ej. un detalle en A4 apaisado).
    if m.trazos >= 300 and m.palabras * 2 < m.trazos:
        return TipoPagina.PLANO
    return TipoPagina.TEXTO
