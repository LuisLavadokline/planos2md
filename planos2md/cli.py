"""Interfaz de línea de comandos: planos2md ARCHIVO_O_CARPETA [...]"""

import argparse
import sys
from pathlib import Path

from rich.console import Console
from rich.progress import BarColumn, MofNCompleteColumn, Progress, TextColumn, TimeElapsedColumn
from rich.table import Table

from planos2md import __version__, i18n, ocr
from planos2md.lote import Resumen, buscar_trabajos, cerrar_lote, convertir_trabajo, esta_al_dia, tipos_texto
from planos2md.optimizador import estimar_tokens, tokens_de_caracteres

def _argumentos(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="planos2md",
        description="Convierte PDFs de ingeniería civil (memorias, especificaciones y planos) a Markdown compacto para Claude.",
        epilog="Ejemplos:\n  planos2md memoria.pdf\n  planos2md C:\\Proyectos\\Puente -o C:\\Proyectos\\Puente_md\n  planos2md planos.pdf --paginas 1-3,7 --modo plano",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("entradas", nargs="+", type=Path, metavar="PDF_O_CARPETA", help="archivos PDF o carpetas (se recorren subcarpetas)")
    parser.add_argument("-o", "--salida", type=Path, help="carpeta donde guardar los .md (por defecto, junto a cada PDF)")
    parser.add_argument(
        "--modo",
        choices=["auto", "documento", "plano"],
        default="auto",
        help="auto: detecta cada página (recomendado); documento/plano: fuerza el tratamiento de las páginas con texto",
    )
    parser.add_argument("--paginas", metavar="RANGO", help='solo estas páginas, p. ej. "1-3,7" (útil para PDFs grandes)')
    parser.add_argument(
        "--ocr",
        metavar="IDIOMAS",
        default=ocr.IDIOMAS_POR_DEFECTO,
        help=f'idiomas para leer escaneos y planos SHX, unidos con "+" (por defecto {ocr.IDIOMAS_POR_DEFECTO})',
    )
    parser.add_argument("--sin-ocr", action="store_true", help="no aplicar OCR (más rápido; esas páginas quedan con un aviso)")
    parser.add_argument(
        "--dpi", type=int, default=ocr.DPI_POR_DEFECTO, help=f"resolución del OCR (por defecto {ocr.DPI_POR_DEFECTO}); súbela si hay textos muy chicos"
    )
    parser.add_argument(
        "--solo-nuevos",
        action="store_true",
        help="no volver a convertir los PDFs cuyo .md ya existe y es más reciente que el PDF",
    )
    parser.add_argument("--version", action="version", version=f"planos2md {__version__}")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    i18n.establecer("es")  # la consola sigue en español hasta la fase 2 (ver docs/proposals/desktop-app-languages.md)
    args = _argumentos(argv)
    consola = Console()
    trabajos, problemas = buscar_trabajos(args.entradas, args.salida)
    config_ocr, avisos_ocr = (None, []) if args.sin_ocr else ocr.preparar(args.ocr, args.dpi)
    for problema in avisos_ocr + problemas:
        consola.print(f"[yellow]⚠ {problema}[/]")
    if not trabajos:
        consola.print("[red]No hay PDFs para convertir.[/]")
        return 2
    if args.solo_nuevos:
        al_dia = [t for t in trabajos if esta_al_dia(t)]
        for trabajo in al_dia:
            consola.print(f"[dim]Sin cambios: {trabajo.destino}[/]")
        trabajos = [t for t in trabajos if t not in al_dia]
        if not trabajos:
            return 0

    resumenes: list[Resumen] = []
    with Progress(
        TextColumn("[bold]{task.description}"), BarColumn(), MofNCompleteColumn(), TextColumn("páginas"), TimeElapsedColumn(),
        console=consola, transient=True,
    ) as progreso:
        for trabajo in trabajos:
            tarea = progreso.add_task(trabajo.pdf.name, total=None)
            resumen = convertir_trabajo(
                trabajo, modo=args.modo, paginas=args.paginas, config_ocr=config_ocr,
                al_avanzar=lambda hechas, total, t=tarea: progreso.update(t, completed=hechas, total=total),
            )
            progreso.remove_task(tarea)
            resumenes.append(resumen)

    tabla = Table(title="Resultado de la conversión", title_justify="left")
    for columna, alineacion in (("PDF", "left"), ("Páginas", "right"), ("Contenido", "left"), ("Texto PDF ≈", "right"), ("Markdown ≈", "right"), ("Estado", "left")):
        tabla.add_column(columna, justify=alineacion)
    for r in resumenes:
        if r.resultado is None:
            tabla.add_row(r.trabajo.pdf.name, "–", "–", "–", "–", f"[red]{r.error}[/]")
            continue
        res = r.resultado
        tokens = estimar_tokens(res.markdown)
        brutos = tokens_de_caracteres(res.caracteres_brutos)
        estado = "[yellow]" + "; ".join(map(str, res.advertencias)) + "[/]" if res.advertencias else "[green]OK[/]"
        tabla.add_row(res.fuente.name, str(res.total_paginas), tipos_texto(res), f"{brutos:,}", f"{tokens:,}", estado)
    consola.print(tabla)
    consola.print("[dim]Tokens estimados (≈4 caracteres por token). «Texto PDF» es el texto bruto que trae el PDF, sin contar las imágenes de página que Claude procesa al leer un PDF directamente.[/]")

    exitosos = [r for r in resumenes if r.resultado is not None]
    indice = cerrar_lote(resumenes, args.salida)
    if indice is not None:
        consola.print(f"Índice del lote: [bold]{indice}[/]")
    for r in exitosos:
        consola.print(f"[green]✔[/] {r.trabajo.destino}")
    return 0 if len(exitosos) == len(resumenes) and not problemas else 1


if __name__ == "__main__":
    sys.exit(main())
