"""Ruta B: planos vectoriales.

En un plano el texto está desperdigado por la hoja. Si lo extraemos de forma
lineal (como hace MarkItDown) sale una "sopa" de cotas y etiquetas sin
contexto. Acá usamos la posición de cada línea de texto para reconstruir:
cajetín, títulos de vistas, notas, tablas, etiquetas y cotas.
"""

import re
import statistics
import unicodedata
from collections import Counter
from dataclasses import dataclass, field

import pymupdf

from planos2md import i18n
from planos2md.i18n import traducir

MAX_VALORES_LISTADOS = 400


@dataclass
class Linea:
    texto: str
    caja: pymupdf.Rect  # coordenadas de la hoja tal como se ve (con rotación)
    tamano: float
    # Donde empieza el texto después de un número de nota ("3.  REINFORCING..."):
    # las líneas que siguen a la nota se alinean ahí (sangría francesa).
    x_texto: float | None = None

    @property
    def inicio_texto(self) -> float:
        return self.caja.x0 if self.x_texto is None else self.x_texto

    @property
    def alto(self) -> float:
        return max(self.caja.height, 1.0)

    @property
    def centro_y(self) -> float:
        return (self.caja.y0 + self.caja.y1) / 2


@dataclass
class Cajetin:
    campos: list[tuple[str, str]] = field(default_factory=list)
    tablas: list[str] = field(default_factory=list)  # tablas de texto (emisiones, revisiones)
    otros: list[str] = field(default_factory=list)  # bloques de Markdown sin etiqueta
    sueltos: list[str] = field(default_factory=list)  # textos cortos sueltos del rótulo
    titulo: tuple[str, float] | None = None  # título sin etiqueta y su altura en la hoja
    caja: pymupdf.Rect | None = None


@dataclass
class ResultadoPlano:
    markdown: str
    titulo: str | None


# --------------------------------------------------------------------------- #
# Utilidades de texto
# --------------------------------------------------------------------------- #

def _normalizar(texto: str) -> str:
    """Mayúsculas y sin tildes, para comparar palabras clave."""
    descompuesto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in descompuesto if not unicodedata.combining(c)).upper().strip()


def _celda(texto: str) -> str:
    return " ".join(texto.split()).replace("|", "\\|")


def tabla_markdown(filas: list[list[str]]) -> str:
    """Tabla Markdown compacta: sin relleno de espacios, que solo gasta tokens."""
    filas = [[_celda(c or "") for c in fila] for fila in filas]
    filas = [f for f in filas if any(f)]
    if not filas:
        return ""
    ancho = max(len(f) for f in filas)
    filas = [f + [""] * (ancho - len(f)) for f in filas]
    salida = ["| " + " | ".join(filas[0]) + " |", "|" + "---|" * ancho]
    salida += ["| " + " | ".join(f) + " |" for f in filas[1:]]
    return "\n".join(salida)


# --------------------------------------------------------------------------- #
# Extracción de líneas
# --------------------------------------------------------------------------- #

# El OCR lee el símbolo de diámetro "Ø" como "@": "@16@20" es en realidad "Ø16@20".
_RE_DIAMETRO_OCR = re.compile(r"(?<![\w@])@(\d{1,2})(?=@\d)")


def corregir_ocr(texto: str) -> str:
    return _RE_DIAMETRO_OCR.sub(r"Ø\1", texto)


_SEPARACION_MAXIMA = 3.0  # hueco entre palabras, en alturas de letra, para seguir en la misma línea


def _grosor(caja: pymupdf.Rect) -> float:
    """Alto de la letra, sirva para texto horizontal o vertical."""
    return caja.height if caja.width >= caja.height else caja.width


def _hueco(a: pymupdf.Rect, b: pymupdf.Rect) -> float:
    dx = max(0.0, b.x0 - a.x1, a.x0 - b.x1)
    dy = max(0.0, b.y0 - a.y1, a.y0 - b.y1)
    return max(dx, dy)


