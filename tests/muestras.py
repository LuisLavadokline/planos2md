"""Genera PDFs sintéticos que imitan documentos reales de ingeniería civil.

Sirven para las pruebas automáticas mientras no tengamos los PDFs reales.
Uso manual:  python -m tests.muestras CARPETA_DESTINO
"""

import sys
from pathlib import Path

import pymupdf

A4 = (595, 842)
A3_APAISADO = (1191, 842)
A1_APAISADO = (2384, 1684)

ENCABEZADO = "CONSORCIO VIAL ANDINO — Memoria de cálculo estructural"
PARRAFO = (
    "El presente documento describe los criterios de diseño adoptados para la superestructura "
    "del puente, considerando las cargas permanentes, la sobrecarga vehicular HL-93 y la acción "
    "sísmica según la norma vigente. Los elementos de hormigón armado se verifican por el método "
    "de resistencia última con factores de mayoración y minoración de la norma."
)
NOTAS = [
    "NOTAS GENERALES:",
    "1. Hormigón de fundaciones f'c = 25 MPa, salvo",
    "indicación contraria en los detalles.",
    "2. Acero de refuerzo ASTM A615 Grado 60.",
    "3. Recubrimiento mínimo de 7.5 cm en elementos",
    "en contacto con el terreno.",
    "4. Cotas en metros, salvo indicación.",
]
CAJETIN = [
    ("PROYECTO:", "Puente Río Claro"),
    ("CLIENTE:", "Ministerio de Obras Públicas"),
    ("PLANO N°:", "E-201"),
    ("ESCALA:", "1:100"),
    ("FECHA:", "2026-10-01"),
    ("REVISIÓN:", "B"),
    ("DIBUJÓ:", "J. Pérez"),
]


def _tabla_con_bordes(page: pymupdf.Page, x: float, y: float, filas: list[list[str]], anchos: list[float], alto=22.0, tam=10.0):
    for i, fila in enumerate(filas):
        cx = x
        for texto, ancho in zip(fila, anchos):
            page.draw_rect(pymupdf.Rect(cx, y + i * alto, cx + ancho, y + (i + 1) * alto), width=0.8)
            page.insert_text((cx + 4, y + i * alto + alto * 0.68), texto, fontsize=tam)
            cx += ancho


def memoria(doc: pymupdf.Document, paginas: int = 4) -> None:
    for n in range(1, paginas + 1):
        page = doc.new_page(width=A4[0], height=A4[1])
        page.insert_text((50, 40), ENCABEZADO, fontsize=9)
        page.insert_textbox(pymupdf.Rect(50, 70, 545, 110), f"{n}. CAPÍTULO {n}", fontsize=13)
        cuerpo = f"En este capítulo se verifica el tramo {n} del tablero. " + PARRAFO
        if page.insert_textbox(pymupdf.Rect(50, 110, 545, 340), cuerpo, fontsize=11) < 0:
            raise ValueError("el texto de muestra no entra en el recuadro")
        if n == 2:
            _tabla_con_bordes(
                page, 50, 360,
                [["Carga", "Valor", "Unidad"], ["Peso propio", "25.0", "kN/m3"], ["Asfalto", "2.2", "kN/m2"], ["Sobrecarga", "HL-93", "-"]],
                [200, 100, 100],
            )
        page.insert_text((260, 810), f"Página {n} de {paginas}", fontsize=9)


