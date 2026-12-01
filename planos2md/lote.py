"""Conversión por lotes: qué PDFs convertir, dónde guardar y el índice final.

Lo comparten la línea de comandos y la ventana, para que ambas den el mismo resultado.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from planos2md import i18n
from planos2md.conversor import Modo, convertir_pdf
from planos2md.i18n import Mensaje, traducir
from planos2md.modelo import ErrorConversion, ResultadoDocumento
from planos2md.ocr import ConfigOCR
from planos2md.optimizador import estimar_tokens

# El índice del lote se llama según el idioma del .md.
NOMBRES_INDICE = {"en": "INDEX.md", "es": "INDICE.md"}


@dataclass
class Trabajo:
    pdf: Path
    destino: Path


@dataclass
class Resumen:
    trabajo: Trabajo
    resultado: ResultadoDocumento | None = None
    error: Mensaje | str | None = None


def buscar_trabajos(entradas: list[Path], salida: Path | None) -> tuple[list[Trabajo], list[Mensaje]]:
    """Los PDFs a convertir (las carpetas se recorren con subcarpetas) y los problemas encontrados."""
    trabajos: list[Trabajo] = []
    problemas: list[Mensaje] = []
    for entrada in entradas:
        if entrada.is_dir():
            pdfs = sorted(p for p in entrada.rglob("*") if p.suffix.lower() == ".pdf" and p.is_file())
            if not pdfs:
                problemas.append(Mensaje("problema.carpeta_sin_pdfs", carpeta=str(entrada)))
            for pdf in pdfs:
                base = salida / entrada.name / pdf.relative_to(entrada) if salida else pdf
                trabajos.append(Trabajo(pdf, base.with_suffix(".md")))
        elif entrada.is_file() and entrada.suffix.lower() == ".pdf":
            base = salida / entrada.name if salida else entrada
            trabajos.append(Trabajo(entrada, base.with_suffix(".md")))
        elif entrada.exists():
            problemas.append(Mensaje("problema.no_es_pdf", ruta=str(entrada)))
        else:
            problemas.append(Mensaje("problema.no_existe", ruta=str(entrada)))
    return trabajos, problemas


def nombre_indice(idioma: str | None = None) -> str:
    return NOMBRES_INDICE[idioma or i18n.idioma_md()]


def idioma_de_md(ruta: Path) -> str | None:
    """El idioma de un .md generado por planos2md, por la primera clave de su cabecera ("source:" o "fuente:")."""
    try:
        with ruta.open(encoding="utf-8") as archivo:
            archivo.readline()  # ---
            clave = archivo.readline().split(":", 1)[0]
    except (OSError, UnicodeDecodeError):
        return None
    return next((codigo for codigo in i18n.IDIOMAS if traducir("md.yaml_fuente", codigo) == clave), None)


def esta_al_dia(trabajo: Trabajo, idioma: str | None = None) -> bool:
    """El .md existe, es posterior al PDF y está en el idioma pedido: no hace falta volver a convertir."""
    if not trabajo.destino.exists() or trabajo.destino.stat().st_mtime < trabajo.pdf.stat().st_mtime:
        return False
    return idioma_de_md(trabajo.destino) in (idioma or i18n.idioma_md(), None)


def convertir_trabajo(
    trabajo: Trabajo,
    modo: Modo = "auto",
    paginas: str | None = None,
    config_ocr: ConfigOCR | None = None,
    al_avanzar: Callable[[int, int], None] | None = None,
    idioma: str | None = None,
) -> Resumen:
    """Convierte un PDF y guarda su .md. Nunca lanza: los errores quedan en el resumen."""
    resumen = Resumen(trabajo)
    try:
        resumen.resultado = convertir_pdf(
            trabajo.pdf, modo=modo, paginas=paginas, config_ocr=config_ocr, al_avanzar=al_avanzar, idioma=idioma
        )
        trabajo.destino.parent.mkdir(parents=True, exist_ok=True)
        trabajo.destino.write_text(resumen.resultado.markdown, encoding="utf-8")
    except ErrorConversion as exc:
        resumen.error = exc.mensaje
    except Exception as exc:  # no frenar un lote entero por un archivo raro
        resumen.error = Mensaje("error.inesperado", detalle=str(exc))
    return resumen


def tipos_texto(resultado: ResultadoDocumento, idioma: str | None = None) -> str:
    """"4 texto, 1 plano", en el idioma pedido (por defecto, el de la interfaz)."""
    return ", ".join(f"{n} {t.etiqueta_en(idioma).lower()}" for t, n in resultado.conteo_tipos().items())


def _en(mensaje: Mensaje | str, idioma: str) -> str:
    return mensaje.texto(idioma) if isinstance(mensaje, Mensaje) else mensaje


def carpeta_comun(rutas: list[Path]) -> Path:
    comun = rutas[0].parent
    for ruta in rutas[1:]:
        while not ruta.is_relative_to(comun):
            comun = comun.parent
    return comun


def escribir_indice(carpeta: Path, resumenes: list[Resumen], idioma: str | None = None) -> Path:
    """El índice del lote, en `idioma` (por defecto, el de los .md convertidos)."""
    idioma = idioma or next((r.resultado.idioma for r in resumenes if r.resultado), None) or i18n.idioma_md()
    filas = [traducir("md.indice_titulo", idioma), "", traducir("md.indice_cabecera", idioma), "|---|---|---|---|---|---|"]
    for r in resumenes:
        destino = r.trabajo.destino
        enlace = destino.relative_to(carpeta).as_posix() if destino.is_relative_to(carpeta) else destino.as_posix()
        if r.resultado is None:
            error = traducir("md.indice_error", idioma, {"detalle": _en(r.error, idioma)})
            filas.append(f"| {r.trabajo.pdf.name} | – | – | – | – | {error} |")
            continue
        res = r.resultado
        planos = "; ".join(p.titulo for p in res.paginas if p.titulo) or "–"
        filas.append(
            f"| [{r.trabajo.pdf.name}]({enlace.replace(' ', '%20')}) | {res.total_paginas} | "
            f"{tipos_texto(res, idioma)} | {planos.replace('|', '/')} | {estimar_tokens(res.markdown):,} | "
            f"{'; '.join(a.texto(idioma) for a in res.advertencias) or '–'} |"
        )
    indice = carpeta / nombre_indice(idioma)
    indice.write_text("\n".join(filas) + "\n", encoding="utf-8")
    _quitar_indices_de_otro_idioma(carpeta, idioma)
    return indice


def _quitar_indices_de_otro_idioma(carpeta: Path, idioma: str) -> None:
    """Borra el índice del otro idioma (p. ej. un INDEX.md viejo al convertir en español), para que no quede
    uno desactualizado al lado del nuevo. Solo si lo generó planos2md: se reconoce por su título."""
    for codigo, nombre in NOMBRES_INDICE.items():
        viejo = carpeta / nombre
        if codigo == idioma or not viejo.is_file():
            continue
        try:
            with viejo.open(encoding="utf-8") as archivo:
                titulo = archivo.readline().rstrip("\n")
            if titulo == traducir("md.indice_titulo", codigo):
                viejo.unlink()
        except (OSError, UnicodeDecodeError):
            pass  # si no se puede leer o borrar, se deja como está


def cerrar_lote(resumenes: list[Resumen], salida: Path | None, idioma: str | None = None) -> Path | None:
    """Escribe el INDEX.md (o INDICE.md) cuando se convirtió más de un PDF. Devuelve su ruta."""
    if len(resumenes) < 2:
        return None
    carpeta = salida or carpeta_comun([r.trabajo.destino for r in resumenes])
    return escribir_indice(carpeta, resumenes, idioma)