def extraer_lineas(page: pymupdf.Page, textpage: pymupdf.TextPage | None = None) -> list[Linea]:
    """Líneas de texto de la hoja, armadas a partir de las palabras.

    Se corta una línea cuando hay un hueco grande entre palabras: el OCR une en
    una sola línea textos que solo comparten la altura, como una fila de la tabla
    de armado y otra del cajetín en el otro extremo de la hoja.
    """
    por_linea: dict[tuple[int, int], list[tuple]] = {}
    for palabra in page.get_text("words", textpage=textpage):
        por_linea.setdefault((palabra[5], palabra[6]), []).append(palabra)

    rotacion = page.rotation_matrix
    lineas: list[Linea] = []
    for palabras in por_linea.values():
        palabras.sort(key=lambda p: p[7])
        tramos: list[list[tuple]] = [[palabras[0]]]
        for palabra in palabras[1:]:
            previa = pymupdf.Rect(tramos[-1][-1][:4])
            if _hueco(previa, pymupdf.Rect(palabra[:4])) > _SEPARACION_MAXIMA * _grosor(previa):
                tramos.append([palabra])
            else:
                tramos[-1].append(palabra)
        for tramo in tramos:
            texto = " ".join(p[4] for p in tramo)
            if textpage is not None:
                texto = corregir_ocr(texto)
            if not any(c.isalnum() for c in texto):  # ruido del OCR: "|||", "—"
                continue
            caja = pymupdf.Rect(tramo[0][:4])
            for palabra in tramo[1:]:
                caja |= pymupdf.Rect(palabra[:4])
            # get_text da coordenadas sin rotar; las pasamos a la hoja tal como se ve.
            x_texto = None
            if len(tramo) > 1 and _RE_MARCADOR.match(tramo[0][4]):
                x_texto = (pymupdf.Rect(tramo[1][:4]) * rotacion).x0
            lineas.append(Linea(texto=texto, caja=caja * rotacion, tamano=_grosor(caja), x_texto=x_texto))
    return _unir_marcadores(lineas)


# Número o viñeta de una nota: "3.", "12)", "a.", "•".
_RE_MARCADOR = re.compile(r"^(?:\(?\d{1,2}[.)]|[a-zA-Z][.)]|[-•·*])$")


def _unir_marcadores(lineas: list[Linea]) -> list[Linea]:
    """Une un número de nota que quedó como línea aparte con el texto a su derecha."""
    marcadores = [l for l in lineas if _RE_MARCADOR.match(l.texto)]
    if not marcadores:
        return lineas
    descartadas: set[int] = set()
    nuevas: list[Linea] = []
    for marcador in marcadores:
        mejor = None
        for otra in lineas:
            if otra is marcador or id(otra) in descartadas or _RE_MARCADOR.match(otra.texto):
                continue
            hueco = otra.caja.x0 - marcador.caja.x1
            # Hasta 6 alturas: a veces entre el número y el texto va un símbolo (achurado).
            if abs(otra.centro_y - marcador.centro_y) <= 0.5 * otra.alto and 0 <= hueco <= 6 * otra.alto:
                if mejor is None or otra.caja.x0 < mejor.caja.x0:
                    mejor = otra
        if mejor is None:
            continue
        descartadas.update({id(marcador), id(mejor)})
        nuevas.append(
            Linea(
                texto=f"{marcador.texto} {mejor.texto}",
                caja=marcador.caja | mejor.caja,
                tamano=mejor.tamano,
                x_texto=mejor.caja.x0,
            )
        )
    return [l for l in lineas if id(l) not in descartadas] + nuevas


# --------------------------------------------------------------------------- #
# Cajetín (rótulo)
# --------------------------------------------------------------------------- #

_CLAVES_CAJETIN = (
    "PROYECTO", "PROJECT", "OBRA", "PLANO", "LAMINA", "HOJA", "SHEET", "DRAWING",
    "DWG", "ESCALA", "SCALE", "FECHA", "DATE", "REVISION", "REV", "DIBUJ", "DRAWN",
    "DISEN", "DESIGN", "CALCUL", "REVISADO", "REVISO", "CHECK", "APROB", "APPROV",
    "CLIENTE", "CLIENT", "PROPIETARIO", "OWNER", "CONTENIDO", "TITULO", "TITLE",
    "ESPECIALIDAD", "DISCIPLINA", "CODIGO", "CODE", "UBICACION", "LOCATION", "JOB",
    "N°", "NO.", "NRO", "PROFESIONAL", "CONTRATISTA", "CONTRACTOR", "EMPRESA",
    "ISSUE", "EMISION", "ESTADO", "STATUS", "NUMBER", "NUMERO",
)
_RE_CLAVE = re.compile(r"^(?:%s)" % "|".join(re.escape(c) for c in _CLAVES_CAJETIN))
# En etiquetas cortas la palabra clave puede no ir al inicio: "HKS PROJECT NUMBER".
_RE_CLAVE_INTERNA = re.compile(
    r"\b(?:PROJECT|PROYECTO|NUMBER|NUMERO|TITLE|TITULO|DATE|FECHA|SHEET|HOJA|SCALE|ESCALA|DRAWING|PLANO)\b"
)
# "ETIQUETA: valor". La etiqueta no lleva dígitos, así "ESCALA 1:100" no se parte mal.
_RE_CAMPO = re.compile(r"^(?P<etiqueta>[^\d:]{2,40}?)\s*:\s*(?P<valor>.*)$")
_RE_CODIGO_PLANO = re.compile(r"^[A-Z]{1,4}[-_. ]?\d{1,4}[A-Z]?(?:[-_.]\d{1,4})*$")

