"""Orquesta la conversión de un PDF: clasifica cada página, la manda por su ruta y arma el Markdown final."""

import json
from datetime import date
from pathlib import Path
from typing import Callable, Literal

import pymupdf

from planos2md import __version__, clasificador, ocr, optimizador, ruta_plano, ruta_texto
from planos2md.modelo import ErrorConversion, MetricasPagina, ResultadoDocumento, ResultadoPagina, TipoPagina
from planos2md.ocr import ConfigOCR

Modo = Literal["auto", "documento", "plano"]

_AVISO_SIN_TEXTO = {
    TipoPagina.ESCANEADO: "Página escaneada (imagen) sin capa de texto. Requiere OCR.",
    TipoPagina.PLANO_SIN_TEXTO: (
        "Plano con textos convertidos en líneas (fuentes SHX de AutoCAD); "
        "no hay texto que extraer. Requiere OCR."
    ),
    TipoPagina.VACIA: None,
}
_AVISO_OCR_VACIO = "El OCR no encontró texto legible en esta página."


def parsear_paginas(rango: str, total: int) -> list[int]:
    """Convierte "1-3,7" en índices 0-based válidos para un PDF de `total` páginas."""
    indices: set[int] = set()
    for parte in rango.replace(" ", "").split(","):
        if not parte:
            continue
        try:
            if "-" in parte:
                inicio, fin = parte.split("-", 1)
                desde, hasta = int(inicio or 1), int(fin or total)
            else:
                desde = hasta = int(parte)
        except ValueError:
            raise ErrorConversion(f"Rango de páginas no válido: «{rango}». Ejemplo correcto: 1-3,7") from None
        indices.update(range(max(desde, 1) - 1, min(hasta, total)))
    if not indices:
        raise ErrorConversion(f"El rango «{rango}» no incluye ninguna página (el PDF tiene {total}).")
    return sorted(indices)


def _abrir(ruta: Path) -> pymupdf.Document:
    try:
        doc = pymupdf.open(ruta)
    except Exception as exc:
        raise ErrorConversion(f"No se pudo abrir «{ruta.name}»: el archivo está dañado o no es un PDF.") from exc
    if not doc.is_pdf:
        doc.close()
        raise ErrorConversion(f"«{ruta.name}» no es un PDF.")
    if doc.needs_pass:
        doc.close()
        raise ErrorConversion(
            f"«{ruta.name}» está protegido con contraseña. Ábrelo en tu visor de PDF, "
            "guárdalo sin contraseña y vuelve a intentarlo."
        )
    if doc.page_count == 0:
        doc.close()
        raise ErrorConversion(f"«{ruta.name}» no tiene páginas.")
    return doc


def _tipo_forzado(tipo: TipoPagina, modo: Modo) -> TipoPagina:
    # Si el usuario fuerza un modo, solo cambia la ruta de las páginas con texto.
    if tipo in (TipoPagina.TEXTO, TipoPagina.PLANO):
        if modo == "documento":
            return TipoPagina.TEXTO
        if modo == "plano":
            return TipoPagina.PLANO
    return tipo


def convertir_pdf(
    ruta: Path,
    modo: Modo = "auto",
    paginas: str | None = None,
    al_avanzar: Callable[[int, int], None] | None = None,
    config_ocr: ConfigOCR | None = None,
) -> ResultadoDocumento:
    """Convierte un PDF. Sin `config_ocr`, las páginas sin texto quedan con un aviso."""
    doc = _abrir(ruta)
    try:
        indices = parsear_paginas(paginas, doc.page_count) if paginas else list(range(doc.page_count))
        resultados: list[ResultadoPagina] = []
        caracteres_brutos = 0
        for n, indice in enumerate(indices, start=1):
            page = doc[indice]
            metricas = clasificador.medir_pagina(page)
            caracteres_brutos += len(page.get_text())
            tipo = _tipo_forzado(clasificador.clasificar(metricas), modo)
            resultados.append(_convertir_pagina(doc, page, indice, tipo, metricas, config_ocr))
            if al_avanzar:
                al_avanzar(n, len(indices))
        total = doc.page_count
    finally:
        doc.close()

    quitadas = _quitar_repetidos_en_texto(resultados)
    comunes = _extraer_comunes_de_planos(resultados)
    advertencias = _advertencias_documento(resultados)
    markdown = _ensamblar(ruta, total, resultados, quitadas, comunes, advertencias)
    return ResultadoDocumento(
        fuente=ruta,
        total_paginas=total,
        paginas=resultados,
        markdown=markdown,
        caracteres_brutos=caracteres_brutos,
        advertencias=advertencias,
    )


