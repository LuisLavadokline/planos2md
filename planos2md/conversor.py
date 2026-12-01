"""Orquesta la conversión de un PDF: clasifica cada página, la manda por su ruta y arma el Markdown final."""

import json
from datetime import date
from pathlib import Path
from typing import Callable, Literal

import pymupdf

from planos2md import __version__, clasificador, ocr, optimizador, ruta_plano, ruta_texto
from planos2md import i18n
from planos2md.i18n import Mensaje, traducir
from planos2md.modelo import ErrorConversion, MetricasPagina, ResultadoDocumento, ResultadoPagina, TipoPagina
from planos2md.ocr import ConfigOCR

Modo = Literal["auto", "documento", "plano"]

_AVISO_SIN_TEXTO = {
    TipoPagina.ESCANEADO: "aviso.escaneada_sin_texto",
    TipoPagina.PLANO_SIN_TEXTO: "aviso.plano_shx_sin_texto",
    TipoPagina.VACIA: None,
}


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
            raise ErrorConversion(Mensaje("error.rango_invalido", rango=rango)) from None
        indices.update(range(max(desde, 1) - 1, min(hasta, total)))
    if not indices:
        raise ErrorConversion(Mensaje("error.rango_vacio", rango=rango, total=total))
    return sorted(indices)


def _abrir(ruta: Path) -> pymupdf.Document:
    try:
        doc = pymupdf.open(ruta)
    except Exception as exc:
        raise ErrorConversion(Mensaje("error.danado", nombre=ruta.name)) from exc
    if not doc.is_pdf:
        doc.close()
        raise ErrorConversion(Mensaje("error.no_es_pdf", nombre=ruta.name))
    if doc.needs_pass:
        doc.close()
        raise ErrorConversion(Mensaje("error.contrasena", nombre=ruta.name))
    if doc.page_count == 0:
        doc.close()
        raise ErrorConversion(Mensaje("error.sin_paginas", nombre=ruta.name))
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
    idioma: str | None = None,
) -> ResultadoDocumento:
    """Convierte un PDF. Sin `config_ocr`, las páginas sin texto quedan con un aviso.

    `idioma` es el del texto que se escribe en el .md (encabezados, cabecera YAML, avisos);
    por defecto, `i18n.idioma_md()`. No depende del idioma de la interfaz.
    """
    idioma = idioma or i18n.idioma_md()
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
            resultados.append(_convertir_pagina(doc, page, indice, tipo, metricas, config_ocr, idioma))
            if al_avanzar:
                al_avanzar(n, len(indices))
        total = doc.page_count
    finally:
        doc.close()

    quitadas = _quitar_repetidos_en_texto(resultados)
    comunes = _extraer_comunes_de_planos(resultados, idioma)
    advertencias = _advertencias_documento(resultados)
    markdown = _ensamblar(ruta, total, resultados, quitadas, comunes, advertencias, idioma)
    return ResultadoDocumento(
        fuente=ruta,
        total_paginas=total,
        paginas=resultados,
        markdown=markdown,
        caracteres_brutos=caracteres_brutos,
        advertencias=advertencias,
        idioma=idioma,
    )


def _convertir_pagina(
    doc: pymupdf.Document,
    page: pymupdf.Page,
    indice: int,
    tipo: TipoPagina,
    metricas: MetricasPagina,
    config_ocr: ConfigOCR | None,
    idioma: str,
) -> ResultadoPagina:
    numero = indice + 1
    if tipo == TipoPagina.TEXTO:
        # La limpieza se hace después, al quitar encabezados y pies repetidos.
        return ResultadoPagina(numero, tipo, ruta_texto.convertir_pagina(doc, indice))
    if tipo == TipoPagina.PLANO:
        return _pagina_plano(numero, tipo, page, metricas, idioma)
    clave = _AVISO_SIN_TEXTO[tipo]
    if clave is None:
        return ResultadoPagina(numero, tipo, traducir("md.pagina_blanco", idioma))
    if config_ocr is not None:
        return _pagina_con_ocr(numero, tipo, page, metricas, config_ocr, idioma)
    return _pagina_con_aviso(numero, tipo, Mensaje(clave), idioma)


def _pagina_con_aviso(numero: int, tipo: TipoPagina, aviso: Mensaje, idioma: str) -> ResultadoPagina:
    texto = traducir("md.aviso", idioma, {"texto": aviso.texto(idioma)})
    return ResultadoPagina(numero, tipo, texto, advertencias=[aviso])


def _pagina_plano(
    numero: int,
    tipo: TipoPagina,
    page: pymupdf.Page,
    metricas: MetricasPagina,
    idioma: str,
    textpage: pymupdf.TextPage | None = None,
) -> ResultadoPagina:
    plano = ruta_plano.convertir_pagina(page, textpage, idioma)
    cuerpo = traducir("md.formato_hoja", idioma, {"formato": metricas.formato})
    if plano.markdown:
        cuerpo += f"\n\n{plano.markdown}"
    return ResultadoPagina(numero, tipo, cuerpo, titulo=plano.titulo, ocr=textpage is not None)


