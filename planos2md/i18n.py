"""Idiomas de la interfaz: inglés (por defecto) y español.

Los textos viven en `planos2md/locales/<código>.py` como diccionarios `clave -> texto`.
Se piden con `t("clave", dato=valor)`; si un texto falta en un idioma, se usa el inglés.

Los avisos y errores del motor se guardan como `Mensaje` (clave + datos) y se traducen
recién al mostrarlos: así, al cambiar de idioma con la ventana abierta, también cambian
los resultados que ya estaban en pantalla.
"""

import json
import os
from pathlib import Path

from planos2md.locales import en, es

IDIOMAS = {"en": "English", "es": "Español"}
POR_DEFECTO = "en"
_CATALOGOS: dict[str, dict[str, str]] = {"en": en.TEXTOS, "es": es.TEXTOS}

_actual = POR_DEFECTO


def idioma() -> str:
    return _actual


def establecer(codigo: str) -> None:
    global _actual
    if codigo not in IDIOMAS:
        raise ValueError(f"Idioma no disponible: {codigo!r}. Opciones: {', '.join(IDIOMAS)}")
    _actual = codigo


def catalogo(codigo: str) -> dict[str, str]:
    return _CATALOGOS[codigo]


def traducir(clave: str, codigo: str | None = None, datos: dict | None = None) -> str:
    """El texto de `clave` en el idioma `codigo` (por defecto, el actual), con los datos insertados."""
    texto = _CATALOGOS.get(codigo or _actual, {}).get(clave) or _CATALOGOS[POR_DEFECTO].get(clave)
    if texto is None:  # no debería pasar: las pruebas revisan que todas las claves existan
        return clave
    return texto.format(**datos) if datos else texto


def t(clave: str, **datos) -> str:
    return traducir(clave, None, datos)


class Mensaje:
    """Un aviso o error para el usuario, sin idioma fijo: se traduce al convertirlo en texto."""

    __slots__ = ("clave", "datos")

    def __init__(self, clave: str, **datos):
        self.clave = clave
        self.datos = datos

    def texto(self, codigo: str | None = None) -> str:
        return traducir(self.clave, codigo, self.datos)

    def __str__(self) -> str:
        return self.texto()

    def __repr__(self) -> str:
        datos = "".join(f", {k}={v!r}" for k, v in self.datos.items())
        return f"Mensaje({self.clave!r}{datos})"

    def __eq__(self, otro: object) -> bool:
        return isinstance(otro, Mensaje) and (self.clave, self.datos) == (otro.clave, otro.datos)

    __hash__ = None


# ---------------------------------------------------------------------- #
# Preferencia guardada
# ---------------------------------------------------------------------- #


def archivo_config() -> Path:
    base = os.environ.get("APPDATA") or Path.home()
    return Path(base) / "planos2md" / "config.json"


def cargar_preferencia() -> str:
    """El idioma que el usuario eligió la última vez; inglés si no eligió o no se puede leer."""
    try:
        codigo = json.loads(archivo_config().read_text(encoding="utf-8")).get("idioma")
    except (OSError, ValueError, AttributeError):
        return POR_DEFECTO
    return codigo if codigo in IDIOMAS else POR_DEFECTO


def guardar_preferencia(codigo: str) -> bool:
    """Recuerda el idioma elegido. Si no se puede escribir, sigue sin él (devuelve False)."""
    archivo = archivo_config()
    try:
        try:
            config = json.loads(archivo.read_text(encoding="utf-8"))
            if not isinstance(config, dict):
                config = {}
        except (OSError, ValueError):
            config = {}
        config["idioma"] = codigo
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
        return True
    except OSError:
        return False