# Zonas donde suele ir el cajetín, como fracción del ancho (W) y alto (H) de la hoja.
_ZONAS_CAJETIN = (
    lambda c, w, h: c.x0 >= 0.55 * w and c.y0 >= 0.6 * h,  # esquina inferior derecha
    lambda c, w, h: c.x0 >= 0.75 * w,  # franja derecha
    lambda c, w, h: c.y0 >= 0.8 * h,  # franja inferior
)


def _es_clave(texto: str) -> bool:
    normal = _normalizar(texto)
    if _RE_CLAVE.match(normal):
        return True
    return len(normal.split()) <= 4 and not re.search(r"\d", normal) and bool(_RE_CLAVE_INTERNA.search(normal))


def _es_etiqueta_sola(texto: str) -> bool:
    limpio = texto.rstrip(":").strip()
    return _es_clave(limpio) and len(limpio.split()) <= 4 and not re.search(r"\d", limpio)


def _valor_cercano(i: int, lineas: list[Linea], usadas: set[int], ancho_hoja: float) -> int | None:
    """Busca el valor de una etiqueta: a su derecha en la misma fila, o justo debajo."""
    base = lineas[i]
    mejor: tuple[tuple[float, ...], int] | None = None
    for j, otra in enumerate(lineas):
        if j == i or j in usadas or _es_etiqueta_sola(otra.texto):
            continue
        misma_fila = abs(otra.centro_y - base.centro_y) <= 0.6 * base.alto
        if misma_fila and otra.caja.x0 >= base.caja.x1 - 1:
            distancia = otra.caja.x0 - base.caja.x1
            if distancia > max(15 * base.alto, 0.1 * ancho_hoja):
                continue
            puntaje = (0, distancia)
        else:
            separacion = otra.caja.y0 - base.caja.y1
            solape = min(otra.caja.x1, base.caja.x1) - max(otra.caja.x0, base.caja.x0)
            if not (-1 <= separacion <= 2.5 * base.alto and solape > 0):
                continue
            # A igual altura, el de más a la izquierda: "24903" antes que ".000".
            puntaje = (1, round(separacion / (0.5 * base.alto)), otra.caja.x0)
        if mejor is None or puntaje < mejor[0]:
            mejor = (puntaje, j)
    return mejor[1] if mejor else None


def _continuacion(j: int, lineas: list[Linea], usadas: set[int]) -> list[int]:
    """Líneas que siguen al valor `j`: a su derecha pegadas, o debajo y alineadas.

    Un valor puede ocupar varias líneas ("LEVEL 3 / ENLARGED / FRAMING PLAN") o
    venir partido en dos textos ("24903" ".000").
    """
    resultado = [j]
    actual = lineas[j]
    while True:
        siguiente = None
        for k, otra in enumerate(lineas):
            if k in usadas or k in resultado or _es_etiqueta_sola(otra.texto):
                continue
            pegada_derecha = (
                abs(otra.centro_y - actual.centro_y) <= 0.5 * actual.alto
                and 0 <= otra.caja.x0 - actual.caja.x1 <= 1.5 * actual.alto
            )
            debajo = (
                abs(otra.caja.x0 - lineas[j].caja.x0) <= actual.alto
                and -0.3 * actual.alto <= otra.caja.y0 - actual.caja.y1 <= 0.8 * actual.alto
                # Un texto mucho más grande debajo es otro dato (p. ej. el N° de lámina).
                and 0.67 <= otra.tamano / max(actual.tamano, 0.1) <= 1.5
            )
            if pegada_derecha or debajo:
                siguiente = k
                break
        if siguiente is None:
            return resultado
        resultado.append(siguiente)
        actual = lineas[siguiente]


