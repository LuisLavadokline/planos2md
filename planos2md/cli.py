"""Interfaz de línea de comandos: planos2md ARCHIVO_O_CARPETA [...]

Cada opción tiene nombre en español y en inglés (`--salida` / `--output`); los dos funcionan siempre.
En inglés o español: `--idioma` (`--language`), la variable PLANOS2MD_LANG o el idioma elegido en la ventana
(ver `i18n.elegir_idioma`). El `.md` generado tiene su propio idioma: `--idioma-md`, la variable
PLANOS2MD_MD_LANG o el elegido en la ventana (ver `i18n.elegir_idioma_md`).
"""

import argparse
import sys
from pathlib import Path

from rich.console import Console
from rich.markup import escape
from rich.progress import BarColumn, MofNCompleteColumn, Progress, TextColumn, TimeElapsedColumn
from rich.table import Table

from planos2md import __version__, i18n, ocr
from planos2md.i18n import t
from planos2md.lote import Resumen, buscar_trabajos, cerrar_lote, convertir_trabajo, esta_al_dia, tipos_texto
from planos2md.optimizador import estimar_tokens, tokens_de_caracteres


# `--modo` acepta también los valores en inglés.
MODOS = {"auto": "auto", "documento": "documento", "plano": "plano", "document": "documento", "drawing": "plano"}


def _modo(valor: str) -> str:
    """El modo en español ("plano"); un valor desconocido da un error con los valores del idioma de la consola."""
    if valor.lower() not in MODOS:
        opciones = t("cli.valores_modo").replace(",", ", ")
        raise argparse.ArgumentTypeError(t("cli.modo_invalido", valor=valor, opciones=opciones))
    return MODOS[valor.lower()]


def _argumentos(argv: list[str]) -> argparse.Namespace:
    op = i18n.opcion
    parser = i18n.crear_parser(prog="planos2md", description=t("cli.descripcion"), epilog=t("cli.ejemplos"))
    parser.add_argument("entradas", nargs="+", type=Path, metavar=t("cli.metavar_entradas"), help=t("cli.ayuda_entradas"))
    parser.add_argument(
        "-o", *op("--salida", "--output"), dest="salida", type=Path, metavar=t("cli.metavar_carpeta"),
        help=t("cli.ayuda_salida"),
    )
    parser.add_argument(
        *op("--modo", "--mode"), dest="modo", type=_modo, default="auto",
        metavar="{" + t("cli.valores_modo") + "}", help=t("cli.ayuda_modo"),
    )
    parser.add_argument(*op("--paginas", "--pages"), dest="paginas", metavar=t("cli.metavar_rango"), help=t("cli.ayuda_paginas"))
    parser.add_argument(
        "--ocr",
        metavar=t("cli.metavar_idiomas"),
        default=ocr.IDIOMAS_POR_DEFECTO,
        help=t("cli.ayuda_ocr", defecto=ocr.IDIOMAS_POR_DEFECTO),
    )
    parser.add_argument(*op("--sin-ocr", "--no-ocr"), dest="sin_ocr", action="store_true", help=t("cli.ayuda_sin_ocr"))
    parser.add_argument("--dpi", type=int, default=ocr.DPI_POR_DEFECTO, help=t("cli.ayuda_dpi", defecto=ocr.DPI_POR_DEFECTO))
    parser.add_argument(
        *op("--solo-nuevos", "--only-new"), dest="solo_nuevos", action="store_true", help=t("cli.ayuda_solo_nuevos")
    )
    i18n.agregar_opcion_idioma(parser)
    i18n.agregar_opcion_idioma_md(parser)
    parser.add_argument("--version", action="version", version=f"planos2md {__version__}", help=t("argparse.version"))
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    i18n.preparar_consola(argv)
    args = _argumentos(argv)
    # Como `--idioma`, ni `--idioma-md` ni la variable se guardan como preferencia.
    idioma_md = i18n.elegir_idioma_md(args.idioma_md)
    consola = Console()
    trabajos, problemas = buscar_trabajos(args.entradas, args.salida)
    config_ocr, avisos_ocr = (None, []) if args.sin_ocr else ocr.preparar(args.ocr, args.dpi)
    for problema in avisos_ocr + problemas:
        consola.print(f"[yellow]⚠ {escape(str(problema))}[/]")
    if not trabajos:
        consola.print(f"[red]{t('cli.sin_pdfs')}[/]")
        return 2
    if args.solo_nuevos:
        al_dia = [trabajo for trabajo in trabajos if esta_al_dia(trabajo, idioma_md)]
        for trabajo in al_dia:
            consola.print(f"[dim]{escape(t('cli.sin_cambios', ruta=trabajo.destino))}[/]")
        trabajos = [trabajo for trabajo in trabajos if trabajo not in al_dia]
        if not trabajos:
            return 0

    resumenes: list[Resumen] = []
    with Progress(
        TextColumn("[bold]{task.description}"), BarColumn(), MofNCompleteColumn(), TextColumn(t("cli.paginas")),
        TimeElapsedColumn(), console=consola, transient=True,
    ) as progreso:
        for trabajo in trabajos:
            tarea = progreso.add_task(escape(trabajo.pdf.name), total=None)
            resumen = convertir_trabajo(
                trabajo, modo=args.modo, paginas=args.paginas, config_ocr=config_ocr, idioma=idioma_md,
                al_avanzar=lambda hechas, total, tarea=tarea: progreso.update(tarea, completed=hechas, total=total),
            )
            progreso.remove_task(tarea)
            resumenes.append(resumen)

    tabla = Table(title=t("cli.tabla_titulo"), title_justify="left")
    columnas = (
        ("PDF", "left"), (t("tabla.paginas"), "right"), (t("tabla.contenido"), "left"),
        (t("cli.col_texto_pdf"), "right"), ("Markdown ≈", "right"), (t("tabla.estado"), "left"),
    )
    for columna, alineacion in columnas:
        tabla.add_column(columna, justify=alineacion)
    for r in resumenes:
        if r.resultado is None:
            tabla.add_row(escape(r.trabajo.pdf.name), "–", "–", "–", "–", f"[red]{escape(str(r.error))}[/]")
            continue
        res = r.resultado
        tokens = estimar_tokens(res.markdown)
        brutos = tokens_de_caracteres(res.caracteres_brutos)
        if res.advertencias:
            estado = "[yellow]" + escape("; ".join(map(str, res.advertencias))) + "[/]"
        else:
            estado = "[green]OK[/]"
        tabla.add_row(escape(res.fuente.name), str(res.total_paginas), tipos_texto(res), f"{brutos:,}", f"{tokens:,}", estado)
    consola.print(tabla)
    consola.print(f"[dim]{t('cli.nota_tokens')}[/]")

    exitosos = [r for r in resumenes if r.resultado is not None]
    indice = cerrar_lote(resumenes, args.salida, idioma_md)
    if indice is not None:
        consola.print(f"{t('cli.indice')} [bold]{escape(str(indice))}[/]")
    for r in exitosos:
        consola.print(f"[green]✔[/] {escape(str(r.trabajo.destino))}")
    return 0 if len(exitosos) == len(resumenes) and not problemas else 1


if __name__ == "__main__":
    sys.exit(main())
