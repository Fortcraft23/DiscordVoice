"""Pestaña «Idioma»: cambiar de idioma al instante y añadir idiomas propios."""
import os
from tkinter import messagebox, simpledialog, ttk

from .. import i18n, tts
from ..i18n import tr
from .constantes import TODOS


class IdiomaMixin:
    def _tab_idioma(self, tab):
        tab.columnconfigure(0, weight=1)
        caja = self.tarjeta(tab, tr("Idioma"))
        caja.grid(row=0, column=0, sticky="new")
        caja.columnconfigure(1, weight=1)
        self._idiomas = i18n.idiomas()
        nombres = [n for _, n in self._idiomas]
        ttk.Label(caja, text=tr("Idioma del programa"), style="Tarjeta.TLabel").grid(row=1, column=0, sticky="w")
        self.combo_idioma = self._combo(caja, values=nombres, state="readonly", width=32)
        self.combo_idioma.grid(row=1, column=1, sticky="w", padx=(10, 0))
        codigos = [c for c, _ in self._idiomas]
        if i18n.actual() in codigos:
            self.combo_idioma.current(codigos.index(i18n.actual()))
        self.combo_idioma.bind("<<ComboboxSelected>>",
                               lambda _e: self.cambiar_idioma(self._idiomas[self.combo_idioma.current()][0]))
        ttk.Label(caja, style="TarjetaSuave.TLabel", justify="left", wraplength=760, text=tr(
            "Cambia los textos, las frases que se leen en voz alta y las voces automáticas. Los nombres y los mensajes "
            "del chat no se traducen.")).grid(row=2, column=0, columnspan=2, sticky="w", pady=(12, 18))
        ttk.Label(caja, text=tr("Añade tu idioma"), style="TarjetaTitulo.TLabel").grid(row=3, column=0, sticky="w")
        ttk.Label(caja, style="TarjetaSuave.TLabel", justify="left", wraplength=760, text=tr(
            "1. Crea una plantilla (trae los textos en inglés).\n2. Abre el archivo con el Bloc de notas y traduce lo que "
            "está a la derecha de los dos puntos; no cambies las palabras entre llaves { }.\n3. Guarda y pulsa «Recargar idiomas»."
        )).grid(row=4, column=0, columnspan=2, sticky="w", pady=(6, 10))
        fila = ttk.Frame(caja, style="Tarjeta.TFrame")
        fila.grid(row=5, column=0, columnspan=2, sticky="w")
        for texto, orden in ((tr("➕ Crear plantilla"), self.crear_idioma), (tr("📂 Abrir carpeta de idiomas"), self.abrir_idiomas),
                             (tr("🔄 Recargar idiomas"), self.recargar_idiomas)):
            ttk.Button(fila, text=texto, command=orden).pack(side="left", padx=(0, 8))

    def cambiar_idioma(self, codigo):
        i18n.usar(codigo)
        self._poner("idioma", i18n.actual())
        try:
            self.pool = tts.edge.armar_pool(self.cfg)
            self.voces.cambiar_pool(self.pool)
        except (SystemExit, Exception) as e:  # sin internet: se conservan las voces anteriores
            messagebox.showwarning("DiscordVoz", tr("No se pudieron cargar las voces de este idioma: {e}", e=e))
        self.voces_selector = self.pool + tts.sapi.nombres()
        self.raiz.after_idle(self._reconstruir)

    def _reconstruir(self):
        """Vuelve a dibujar la ventana en el idioma nuevo, sin detener la lectura."""
        pestana = self.libreta.index(self.libreta.select())
        arriba = self.var_arriba.get()
        for w in self.raiz.winfo_children():
            w.destroy()
        self._combos = []
        self._construir()
        self.var_arriba.set(arriba)
        self.raiz.title(tr("DiscordVoz · control de voces"))
        self.combo_canal.configure(values=[tr(TODOS)] + self.canales_vistos)
        self._pintar_extras()
        self._refrescar_tabla()
        self.libreta.select(pestana)

    def crear_idioma(self):
        codigo = simpledialog.askstring("DiscordVoz", tr("Código del idioma (por ejemplo fr, pt-BR o de):"), parent=self.raiz)
        if not codigo:
            return
        nombre = simpledialog.askstring("DiscordVoz", tr("Nombre del idioma (como quieres verlo en la lista):"), parent=self.raiz)
        if nombre is None:
            return
        try:
            ruta = i18n.guardar_plantilla(codigo, nombre)
        except FileExistsError as e:
            messagebox.showinfo("DiscordVoz", tr("Ese idioma ya tiene un archivo:\n{ruta}", ruta=e))
            return
        except (ValueError, OSError) as e:
            messagebox.showwarning("DiscordVoz", str(e))
            return
        messagebox.showinfo("DiscordVoz", tr("Plantilla creada:\n{ruta}", ruta=ruta))
        self.recargar_idiomas()

    def abrir_idiomas(self):
        i18n.CARPETA_USUARIO.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(i18n.CARPETA_USUARIO)
        except AttributeError:  # no es Windows
            messagebox.showinfo("DiscordVoz", str(i18n.CARPETA_USUARIO))

    def recargar_idiomas(self):
        i18n.cargar()
        self.cambiar_idioma(i18n.actual())