def _pagina_con_ocr(
    numero: int,
    tipo: TipoPagina,
    page: pymupdf.Page,
    metricas: MetricasPagina,
    config_ocr: ConfigOCR,
    idioma: str,
) -> ResultadoPagina:
    # Un plano SHX o un escaneo en gran formato se leen como plano; el resto, como documento.
    gran_formato = max(metricas.ancho, metricas.alto) >= clasificador.LADO_LARGO_GRAN_FORMATO
    es_plano = tipo == TipoPagina.PLANO_SIN_TEXTO or gran_formato
    try:
        textpage = ocr.reconocer(page, config_ocr, es_plano)
    except Exception as exc:  # p. ej. memoria insuficiente en hojas enormes
        return _pagina_con_aviso(numero, tipo, Mensaje("aviso.ocr_fallo", detalle=str(exc)), idioma)
    texto = page.get_text(textpage=textpage)
    if len(texto.strip()) < clasificador.MIN_CARACTERES_CON_TEXTO:
        return _pagina_con_aviso(numero, tipo, Mensaje("aviso.ocr_vacio"), idioma)
    if es_plano:
        return _pagina_plano(numero, tipo, page, metricas, idioma, textpage)
    return ResultadoPagina(numero, tipo, optimizador.limpiar(texto), ocr=True)


def _quitar_repetidos_en_texto(resultados: list[ResultadoPagina]) -> list[str]:
    de_texto = [r for r in resultados if r.tipo == TipoPagina.TEXTO]
    limpias, quitadas = optimizador.quitar_repetidos([r.markdown for r in de_texto])
    for resultado, limpio in zip(de_texto, limpias):
        resultado.markdown = optimizador.limpiar(limpio)
    return quitadas


def _extraer_comunes_de_planos(resultados: list[ResultadoPagina], idioma: str) -> str:
    planos = [r for r in resultados if r.tipo in (TipoPagina.PLANO, TipoPagina.PLANO_SIN_TEXTO) and not r.advertencias]
    limpias, comunes = optimizador.extraer_comunes([r.markdown for r in planos], ruta_plano.cabecera_campos(idioma))
    for resultado, limpio in zip(planos, limpias):
        resultado.markdown = limpio
    return comunes


def _advertencias_documento(resultados: list[ResultadoPagina]) -> list[Mensaje]:
    advertencias = []
    con_ocr = [r.numero for r in resultados if r.ocr]
    if con_ocr:
        advertencias.append(Mensaje("aviso.ocr_verificar", paginas=_rangos(con_ocr)))
    sin_texto = [
        r.numero
        for r in resultados
        if r.tipo in (TipoPagina.ESCANEADO, TipoPagina.PLANO_SIN_TEXTO) and not r.ocr
    ]
    if sin_texto:
        advertencias.append(Mensaje("aviso.sin_texto", paginas=_rangos(sin_texto)))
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
    advertencias: list[Mensaje],
    idioma: str,
) -> str:
    def tr(clave: str, **datos) -> str:
        return traducir(clave, idioma, datos)

    conteo: dict[str, int] = {}
    for r in resultados:
        clave = tr(f"md.yaml_tipo_{r.tipo.value}")
        conteo[clave] = conteo.get(clave, 0) + 1
    planos = [f"p.{r.numero}: {r.titulo}" for r in resultados if r.titulo]

    cabecera = ["---", f"{tr('md.yaml_fuente')}: {_yaml(ruta.name)}", f"{tr('md.yaml_paginas')}: {total}"]
    if len(resultados) != total:
        cabecera.append(f"{tr('md.yaml_convertidas')}: {_yaml(_rangos([r.numero for r in resultados]))}")
    cabecera.append(f"{tr('md.yaml_tipos')}: {{" + ", ".join(f"{k}: {v}" for k, v in conteo.items()) + "}")
    if planos:
        cabecera.append(f"{tr('md.yaml_planos')}:")
        cabecera += [f"  - {_yaml(p)}" for p in planos]
    if quitadas:
        cabecera.append(f"{tr('md.yaml_omitidos')}:")
        cabecera += [f"  - {_yaml(q)}" for q in quitadas]
    if advertencias:
        cabecera.append(f"{tr('md.yaml_advertencias')}:")
        cabecera += [f"  - {_yaml(a.texto(idioma))}" for a in advertencias]
    generado = tr("md.generado", fecha=date.today().isoformat(), version=__version__)
    cabecera += [f"{tr('md.yaml_generado')}: {generado}", "---"]

    cuerpo = []
    if comunes:
        cuerpo.append(f"## {tr('md.comun_titulo')}\n\n{tr('md.comun_nota')}\n\n{comunes}")
    for r in resultados:
        titulo = f"## {tr('md.pagina', numero=r.numero)}"
        if r.tipo != TipoPagina.TEXTO:
            titulo += f" · {r.tipo.etiqueta_en(idioma)}"
        if r.ocr:
            titulo += " (OCR)"
        if r.titulo:
            titulo += f" · {r.titulo}"
        cuerpo.append(f"{titulo}\n\n{r.markdown}" if r.markdown else titulo)

    return "\n".join(cabecera) + "\n\n" + "\n\n".join(cuerpo) + "\n"
