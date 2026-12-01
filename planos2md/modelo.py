"""Tipos de datos compartidos por todo el conversor."""

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from planos2md.i18n import Mensaje, traducir


class TipoPagina(StrEnum):
    TEXTO = "texto"
    PLANO = "plano"
    PLANO_SIN_TEXTO = "plano_sin_texto"  # textos SHX convertidos en líneas
    ESCANEADO = "escaneado"
    VACIA = "vacia"

    @property
    def etiqueta(self) -> str:
        """Nombre para mostrar, en el idioma actual de la interfaz."""
        return self.etiqueta_en(None)

    def etiqueta_en(self, idioma: str | None) -> str:
        return traducir(f"tipo.{self.value}", idioma)


class ErrorConversion(Exception):
    """Error con un mensaje pensado para el usuario final.

    Con un `Mensaje` se traduce al idioma de la interfaz; un texto simple se muestra tal cual.
    """

    def __init__(self, mensaje: Mensaje | str):
        super().__init__(mensaje)
        self.mensaje = mensaje

    def __str__(self) -> str:
        return str(self.mensaje)


@dataclass
class MetricasPagina:
    numero: int  # 1-based
    ancho: float  # puntos, ya con la rotación aplicada
    alto: float
    caracteres: int
    palabras: int
    trazos: int
    cobertura_imagen: float  # 0..1
    formato: str  # "A4", "A1", "ANSI D", ...


@dataclass
class ResultadoPagina:
    numero: int
    tipo: TipoPagina
    markdown: str
    titulo: str | None = None  # p. ej. "E-201 — Planta de cimentación"
    advertencias: list[Mensaje] = field(default_factory=list)
    ocr: bool = False  # el texto se obtuvo por OCR


@dataclass
class ResultadoDocumento:
    fuente: Path
    total_paginas: int
    paginas: list[ResultadoPagina]
    markdown: str
    caracteres_brutos: int  # texto extraído sin procesar, como referencia
    advertencias: list[Mensaje] = field(default_factory=list)
    idioma: str = "en"  # idioma en que se escribió el .md

    def conteo_tipos(self) -> dict[TipoPagina, int]:
        conteo: dict[TipoPagina, int] = {}
        for pagina in self.paginas:
            conteo[pagina.tipo] = conteo.get(pagina.tipo, 0) + 1
        return conteo
