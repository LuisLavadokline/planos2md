import os
import time

import pymupdf
import pytest

from planos2md import recorte
from planos2md.cli import main
from planos2md.modelo import ErrorConversion
from tests import muestras


def _tamano(png):
    pix = pymupdf.Pixmap(str(png))
    return pix.width, pix.height


def test_recorta_alrededor_de_un_texto(pdfs, tmp_path):
    [r] = recorte.recortar(pdfs["plano"], pagina=1, buscar="NOTAS GENERALES", salida=tmp_path)
    assert r.archivo.exists() and r.pagina == 1
    ancho, alto = _tamano(r.archivo)
    assert (ancho, alto) == (r.ancho_px, r.alto_px)
    assert max(ancho, alto) <= recorte.MAX_PIXELES
    assert ancho * alto <= recorte.MAX_AREA_PIXELES * 1.01
    assert r.tokens <= 1600


def test_busca_en_todo_el_pdf_sin_pagina(pdfs, tmp_path):
    recortes = recorte.recortar(pdfs["juego"], buscar="NOTAS DE LOSA", salida=tmp_path)
    assert [r.pagina for r in recortes] == [1, 2, 3]


def test_zona_de_cuadricula_y_fracciones(pdfs, tmp_path):
    with pymupdf.open(pdfs["plano"]) as doc:
        page = doc[0]
        assert recorte.rect_de_zona(page, "A1") == pymupdf.Rect(0, 0, page.rect.width / 4, page.rect.height / 3)
        assert recorte.rect_de_zona(page, "d3").br == page.rect.br
        assert recorte.rect_de_zona(page, "0.5,0.5,1,1") == pymupdf.Rect(
            page.rect.width / 2, page.rect.height / 2, page.rect.width, page.rect.height
        )
        cajetin = recorte.rect_de_zona(page, "cajetin")
        assert cajetin.contains(page.search_for("E-201")[0])


@pytest.mark.parametrize("zona", ["E1", "A4", "1,0,0.5,1", "centro"])
def test_zona_no_valida(pdfs, zona):
    with pymupdf.open(pdfs["plano"]) as doc, pytest.raises(ErrorConversion):
        recorte.rect_de_zona(doc[0], zona)


def test_recorte_en_hoja_rotada(pdfs, tmp_path):
    rotado = tmp_path / "rotado.pdf"
    with pymupdf.open(pdfs["plano"]) as fuente, pymupdf.open() as doc:
        page = doc.new_page(width=fuente[0].rect.height, height=fuente[0].rect.width)
        page.show_pdf_page(page.rect, fuente, 0, rotate=90)
        page.set_rotation(90)
        doc.save(rotado)
    [r] = recorte.recortar(rotado, pagina=1, buscar="NOTAS GENERALES", salida=tmp_path)
    assert r.ancho_px > 100 and r.alto_px > 100  # antes de corregir las coordenadas salía vacío


def test_errores_claros(pdfs, tmp_path):
    with pytest.raises(ErrorConversion, match="no existe"):
        recorte.recortar(pdfs["plano"], pagina=5, zona="A1", salida=tmp_path)
    with pytest.raises(ErrorConversion, match="No se encontró"):
        recorte.recortar(pdfs["plano"], pagina=1, buscar="TEXTO INEXISTENTE", salida=tmp_path)
    with pytest.raises(ErrorConversion, match="página"):
        recorte.recortar(pdfs["plano"], zona="A1", salida=tmp_path)


def test_cli_de_recorte(pdfs, tmp_path, capsys):
    argumentos = [str(pdfs["plano"]), "--pagina", "1", "--zona", "cajetin", "--salida", str(tmp_path)]
    assert recorte.main(argumentos + ["--idioma", "es"]) == 0
    salida = capsys.readouterr().out
    assert "página 1" in salida and "tokens" in salida
    assert recorte.main([str(pdfs["plano"]), "--pagina", "1", "--zona", "Z9", "--idioma", "es"]) == 1
    assert "Zona no válida" in capsys.readouterr().err


def test_cli_de_recorte_en_ingles_por_defecto(pdfs, tmp_path, capsys):
    assert recorte.main([str(pdfs["plano"]), "--pagina", "1", "--zona", "titleblock", "--salida", str(tmp_path)]) == 0
    assert "\tpage 1\t" in capsys.readouterr().out
    assert recorte.main([str(pdfs["plano"]), "--pagina", "1", "--zona", "Z9"]) == 1
    assert "Invalid zone: “Z9”" in capsys.readouterr().err


def test_solo_nuevos_no_reconvierte(tmp_path):
    pdf = muestras.guardar(tmp_path, "plano.pdf", muestras.plano)
    assert main([str(pdf), "--solo-nuevos"]) == 0
    md = pdf.with_suffix(".md")
    primera = md.stat().st_mtime_ns
    time.sleep(0.05)
    assert main([str(pdf), "--solo-nuevos"]) == 0
    assert md.stat().st_mtime_ns == primera  # sin cambios en el PDF: no se reescribe
    os.utime(pdf, None)  # el PDF cambió después del .md
    time.sleep(0.05)
    assert main([str(pdf), "--solo-nuevos"]) == 0
    assert md.stat().st_mtime_ns > primera
