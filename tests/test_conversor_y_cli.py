import pytest

from planos2md.cli import main
from planos2md.lote import nombre_indice
from planos2md.conversor import convertir_pdf, parsear_paginas
from planos2md.modelo import ErrorConversion, TipoPagina
from tests import muestras


def test_memoria_queda_limpia(pdfs):
    md = convertir_pdf(pdfs["memoria"]).markdown
    assert md.startswith('---\nfuente: "memoria.pdf"\npaginas: 4\n')
    assert "Página 2 de 4" not in md.split("---", 2)[2]
    assert "## Página 3\n\n3. CAPÍTULO 3" in md
    assert "| Peso propio | 25.0 | kN/m3 |" in md


def test_documento_mixto_va_por_rutas_distintas(pdfs):
    resultado = convertir_pdf(pdfs["mixto"])
    tipos = [p.tipo for p in resultado.paginas]
    assert tipos == [TipoPagina.TEXTO] * 4 + [TipoPagina.PLANO, TipoPagina.ESCANEADO]
    assert "## Página 5 · Plano · E-201 — Planta de cimentación" in resultado.markdown
    assert [str(a) for a in resultado.advertencias] == ["Sin texto (requiere OCR): p. 6"]


def test_juego_de_planos_deja_lo_comun_una_sola_vez(pdfs):
    resultado = convertir_pdf(pdfs["juego"])
    md = resultado.markdown
    comun, laminas = md.split("## Página 1", 1)
    assert "## Común a todas las láminas" in comun
    assert "| PROYECTO | Puente Río Claro |" in comun
    assert "**NOTAS GENERALES:**" in comun
    assert md.count("Puente Río Claro") == 1
    # Lo propio de cada lámina queda en su página.
    for n in (1, 2, 3):
        assert f"| PLANO N° | E-20{n} |" in laminas
    assert [p.titulo for p in resultado.paginas] == [f"E-20{n} — Planta de cimentación" for n in (1, 2, 3)]


def test_rango_de_paginas(pdfs):
    resultado = convertir_pdf(pdfs["mixto"], paginas="5")
    assert [p.numero for p in resultado.paginas] == [5]
    assert 'paginas_convertidas: "5"' in resultado.markdown


def test_modo_documento_fuerza_ruta_de_texto(pdfs):
    resultado = convertir_pdf(pdfs["plano"], modo="documento")
    assert resultado.paginas[0].tipo == TipoPagina.TEXTO


@pytest.mark.parametrize(("rango", "esperado"), [("1-3,7", [0, 1, 2, 6]), ("8-", [7, 8, 9]), ("2, 2", [1])])
def test_parsear_paginas(rango, esperado):
    assert parsear_paginas(rango, 10) == esperado


@pytest.mark.parametrize("rango", ["a-b", "20-30"])
def test_parsear_paginas_invalidas(rango):
    with pytest.raises(ErrorConversion):
        parsear_paginas(rango, 10)


def test_pdf_protegido_da_mensaje_claro(tmp_path):
    with pytest.raises(ErrorConversion, match="contraseña"):
        convertir_pdf(muestras.generar_protegido(tmp_path))


def test_archivo_que_no_es_pdf(tmp_path):
    falso = tmp_path / "falso.pdf"
    falso.write_text("no soy un pdf")
    with pytest.raises(ErrorConversion, match="dañado"):
        convertir_pdf(falso)


def test_cli_convierte_carpeta_y_crea_indice(pdfs, tmp_path):
    carpeta = pdfs["memoria"].parent
    salida = tmp_path / "md"
    assert main([str(carpeta), "-o", str(salida)]) == 0
    convertidos = sorted(p.name for p in (salida / carpeta.name).glob("*.md"))
    assert convertidos == ["escaneado.md", "juego_planos.md", "memoria.md", "mixto.md", "plano.md", "plano_shx.md"]
    indice = (salida / nombre_indice("es")).read_text(encoding="utf-8")
    assert f"[plano.pdf]({carpeta.name}/plano.md)" in indice
    assert "E-201 — Planta de cimentación" in indice


def test_cli_informa_errores_sin_cortar_el_lote(pdfs, tmp_path):
    protegido = muestras.generar_protegido(tmp_path / "protegido")
    assert main([str(protegido), str(pdfs["plano"]), "-o", str(tmp_path / "md")]) == 1
    assert (tmp_path / "md" / "plano.md").exists()
    assert not (tmp_path / "md" / "protegido.md").exists()
