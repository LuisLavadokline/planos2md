import pytest

from planos2md import i18n
from tests import muestras


@pytest.fixture(scope="session")
def pdfs(tmp_path_factory):
    return muestras.generar_todas(tmp_path_factory.mktemp("muestras"))


@pytest.fixture(autouse=True)
def idioma_es(tmp_path_factory, monkeypatch):
    """Las pruebas comparan textos en español y nunca tocan la preferencia real del usuario.

    También el `.md` sale en español (la variable cubre también la consola, que la lee al arrancar).
    Las pruebas del idioma por defecto quitan la variable.
    """
    config = tmp_path_factory.mktemp("config") / "config.json"
    monkeypatch.setattr(i18n, "archivo_config", lambda: config)
    monkeypatch.delenv(i18n.VARIABLE_ENTORNO, raising=False)
    monkeypatch.setenv(i18n.VARIABLE_ENTORNO_MD, "es")
    anterior, anterior_md = i18n.idioma(), i18n.idioma_md()
    i18n.establecer("es")
    i18n.establecer_md("es")
    yield
    i18n.establecer(anterior)
    i18n.establecer_md(anterior_md)