def detectar_cajetin(lineas: list[Linea], ancho: float, alto: float) -> Cajetin:
    mejor_zona: list[Linea] = []
    for en_zona in _ZONAS_CAJETIN:
        claves = [l for l in lineas if en_zona(l.caja, ancho, alto) and _es_clave(l.texto)]
        if len(claves) > len(mejor_zona):
            mejor_zona = claves
    if len(mejor_zona) < 2:
        return Cajetin()

    caja = pymupdf.Rect(mejor_zona[0].caja)
    for linea in mejor_zona[1:]:
        caja |= linea.caja
    # El cajetín llega hasta el borde derecho e inferior de la hoja: los valores
    # suelen estar a la derecha de las etiquetas o debajo de ellas.
    margen = max(3 * statistics.median(l.alto for l in mejor_zona), 0.02 * min(ancho, alto))
    caja = pymupdf.Rect(caja.x0 - margen, caja.y0 - margen, ancho, alto)

    dentro = sorted(
        (l for l in lineas if _centro_dentro(l.caja, caja)),
        key=lambda l: (round(l.caja.y0), l.caja.x0),
    )
    cajetin = Cajetin(caja=caja)
    usadas: set[int] = set()
    # Primero las tablas de texto (emisiones, revisiones), para que sus títulos
    # ("Issue", "Revisions") no se tomen como etiquetas de un campo.
    cajetin.tablas = _tablas_de_texto(dentro, usadas)
    for i, linea in enumerate(dentro):
        if i in usadas:
            continue
        campo = _RE_CAMPO.match(linea.texto)
        if campo and _es_clave(campo["etiqueta"]):
            usadas.add(i)
            if campo["valor"].strip():
                cajetin.campos.append((campo["etiqueta"].strip(), campo["valor"].strip()))
                continue
            etiqueta = campo["etiqueta"].strip()
        elif _es_etiqueta_sola(linea.texto):
            usadas.add(i)
            etiqueta = linea.texto.rstrip(":").strip()
        else:
            continue
        j = _valor_cercano(i, dentro, usadas, ancho)
        if j is not None:
            partes = _continuacion(j, dentro, usadas)
            usadas.update(partes)
            valor = dentro[partes[0]].texto
            for previa, k in zip(partes, partes[1:]):
                a, b = dentro[previa], dentro[k]
                pegadas = abs(a.centro_y - b.centro_y) <= 0.5 * a.alto and b.caja.x0 - a.caja.x1 < 0.3 * a.alto
                valor += ("" if pegadas else " ") + b.texto
            cajetin.campos.append((etiqueta, valor))
        # Una etiqueta sin valor (p. ej. "REVISION" sobre su tabla) no aporta nada.
    restantes = [l for i, l in enumerate(dentro) if i not in usadas]
    referencia = statistics.median(l.tamano for l in dentro)
    sueltos: list[str] = []
    for grupo in _agrupar_parrafos(restantes):
        texto = " ".join(l.texto for l in grupo)
        if _es_titulo_de_lamina(grupo, referencia):
            # Nos quedamos con el más bajo: arriba suele ir el nombre del proyecto.
            if cajetin.titulo is None or grupo[0].caja.y0 > cajetin.titulo[1]:
                if cajetin.titulo is not None:
                    sueltos.append(cajetin.titulo[0])
                cajetin.titulo = (texto, grupo[0].caja.y0)
                continue
        if len(grupo) == 1:
            sueltos.append(texto)
        else:
            cajetin.otros.append(_bloque_markdown(grupo))
    if sueltos:
        cajetin.sueltos = sueltos
    return cajetin


def _es_titulo_de_lamina(grupo: list[Linea], tamano_referencia: float) -> bool:
    """Texto grande, horizontal y con palabras: el título de la lámina sin etiqueta."""
    texto = " ".join(l.texto for l in grupo)
    letras = sum(c.isalpha() for c in texto)
    caja = pymupdf.Rect(grupo[0].caja)
    for linea in grupo[1:]:
        caja |= linea.caja
    return (
        statistics.median(l.tamano for l in grupo) >= 1.4 * tamano_referencia
        and letras >= 4
        and letras >= 0.6 * len(texto.replace(" ", ""))
        and caja.width >= 2 * caja.height / len(grupo)
        and not _RE_CODIGO_PLANO.match(_normalizar(texto))
    )


_RE_COLUMNA_NUMERO = re.compile(r"^(?:NO\.?|N°|NRO\.?|REV\.?|MARK|#)$")
_RE_COLUMNA_FECHA = re.compile(r"^(?:DATE|FECHA)$")


