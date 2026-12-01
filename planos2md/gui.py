"""Ventana para convertir arrastrando PDFs o carpetas, pensada para quien no usa la consola.

Se abre con `planos2md-gui` (o desde "Enviar a" de Windows con archivos ya elegidos).
La conversión corre en un hilo aparte y avisa a la ventana por una cola, así la
ventana nunca se congela.

Inglés o español: la lista de arriba a la derecha cambia el idioma al instante. Cada
texto se guarda por su clave (y cada fila por su estado o su `Resumen`) para volver
a pintarlo en el idioma nuevo. `planos2md-gui --idioma es` (o `--language es`, o PLANOS2MD_LANG=es) fuerza un idioma.
El idioma del `.md` se elige aparte, en las opciones (o con PLANOS2MD_MD_LANG).
"""

import os
import queue
import sys
import threading
from dataclasses import dataclass, field
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
import tkinter as tk

from planos2md import __version__, i18n, ocr
from planos2md.i18n import t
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
COLUMNAS = (
    ("#0", "tabla.archivo"),
    ("paginas", "tabla.paginas"),
    ("contenido", "tabla.contenido"),
    ("tokens", "tabla.tokens"),
    ("estado", "tabla.estado"),
)
ESTADOS_SIMPLES = {"cola": "fila.en_cola", "convirtiendo": "fila.convirtiendo", "cancelado": "fila.cancelado"}


@dataclass
class Lote:
    trabajos: list[Trabajo]
    salida: Path | None
    usar_ocr: bool
    idioma_md: str
    resumenes: list[Resumen] = field(default_factory=list)


