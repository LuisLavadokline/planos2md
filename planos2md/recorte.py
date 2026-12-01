"""Recortes de imagen de una zona del plano, para cuando Claude necesita ver la geometría.

El Markdown trae el texto del plano, pero no el dibujo. Cuando hace falta ver un
detalle (dónde está una viga, cómo se arma un nudo), se recorta solo esa zona en
vez de mandar la hoja entera: una hoja ARCH E reducida a una imagen no deja leer
nada, y un recorte chico sí, por unos 1.000–1.600 tokens.

Uso:  planos2md-recorte PLANO.pdf --pagina 9 --buscar "STAIR A"
      planos2md-recorte PLANO.pdf --pagina 9 --zona B2
      planos2md-recorte PLANO.pdf --pagina 9 --zona cajetin
"""

import argparse
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import pymupdf

from planos2md import ruta_plano
from planos2md.modelo import ErrorConversion

# Claude reduce las imágenes a ~1568 px por lado y ~1,15 megapíxeles: más no se aprovecha.
MAX_PIXELES = 1568
MAX_AREA_PIXELES = 1_150_000
DPI_MAXIMO = 300
MAX_HALLAZGOS = 6
COLUMNAS, FILAS = "ABCD", 3  # cuadrícula de zonas: A1 (arriba a la izquierda) … D3 (abajo a la derecha)


@dataclass
class Recorte:
    archivo: Path
    pagina: int
    ancho_px: int
    alto_px: int
    descripcion: str

    @property
    def tokens(self) -> int:
        """Estimación de tokens de imagen de Claude: ancho × alto / 750."""
        return round(self.ancho_px * self.alto_px / 750)


def _abrir(pdf: Path) -> pymupdf.Document:
    try:
        doc = pymupdf.open(pdf)
    except Exception as exc:
        raise ErrorConversion(f"No se pudo abrir «{pdf.name}».") from exc
    if doc.needs_pass:
        raise ErrorConversion(f"«{pdf.name}» está protegido con contraseña.")
    return doc


def rect_de_zona(page: pymupdf.Page, zona: str) -> pymupdf.Rect:
    """Rectángulo visible de una zona: "B2", "cajetin" o fracciones "x0,y0,x1,y1"."""
    ancho, alto = page.rect.width, page.rect.height
    texto = zona.strip()
    celda = re.fullmatch(r"([A-Da-d])([1-3])", texto)
    if celda:
        col = COLUMNAS.index(celda[1].upper())
        fila = int(celda[2]) - 1
        paso_x, paso_y = ancho / len(COLUMNAS), alto / FILAS
        return pymupdf.Rect(col * paso_x, fila * paso_y, (col + 1) * paso_x, (fila + 1) * paso_y)
    if texto.lower() in ("cajetin", "cajetín", "rotulo", "rótulo", "title"):
        cajetin = ruta_plano.detectar_cajetin(ruta_plano.extraer_lineas(page), ancho, alto)
        if cajetin.caja is None:
            raise ErrorConversion("No se encontró el cajetín en esta página; prueba con una zona como D3.")
        # La caja del cajetín empieza en la primera etiqueta; se sube un poco para incluir el título del proyecto.
        return pymupdf.Rect(cajetin.caja.x0, max(0, cajetin.caja.y0 - 0.05 * alto), ancho, alto)
    fracciones = re.fullmatch(r"\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*", texto)
    if fracciones:
        x0, y0, x1, y1 = (float(v) for v in fracciones.groups())
        if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
            raise ErrorConversion("Las fracciones van de 0 a 1 y en orden: x0,y0,x1,y1 (p. ej. 0.5,0,1,0.5).")
        return pymupdf.Rect(x0 * ancho, y0 * alto, x1 * ancho, y1 * alto)
    raise ErrorConversion(
        f"Zona no válida: «{zona}». Usa una celda de A1 a D3 (columnas A-D de izquierda a derecha, "
        "filas 1-3 de arriba abajo), «cajetin» o fracciones x0,y0,x1,y1."
    )


def rects_de_busqueda(page: pymupdf.Page, texto: str, margen: float) -> list[pymupdf.Rect]:
    """Zonas alrededor de cada aparición del texto (visibles, unidas si se solapan)."""
    lado = margen * min(page.rect.width, page.rect.height)
    zonas: list[pymupdf.Rect] = []
    for hallazgo in page.search_for(texto):
        visible = hallazgo * page.rotation_matrix  # search_for da coordenadas sin rotar
        zona = pymupdf.Rect(visible.x0 - lado, visible.y0 - lado, visible.x1 + lado, visible.y1 + lado) & page.rect
        for k, existente in enumerate(zonas):
            if existente.intersects(zona):
                zonas[k] = existente | zona
                break
        else:
            zonas.append(zona)
    return zonas[:MAX_HALLAZGOS]