def _tablas_de_texto(lineas: list[Linea], usadas: set[int]) -> list[str]:
    """Tablas sin líneas dibujadas, como el registro de emisiones del cajetín.

    Se reconocen por un encabezado "NO. … DATE" en una misma fila; las filas
    siguientes se juntan hasta encontrar un hueco grande.
    """
    tablas = []
    for i, cabeza in enumerate(lineas):
        if i in usadas or not _RE_COLUMNA_NUMERO.match(_normalizar(cabeza.texto)):
            continue
        encabezado = sorted(
            (k for k, l in enumerate(lineas)
             if k not in usadas and abs(l.centro_y - cabeza.centro_y) <= 0.5 * cabeza.alto and l.caja.x0 >= cabeza.caja.x0),
            key=lambda k: lineas[k].caja.x0,
        )
        if not any(_RE_COLUMNA_FECHA.match(_normalizar(lineas[k].texto)) for k in encabezado):
            continue
        x_min = cabeza.caja.x0 - cabeza.alto
        x_max = max(lineas[k].caja.x1 for k in encabezado) + 2 * cabeza.alto
        debajo = sorted(
            (k for k, l in enumerate(lineas)
             if k not in usadas and k not in encabezado and l.caja.y0 >= cabeza.caja.y1 - 0.3 * cabeza.alto
             and l.caja.x0 >= x_min and l.caja.x1 <= x_max),
            key=lambda k: lineas[k].caja.y0,
        )
        filas: list[list[int]] = []
        fondo = cabeza.caja.y1
        for k in debajo:
            linea = lineas[k]
            if filas and abs(linea.centro_y - lineas[filas[-1][0]].centro_y) <= 0.5 * linea.alto:
                filas[-1].append(k)
            elif linea.caja.y0 - fondo <= 1.5 * cabeza.alto:
                filas.append([k])
            else:
                break
            fondo = max(fondo, linea.caja.y1)
        if not filas:
            continue

        # Columnas: las de la fila más completa; cada texto va a la más cercana.
        modelo = max(filas, key=len)
        columnas = sorted(lineas[k].caja.x0 for k in modelo)
        if len(encabezado) > len(columnas):
            columnas = sorted(lineas[k].caja.x0 for k in encabezado)

        def ubicar(indices: list[int]) -> list[str]:
            celdas = [""] * len(columnas)
            for k in sorted(indices, key=lambda k: lineas[k].caja.x0):
                c = min(range(len(columnas)), key=lambda c: abs(columnas[c] - lineas[k].caja.x0))
                celdas[c] = f"{celdas[c]} {lineas[k].texto}".strip()
            return celdas

        usadas.update(encabezado)
        for fila in filas:
            usadas.update(fila)
        partes = []
        # Título de la tabla justo encima: "Issue", "Revisions".
        for k, l in enumerate(lineas):
            if (
                k not in usadas
                and 0 <= cabeza.caja.y0 - l.caja.y1 <= 1.5 * cabeza.alto
                and abs(l.caja.x0 - cabeza.caja.x0) <= 2 * cabeza.alto
            ):
                usadas.add(k)
                partes.append(f"**{l.texto}**")
                break
        partes.append(tabla_markdown([ubicar(encabezado), *[ubicar(f) for f in filas]]))
        # Sin línea en blanco: el título y su tabla son un solo bloque, así no se
        # separan al sacar lo común entre láminas.
        tablas.append("\n".join(partes))
    return tablas


def _centro_dentro(caja: pymupdf.Rect, zona: pymupdf.Rect) -> bool:
    return zona.contains(pymupdf.Point((caja.x0 + caja.x1) / 2, (caja.y0 + caja.y1) / 2))


def titulo_desde_cajetin(cajetin: Cajetin) -> str | None:
    numero = nombre = None
    for etiqueta, valor in cajetin.campos:
        if not valor:
            continue
        clave = _normalizar(etiqueta)
        es_codigo = bool(_RE_CODIGO_PLANO.match(_normalizar(valor)))
        if es_codigo and numero is None and re.search(r"PLANO|LAMINA|HOJA|SHEET|DRAWING|DWG|N°|NO\.|NRO|CODIGO|CODE", clave):
            numero = valor
        elif not es_codigo and nombre is None and re.search(r"TITULO|TITLE|CONTENIDO|DESCRIPCION|^PLANO$|^LAMINA$", clave):
            nombre = valor
    if nombre is None and cajetin.titulo is not None:
        nombre = cajetin.titulo[0]
    if numero and nombre:
        return f"{numero} — {nombre}"
    return numero or nombre


# --------------------------------------------------------------------------- #
# Tablas dibujadas en el plano (cuadros de armado, de columnas, de cargas...)
# --------------------------------------------------------------------------- #

_TABLA_ANCHO_MINIMO = 100  # puntos (~3.5 cm)
_TABLA_ALTO_MINIMO = 40


