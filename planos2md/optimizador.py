"""Reduce tokens sin perder información: repetidos, espacios, tablas y párrafos."""

import math
import re
from collections import Counter

_LINEAS_BORDE = 2  # líneas al inicio y al final de cada página donde buscar encabezados/pies
_RE_TABLA = re.compile(r"^\s*\|")
_RE_SEPARADOR = re.compile(r"^:?-+:?$")
_RE_INICIO_ESPECIAL = re.compile(r"^(?:#|\||>|[-*•·]\s|\d{1,3}[.)]\s|[a-zA-Z][.)]\s|\*\*)")


def tokens_de_caracteres(caracteres: int) -> int:
    """Estimación rápida (≈4 caracteres por token), suficiente para comparar."""
    return math.ceil(caracteres / 4)


def estimar_tokens(texto: str) -> int:
    return tokens_de_caracteres(len(texto))


# --------------------------------------------------------------------------- #
# Encabezados y pies de página repetidos
# --------------------------------------------------------------------------- #

# "3", "- 3 -", "3 de 10", "Página 3 de 10", "Informe X — Pág. 3/10" (la numeración va al final).
_RE_NUMERACION = re.compile(
    r"(?:^[-–—\s]*\d+[-–—\s]*$|^\s*\d+\s*(?:de|of|/)\s*\d+\s*$"
    r"|\b(?:p[aá]g(?:ina)?\.?|page|hoja|sheet|folio)\s*\d+(?:\s*(?:de|of|/)\s*\d+)?\s*$)",
    re.I,
)


def _clave_repeticion(linea: str) -> str:
    clave = " ".join(linea.split()).lower()
    # "Página 3 de 10" y "Página 4 de 10" deben contar como la misma línea. Solo
    # se ignoran los números en líneas de numeración, para no confundir títulos
    # como "1. CAPÍTULO 1" y "2. CAPÍTULO 2" con un encabezado.
    if _RE_NUMERACION.search(clave):
        return re.sub(r"\d+", "#", clave)
    return clave


def _bordes(lineas: list[str]) -> list[int]:
    con_texto = [i for i, l in enumerate(lineas) if l.strip()]
    return sorted(set(con_texto[:_LINEAS_BORDE] + con_texto[-_LINEAS_BORDE:]))


def quitar_repetidos(paginas: list[str]) -> tuple[list[str], list[str]]:
    """Quita encabezados/pies que se repiten en la mayoría de las páginas.

    Devuelve las páginas limpias y la lista de líneas quitadas (una vez cada una),
    para dejarlas anotadas al inicio del documento.
    """
    if len(paginas) < 3:
        return paginas, []
    divididas = [p.splitlines() for p in paginas]
    presencia: Counter[str] = Counter()
    for lineas in divididas:
        # Una línea que empieza en minúscula es continuación de un párrafo, no un encabezado.
        presencia.update(
            {_clave_repeticion(lineas[i]) for i in _bordes(lineas) if not lineas[i].lstrip()[:1].islower()}
        )
    umbral = max(3, math.ceil(0.6 * len(paginas)))
    repetidas = {clave for clave, n in presencia.items() if n >= umbral and clave}

    quitadas: dict[str, str] = {}
    limpias = []
    for lineas in divididas:
        borrar = set()
        for i in _bordes(lineas):
            clave = _clave_repeticion(lineas[i])
            if clave in repetidas:
                borrar.add(i)
                quitadas.setdefault(clave, lineas[i].strip())
        limpias.append("\n".join(l for i, l in enumerate(lineas) if i not in borrar))
    return limpias, list(quitadas.values())


# --------------------------------------------------------------------------- #
# Datos comunes a varias láminas de un mismo juego de planos
# --------------------------------------------------------------------------- #

# Fila de títulos de la tabla de campos del cajetín; depende del idioma del .md ("| Field | Value |").
_CABECERA_CAMPOS = "| Campo | Valor |"


def _trozos(markdown: str) -> list[str]:
    return [t for t in markdown.split("\n\n") if t.strip()]


def _filas_campos(trozo: str, cabecera: str) -> list[str]:
    return trozo.splitlines()[2:] if trozo.startswith(cabecera) else []


