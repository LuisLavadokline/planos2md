import dataclasses

import pytest

from planos2md import ocr
from planos2md.conversor import convertir_pdf
from planos2md.ruta_plano import corregir_ocr

CONFIG, _ = ocr.preparar()
requiere_ocr = pytest.mark.skipif(CONFIG is None, reason="Tesseract o sus idiomas no están instalados")


@pytest.fixture(scope="module")
def shx_md(pdfs):
    return convertir_pdf(pdfs["shx"], config_ocr=CONFIG)


@requiere_ocr
def test_escaneo_se_lee_como_documento(pdfs):
    resultado = convertir_pdf(pdfs["escaneado"], config_ocr=CONFIG)
    pagina = resultado.paginas[0]
    assert pagina.ocr
    assert "hormigón armado" in pagina.markdown
    assert "## Página 1 · Escaneada (OCR)" in resultado.markdown
    assert [str(a) for a in resultado.advertencias] == ["Texto por OCR, verificar cifras: p. 1"]


@requiere_ocr
def test_motor_incorporado_de_pymupdf_como_alternativa(pdfs):
    sin_ejecutable = dataclasses.replace(CONFIG, tesseract=None)
    resultado = convertir_pdf(pdfs["escaneado"], config_ocr=sin_ejecutable)
    assert "hormigón armado" in resultado.paginas[0].markdown


@requiere_ocr
def test_plano_shx_recupera_cajetin_y_notas(shx_md):
    md = shx_md.markdown
    assert "| PROYECTO | Puente Río Claro |" in md
    assert "| ESCALA | 1:100 |" in md
    assert shx_md.paginas[0].titulo == "E-201 — Planta de cimentación"
    assert "**NOTAS GENERALES:**" in md
    assert "2. Acero de refuerzo ASTM A615 Grado 60." in md


@requiere_ocr
def test_plano_shx_sin_ruido_de_recuadros(shx_md):
    assert "|||" not in shx_md.markdown


@requiere_ocr
def test_ocr_en_un_documento_mixto_solo_toca_la_pagina_escaneada(pdfs):
    resultado = convertir_pdf(pdfs["mixto"], config_ocr=CONFIG)
    assert [p.ocr for p in resultado.paginas] == [False] * 5 + [True]


def test_sin_ocr_queda_el_aviso(pdfs):
    resultado = convertir_pdf(pdfs["shx"])
    assert [str(a) for a in resultado.advertencias] == ["Sin texto (requiere OCR): p. 1"]
    assert "Requiere OCR" in resultado.markdown


@pytest.mark.parametrize(
    ("leido", "corregido"),
    [("@16@20", "Ø16@20"), ("@12@10 ", "Ø12@10 "), ("8@16", "8@16"), ("e@mail", "e@mail")],
)
def test_corrige_diametro_leido_como_arroba(leido, corregido):
    assert corregir_ocr(leido) == corregido


@requiere_ocr
def test_idioma_faltante_avisa_y_usa_los_demas():
    config, avisos = ocr.preparar("spa+zzz")
    assert config is not None and config.idiomas == "spa"
    assert "zzz" in str(avisos[0])


def test_sin_idiomas_disponibles_no_hay_ocr():
    config, avisos = ocr.preparar("zzz")
    assert config is None
    assert avisos
