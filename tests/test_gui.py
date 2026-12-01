import shutil
import time

import pytest

from planos2md import gui, i18n
from planos2md.lote import buscar_trabajos, cerrar_lote, convertir_trabajo, nombre_indice


@pytest.fixture
def app():
    try:
        raiz = gui.crear_raiz()
    except Exception as exc:  # sin pantalla (p. ej. un servidor de integración continua)
        pytest.skip(f"Tk no disponible: {exc}")
    raiz.withdraw()
    aplicacion = gui.Aplicacion(raiz)
    yield aplicacion
    raiz.destroy()


def _esperar(app, limite_s: float = 120) -> None:
    fin = time.time() + limite_s
    while time.time() < fin:
        app.raiz.update()
        if app.pendientes == 0 and app.conversor.lotes.empty() and app.estado.cget("text").startswith("Listo"):
            return
        time.sleep(0.05)
    raise TimeoutError("la ventana no terminó de convertir")


def _estados(app) -> dict[str, str]:
    return {app.tabla.item(f, "text"): app.tabla.set(f, "estado") for f in app.tabla.get_children()}


def test_ventana_convierte_lo_que_se_suelta(app, pdfs, tmp_path):
    for nombre in ("memoria", "plano"):
        shutil.copy(pdfs[nombre], tmp_path)
    app.usar_ocr.set(False)
    app.encolar([tmp_path])
    _esperar(app)
    assert _estados(app) == {"memoria.pdf": "✔ Listo", "plano.pdf": "✔ Listo"}
    assert (tmp_path / "memoria.md").exists() and (tmp_path / "plano.md").exists()
    assert app.estado.cget("text") == f"Listo. Se creó {nombre_indice('es')} en «{tmp_path.name}»."
    assert str(app.boton_md.cget("state")) == "normal"  # queda seleccionado el primero


def test_ventana_muestra_errores_sin_cortar_el_lote(app, pdfs, tmp_path):
    shutil.copy(pdfs["plano"], tmp_path)
    (tmp_path / "roto.pdf").write_text("no es un pdf")
    app.usar_ocr.set(False)
    app.encolar([tmp_path / "roto.pdf", tmp_path / "plano.pdf"])
    _esperar(app)
    estados = _estados(app)
    assert estados["roto.pdf"].startswith("✖") and "dañado" in estados["roto.pdf"]
    assert estados["plano.pdf"] == "✔ Listo"


def test_guardar_en_otra_carpeta(app, pdfs, tmp_path):
    salida = tmp_path / "salida"
    app.guardar_junto.set(False)
    app.carpeta_salida = salida
    app.usar_ocr.set(False)
    app.encolar([pdfs["plano"]])
    _esperar(app)
    assert (salida / "plano.md").exists()


def test_lote_un_solo_pdf_no_crea_indice(pdfs, tmp_path):
    shutil.copy(pdfs["plano"], tmp_path)
    trabajos, problemas = buscar_trabajos([tmp_path / "plano.pdf"], None)
    assert problemas == []
    resumen = convertir_trabajo(trabajos[0])
    assert resumen.error is None and trabajos[0].destino.exists()
    assert cerrar_lote([resumen], None) is None


def test_lote_informa_lo_que_no_es_pdf(tmp_path):
    (tmp_path / "notas.txt").write_text("x")
    vacia = tmp_path / "vacia"
    vacia.mkdir()
    trabajos, problemas = buscar_trabajos([tmp_path / "notas.txt", vacia, tmp_path / "no_existe.pdf"], None)
    assert trabajos == []
    assert len(problemas) == 3


def test_cambiar_idioma_repinta_la_ventana_y_los_resultados(app, pdfs, tmp_path):
    shutil.copy(pdfs["plano"], tmp_path)
    shutil.copy(pdfs["mixto"], tmp_path)
    app.usar_ocr.set(False)
    app.encolar([tmp_path])
    _esperar(app)
    assert _estados(app)["mixto.pdf"] == "⚠ Sin texto (requiere OCR): p. 6"

    app.cambiar_idioma("en")
    assert app.raiz.title() == "planos2md — PDF to Markdown"
    assert app.tabla.heading("estado", "text") == "Status"
    assert app.boton_md.cget("text") == "Open .md"
    assert app.estado.cget("text") == f"Done. {nombre_indice('es')} was created in “{tmp_path.name}”."
    assert _estados(app) == {"mixto.pdf": "⚠ No text (OCR required): p. 6", "plano.pdf": "✔ Done"}
    fila = app.filas[tmp_path / "mixto.pdf"]
    assert app.tabla.set(fila, "contenido") == "4 text, 1 drawing, 1 scanned"
    assert app.selector_idioma.get() == "English"
    assert i18n.cargar_preferencia() == "en"  # se recuerda para la próxima vez
    # El .md no cambia de idioma.
    assert "## Página 6 · Escaneada" in (tmp_path / "mixto.md").read_text(encoding="utf-8")

    app.cambiar_idioma("es")
    assert app.tabla.heading("estado", "text") == "Estado"
    assert _estados(app)["plano.pdf"] == "✔ Listo"



def test_idioma_del_md_se_elige_aparte(app, pdfs, tmp_path):
    shutil.copy(pdfs["plano"], tmp_path)
    shutil.copy(pdfs["mixto"], tmp_path)
    app.usar_ocr.set(False)
    assert app.selector_idioma_md.get() == "Español"  # fijado en conftest
    app.cambiar_idioma_md("en")
    app.encolar([tmp_path])
    _esperar(app)
    assert "## Page 6 · Scanned" in (tmp_path / "mixto.md").read_text(encoding="utf-8")
    assert app.estado.cget("text") == f"Listo. Se creó INDEX.md en «{tmp_path.name}»."  # la ventana sigue en español
    assert i18n.cargar_preferencia(i18n.CLAVE_IDIOMA_MD) == "en"
    assert i18n.cargar_preferencia() == "en"  # nada guardado para la interfaz: el valor por defecto
    assert i18n.idioma() == "es"
