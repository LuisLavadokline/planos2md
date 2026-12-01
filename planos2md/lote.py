"""Conversión por lotes: qué PDFs convertir, dónde guardar y el índice final.

Lo comparten la línea de comandos y la ventana, para que ambas den el mismo resultado.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from planos2md.conversor import IDIOMA_MARKDOWN, Modo, convertir_pdf
from planos2md.i18n import Mensaje
from planos2md.modelo import ErrorConversion, ResultadoDocumento
from planos2md.ocr import ConfigOCR
from planos2md.optimizador import estimar_tokens

NOMBRE_INDICE = "INDICE.md"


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


def esta_al_dia(trabajo: Trabajo) -> bool:
    """El .md existe y es posterior al PDF: no hace falta volver a convertir."""
    return trabajo.destino.exists() and trabajo.destino.stat().st_mtime >= trabajo.pdf.stat().st_mtime


def convertir_trabajo(
    trabajo: Trabajo,
    modo: Modo = "auto",
    paginas: str | None = None,
    config_ocr: ConfigOCR | None = None,
    al_avanzar: Callable[[int, int], None] | None = None,
) -> Resumen:
    """Convierte un PDF y guarda su .md. Nunca lanza: los errores quedan en el resumen."""
    resumen = Resumen(trabajo)
    try:
        resumen.resultado = convertir_pdf(
            trabajo.pdf, modo=modo, paginas=paginas, config_ocr=config_ocr, al_avanzar=al_avanzar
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


def escribir_indice(carpeta: Path, resumenes: list[Resumen]) -> Path:
    filas = [
        "# Índice de documentos convertidos",
        "",
        "| Documento | Páginas | Contenido | Planos | Tokens ≈ | Avisos |",
        "|---|---|---|---|---|---|",
    ]
    for r in resumenes:
        destino = r.trabajo.destino
        enlace = destino.relative_to(carpeta).as_posix() if destino.is_relative_to(carpeta) else destino.as_posix()
        if r.resultado is None:
            filas.append(f"| {r.trabajo.pdf.name} | – | – | – | – | Error: {_en(r.error, IDIOMA_MARKDOWN)} |")
            continue
        res = r.resultado
        planos = "; ".join(p.titulo for p in res.paginas if p.titulo) or "–"
        filas.append(
            f"| [{r.trabajo.pdf.name}]({enlace.replace(' ', '%20')}) | {res.total_paginas} | "
            f"{tipos_texto(res, IDIOMA_MARKDOWN)} | {planos.replace('|', '/')} | {estimar_tokens(res.markdown):,} | "
            f"{'; '.join(a.texto(IDIOMA_MARKDOWN) for a in res.advertencias) or '–'} |"
        )
    indice = carpeta / NOMBRE_INDICE
    indice.write_text("\n".join(filas) + "\n", encoding="utf-8")
    return indice


def cerrar_lote(resumenes: list[Resumen], salida: Path | None) -> Path | None:
    """Escribe el INDICE.md cuando se convirtió más de un PDF. Devuelve su ruta."""
    if len(resumenes) < 2:
        return None
    carpeta = salida or carpeta_comun([r.trabajo.destino for r in resumenes])
    return escribir_indice(carpeta, resumenes)
