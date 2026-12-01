import re
import string
from pathlib import Path

import pytest

from planos2md import i18n
from planos2md.conversor import convertir_pdf
from planos2md.i18n import Mensaje, t
from planos2md.lote import buscar_trabajos, convertir_trabajo
from planos2md.modelo import ErrorConversion, TipoPagina

CODIGO = Path(__file__).parent.parent / "planos2md"


def _marcadores(texto: str) -> set[str]:
    return {nombre for _, nombre, _, _ in string.Formatter().parse(texto) if nombre}


def test_los_catalogos_tienen_las_mismas_claves_y_marcadores():
    en, es = i18n.catalogo("en"), i18n.catalogo("es")
    assert set(en) == set(es)
    for clave in en:
        assert _marcadores(en[clave]) == _marcadores(es[clave]), clave


def test_todas_las_claves_usadas_en_el_codigo_existen():
    usadas = set()
    for archivo in CODIGO.rglob("*.py"):
        if archivo.parent.name == "locales":
            continue
        fuente = archivo.read_text(encoding="utf-8")
        usadas |= set(re.findall(r"""["']((?:fila|tabla|tipo|aviso|error|estado|boton|opcion|zona|ventana|dialogo|ocr|problema|cli|recorte|argparse)\.[a-z_]+)["']""", fuente))
    usadas |= {f"tipo.{tipo.value}" for tipo in TipoPagina}
    faltan = usadas - set(i18n.catalogo("en"))
    assert not faltan
    assert len(usadas) > 100  # la búsqueda encontró las claves


def test_el_idioma_por_defecto_es_ingles():
    assert i18n.POR_DEFECTO == "en"


def test_mensaje_se_traduce_al_mostrarlo():
    aviso = Mensaje("aviso.sin_texto", paginas="1-3")
    i18n.establecer("en")
    assert str(aviso) == "No text (OCR required): p. 1-3"
    i18n.establecer("es")
    assert str(aviso) == "Sin texto (requiere OCR): p. 1-3"
    assert aviso.texto("en") == "No text (OCR required): p. 1-3"
    assert aviso == Mensaje("aviso.sin_texto", paginas="1-3")


def test_idioma_desconocido():
    with pytest.raises(ValueError):
        i18n.establecer("fr")


def test_falta_en_espanol_usa_ingles(monkeypatch):
    monkeypatch.setitem(i18n.catalogo("en"), "prueba.solo_ingles", "Only in English")
    assert t("prueba.solo_ingles") == "Only in English"


def test_preferencia_se_guarda_y_se_lee():
    assert i18n.cargar_preferencia() == "en"  # sin elección guardada
    assert i18n.guardar_preferencia("es")
    assert i18n.cargar_preferencia() == "es"


@pytest.mark.parametrize("contenido", ["{no es json", '["es"]', '{"idioma": "fr"}'])
def test_preferencia_dañada_abre_en_ingles(contenido):
    archivo = i18n.archivo_config()
    archivo.write_text(contenido, encoding="utf-8")
    assert i18n.cargar_preferencia() == "en"
    assert i18n.guardar_preferencia("es")  # y se puede volver a guardar encima
    assert i18n.cargar_preferencia() == "es"


def test_errores_del_motor_en_el_idioma_de_la_interfaz(tmp_path):
    roto = tmp_path / "roto.pdf"
    roto.write_text("no es un pdf")
    i18n.establecer("en")
    with pytest.raises(ErrorConversion, match="damaged"):
        convertir_pdf(roto)
    trabajos, problemas = buscar_trabajos([roto, tmp_path / "no_existe.pdf"], None)
    assert str(problemas[0]) == f"“{tmp_path / 'no_existe.pdf'}” does not exist."
    resumen = convertir_trabajo(trabajos[0])
    assert "damaged" in str(resumen.error)
    i18n.establecer("es")
    assert "dañado" in str(resumen.error)  # el mismo resultado, ya traducido


