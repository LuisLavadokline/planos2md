"""Ventana para convertir arrastrando PDFs o carpetas, pensada para quien no usa la consola.

Se abre con `planos2md-gui` (o desde "Enviar a" de Windows con archivos ya elegidos).
La conversión corre en un hilo aparte y avisa a la ventana por una cola, así la
ventana nunca se congela.
"""

import os
import queue
import sys
import threading
from dataclasses import dataclass, field
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
import tkinter as tk

from planos2md import __version__, ocr
from planos2md.lote import Resumen, Trabajo, buscar_trabajos, cerrar_lote, convertir_trabajo, tipos_texto
from planos2md.optimizador import estimar_tokens

try:  # arrastrar y soltar desde el Explorador de Windows
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:  # sin tkinterdnd2 la ventana funciona igual, con los botones
    TkinterDnD = None

FUENTE = "Segoe UI"
COLOR_FONDO = "#f6f7f9"
COLOR_ZONA = "#ffffff"
COLOR_ZONA_ACTIVA = "#e8f1fd"
COLOR_BORDE = "#9aa5b1"
COLOR_TEXTO_SUAVE = "#5f6b7a"
INTERVALO_MS = 100


@dataclass
class Lote:
    trabajos: list[Trabajo]
    salida: Path | None
    usar_ocr: bool
    resumenes: list[Resumen] = field(default_factory=list)


class Conversor(threading.Thread):
    """Hilo que convierte los lotes en orden y cuenta lo que pasa por `eventos`."""

    def __init__(self, eventos: queue.Queue):
        super().__init__(daemon=True)
        self.eventos = eventos
        self.lotes: queue.Queue[Lote] = queue.Queue()
        self.cancelar = threading.Event()
        self._config_ocr: tuple[ocr.ConfigOCR | None, list[str]] | None = None

    def config_ocr(self) -> tuple[ocr.ConfigOCR | None, list[str]]:
        if self._config_ocr is None:
            self._config_ocr = ocr.preparar()
        return self._config_ocr

    def run(self) -> None:
        while True:
            lote = self.lotes.get()
            config = self.config_ocr()[0] if lote.usar_ocr else None
            for trabajo in lote.trabajos:
                if self.cancelar.is_set():
                    self.eventos.put(("cancelado", trabajo, None))
                    continue
                self.eventos.put(("inicio", trabajo, None))
                resumen = convertir_trabajo(
                    trabajo,
                    config_ocr=config,
                    al_avanzar=lambda hechas, total, t=trabajo: self.eventos.put(("avance", t, (hechas, total))),
                )
                lote.resumenes.append(resumen)
                self.eventos.put(("fin", trabajo, resumen))
            indice = cerrar_lote(lote.resumenes, lote.salida) if lote.resumenes else None
            self.cancelar.clear()
            self.eventos.put(("lote", None, indice))