def _convertir_pagina(
    doc: pymupdf.Document,
    page: pymupdf.Page,
    indice: int,
    tipo: TipoPagina,
    metricas: MetricasPagina,
    config_ocr: ConfigOCR | None,
) -> ResultadoPagina:
    numero = indice + 1
    if tipo == TipoPagina.TEXTO:
        # La limpieza se hace después, al quitar encabezados y pies repetidos.
        return ResultadoPagina(numero, tipo, ruta_texto.convertir_pagina(doc, indice))
    if tipo == TipoPagina.PLANO:
        return _pagina_plano(numero, tipo, page, metricas)
    aviso = _AVISO_SIN_TEXTO[tipo]
    if aviso is None:
        return ResultadoPagina(numero, tipo, "_(página en blanco)_")
    if config_ocr is not None:
        return _pagina_con_ocr(numero, tipo, page, metricas, config_ocr)
    return ResultadoPagina(numero, tipo, f"> **Aviso:** {aviso}", advertencias=[aviso])


def _pagina_plano(
    numero: int,
    tipo: TipoPagina,
    page: pymupdf.Page,
    metricas: MetricasPagina,
    textpage: pymupdf.TextPage | None = None,
) -> ResultadoPagina:
    plano = ruta_plano.convertir_pagina(page, textpage)
    cuerpo = f"Formato de hoja: {metricas.formato}"
    if plano.markdown:
        cuerpo += f"\n\n{plano.markdown}"
    return ResultadoPagina(numero, tipo, cuerpo, titulo=plano.titulo, ocr=textpage is not None)


def _pagina_con_ocr(
    numero: int, tipo: TipoPagina, page: pymupdf.Page, metricas: MetricasPagina, config_ocr: ConfigOCR
) -> ResultadoPagina:
    # Un plano SHX o un escaneo en gran formato se leen como plano; el resto, como documento.
    gran_formato = max(metricas.ancho, metricas.alto) >= clasificador.LADO_LARGO_GRAN_FORMATO
    es_plano = tipo == TipoPagina.PLANO_SIN_TEXTO or gran_formato
    try:
        textpage = ocr.reconocer(page, config_ocr, es_plano)
    except Exception as exc:  # p. ej. memoria insuficiente en hojas enormes
        aviso = f"Falló el OCR de esta página: {exc}"
        return ResultadoPagina(numero, tipo, f"> **Aviso:** {aviso}", advertencias=[aviso])
    texto = page.get_text(textpage=textpage)
    if len(texto.strip()) < clasificador.MIN_CARACTERES_CON_TEXTO:
        return ResultadoPagina(numero, tipo, f"> **Aviso:** {_AVISO_OCR_VACIO}", advertencias=[_AVISO_OCR_VACIO])
    if es_plano:
        return _pagina_plano(numero, tipo, page, metricas, textpage)
    return ResultadoPagina(numero, tipo, optimizador.limpiar(texto), ocr=True)


def _quitar_repetidos_en_texto(resultados: list[ResultadoPagina]) -> list[str]:
    de_texto = [r for r in resultados if r.tipo == TipoPagina.TEXTO]
    limpias, quitadas = optimizador.quitar_repetidos([r.markdown for r in de_texto])
    for resultado, limpio in zip(de_texto, limpias):
        resultado.markdown = optimizador.limpiar(limpio)
    return quitadas