def plano(doc: pymupdf.Document, numero: str = "E-201") -> pymupdf.Page:
    ancho, alto = A1_APAISADO
    page = doc.new_page(width=ancho, height=alto)
    x0, y0, paso = 150, 150, 140
    ejes_x, ejes_y = 11, 8
    for i in range(ejes_x):  # ejes verticales A..K y columnas
        x = x0 + i * paso
        page.draw_line((x, y0 - 40), (x, y0 + (ejes_y - 1) * paso + 40), width=0.3)
        page.insert_text((x - 4, y0 - 50), chr(ord("A") + i), fontsize=14)
        if i < ejes_x - 1:
            page.insert_text((x + paso / 2 - 12, y0 - 20), "6.00", fontsize=9)
    for j in range(ejes_y):
        y = y0 + j * paso
        page.draw_line((x0 - 40, y), (x0 + (ejes_x - 1) * paso + 40, y), width=0.3)
        page.insert_text((x0 - 70, y + 4), str(j + 1), fontsize=14)
        for i in range(ejes_x):
            x = x0 + i * paso
            page.draw_rect(pymupdf.Rect(x - 15, y - 15, x + 15, y + 15), width=1.2)
            page.insert_text((x + 18, y - 18), "C-1", fontsize=9)
            if (i + j) % 3 == 0:
                page.insert_text((x + 18, y + 26), "Ø16@20", fontsize=8)
    page.insert_text((600, y0 + ejes_y * paso + 40), "PLANTA DE CIMENTACIÓN", fontsize=28)
    page.insert_text((600, y0 + ejes_y * paso + 70), "ESC. 1:100", fontsize=9)

    for k, linea in enumerate(NOTAS):
        page.insert_text((1800, 160 + k * 16), linea, fontsize=11)

    # Notas con sangría francesa: el número es un texto aparte y los renglones
    # siguientes se alinean con el texto, no con el número.
    page.insert_text((1800, 400), "NOTAS DE LOSA:", fontsize=11)
    renglones = [
        ("1.", "Losa maciza de 20 cm con malla"),
        (None, "superior e inferior Ø12@20."),
        ("2.", "Ver detalle típico de bordes."),
    ]
    y = 420
    for marca, texto in renglones:
        y += 6 if marca else 0  # más aire entre notas que entre renglones
        if marca:
            page.insert_text((1800, y), marca, fontsize=11)
        page.insert_text((1820, y), texto, fontsize=11)
        y += 14

    _tabla_con_bordes(
        page, 150, 1380,
        [["ELEMENTO", "ARMADURA", "ESTRIBOS"], ["Z-1", "8Ø16", "Ø10@15"], ["Z-2", "10Ø20", "Ø10@15"], ["Z-3", "12Ø20", "Ø12@10"]],
        [140, 140, 140],
    )

    # Marco de la hoja: find_tables lo confunde con una tabla que abarca todo el plano.
    page.draw_rect(pymupdf.Rect(20, 20, ancho - 20, alto - 20), width=1.5)

    cx0, cy0 = 1900, 1380
    page.draw_rect(pymupdf.Rect(cx0, cy0, ancho - 40, alto - 40), width=2)
    cajetin = [(e, numero if e == "PLANO N°:" else v) for e, v in CAJETIN]
    for k, (etiqueta, valor) in enumerate(cajetin):
        y = cy0 + 30 + k * 28
        page.insert_text((cx0 + 15, y), etiqueta, fontsize=10)
        page.insert_text((cx0 + 130, y), valor, fontsize=10)
    # Etiqueta con la palabra clave en medio y valor debajo, como en los cajetines de EE. UU.
    page.insert_text((cx0 + 300, cy0 + 30), "ACME PROJECT NUMBER", fontsize=8)
    page.insert_text((cx0 + 300, cy0 + 44), "24903.000", fontsize=10)
    # Valor en dos líneas debajo de su etiqueta.
    y = cy0 + 30 + len(CAJETIN) * 28
    page.insert_text((cx0 + 15, y), "CONTENIDO", fontsize=10)
    page.insert_text((cx0 + 15, y + 15), "Planta de", fontsize=12)
    page.insert_text((cx0 + 15, y + 29), "cimentación", fontsize=12)
    return page


def escaneado(doc: pymupdf.Document) -> None:
    fuente = pymupdf.open()
    memoria(fuente, paginas=1)
    imagen = fuente[0].get_pixmap(dpi=100)
    page = doc.new_page(width=A4[0], height=A4[1])
    page.insert_image(page.rect, pixmap=imagen)
    fuente.close()


def plano_shx(doc: pymupdf.Document) -> None:
    """El mismo plano, pero con los textos convertidos en trazos (como al exportar fuentes SHX)."""
    fuente = pymupdf.open()
    svg = plano(fuente).get_svg_image(text_as_path=True)
    fuente.close()
    with pymupdf.open(stream=svg.encode(), filetype="svg") as dibujo:
        with pymupdf.open("pdf", dibujo.convert_to_pdf()) as convertido:
            doc.insert_pdf(convertido)


def guardar(destino: Path, nombre: str, *constructores, **opciones_guardado) -> Path:
    doc = pymupdf.open()
    for construir in constructores:
        construir(doc)
    ruta = destino / nombre
    doc.save(ruta, **opciones_guardado)
    doc.close()
    return ruta


def generar_todas(destino: Path) -> dict[str, Path]:
    destino.mkdir(parents=True, exist_ok=True)
    return {
        "memoria": guardar(destino, "memoria.pdf", memoria),
        "plano": guardar(destino, "plano.pdf", plano),
        "escaneado": guardar(destino, "escaneado.pdf", escaneado),
        "shx": guardar(destino, "plano_shx.pdf", plano_shx),
        "mixto": guardar(destino, "mixto.pdf", memoria, plano, escaneado),
        "juego": guardar(destino, "juego_planos.pdf", *[lambda d, n=n: plano(d, f"E-20{n}") for n in (1, 2, 3)]),
    }


def generar_protegido(destino: Path) -> Path:
    destino.mkdir(parents=True, exist_ok=True)
    return guardar(
        destino, "protegido.pdf", memoria,
        encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="clave", owner_pw="dueño",
    )


if __name__ == "__main__":
    carpeta = Path(sys.argv[1] if len(sys.argv) > 1 else "muestras")
    for nombre, ruta in generar_todas(carpeta).items():
        print(f"{nombre}: {ruta}")