class Conversor(threading.Thread):
    """Hilo que convierte los lotes en orden y cuenta lo que pasa por `eventos`."""

    def __init__(self, eventos: queue.Queue):
        super().__init__(daemon=True)
        self.eventos = eventos
        self.lotes: queue.Queue[Lote] = queue.Queue()
        self.cancelar = threading.Event()
        self._config_ocr: tuple[ocr.ConfigOCR | None, list[i18n.Mensaje]] | None = None

    def config_ocr(self) -> tuple[ocr.ConfigOCR | None, list[i18n.Mensaje]]:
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
                    idioma=lote.idioma_md,
                    al_avanzar=lambda hechas, total, t=trabajo: self.eventos.put(("avance", t, (hechas, total))),
                )
                lote.resumenes.append(resumen)
                self.eventos.put(("fin", trabajo, resumen))
            indice = cerrar_lote(lote.resumenes, lote.salida, lote.idioma_md) if lote.resumenes else None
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

        # Lo necesario para repintar al cambiar de idioma.
        self._traducibles: list[tuple[tk.Widget, str]] = []  # widget y clave de su texto
        self.estado_fila: dict[str, tuple] = {}  # id de fila -> ("cola",) | ("pagina", 3, 10) | ("fin", Resumen) …
        self._estado: tuple[str, dict] = ("estado.inicio", {})  # barra de estado: clave y datos
        self._ocr: tuple[ocr.ConfigOCR | None, list[i18n.Mensaje]] | None = None  # None mientras se busca
        self._zona_activa = False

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

        # Título y, a la derecha, el idioma (cada opción escrita en su propio idioma).
        cabecera = ttk.Frame(marco)
        cabecera.pack(fill="x")
        self.selector_idioma = ttk.Combobox(
            cabecera, state="readonly", values=list(i18n.IDIOMAS.values()), width=10, font=(FUENTE, 10)
        )
        self.selector_idioma.set(i18n.IDIOMAS[i18n.idioma()])
        self.selector_idioma.bind("<<ComboboxSelected>>", self._al_elegir_idioma)
        self.selector_idioma.pack(side="right", anchor="n")
        self._traducible(ttk.Label(cabecera, style="Titulo.TLabel"), "ventana.titulo").pack(side="left", anchor="w")
        self._traducible(ttk.Label(marco, style="Suave.TLabel"), "ventana.subtitulo").pack(anchor="w", pady=(2, 12))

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
        self._traducible(ttk.Button(botones, command=self._elegir_pdfs), "boton.elegir_pdfs").pack(side="left")
        self._traducible(ttk.Button(botones, command=self._elegir_carpeta), "boton.elegir_carpeta").pack(
            side="left", padx=(8, 0)
        )

        # Opciones.
        opciones = ttk.Frame(marco)
        opciones.pack(fill="x", pady=(14, 6))
        self._traducible(ttk.Label(opciones), "opcion.guardar").grid(row=0, column=0, sticky="w")
        self._traducible(ttk.Radiobutton(opciones, variable=self.guardar_junto, value=True), "opcion.junto").grid(
            row=0, column=1, sticky="w", padx=(8, 0)
        )
        self._traducible(
            ttk.Radiobutton(opciones, variable=self.guardar_junto, value=False, command=self._elegir_salida),
            "opcion.otra_carpeta",
        ).grid(row=0, column=2, sticky="w", padx=(12, 0))
        self.etiqueta_salida = ttk.Label(opciones, text="", style="Suave.TLabel")
        self.etiqueta_salida.grid(row=0, column=3, sticky="w", padx=(8, 0))
        self._traducible(ttk.Checkbutton(opciones, variable=self.usar_ocr), "opcion.ocr").grid(
            row=1, column=0, columnspan=3, sticky="w", pady=(6, 0)
        )
        self.etiqueta_ocr = ttk.Label(opciones, style="Suave.TLabel")
        self.etiqueta_ocr.grid(row=1, column=3, sticky="w", padx=(8, 0), pady=(6, 0))
        # El idioma del .md va aparte del de la ventana: el .md lo lee Claude.
        # En su propio marco, para que una etiqueta larga no ensanche la columna de "Guardar el .md:".
        fila_md = ttk.Frame(opciones)
        fila_md.grid(row=2, column=0, columnspan=4, sticky="w", pady=(6, 0))
        self._traducible(ttk.Label(fila_md), "opcion.idioma_md").pack(side="left")
        self.selector_idioma_md = ttk.Combobox(
            fila_md, values=list(i18n.IDIOMAS.values()), state="readonly", width=10
        )
        self.selector_idioma_md.set(i18n.IDIOMAS[i18n.idioma_md()])
        self.selector_idioma_md.bind("<<ComboboxSelected>>", self._al_elegir_idioma_md)
        self.selector_idioma_md.pack(side="left", padx=(8, 0))

        # Resultados.
        columnas = ("paginas", "contenido", "tokens", "estado")
        self.tabla = ttk.Treeview(marco, columns=columnas, show="tree headings", selectmode="browse")
        for columna in ("#0", "contenido", "estado"):
            self.tabla.heading(columna, anchor="w")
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
        self.boton_cancelar = self._traducible(
            ttk.Button(pie, command=self._cancelar, state="disabled"), "boton.cancelar"
        )
        self.boton_cancelar.pack(side="right")
        self.boton_carpeta = self._traducible(
            ttk.Button(pie, command=self._abrir_carpeta, state="disabled"), "boton.abrir_carpeta"
        )
        self.boton_carpeta.pack(side="right", padx=(0, 8))
        self.boton_md = self._traducible(ttk.Button(pie, command=self._abrir_md, state="disabled"), "boton.abrir_md")
        self.boton_md.pack(side="right", padx=(0, 8))
        self.progreso = ttk.Progressbar(pie, mode="determinate", length=self._px(160))
        self.progreso.pack(side="left")
        self.estado = ttk.Label(pie, style="Suave.TLabel")
        self.estado.pack(side="left", padx=(10, 8), fill="x", expand=True)

        self._aplicar_idioma()

    def _px(self, pixeles: float) -> int:
        return round(pixeles * self.escala)

    def _traducible(self, widget, clave: str):
        """Le pone al widget el texto de `clave` y lo anota para cambiarlo junto con el idioma."""
        widget.configure(text=t(clave))
        self._traducibles.append((widget, clave))
        return widget

    def _dibujar_zona(self, _evento=None) -> None:
        z = self.zona
        z.delete("all")
        ancho, alto = z.winfo_width(), z.winfo_height()
        z.configure(bg=COLOR_ZONA_ACTIVA if self._zona_activa else COLOR_ZONA)
        z.create_rectangle(4, 4, ancho - 4, alto - 4, outline=COLOR_BORDE, dash=(6, 4), width=2)
        principal = t("zona.soltar") if self._zona_activa else t("zona.arrastrar")
        z.create_text(ancho / 2, alto / 2 - self._px(12), text=principal, font=(FUENTE, 13, "bold"), fill="#1f2a37")
        secundario = t("zona.clic") if TkinterDnD is not None else t("zona.sin_arrastre")
        z.create_text(ancho / 2, alto / 2 + self._px(14), text=secundario, font=(FUENTE, 10), fill=COLOR_TEXTO_SUAVE)

    def _resaltar_zona(self, activa: bool) -> None:
        self._zona_activa = activa
        self._dibujar_zona()

    def _revisar_ocr(self) -> None:
        self.eventos.put(("ocr", None, self.conversor.config_ocr()))

    # ------------------------------------------------------------------ #
    # Idioma
    # ------------------------------------------------------------------ #

    def _al_elegir_idioma(self, _evento=None) -> None:
        nombre = self.selector_idioma.get()
        codigo = next(c for c, n in i18n.IDIOMAS.items() if n == nombre)
        self.selector_idioma.selection_clear()
        if codigo != i18n.idioma():
            self.cambiar_idioma(codigo)

    def _al_elegir_idioma_md(self, _evento=None) -> None:
        nombre = self.selector_idioma_md.get()
        self.selector_idioma_md.selection_clear()
        self.cambiar_idioma_md(next(c for c, n in i18n.IDIOMAS.items() if n == nombre))

    def cambiar_idioma_md(self, codigo: str) -> None:
        """El idioma de los próximos .md; los que ya están en cola o convertidos no cambian."""
        i18n.establecer_md(codigo)
        i18n.guardar_preferencia(codigo, i18n.CLAVE_IDIOMA_MD)
        self.selector_idioma_md.set(i18n.IDIOMAS[codigo])

    def cambiar_idioma(self, codigo: str) -> None:
        i18n.establecer(codigo)
        i18n.guardar_preferencia(codigo)
        self.selector_idioma.set(i18n.IDIOMAS[codigo])
        self._aplicar_idioma()

    def _aplicar_idioma(self) -> None:
        """Vuelve a escribir todos los textos de la ventana en el idioma actual."""
        self.raiz.title(t("ventana.titulo_barra"))
        for widget, clave in self._traducibles:
            widget.configure(text=t(clave))
        for columna, clave in COLUMNAS:
            self.tabla.heading(columna, text=t(clave))
        self._dibujar_zona()
        self._pintar_ocr()
        self._pintar_estado()
        for fila in self.estado_fila:
            self._pintar_fila(fila)

    def _pintar_ocr(self) -> None:
        if self._ocr is None:
            self.etiqueta_ocr.configure(text=t("ocr.buscando"))
            return
        config, avisos = self._ocr
        texto = t("ocr.listo", idiomas=config.idiomas) if config is not None else t("ocr.no_instalado")
        if avisos:
            texto += " · " + str(avisos[0])[:80] + "…"
        self.etiqueta_ocr.configure(text=texto)

    def _mostrar_estado(self, clave: str, **datos) -> None:
        self._estado = (clave, datos)
        self._pintar_estado()

    def _pintar_estado(self) -> None:
        clave, datos = self._estado
        self.estado.configure(text=t(clave, **datos))

    def _mostrar_pendientes(self) -> None:
        if self.pendientes == 1:
            self._mostrar_estado("estado.pendientes_uno")
        else:
            self._mostrar_estado("estado.pendientes_varios", n=self.pendientes)

    def _cambiar_fila(self, fila: str, *estado) -> None:
        self.estado_fila[fila] = estado
        self._pintar_fila(fila)

    def _pintar_fila(self, fila: str) -> None:
        estado = self.estado_fila[fila]
        if estado[0] == "fin":
            self._pintar_resultado(fila, estado[1])
        elif estado[0] == "pagina":
            self.tabla.set(fila, "estado", t("fila.pagina", hechas=estado[1], total=estado[2]))
        else:
            self.tabla.set(fila, "estado", t(ESTADOS_SIMPLES[estado[0]]))

    def _pintar_resultado(self, fila: str, resumen: Resumen) -> None:
        if resumen.resultado is None:
            self.tabla.item(fila, values=("–", "–", "–", f"✖ {resumen.error}"), tags=("error",))
            return
        res = resumen.resultado
        if res.advertencias:
            estado, etiqueta = "⚠ " + "; ".join(map(str, res.advertencias)), "aviso"
        else:
            estado, etiqueta = "✔ " + t("fila.listo"), "listo"
        valores = (res.total_paginas, tipos_texto(res), f"{estimar_tokens(res.markdown):,}", estado)
        self.tabla.item(fila, values=valores, tags=(etiqueta,))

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
            parent=self.raiz,
            title=t("dialogo.elegir_pdfs"),
            filetypes=[("PDF", "*.pdf"), (t("dialogo.todos_los_archivos"), "*.*")],
        )
        if rutas:
            self.encolar([Path(r) for r in rutas])

    def _elegir_carpeta(self) -> None:
        carpeta = filedialog.askdirectory(parent=self.raiz, title=t("dialogo.elegir_carpeta"))
        if carpeta:
            self.encolar([Path(carpeta)])

    def _elegir_salida(self) -> None:
        carpeta = filedialog.askdirectory(parent=self.raiz, title=t("dialogo.carpeta_salida"))
        if carpeta:
            self.carpeta_salida = Path(carpeta)
            self.etiqueta_salida.configure(text=str(self.carpeta_salida))
        elif self.carpeta_salida is None:
            self.guardar_junto.set(True)

    def encolar(self, rutas: list[Path]) -> None:
        salida = None if self.guardar_junto.get() else self.carpeta_salida
        trabajos, problemas = buscar_trabajos(rutas, salida)
        if problemas:
            messagebox.showwarning(t("dialogo.problemas"), "\n".join(map(str, problemas)), parent=self.raiz)
        if not trabajos:
            return
        for trabajo in trabajos:
            fila = self.tabla.insert("", "end", text=trabajo.pdf.name, values=("", "", "", ""))
            self.filas[trabajo.pdf] = fila
            self.destinos[fila] = trabajo.destino
            self._cambiar_fila(fila, "cola")
        self.pendientes += len(trabajos)
        self.conversor.lotes.put(Lote(trabajos, salida, self.usar_ocr.get(), i18n.idioma_md()))
        self.boton_cancelar.configure(state="normal")
        self._mostrar_pendientes()

    def _cancelar(self) -> None:
        self.conversor.cancelar.set()
        self.boton_cancelar.configure(state="disabled")
        self._mostrar_estado("estado.cancelando")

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
            self._ocr = dato
            self._pintar_ocr()
        elif tipo == "inicio":
            self._cambiar_fila(fila, "convirtiendo")
            self.tabla.see(fila)
            self.progreso.configure(value=0, maximum=1)
            self._mostrar_estado("estado.convirtiendo", nombre=trabajo.pdf.name)
        elif tipo == "avance":
            hechas, total = dato
            self.progreso.configure(value=hechas, maximum=total)
            self._cambiar_fila(fila, "pagina", hechas, total)
        elif tipo == "fin":
            self._mostrar_resultado(fila, dato)
            self.pendientes -= 1
        elif tipo == "cancelado":
            self._cambiar_fila(fila, "cancelado")
            self.pendientes -= 1
        elif tipo == "lote":
            if dato is not None:
                self.ultimo_indice = dato
            if self.pendientes <= 0:
                self.pendientes = 0
                self.boton_cancelar.configure(state="disabled")
                self.progreso.configure(value=0)
                if dato is not None:
                    self._mostrar_estado("estado.listo_indice", indice=dato.name, carpeta=dato.parent.name)
                else:
                    self._mostrar_estado("estado.listo")
            self._actualizar_botones()

    def _mostrar_resultado(self, fila: str, resumen: Resumen) -> None:
        self._cambiar_fila(fila, "fin", resumen)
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
    idioma, argv = i18n.separar_idioma(argv)  # el resto son archivos (desde "Enviar a")
    # `--idioma` y PLANOS2MD_LANG no se guardan como preferencia; un código desconocido se ignora.
    i18n.establecer(i18n.elegir_idioma(idioma))
    i18n.establecer_md(i18n.elegir_idioma_md())
    raiz = crear_raiz()
    app = Aplicacion(raiz)
    if argv:  # desde "Enviar a": empezar con lo que eligió el usuario
        raiz.after(200, lambda: app.encolar([Path(a) for a in argv]))
    raiz.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