def _extraer_comunes_de_planos(resultados: list[ResultadoPagina]) -> str:
    planos = [r for r in resultados if r.tipo in (TipoPagina.PLANO, TipoPagina.PLANO_SIN_TEXTO) and not r.advertencias]
    limpias, comunes = optimizador.extraer_comunes([r.markdown for r in planos])
    for resultado, limpio in zip(planos, limpias):
        resultado.markdown = limpio
    return comunes


def _advertencias_documento(resultados: list[ResultadoPagina]) -> list[str]:
    advertencias = []
    con_ocr = [r.numero for r in resultados if r.ocr]
    if con_ocr:
        advertencias.append(f"Texto por OCR, verificar cifras: p. {_rangos(con_ocr)}")
    sin_texto = [
        r.numero
        for r in resultados
        if r.tipo in (TipoPagina.ESCANEADO, TipoPagina.PLANO_SIN_TEXTO) and not r.ocr
    ]
    if sin_texto:
        advertencias.append(f"Sin texto (requiere OCR): p. {_rangos(sin_texto)}")
    return advertencias


def _rangos(numeros: list[int]) -> str:
    """[1,2,3,7] -> "1-3, 7"."""
    partes: list[str] = []
    inicio = previo = numeros[0]
    for n in numeros[1:] + [None]:
        if n is not None and n == previo + 1:
            previo = n
            continue
        partes.append(str(inicio) if inicio == previo else f"{inicio}-{previo}")
        if n is not None:
            inicio = previo = n
    return ", ".join(partes)


def _yaml(valor: object) -> str:
    # JSON es YAML válido y nos ahorra escapar a mano.
    return json.dumps(valor, ensure_ascii=False)


def _ensamblar(
    ruta: Path,
    total: int,
    resultados: list[ResultadoPagina],
    quitadas: list[str],
    comunes: str,
    advertencias: list[str],
) -> str:
    conteo: dict[str, int] = {}
    for r in resultados:
        conteo[r.tipo.value] = conteo.get(r.tipo.value, 0) + 1
    planos = [f"p.{r.numero}: {r.titulo}" for r in resultados if r.titulo]

    cabecera = ["---", f"fuente: {_yaml(ruta.name)}", f"paginas: {total}"]
    if len(resultados) != total:
        cabecera.append(f"paginas_convertidas: {_yaml(_rangos([r.numero for r in resultados]))}")
    cabecera.append("tipos: {" + ", ".join(f"{k}: {v}" for k, v in conteo.items()) + "}")
    if planos:
        cabecera.append("planos:")
        cabecera += [f"  - {_yaml(p)}" for p in planos]
    if quitadas:
        cabecera.append("encabezados_y_pies_omitidos:")
        cabecera += [f"  - {_yaml(q)}" for q in quitadas]
    if advertencias:
        cabecera.append("advertencias:")
        cabecera += [f"  - {_yaml(a)}" for a in advertencias]
    cabecera += [f"generado: {date.today().isoformat()} con planos2md {__version__}", "---"]

    cuerpo = []
    if comunes:
        cuerpo.append(
            "## Común a todas las láminas\n\n"
            "_Datos que se repiten en las láminas de este juego; se muestran una sola vez._\n\n" + comunes
        )
    for r in resultados:
        titulo = f"## Página {r.numero}"
        if r.tipo != TipoPagina.TEXTO:
            titulo += f" · {r.tipo.etiqueta}"
        if r.ocr:
            titulo += " (OCR)"
        if r.titulo:
            titulo += f" · {r.titulo}"
        cuerpo.append(f"{titulo}\n\n{r.markdown}" if r.markdown else titulo)

    return "\n".join(cabecera) + "\n\n" + "\n\n".join(cuerpo) + "\n"
