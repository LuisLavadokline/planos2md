"""Tipos de datos compartidos por todo el conversor."""

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path


class TipoPagina(StrEnum):
    TEXTO = "texto"
    PLANO = "plano"
    PLANO_SIN_TEXTO = "plano_sin_texto"  # textos SHX convertidos en líneas
    ESCANEADO = "escaneado"
    VACIA = "vacia"

    @property
    def etiqueta(self) -> str:
        return {
            TipoPagina.TEXTO: "Texto",
            TipoPagina.PLANO: "Plano",
            TipoPagina.PLANO_SIN_TEXTO: "Plano sin capa de texto",
            TipoPagina.ESCANEADO: "Escaneada",
            TipoPagina.VACIA: "Vacía",
        }[self]


class ErrorConversion(Exception):
    """Error con un mensaje pensado para el usuario final."""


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
    advertencias: list[str] = field(default_factory=list)
    ocr: bool = False  # el texto se obtuvo por OCR


@dataclass
class ResultadoDocumento:
    fuente: Path
    total_paginas: int
    paginas: list[ResultadoPagina]
    markdown: str
    caracteres_brutos: int  # texto extraído sin procesar, como referencia
    advertencias: list[str] = field(default_factory=list)

    def conteo_tipos(self) -> dict[TipoPagina, int]:
        conteo: dict[TipoPagina, int] = {}
        for pagina in self.paginas:
            conteo[pagina.tipo] = conteo.get(pagina.tipo, 0) + 1
        return conteo