def _palabras_visibles(page: pymupdf.Page, textpage: pymupdf.TextPage | None) -> list[tuple[pymupdf.Rect, str]]:
    rotacion = page.rotation_matrix
    return [(pymupdf.Rect(p[:4]) * rotacion, p[4]) for p in page.get_text("words", textpage=textpage)]


def _texto_en(celda: pymupdf.Rect, palabras: list[tuple[pymupdf.Rect, str]]) -> str:
    """Texto de las palabras cuyo centro cae en la celda, en orden de lectura.

    Se usa el centro y no el solape: con get_textbox o tabla.extract() se cuelan
    letras de la fila vecina y salen cosas como "Z 1 -" en vez de "Z-1".
    """
    dentro = [(r, t) for r, t in palabras if _centro_dentro(r, celda)]
    renglones: list[list[tuple[pymupdf.Rect, str]]] = []
    for rect, texto in sorted(dentro, key=lambda p: p[0].y0):
        if renglones and abs(rect.y0 - renglones[-1][0][0].y0) <= 0.5 * rect.height:
            renglones[-1].append((rect, texto))
        else:
            renglones.append([(rect, texto)])
    return " ".join(t for renglon in renglones for _, t in sorted(renglon, key=lambda p: p[0].x0))


def detectar_tablas(page: pymupdf.Page, textpage: pymupdf.TextPage | None = None) -> list[tuple[pymupdf.Rect, str]]:
    try:
        # use_layout=False: con pymupdf_layout instalado, find_tables corre antes
        # un modelo de IA de diseño de página que tarda ~30 s en un plano y no
        # sirve para dibujos técnicos.
        hallazgo = page.find_tables(use_layout=False)
    except Exception:  # find_tables puede fallar con dibujos muy complejos
        return []
    area_hoja = page.rect.width * page.rect.height
    palabras: list[tuple[pymupdf.Rect, str]] | None = None
    tablas = []
    for tabla in hallazgo.tables:
        caja = pymupdf.Rect(tabla.bbox)
        if tabla.row_count < 2 or tabla.col_count < 2:
            continue
        # Descartes: el marco de la hoja (abarca casi todo el plano) y recuadros
        # diminutos como burbujas de ejes o marcas de sección.
        if caja.get_area() > 0.25 * area_hoja or caja.width < _TABLA_ANCHO_MINIMO or caja.height < _TABLA_ALTO_MINIMO:
            continue
        if palabras is None:
            palabras = _palabras_visibles(page, textpage)
        filas = [[_texto_en(pymupdf.Rect(c), palabras) if c else "" for c in fila.cells] for fila in tabla.rows]
        celdas = [c for fila in filas for c in fila]
        llenas = sum(1 for c in celdas if c)
        # Las grillas estructurales se detectan como "tablas" vacías.
        if not celdas or llenas < 4 or llenas / len(celdas) < 0.4:
            continue
        md = tabla_markdown(filas)
        if md:
            tablas.append((caja, md))
    return tablas


# --------------------------------------------------------------------------- #
# Cotas, etiquetas y bloques de texto
# --------------------------------------------------------------------------- #

_RE_TOKEN_COTA = re.compile(
    r"""^(?:
        [±+\-]?\d+(?:[.,]\d+)*(?:m|cm|mm|km|m2|m²|m3|m³|%|°|"|'|ft|in)?   # 3.50  2,75m  2%
      | (?:m|cm|mm|km|m2|m²|m3|m³|ml|kg|t|kN|kPa|MPa|ft|in)                # unidad suelta
      | \d+(?:[.,]\d+)?\s?(?:K|KIPS?|KLF|PLF|PSF|PSI|KSI|LBS?|kN|kPa|MPa|kg|t|tf)(?:/(?:FT|m2?|m²|cm2|LF))?  # cargas: 108K 18K/FT 5kN/m
      | \d+'-?\d*(?:\s?\d+/\d+)?"?                                       # 12'-6"
      | \d+/\d+"?                                                       # 3/4"
      | 1:\d+                                                           # escala
      | \d*[ØΦ∅\#]\d+(?:[.,]\d+)?(?:@\d+(?:[.,]\d+)?)?(?:mm|cm)?        # Ø12@20  4Ø16
      | @\d+(?:[.,]\d+)?
      | [xX×=]
      | [(\[]?[±+\-]?\d+(?:[.,]\d+)?[)\]]?
    )$""",
    re.X,
)
_RE_PREFIJO_NIVEL = re.compile(r"^(?:N\.?[PFTN]?\.?[PTN]?\.?|NPT|NTT|NFP|NTN|EL\.?|ELEV\.?|COTA|S=|P=|i=)[+\-]?[\d.,]*$", re.I)
_RE_VINETA = re.compile(r"^(?:\d{1,2}[.)\-]|[a-zA-Z][.)]|[-•·*])\s")


