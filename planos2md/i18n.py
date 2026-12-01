"""Idiomas de la interfaz (ventana y consola): inglés (por defecto) y español.

Los textos viven en `planos2md/locales/<código>.py` como diccionarios `clave -> texto`.
Se piden con `t("clave", dato=valor)`; si un texto falta en un idioma, se usa el inglés.

Los avisos y errores del motor se guardan como `Mensaje` (clave + datos) y se traducen
recién al mostrarlos: así, al cambiar de idioma con la ventana abierta, también cambian
los resultados que ya estaban en pantalla.

El `.md` generado tiene su propio idioma (`idioma_md()`), aparte del de la interfaz: el `.md`
lo lee Claude, no la persona, y alguien puede querer la ventana en español y el `.md` en inglés.
"""

import argparse
import json
import os
from pathlib import Path

from planos2md.locales import en, es

IDIOMAS = {"en": "English", "es": "Español"}
POR_DEFECTO = "en"
VARIABLE_ENTORNO = "PLANOS2MD_LANG"  # p. ej. PLANOS2MD_LANG=es (también acepta "es_ES", "es-MX")
VARIABLE_ENTORNO_MD = "PLANOS2MD_MD_LANG"  # idioma del .md generado
_CATALOGOS: dict[str, dict[str, str]] = {"en": en.TEXTOS, "es": es.TEXTOS}

_actual = POR_DEFECTO
_actual_md = POR_DEFECTO


def idioma() -> str:
    return _actual


def establecer(codigo: str) -> None:
    global _actual
    if codigo not in IDIOMAS:
        raise ValueError(f"Idioma no disponible: {codigo!r}. Opciones: {', '.join(IDIOMAS)}")
    _actual = codigo


def idioma_md() -> str:
    """El idioma en que se escribe el `.md` cuando quien convierte no pide otro."""
    return _actual_md


def establecer_md(codigo: str) -> None:
    global _actual_md
    if codigo not in IDIOMAS:
        raise ValueError(f"Idioma no disponible: {codigo!r}. Opciones: {', '.join(IDIOMAS)}")
    _actual_md = codigo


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
# Qué idioma usar al arrancar
# ---------------------------------------------------------------------- #


OPCIONES_IDIOMA = ("--idioma", "--language")


def separar_idioma(argv: list[str]) -> tuple[str | None, list[str]]:
    """Saca `--idioma XX` o `--language XX` (también con "=") de los argumentos y devuelve el código y el resto."""
    codigo, resto = None, []
    i = 0
    while i < len(argv):
        if argv[i] in OPCIONES_IDIOMA and i + 1 < len(argv):
            codigo = argv[i + 1]
            i += 2
            continue
        if argv[i].startswith(tuple(f"{o}=" for o in OPCIONES_IDIOMA)):
            codigo = argv[i].split("=", 1)[1]
        else:
            resto.append(argv[i])
        i += 1
    return codigo, resto


def normalizar(codigo: str | None) -> str | None:
    """"es", "ES", "es_ES" o "es-MX" -> "es"; None si no es un idioma disponible."""
    if not codigo:
        return None
    corto = codigo.strip().lower().replace("-", "_").split("_")[0]
    return corto if corto in IDIOMAS else None


def elegir_idioma(argumento: str | None = None) -> str:
    """El idioma al arrancar: `--idioma`, luego `PLANOS2MD_LANG`, luego el guardado y, si no, inglés.

    Un código desconocido se ignora y se pasa al siguiente.
    """
    return normalizar(argumento) or normalizar(os.environ.get(VARIABLE_ENTORNO)) or cargar_preferencia()


def elegir_idioma_md(argumento: str | None = None) -> str:
    """El idioma del `.md`: `--idioma-md`, luego `PLANOS2MD_MD_LANG`, luego el guardado y, si no, inglés.

    No depende del idioma de la interfaz.
    """
    return (
        normalizar(argumento)
        or normalizar(os.environ.get(VARIABLE_ENTORNO_MD))
        or cargar_preferencia(CLAVE_IDIOMA_MD)
    )


# ---------------------------------------------------------------------- #
# Línea de comandos
# ---------------------------------------------------------------------- #


class _FormatoAyuda(argparse.RawDescriptionHelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        return super().add_usage(usage, actions, groups, t("argparse.uso") if prefix is None else prefix)


def crear_parser(**opciones) -> argparse.ArgumentParser:
    """Un `ArgumentParser` con la ayuda en el idioma actual (uso, secciones y -h).

    Los mensajes de error propios de argparse ("the following arguments are required…")
    siguen en inglés: argparse no trae traducción al español.
    """
    parser = argparse.ArgumentParser(formatter_class=_FormatoAyuda, add_help=False, **opciones)
    parser._positionals.title = t("argparse.posicionales")
    parser._optionals.title = t("argparse.opciones")
    parser.add_argument("-h", "--help", action="help", help=t("argparse.ayuda"))
    return parser


def opcion(espanol: str, ingles: str) -> tuple[str, str]:
    """Los dos nombres de una opción ("--salida", "--output"), con el del idioma actual primero en la ayuda.

    Los dos funcionan siempre, sea cual sea el idioma: la skill y los scripts usan los nombres en español.
    """
    return (ingles, espanol) if idioma() == "en" else (espanol, ingles)


def agregar_opcion_idioma(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        *opcion(*OPCIONES_IDIOMA),
        dest="idioma",
        type=str.lower,
        choices=list(IDIOMAS),
        help=t("argparse.idioma", variable=VARIABLE_ENTORNO),
    )


def agregar_opcion_idioma_md(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        *opcion("--idioma-md", "--md-language"),
        dest="idioma_md",
        type=str.lower,
        choices=list(IDIOMAS),
        help=t("argparse.idioma_md", variable=VARIABLE_ENTORNO_MD),
    )


def preparar_consola(argv: list[str]) -> None:
    """Fija el idioma de un comando antes de armar su ayuda (que ya sale en ese idioma)."""
    establecer(elegir_idioma(separar_idioma(argv)[0]))


# ---------------------------------------------------------------------- #
# Preferencia guardada
# ---------------------------------------------------------------------- #


def archivo_config() -> Path:
    base = os.environ.get("APPDATA") or Path.home()
    return Path(base) / "planos2md" / "config.json"


CLAVE_IDIOMA = "idioma"  # idioma de la interfaz
CLAVE_IDIOMA_MD = "idioma_md"  # idioma del .md generado


def cargar_preferencia(clave: str = CLAVE_IDIOMA) -> str:
    """El idioma que el usuario eligió la última vez; inglés si no eligió o no se puede leer."""
    try:
        codigo = json.loads(archivo_config().read_text(encoding="utf-8")).get(clave)
    except (OSError, ValueError, AttributeError):
        return POR_DEFECTO
    return codigo if codigo in IDIOMAS else POR_DEFECTO


def guardar_preferencia(codigo: str, clave: str = CLAVE_IDIOMA) -> bool:
    """Recuerda el idioma elegido. Si no se puede escribir, sigue sin él (devuelve False)."""
    archivo = archivo_config()
    try:
        try:
            config = json.loads(archivo.read_text(encoding="utf-8"))
            if not isinstance(config, dict):
                config = {}
        except (OSError, ValueError):
            config = {}
        config[clave] = codigo
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
        return True
    except OSError:
        return False
