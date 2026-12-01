import pymupdf
import pytest

from planos2md.clasificador import clasificar, formato_hoja, medir_pagina
from planos2md.modelo import TipoPagina


@pytest.mark.parametrize(
    ("muestra", "esperado"),
    [
        ("memoria", TipoPagina.TEXTO),
        ("plano", TipoPagina.PLANO),
        ("escaneado", TipoPagina.ESCANEADO),
        ("shx", TipoPagina.PLANO_SIN_TEXTO),
    ],
)
def test_clasifica_cada_tipo_de_pagina(pdfs, muestra, esperado):
    with pymupdf.open(pdfs[muestra]) as doc:
        assert clasificar(medir_pagina(doc[0])) == esperado


def test_pagina_en_blanco():
    doc = pymupdf.open()
    page = doc.new_page()
    assert clasificar(medir_pagina(page)) == TipoPagina.VACIA


def test_plano_rotado_sigue_siendo_plano(pdfs):
    with pymupdf.open(pdfs["plano"]) as doc:
        doc[0].set_rotation(90)
        metricas = medir_pagina(doc[0])
        assert metricas.alto > metricas.ancho
        assert clasificar(metricas) == TipoPagina.PLANO


@pytest.mark.parametrize(
    ("ancho", "alto", "nombre"),
    [(595, 842, "A4"), (2384, 1684, "A1"), (612, 792, "Carta"), (2448, 1584, "ANSI D"), (500, 500, "176×176 mm")],
)
def test_formato_hoja(ancho, alto, nombre):
    assert formato_hoja(ancho, alto) == nombre