def es_cota(texto: str) -> bool:
    tokens = texto.split()
    if not tokens or not re.search(r"\d", texto):
        return False
    return all(_RE_TOKEN_COTA.match(t) or _RE_PREFIJO_NIVEL.match(t) for t in tokens)


def _agrupar_parrafos(lineas: list[Linea]) -> list[list[Linea]]:
    """Une líneas alineadas a la izquierda y consecutivas en un mismo párrafo."""
    grupos: list[list[Linea]] = []
    for linea in sorted(lineas, key=lambda l: (l.caja.y0, l.caja.x0)):
        destino = None
        for grupo in reversed(grupos[-40:]):  # solo grupos recientes: la lista va por altura
            ultima = grupo[-1]
            separacion = linea.caja.y0 - ultima.caja.y1
            if (
                (  # alineadas a la izquierda, con sangría francesa o centradas
                    abs(linea.caja.x0 - grupo[0].caja.x0) <= 0.8 * ultima.alto
                    or abs(linea.caja.x0 - ultima.inicio_texto) <= 0.8 * ultima.alto
                    or abs((linea.caja.x0 + linea.caja.x1) - (ultima.caja.x0 + ultima.caja.x1)) <= 2 * ultima.alto
                )
                # Entre notas numeradas suele haber más aire que entre renglones.
                and -0.3 * ultima.alto <= separacion <= (2.0 if _RE_VINETA.match(linea.texto) else 1.2) * ultima.alto
                and 0.6 <= linea.tamano / max(ultima.tamano, 0.1) <= 1.67
            ):
                destino = grupo
                break
        if destino is None:
            grupos.append([linea])
        else:
            destino.append(linea)
    return grupos


def _es_encabezado(texto: str) -> bool:
    letras = [c for c in texto if c.isalpha()]
    return bool(letras) and texto == texto.upper() and (texto.endswith(":") or len(texto.split()) <= 6)


def _bloque_markdown(grupo: list[Linea]) -> str:
    salida: list[str] = []
    for k, linea in enumerate(grupo):
        texto = linea.texto
        # "BRACKET TO / COLUMN, TYP." es una frase partida, no un título con su contenido.
        es_titulo = texto.endswith(":") or len(grupo) >= 3
        if k == 0 and len(grupo) > 1 and es_titulo and _es_encabezado(texto):
            salida.append(f"**{texto}**")
        elif not salida or salida[-1].startswith("**") or _RE_VINETA.match(texto):
            salida.append(texto)
        elif salida[-1].endswith("-") and not salida[-1].endswith(" -"):
            salida[-1] = salida[-1][:-1] + texto
        else:
            salida[-1] += " " + texto
    return "\n".join(salida)


def _lista_con_conteo(conteo: Counter[str], ordenar_por_frecuencia: bool, idioma: str) -> str:
    if ordenar_por_frecuencia:
        items = sorted(conteo.items(), key=lambda kv: (-kv[1], kv[0]))
    else:
        items = sorted(conteo.items(), key=lambda kv: kv[0])
    partes = [f"{v} (×{n})" if n > 1 else v for v, n in items[:MAX_VALORES_LISTADOS]]
    texto = " · ".join(partes)
    if len(items) > MAX_VALORES_LISTADOS:
        texto += f" · … ({traducir('md.valores_mas', idioma, {'n': len(items) - MAX_VALORES_LISTADOS})})"
    return texto


# --------------------------------------------------------------------------- #
# Página completa
# --------------------------------------------------------------------------- #

def cabecera_campos(idioma: str) -> str:
    """La fila de títulos de la tabla de campos del cajetín: "| Field | Value |"."""
    return f"| {traducir('md.campo', idioma)} | {traducir('md.valor', idioma)} |"


