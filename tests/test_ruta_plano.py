import pymupdf
import pytest

from planos2md import ruta_plano
from planos2md.ruta_plano import es_cota


@pytest.fixture(params=[False, True], ids=["normal", "rotado"])
def plano_md(request, pdfs):
    with pymupdf.open(pdfs["plano"]) as fuente:
        if not request.param:
            return ruta_plano.convertir_pagina(fuente[0])
        # Como exporta AutoCAD a veces: hoja vertical con /Rotate 90 que se ve apaisada.
        with pymupdf.open() as doc:
            page = doc.new_page(width=fuente[0].rect.height, height=fuente[0].rect.width)
            page.show_pdf_page(page.rect, fuente, 0, rotate=90)
            page.set_rotation(90)
            return ruta_plano.convertir_pagina(page)


def test_cajetin_empareja_etiquetas_y_valores(plano_md):
    md = plano_md.markdown
    assert "| PLANO N° | E-201 |" in md
    assert "| ESCALA | 1:100 |" in md
    assert "| DIBUJÓ | J. Pérez |" in md
    assert "| CONTENIDO | Planta de cimentación |" in md  # valor en dos líneas debajo de la etiqueta
    assert "| ACME PROJECT NUMBER | 24903.000 |" in md


def test_marco_de_la_hoja_no_es_una_tabla(plano_md):
    tablas = plano_md.markdown.split("### Tablas")[1].split("###")[0]
    assert "C-1" not in tablas and "NOTAS" not in tablas


def test_titulo_del_plano(plano_md):
    assert plano_md.titulo == "E-201 — Planta de cimentación"


def test_notas_unen_lineas_cortadas(plano_md):
    md = plano_md.markdown
    assert "**NOTAS GENERALES:**" in md
    assert "1. Hormigón de fundaciones f'c = 25 MPa, salvo indicación contraria en los detalles." in md
    assert "4. Cotas en metros, salvo indicación." in md


def test_notas_con_sangria_francesa(plano_md):
    assert (
        "**NOTAS DE LOSA:**\n"
        "1. Losa maciza de 20 cm con malla superior e inferior Ø12@20.\n"
        "2. Ver detalle típico de bordes."
    ) in plano_md.markdown


def test_tabla_de_armado(plano_md):
    assert "| Z-1 | 8Ø16 | Ø10@15 |" in plano_md.markdown


def test_repetidos_se_resumen_con_conteo(plano_md):
    md = plano_md.markdown
    assert "C-1 (×88)" in md
    assert "Ø16@20 (×29)" in md
    assert md.count("C-1") == 1


def test_titulo_de_vista_y_textos_del_cajetin_no_se_mezclan(plano_md):
    md = plano_md.markdown
    assert "### Títulos de vistas\n\n- PLANTA DE CIMENTACIÓN" in md
    notas = md.split("### Notas y textos")[1].split("###")[0]
    assert "Puente Río Claro" not in notas


@pytest.mark.parametrize("texto", ["3.50", "2,75 m", "Ø12@20", "4Ø16", "N+0.00", "NPT +3.20", "12'-6\"", "1:50", "2%", "(5.20)"])
def test_reconoce_cotas(texto):
    assert es_cota(texto)


@pytest.mark.parametrize("texto", ["C-1", "VIGA V-101", "DORMITORIO", "Ver detalle 3", "NOTAS"])
def test_no_confunde_textos_con_cotas(texto):
    assert not es_cota(texto)