class Aplicacion:
    def __init__(self, raiz: tk.Tk):
        self.raiz = raiz
        self.eventos: queue.Queue = queue.Queue()
        self.conversor = Conversor(self.eventos)
        self.conversor.start()
        self.filas: dict[Path, str] = {}  # PDF -> id de fila en la tabla
        self.destinos: dict[str, Path] = {}  # id de fila -> .md
        self.pendientes = 0
        self.ultimo_indice: Path | None = None

        self.guardar_junto = tk.BooleanVar(value=True)
        self.carpeta_salida: Path | None = None
        self.usar_ocr = tk.BooleanVar(value=True)

        # Factor de escala de Windows (1.0 = 100 %, 1.5 = 150 %) para los tamaños en píxeles.
        self.escala = raiz.winfo_fpixels("1i") / 96
        self._construir()
        self.raiz.after(INTERVALO_MS, self._atender_eventos)
        threading.Thread(target=self._revisar_ocr, daemon=True).start()

    # ------------------------------------------------------------------ #
    # Construcción de la ventana
    # ------------------------------------------------------------------ #

    def _construir(self) -> None:
        r = self.raiz
        r.title("planos2md — PDF a Markdown")
        r.geometry(f"{self._px(900)}x{self._px(640)}")
        r.minsize(self._px(720), self._px(520))
        r.configure(bg=COLOR_FONDO)

        estilo = ttk.Style(r)
        if "vista" in estilo.theme_names():
            estilo.theme_use("vista")
        estilo.configure("TFrame", background=COLOR_FONDO)
        estilo.configure("TLabel", background=COLOR_FONDO, font=(FUENTE, 10))
        estilo.configure("Titulo.TLabel", font=(FUENTE, 16, "bold"))
        estilo.configure("Suave.TLabel", foreground=COLOR_TEXTO_SUAVE)
        estilo.configure("TCheckbutton", background=COLOR_FONDO, font=(FUENTE, 10))
        estilo.configure("TRadiobutton", background=COLOR_FONDO, font=(FUENTE, 10))
        estilo.configure("TButton", font=(FUENTE, 10), padding=(10, 4))
        estilo.configure("Treeview", font=(FUENTE, 10), rowheight=self._px(26))
        estilo.configure("Treeview.Heading", font=(FUENTE, 10, "bold"))

        marco = ttk.Frame(r, padding=(self._px(20), self._px(16)))
        marco.pack(fill="both", expand=True)

        ttk.Label(marco, text="Convertir PDFs a Markdown para Claude", style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(
            marco,
            text="Planos, memorias de cálculo y especificaciones. Todo se procesa en esta computadora.",
            style="Suave.TLabel",
        ).pack(anchor="w", pady=(2, 12))

        # Zona para soltar archivos.
        self.zona = tk.Canvas(marco, height=self._px(120), bg=COLOR_ZONA, highlightthickness=0, cursor="hand2")
        self.zona.pack(fill="x")
        self.zona.bind("<Configure>", self._dibujar_zona)
        self.zona.bind("<Button-1>", lambda _e: self._elegir_pdfs())
        if TkinterDnD is not None:
            self.zona.drop_target_register(DND_FILES)
            self.zona.dnd_bind("<<DropEnter>>", lambda e: self._resaltar_zona(True) or e.action)
            self.zona.dnd_bind("<<DropLeave>>", lambda e: self._resaltar_zona(False) or e.action)
            self.zona.dnd_bind("<<Drop>>", self._al_soltar)

        botones = ttk.Frame(marco)
        botones.pack(fill="x", pady=(8, 0))
        ttk.Button(botones, text="Elegir PDFs…", command=self._elegir_pdfs).pack(side="left")
        ttk.Button(botones, text="Elegir carpeta…", command=self._elegir_carpeta).pack(side="left", padx=(8, 0))

        # Opciones.
        opciones = ttk.Frame(marco)
        opciones.pack(fill="x", pady=(14, 6))
        ttk.Label(opciones, text="Guardar el .md:").grid(row=0, column=0, sticky="w")
        ttk.Radiobutton(
            opciones, text="junto a cada PDF", variable=self.guardar_junto, value=True
        ).grid(row=0, column=1, sticky="w", padx=(8, 0))
        ttk.Radiobutton(
            opciones, text="en otra carpeta", variable=self.guardar_junto, value=False, command=self._elegir_salida
        ).grid(row=0, column=2, sticky="w", padx=(12, 0))
        self.etiqueta_salida = ttk.Label(opciones, text="", style="Suave.TLabel")
        self.etiqueta_salida.grid(row=0, column=3, sticky="w", padx=(8, 0))
        ttk.Checkbutton(
            opciones, text="Leer escaneos y planos SHX con OCR (más lento)", variable=self.usar_ocr
        ).grid(row=1, column=0, columnspan=3, sticky="w", pady=(6, 0))
        self.etiqueta_ocr = ttk.Label(opciones, text="Buscando Tesseract…", style="Suave.TLabel")
        self.etiqueta_ocr.grid(row=1, column=3, sticky="w", padx=(8, 0), pady=(6, 0))

        # Resultados.
        columnas = ("paginas", "contenido", "tokens", "estado")
        self.tabla = ttk.Treeview(marco, columns=columnas, show="tree headings", selectmode="browse")
        self.tabla.heading("#0", text="Archivo", anchor="w")
        self.tabla.heading("paginas", text="Páginas")
        self.tabla.heading("contenido", text="Contenido", anchor="w")
        self.tabla.heading("tokens", text="Tokens ≈")
        self.tabla.heading("estado", text="Estado", anchor="w")
        self.tabla.column("#0", width=self._px(280), stretch=True)
        self.tabla.column("paginas", width=self._px(70), anchor="e", stretch=False)
        self.tabla.column("contenido", width=self._px(170), stretch=True)
        self.tabla.column("tokens", width=self._px(80), anchor="e", stretch=False)
        self.tabla.column("estado", width=self._px(220), stretch=True)
        self.tabla.tag_configure("error", foreground="#b42318")
        self.tabla.tag_configure("aviso", foreground="#b54708")
        self.tabla.tag_configure("listo", foreground="#067647")
        self.tabla.pack(fill="both", expand=True, pady=(10, 0))
        self.tabla.bind("<Double-1>", lambda _e: self._abrir_md())
        self.tabla.bind("<<TreeviewSelect>>", lambda _e: self._actualizar_botones())

        # Pie: avance y acciones.
        # Se empaca antes que la tabla para que, si la ventana es chica, se achique
        # la tabla y no desaparezcan los botones.
        pie = ttk.Frame(marco)
        pie.pack(side="bottom", fill="x", pady=(10, 0), before=self.tabla)
        # Los botones primero: el texto de estado ocupa solo lo que sobra.
        self.boton_cancelar = ttk.Button(pie, text="Cancelar", command=self._cancelar, state="disabled")
        self.boton_cancelar.pack(side="right")
        self.boton_carpeta = ttk.Button(pie, text="Abrir carpeta", command=self._abrir_carpeta, state="disabled")
        self.boton_carpeta.pack(side="right", padx=(0, 8))
        self.boton_md = ttk.Button(pie, text="Abrir .md", command=self._abrir_md, state="disabled")
        self.boton_md.pack(side="right", padx=(0, 8))
        self.progreso = ttk.Progressbar(pie, mode="determinate", length=self._px(160))
        self.progreso.pack(side="left")
        self.estado = ttk.Label(pie, text="Arrastra PDFs para empezar.", style="Suave.TLabel")
        self.estado.pack(side="left", padx=(10, 8), fill="x", expand=True)

    def _px(self, pixeles: float) -> int:
        return round(pixeles * self.escala)

    def _dibujar_zona(self, _evento=None, activa: bool = False) -> None:
        z = self.zona
        z.delete("all")
        ancho, alto = z.winfo_width(), z.winfo_height()
        z.configure(bg=COLOR_ZONA_ACTIVA if activa else COLOR_ZONA)
        z.create_rectangle(4, 4, ancho - 4, alto - 4, outline=COLOR_BORDE, dash=(6, 4), width=2)
        principal = "Suelta aquí para convertir" if activa else "Arrastra aquí tus PDFs o carpetas"
        z.create_text(ancho / 2, alto / 2 - self._px(12), text=principal, font=(FUENTE, 13, "bold"), fill="#1f2a37")
        secundario = (
            "o haz clic para elegirlos · el .md queda listo para Claude"
            if TkinterDnD is not None
            else "Haz clic para elegirlos (arrastrar no está disponible: falta tkinterdnd2)"
        )
        z.create_text(ancho / 2, alto / 2 + self._px(14), text=secundario, font=(FUENTE, 10), fill=COLOR_TEXTO_SUAVE)

    def _resaltar_zona(self, activa: bool) -> None:
        self._dibujar_zona(activa=activa)

    def _revisar_ocr(self) -> None:
        config, avisos = self.conversor.config_ocr()
        if config is not None:
            texto = f"Tesseract listo ({config.idiomas})"
        else:
            texto = "Tesseract no instalado: los escaneos quedarán con un aviso"
        self.eventos.put(("ocr", None, (texto, avisos)))

    # ------------------------------------------------------------------ #
    # Acciones del usuario
    # ------------------------------------------------------------------ #

    def _al_soltar(self, evento) -> str:
        self._resaltar_zona(False)
        rutas = [Path(p) for p in self.raiz.tk.splitlist(evento.data)]
        self.encolar(rutas)
        return evento.action

    def _elegir_pdfs(self) -> None:
        rutas = filedialog.askopenfilenames(
            parent=self.raiz, title="Elegir PDFs", filetypes=[("PDF", "*.pdf"), ("Todos los archivos", "*.*")]
        )
        if rutas:
            self.encolar([Path(r) for r in rutas])

    def _elegir_carpeta(self) -> None:
        carpeta = filedialog.askdirectory(parent=self.raiz, title="Elegir carpeta con PDFs")
        if carpeta:
            self.encolar([Path(carpeta)])

    def _elegir_salida(self) -> None:
        carpeta = filedialog.askdirectory(parent=self.raiz, title="Carpeta donde guardar los .md")
        if carpeta:
            self.carpeta_salida = Path(carpeta)
            self.etiqueta_salida.configure(text=str(self.carpeta_salida))
        elif self.carpeta_salida is None:
            self.guardar_junto.set(True)

    def encolar(self, rutas: list[Path]) -> None:
        salida = None if self.guardar_junto.get() else self.carpeta_salida
        trabajos, problemas = buscar_trabajos(rutas, salida)
        if problemas:
            messagebox.showwarning("Algunos archivos no se pueden convertir", "\n".join(problemas), parent=self.raiz)
        if not trabajos:
            return
        for trabajo in trabajos:
            fila = self.tabla.insert("", "end", text=trabajo.pdf.name, values=("", "", "", "En cola"))
            self.filas[trabajo.pdf] = fila
            self.destinos[fila] = trabajo.destino
        self.pendientes += len(trabajos)
        self.conversor.lotes.put(Lote(trabajos, salida, self.usar_ocr.get()))
        self.boton_cancelar.configure(state="normal")
        self._mostrar_estado(f"{self.pendientes} archivo(s) por convertir…")

    def _cancelar(self) -> None:
        self.conversor.cancelar.set()
        self.boton_cancelar.configure(state="disabled")
        self._mostrar_estado("Cancelando: se detendrá al terminar el archivo actual.")

    def _seleccion(self) -> str | None:
        seleccion = self.tabla.selection()
        return seleccion[0] if seleccion else None

    def _abrir_md(self) -> None:
        fila = self._seleccion()
        destino = self.destinos.get(fila) if fila else None
        if destino is not None and destino.exists():
            _abrir(destino)

    def _abrir_carpeta(self) -> None:
        fila = self._seleccion()
        destino = self.destinos.get(fila) if fila else self.ultimo_indice
        if destino is not None:
            _abrir(destino.parent)

    def _actualizar_botones(self) -> None:
        fila = self._seleccion()
        listo = fila in self.destinos and self.destinos[fila].exists()
        self.boton_md.configure(state="normal" if listo else "disabled")
        self.boton_carpeta.configure(state="normal" if listo or self.ultimo_indice else "disabled")

    def _mostrar_estado(self, texto: str) -> None:
        self.estado.configure(text=texto)

    # ------------------------------------------------------------------ #
    # Eventos del hilo de conversión
    # ------------------------------------------------------------------ #

    def _atender_eventos(self) -> None:
        try:
            while True:
                self._procesar(*self.eventos.get_nowait())
        except queue.Empty:
            pass
        self.raiz.after(INTERVALO_MS, self._atender_eventos)

    def _procesar(self, tipo: str, trabajo: Trabajo | None, dato) -> None:
        fila = self.filas.get(trabajo.pdf) if trabajo is not None else None
        if tipo == "ocr":
            texto, avisos = dato
            self.etiqueta_ocr.configure(text=texto)
            if avisos:
                self.etiqueta_ocr.configure(text=texto + " · " + avisos[0][:80] + "…")
        elif tipo == "inicio":
            self.tabla.set(fila, "estado", "Convirtiendo…")
            self.tabla.see(fila)
            self.progreso.configure(value=0, maximum=1)
            self._mostrar_estado(f"Convirtiendo {trabajo.pdf.name}…")
        elif tipo == "avance":
            hechas, total = dato
            self.progreso.configure(value=hechas, maximum=total)
            self.tabla.set(fila, "estado", f"Página {hechas} de {total}")
        elif tipo == "fin":
            self._mostrar_resultado(fila, dato)
            self.pendientes -= 1
        elif tipo == "cancelado":
            self.tabla.set(fila, "estado", "Cancelado")
            self.pendientes -= 1
        elif tipo == "lote":
            if dato is not None:
                self.ultimo_indice = dato
            if self.pendientes <= 0:
                self.pendientes = 0
                self.boton_cancelar.configure(state="disabled")
                self.progreso.configure(value=0)
                if dato is not None:
                    self._mostrar_estado(f"Listo. Se creó {dato.name} en «{dato.parent.name}».")
                else:
                    self._mostrar_estado("Listo. Doble clic en un archivo para abrir su .md.")
            self._actualizar_botones()

    def _mostrar_resultado(self, fila: str, resumen: Resumen) -> None:
        if resumen.resultado is None:
            self.tabla.item(fila, values=("–", "–", "–", f"✖ {resumen.error}"), tags=("error",))
            return
        res = resumen.resultado
        if res.advertencias:
            estado, etiqueta = "⚠ " + "; ".join(res.advertencias), "aviso"
        else:
            estado, etiqueta = "✔ Listo", "listo"
        valores = (res.total_paginas, tipos_texto(res), f"{estimar_tokens(res.markdown):,}", estado)
        self.tabla.item(fila, values=valores, tags=(etiqueta,))
        if self._seleccion() is None:
            self.tabla.selection_set(fila)
        self._actualizar_botones()


def _abrir(ruta: Path) -> None:
    """Abre un archivo o carpeta con el programa predeterminado de Windows."""
    if hasattr(os, "startfile"):
        os.startfile(ruta)  # noqa: S606 - ruta elegida por el propio usuario


def crear_raiz() -> tk.Tk:
    # Sin esto, en pantallas con escala de Windows (125 %, 150 %) la ventana se ve borrosa.
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    return TkinterDnD.Tk() if TkinterDnD is not None else tk.Tk()


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("--version", "-V"):
        print(f"planos2md {__version__}")
        return 0
    raiz = crear_raiz()
    app = Aplicacion(raiz)
    if argv:  # desde "Enviar a": empezar con lo que eligió el usuario
        raiz.after(200, lambda: app.encolar([Path(a) for a in argv]))
    raiz.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