def convertir_pagina(
    page: pymupdf.Page, textpage: pymupdf.TextPage | None = None, idioma: str | None = None
) -> ResultadoPlano:
    """`textpage` permite pasar el texto obtenido por OCR en vez del texto del PDF.

    `idioma` es el de los títulos de sección del .md (por defecto, `i18n.idioma_md()`).
    """
    idioma = idioma or i18n.idioma_md()

    def tr(clave: str, **datos) -> str:
        return traducir(clave, idioma, datos)

    ancho, alto = page.rect.width, page.rect.height
    # find_tables ya trabaja con la hoja tal como se ve, igual que Linea.caja.
    # Las tablas van primero para que sus celdas no se tomen como campos del cajetín.
    tablas = detectar_tablas(page, textpage)
    lineas = [
        l for l in extraer_lineas(page, textpage) if not any(_centro_dentro(l.caja, caja) for caja, _ in tablas)
    ]

    cajetin = detectar_cajetin(lineas, ancho, alto)
    tablas_cajetin: list[str] = []
    tablas_plano: list[str] = []
    for caja, md in tablas:
        dentro_cajetin = cajetin.caja is not None and _centro_dentro(caja, cajetin.caja)
        (tablas_cajetin if dentro_cajetin else tablas_plano).append(md)

    restantes = [l for l in lineas if cajetin.caja is None or not _centro_dentro(l.caja, cajetin.caja)]

    cotas: Counter[str] = Counter()
    textuales: list[Linea] = []
    for linea in restantes:
        if es_cota(linea.texto):
            cotas[linea.texto] += 1
        else:
            textuales.append(linea)

    tamano_tipico = statistics.median(l.tamano for l in textuales) if textuales else 0
    titulos_vista: list[str] = []
    etiquetas: Counter[str] = Counter()
    bloques: Counter[str] = Counter()  # la misma nota repetida en varias vigas va una vez
    for grupo in _agrupar_parrafos(textuales):
        if len(grupo) == 1:
            linea = grupo[0]
            # Texto grande y con palabras: título de vista. Una letra o número
            # grande suele ser la burbuja de un eje y va con las etiquetas.
            # Los títulos van horizontales; un texto inclinado sobre una viga tiene
            # una caja casi cuadrada y parecería "grande".
            # Y son palabras: "CONT. 6#5" o burbujas pegadas como "NE.2NE.4NE.6" no lo son.
            letras = sum(c.isalpha() for c in linea.texto)
            es_titulo = (
                letras >= 4
                and letras >= 0.6 * len(linea.texto.replace(" ", ""))
                and len(linea.texto.split()) >= 2
                and linea.caja.width >= 3 * linea.caja.height
            )
            if tamano_tipico and linea.tamano >= 1.4 * tamano_tipico and es_titulo:
                titulos_vista.append(linea.texto)
                continue
            if len(linea.texto) <= 30 and len(linea.texto.split()) <= 4:
                etiquetas[linea.texto] += 1
                continue
        bloques[_bloque_markdown(grupo)] += 1

    secciones: list[str] = []
    campos = list(cajetin.campos)
    if cajetin.titulo is not None:
        campos.append((tr("md.titulo"), cajetin.titulo[0]))
    if campos or cajetin.otros or cajetin.sueltos or cajetin.tablas or tablas_cajetin:
        partes = [f"### {tr('md.cajetin')}"]
        if campos:
            partes.append(tabla_markdown([[tr("md.campo"), tr("md.valor")], *[[e, v] for e, v in campos]]))
        # Cada bloque por separado, para que los que se repiten en todas las
        # láminas (consultores, certificaciones) pasen a la sección común.
        partes += cajetin.tablas + tablas_cajetin + cajetin.otros
        if cajetin.sueltos:
            partes.append(tr("md.otros_textos", textos=" · ".join(cajetin.sueltos)))
        secciones.append("\n\n".join(partes))
    if titulos_vista:
        secciones.append(f"### {tr('md.titulos_vistas')}\n\n" + "\n".join(f"- {t}" for t in dict.fromkeys(titulos_vista)))
    if bloques:
        textos = [f"{b} (×{n})" if n > 1 else b for b, n in bloques.items()]
        secciones.append(f"### {tr('md.notas')}\n\n" + "\n\n".join(textos))
    if tablas_plano:
        secciones.append(f"### {tr('md.tablas')}\n\n" + "\n\n".join(tablas_plano))
    if etiquetas:
        secciones.append(
            f"### {tr('md.etiquetas', distintas=len(etiquetas))}\n\n"
            + _lista_con_conteo(etiquetas, ordenar_por_frecuencia=True, idioma=idioma)
        )
    if cotas:
        secciones.append(
            f"### {tr('md.cotas', total=sum(cotas.values()), distintos=len(cotas))}\n\n"
            + _lista_con_conteo(cotas, ordenar_por_frecuencia=False, idioma=idioma)
        )

    return ResultadoPlano(markdown="\n\n".join(secciones), titulo=titulo_desde_cajetin(cajetin))