def _guardar(page: pymupdf.Page, zona: pymupdf.Rect, destino: Path, max_pixeles: int) -> tuple[int, int]:
    lado_mayor = max(zona.width, zona.height) or 1
    area_pulgadas = max(zona.width * zona.height, 1) / 72**2
    dpi_por_lado = max_pixeles * 72 / lado_mayor
    dpi_por_area = (MAX_AREA_PIXELES / area_pulgadas) ** 0.5
    dpi = max(36, min(DPI_MAXIMO, int(min(dpi_por_lado, dpi_por_area))))
    pixmap = page.get_pixmap(dpi=dpi, clip=zona)  # clip va en coordenadas visibles
    pixmap.save(destino)
    return pixmap.width, pixmap.height


def _nombre(texto: str) -> str:
    return re.sub(r"[^\w-]+", "_", texto, flags=re.UNICODE).strip("_")[:40] or "zona"


def recortar(
    pdf: Path,
    pagina: int | None = None,
    zona: str | None = None,
    buscar: str | None = None,
    margen: float = 0.08,
    max_pixeles: int = MAX_PIXELES,
    salida: Path | None = None,
) -> list[Recorte]:
    """Genera los recortes pedidos y devuelve dónde quedaron.

    Con `buscar` y sin `pagina` busca en todo el PDF. Con `zona` hace falta `pagina`.
    """
    if (zona is None) == (buscar is None):
        raise ErrorConversion("Indica una zona (--zona) o un texto a buscar (--buscar), uno de los dos.")
    salida = salida or Path(tempfile.gettempdir()) / "planos2md" / "recortes"
    salida.mkdir(parents=True, exist_ok=True)
    doc = _abrir(pdf)
    try:
        if pagina is not None and not 1 <= pagina <= doc.page_count:
            raise ErrorConversion(f"La página {pagina} no existe: «{pdf.name}» tiene {doc.page_count}.")
        if zona is not None:
            if pagina is None:
                raise ErrorConversion("Para recortar una zona indica la página (--pagina).")
            pedidos = [(pagina, rect_de_zona(doc[pagina - 1], zona), f"zona {zona}")]
        else:
            paginas = [pagina] if pagina is not None else range(1, doc.page_count + 1)
            pedidos = []
            for numero in paginas:
                for rect in rects_de_busqueda(doc[numero - 1], buscar, margen):
                    pedidos.append((numero, rect, f"«{buscar}»"))
                if len(pedidos) >= MAX_HALLAZGOS:
                    break
            if not pedidos:
                donde = f"la página {pagina}" if pagina is not None else "el PDF"
                raise ErrorConversion(f"No se encontró «{buscar}» en {donde}.")
        recortes = []
        for k, (numero, rect, descripcion) in enumerate(pedidos[:MAX_HALLAZGOS], start=1):
            etiqueta = _nombre(zona if zona is not None else buscar)
            destino = salida / f"{_nombre(pdf.stem)}_p{numero}_{etiqueta}_{k}.png"
            ancho, alto = _guardar(doc[numero - 1], rect, destino, max_pixeles)
            recortes.append(Recorte(destino, numero, ancho, alto, descripcion))
        return recortes
    finally:
        doc.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="planos2md-recorte",
        description="Recorta una zona de un plano PDF como imagen PNG, para ver la geometría que el Markdown no trae.",
        epilog=(
            "Ejemplos:\n"
            '  planos2md-recorte planos.pdf --pagina 9 --buscar "STAIR A"\n'
            "  planos2md-recorte planos.pdf --pagina 9 --zona B2\n"
            "  planos2md-recorte planos.pdf --pagina 9 --zona cajetin\n"
            "Cuadrícula de zonas: columnas A-D de izquierda a derecha, filas 1-3 de arriba abajo."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--pagina", type=int, help="número de página (como en «## Página N» del .md)")
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--zona", help='celda A1…D3, "cajetin" o fracciones "x0,y0,x1,y1"')
    grupo.add_argument("--buscar", metavar="TEXTO", help="recorta alrededor de cada aparición del texto (máx. 6)")
    parser.add_argument("--margen", type=float, default=0.08, help="margen alrededor del texto buscado, en fracción del lado corto de la hoja (por defecto 0.08)")
    parser.add_argument("--max-px", type=int, default=MAX_PIXELES, help=f"lado mayor de la imagen en píxeles (por defecto {MAX_PIXELES})")
    parser.add_argument("--salida", type=Path, help="carpeta para las imágenes (por defecto, la carpeta temporal)")
    args = parser.parse_args(argv)
    try:
        recortes = recortar(args.pdf, args.pagina, args.zona, args.buscar, args.margen, args.max_px, args.salida)
    except ErrorConversion as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    for r in recortes:
        print(f"{r.archivo}\tpágina {r.pagina}\t{r.ancho_px}×{r.alto_px} px\t≈{r.tokens} tokens\t{r.descripcion}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
