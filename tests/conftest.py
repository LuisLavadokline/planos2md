import pytest

from tests import muestras


@pytest.fixture(scope="session")
def pdfs(tmp_path_factory):
    return muestras.generar_todas(tmp_path_factory.mktemp("muestras"))
