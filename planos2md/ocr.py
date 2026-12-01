"""OCR local con Tesseract para escaneos y planos con textos SHX.

Si está instalado `tesseract.exe` (5.x) lo usamos directamente: permite elegir el
modo de segmentación y reconoce mucho mejor los planos que el motor que trae
PyMuPDF incorporado, que se usa solo como alternativa. Nada sale de la computadora.
"""

import os
import shutil
import subprocess
import tempfile
import weakref
from dataclasses import dataclass
from pathlib import Path

import pymupdf

IDIOMAS_POR_DEFECTO = "spa+eng"
DPI_POR_DEFECTO = 300
# Tope de píxeles por lado: un A0 a 300 ppp ocupa demasiada memoria y tiempo.
MAX_PIXELES_LADO = 12000
TIEMPO_MAXIMO_SEGUNDOS = 600

# Modos de segmentación de Tesseract: 3 = página de documento, 11 = texto disperso.
# En un plano el modo de documento descarta zonas con recuadros (tablas, cajetín).
PSM_DOCUMENTO = 3
PSM_PLANO = 11


@dataclass(frozen=True)
class ConfigOCR:
    tessdata: Path
    idiomas: str
    dpi: int = DPI_POR_DEFECTO
    tesseract: Path | None = None  # None: motor incorporado en PyMuPDF


def _carpetas_programa() -> list[Path]:
    return [
        Path(p) / "Tesseract-OCR"
        for p in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"))
        if p
    ]


# Idiomas que viajan con el proyecto, para no descargarlos en cada computadora.
TESSDATA_PROYECTO = Path(__file__).resolve().parents[1] / "ocr" / "tessdata"


def _carpetas_candidatas() -> list[Path]:
    candidatas = [TESSDATA_PROYECTO]
    if os.environ.get("TESSDATA_PREFIX"):
        candidatas.append(Path(os.environ["TESSDATA_PREFIX"]))
    if os.environ.get("LOCALAPPDATA"):
        candidatas.append(Path(os.environ["LOCALAPPDATA"]) / "planos2md" / "tessdata")
    candidatas += [carpeta / "tessdata" for carpeta in _carpetas_programa()]
    candidatas += [Path("/usr/share/tesseract-ocr/5/tessdata"), Path("/usr/share/tessdata")]
    return candidatas


def buscar_tesseract() -> Path | None:
    encontrado = shutil.which("tesseract")
    if encontrado:
        return Path(encontrado)
    for carpeta in _carpetas_programa():
        if (carpeta / "tesseract.exe").is_file():
            return carpeta / "tesseract.exe"
    return None


def idiomas_disponibles(tessdata: Path) -> set[str]:
    return {p.stem for p in tessdata.glob("*.traineddata")} - {"osd"}


def buscar_tessdata(idiomas: list[str]) -> Path | None:
    """La primera carpeta que tenga todos los idiomas pedidos; si ninguna, la que tenga más."""
    mejor: tuple[int, Path] | None = None
    for carpeta in _carpetas_candidatas():
        if not carpeta.is_dir():
            continue
        presentes = len(set(idiomas) & idiomas_disponibles(carpeta))
        if presentes == len(idiomas):
            return carpeta
        if presentes and (mejor is None or presentes > mejor[0]):
            mejor = (presentes, carpeta)
    return mejor[1] if mejor else None


def _asegurar_fuente_pdf(tessdata: Path, tesseract: Path) -> bool:
    """Tesseract necesita `pdf.ttf` en tessdata para generar la capa de texto."""
    if (tessdata / "pdf.ttf").is_file():
        return True
    original = tesseract.parent / "tessdata" / "pdf.ttf"
    try:
        shutil.copyfile(original, tessdata / "pdf.ttf")
        return True
    except OSError:
        return False


def preparar(idiomas: str = IDIOMAS_POR_DEFECTO, dpi: int = DPI_POR_DEFECTO) -> tuple[ConfigOCR | None, list[str]]:
    """Busca Tesseract y los idiomas. Devuelve la configuración y avisos para el usuario."""
    pedidos = [i for i in idiomas.split("+") if i]
    tessdata = buscar_tessdata(pedidos)
    if tessdata is None:
        return None, [
            "No se encontró Tesseract (OCR): las páginas escaneadas y los planos SHX quedarán sin texto. "
            "Instálalo con: winget install UB-Mannheim.TesseractOCR"
        ]
    disponibles = idiomas_disponibles(tessdata)
    usables = [i for i in pedidos if i in disponibles]
    avisos = []
    faltan = [i for i in pedidos if i not in disponibles]
    if faltan:
        avisos.append(
            f"Faltan los idiomas de OCR {', '.join(faltan)} en {tessdata}. "
            "Descarga el archivo .traineddata de github.com/tesseract-ocr/tessdata_fast y cópialo ahí."
        )
    if not usables:
        return None, avisos
    tesseract = buscar_tesseract()
    if tesseract is not None and not _asegurar_fuente_pdf(tessdata, tesseract):
        tesseract = None
    return ConfigOCR(tessdata=tessdata, idiomas="+".join(usables), dpi=dpi, tesseract=tesseract), avisos


def dpi_para(page: pymupdf.Page, dpi: int) -> int:
    lado_mayor_pulgadas = max(page.rect.width, page.rect.height) / 72
    return max(72, min(dpi, int(MAX_PIXELES_LADO / lado_mayor_pulgadas)))


def reconocer(page: pymupdf.Page, config: ConfigOCR, es_plano: bool = False) -> pymupdf.TextPage:
    dpi = dpi_para(page, config.dpi)
    if config.tesseract is None:
        return page.get_textpage_ocr(language=config.idiomas, dpi=dpi, full=True, tessdata=str(config.tessdata))
    return _reconocer_con_tesseract(page, config, dpi, PSM_PLANO if es_plano else PSM_DOCUMENTO)


def _reconocer_con_tesseract(page: pymupdf.Page, config: ConfigOCR, dpi: int, psm: int) -> pymupdf.TextPage:
    with tempfile.TemporaryDirectory(prefix="planos2md_") as carpeta:
        imagen = Path(carpeta) / "pagina.png"
        page.get_pixmap(dpi=dpi).save(imagen)
        salida = Path(carpeta) / "ocr"
        proceso = subprocess.run(
            [
                str(config.tesseract), str(imagen), str(salida),
                "-l", config.idiomas,
                "--psm", str(psm),
                "--dpi", str(dpi),
                "--tessdata-dir", str(config.tessdata),
                "-c", "tessedit_create_pdf=1",
                "-c", "textonly_pdf=1",
            ],
            capture_output=True,
            text=True,
            timeout=TIEMPO_MAXIMO_SEGUNDOS,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        pdf_ocr = salida.with_suffix(".pdf")
        if proceso.returncode != 0 or not pdf_ocr.is_file():
            raise RuntimeError((proceso.stderr or "Tesseract no generó resultado").strip().splitlines()[-1])
        with pymupdf.open(pdf_ocr) as doc_ocr:
            pagina_ocr = doc_ocr[0]
            # Mismo procedimiento que PyMuPDF: llevar el texto a las coordenadas de la página original.
            escala = page.rect.width / pagina_ocr.rect.width
            textpage = pagina_ocr.get_textpage(matrix=pymupdf.Matrix(escala, escala) * page.derotation_matrix)
            textpage.parent = weakref.proxy(page)
            return textpage