def test_el_md_sigue_en_espanol_con_la_interfaz_en_ingles(pdfs):
    i18n.establecer("en")
    resultado = convertir_pdf(pdfs["mixto"])
    assert [str(a) for a in resultado.advertencias] == ["No text (OCR required): p. 6"]
    assert "## Página 6 · Escaneada" in resultado.markdown
    assert '  - "Sin texto (requiere OCR): p. 6"' in resultado.markdown
    assert "Requiere OCR" in resultado.markdown


# ---------------------------------------------------------------------- #
# Idioma al arrancar y consola
# ---------------------------------------------------------------------- #


def test_separar_idioma_de_los_argumentos():
    assert i18n.separar_idioma(["--idioma", "es", "a.pdf"]) == ("es", ["a.pdf"])
    assert i18n.separar_idioma(["a.pdf", "--idioma=en"]) == ("en", ["a.pdf"])
    assert i18n.separar_idioma(["a.pdf", "b.pdf"]) == (None, ["a.pdf", "b.pdf"])


@pytest.mark.parametrize("codigo, esperado", [("es", "es"), ("ES", "es"), ("es_ES", "es"), ("en-US", "en"), ("fr", None), ("", None)])
def test_normalizar(codigo, esperado):
    assert i18n.normalizar(codigo) == esperado


def test_orden_para_elegir_el_idioma(monkeypatch):
    assert i18n.elegir_idioma() == "en"  # nada configurado
    i18n.guardar_preferencia("es")
    assert i18n.elegir_idioma() == "es"  # lo elegido en la ventana
    monkeypatch.setenv(i18n.VARIABLE_ENTORNO, "en_US")
    assert i18n.elegir_idioma() == "en"  # la variable gana a la preferencia
    assert i18n.elegir_idioma("es") == "es"  # y el argumento gana a todo
    assert i18n.elegir_idioma("fr") == "en"  # un código desconocido se ignora


def test_ayuda_de_la_consola_en_cada_idioma(capsys):
    from planos2md import cli

    with pytest.raises(SystemExit):
        cli.main(["--help"])
    ayuda = capsys.readouterr().out
    assert ayuda.startswith("usage: planos2md")
    assert "positional arguments" in ayuda and "Examples:" in ayuda and "PDF_OR_FOLDER" in ayuda
    assert "--idioma {en,es}" in ayuda

    with pytest.raises(SystemExit):
        cli.main(["--help", "--idioma", "es"])
    ayuda = capsys.readouterr().out
    assert ayuda.startswith("uso: planos2md")
    assert "argumentos" in ayuda and "Ejemplos:" in ayuda and "muestra esta ayuda y termina" in ayuda


def test_consola_en_ingles_por_defecto_y_con_la_variable(pdfs, tmp_path, capsys, monkeypatch):
    from planos2md import cli

    monkeypatch.setenv("COLUMNS", "400")  # que rich no parta la tabla en varias líneas
    salida = tmp_path / "md"
    assert cli.main([str(pdfs["mixto"]), "--sin-ocr", "-o", str(salida)]) == 0
    texto = capsys.readouterr().out
    assert "Conversion results" in texto and "No text (OCR required): p. 6" in texto
    assert cli.main([str(pdfs["mixto"]), "--sin-ocr", "-o", str(salida), "--solo-nuevos"]) == 0
    assert "Unchanged:" in capsys.readouterr().out

    monkeypatch.setenv(i18n.VARIABLE_ENTORNO, "es")
    assert cli.main([str(pdfs["mixto"]), "--sin-ocr", "-o", str(salida), "--solo-nuevos"]) == 0
    assert "Sin cambios:" in capsys.readouterr().out
    # El .md sigue en español sea cual sea el idioma de la consola.
    assert "## Página 6 · Escaneada" in (salida / "mixto.md").read_text(encoding="utf-8")


def test_idioma_no_valido_en_la_consola():
    from planos2md import cli

    with pytest.raises(SystemExit) as salida:
        cli.main(["a.pdf", "--idioma", "fr"])
    assert salida.value.code == 2