def _quitar_titulos_vacios(trozos: list[str]) -> list[str]:
    """Quita un "### Sección" que quedó sin contenido."""
    salida = []
    for k, trozo in enumerate(trozos):
        siguiente = trozos[k + 1] if k + 1 < len(trozos) else "### "
        if trozo.startswith("### ") and siguiente.startswith("### "):
            continue
        salida.append(trozo)
    return salida


def extraer_comunes(paginas: list[str], cabecera: str = _CABECERA_CAMPOS) -> tuple[list[str], str]:
    """Saca de cada lámina lo que se repite en casi todas (rótulo, consultores, notas fijas).

    En un juego de planos el cajetín y sus textos se repiten idénticos en cada
    hoja; se dejan una sola vez. Se trabaja por párrafo y, en la tabla de campos
    del cajetín (la que empieza con `cabecera`), por fila. Devuelve las páginas sin lo
    común y el bloque común.
    """
    if len(paginas) < 3:
        return paginas, ""
    umbral = max(3, math.ceil(0.6 * len(paginas)))
    presencia: Counter[str] = Counter()
    for pagina in paginas:
        claves: set[str] = set()
        for trozo in _trozos(pagina):
            if trozo.startswith(cabecera):
                claves.update(_filas_campos(trozo, cabecera))
            elif not trozo.startswith("#"):
                claves.add(trozo)
        presencia.update(claves)
    comunes = {clave for clave, n in presencia.items() if n >= umbral}
    if not comunes:
        return paginas, ""

    filas_comunes: list[str] = []
    trozos_comunes: list[str] = []
    limpias = []
    for pagina in paginas:
        quedan = []
        for trozo in _trozos(pagina):
            if trozo.startswith(cabecera):
                filas = _filas_campos(trozo, cabecera)
                filas_comunes += [f for f in filas if f in comunes and f not in filas_comunes]
                propias = [f for f in filas if f not in comunes]
                if propias:
                    quedan.append("\n".join(trozo.splitlines()[:2] + propias))
            elif trozo in comunes:
                if trozo not in trozos_comunes:
                    trozos_comunes.append(trozo)
            else:
                quedan.append(trozo)
        limpias.append("\n\n".join(_quitar_titulos_vacios(quedan)))

    bloque = []
    if filas_comunes:
        bloque.append("\n".join([cabecera, "|---|---|", *filas_comunes]))
    bloque += trozos_comunes
    return limpias, "\n\n".join(bloque)


# --------------------------------------------------------------------------- #
# Limpieza de texto
# --------------------------------------------------------------------------- #

def compactar_fila_tabla(linea: str) -> str:
    celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
    # Solo la fila separadora queda como "|---|---|": una celda con "-" es un dato.
    if all(_RE_SEPARADOR.match(c) for c in celdas):
        return "|" + "---|" * len(celdas)
    return "| " + " | ".join(celdas) + " |"


def _unir_parrafos(lineas: list[str]) -> list[str]:
    """Une líneas cortadas por el ancho de la hoja (no por el autor)."""
    salida: list[str] = []
    for linea in lineas:
        previa = salida[-1] if salida else ""
        continua = (
            previa.strip()
            and linea.strip()
            and not _RE_TABLA.match(previa)
            and not _RE_INICIO_ESPECIAL.match(previa.strip())
            and not _RE_INICIO_ESPECIAL.match(linea.strip())
            and linea.lstrip()[:1].islower()
        )
        if continua:
            if re.search(r"[a-záéíóúñü]-$", previa):  # palabra cortada con guion
                salida[-1] = previa[:-1] + linea.strip()
            else:
                salida[-1] = previa + " " + linea.strip()
        else:
            salida.append(linea)
    return salida


def limpiar(texto: str) -> str:
    lineas = []
    for linea in texto.splitlines():
        if _RE_TABLA.match(linea):
            lineas.append(compactar_fila_tabla(linea))
        else:
            lineas.append(" ".join(linea.split()))
    salida: list[str] = []
    for linea in _unir_parrafos(lineas):
        # Una tabla necesita una línea en blanco antes para que Markdown la reconozca.
        if _RE_TABLA.match(linea) and salida and salida[-1].strip() and not _RE_TABLA.match(salida[-1]):
            salida.append("")
        salida.append(linea)
    resultado = "\n".join(salida)
    resultado = re.sub(r"\n{3,}", "\n\n", resultado)
    return resultado.strip()
