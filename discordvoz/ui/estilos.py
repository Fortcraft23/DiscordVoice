"""Estilos de ttk según el tema, tarjetas y listas desplegables."""
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from .tema import TEMAS


class EstilosMixin:
    def _estilos(self):
        p = self.pal = TEMAS[self.tema]
        r, e = self.raiz, ttk.Style(self.raiz)
        e.theme_use("clam")
        base = tkfont.nametofont("TkDefaultFont")
        if "Segoe UI" in tkfont.families(r):
            base.configure(family="Segoe UI")
        base.configure(size=10)
        fam = base.actual("family")
        self.f_negrita = tkfont.Font(family=fam, size=10, weight="bold")
        self.f_titulo = tkfont.Font(family=fam, size=19, weight="bold")
        self.f_sub = tkfont.Font(family=fam, size=12, weight="bold")
        r.configure(bg=p["fondo"])
        r.option_add("*TCombobox*Listbox.font", base)
        e.configure(".", background=p["fondo"], foreground=p["texto"], fieldbackground=p["campo"],
                    bordercolor=p["borde"], lightcolor=p["borde"], darkcolor=p["borde"], troughcolor=p["campo"],
                    focuscolor=p["acento"], selectbackground=p["acento"], selectforeground="#ffffff",
                    insertcolor=p["texto"], font=base)
        e.configure("TFrame", background=p["fondo"])
        e.configure("Tarjeta.TFrame", background=p["tarjeta"], bordercolor=p["borde"])
        e.configure("TLabel", background=p["fondo"], foreground=p["texto"])
        e.configure("Tarjeta.TLabel", background=p["tarjeta"])
        e.configure("Suave.TLabel", foreground=p["suave"])
        e.configure("TarjetaSuave.TLabel", background=p["tarjeta"], foreground=p["suave"])
        e.configure("Titulo.TLabel", font=self.f_titulo)
        e.configure("TarjetaTitulo.TLabel", background=p["tarjeta"], font=self.f_sub)
        e.configure("Pastilla.TLabel", background=p["tarjeta"], font=self.f_negrita, padding=(12, 4))
        for nombre, fondo, hover, texto in (
            ("TButton", p["boton"], p["boton2"], p["texto"]),
            ("Primario.TButton", p["acento"], p["acento2"], "#ffffff"),
            ("Peligro.TButton", p["mal"], p["mal2"], "#ffffff"),
        ):
            e.configure(nombre, background=fondo, foreground=texto, bordercolor=fondo, lightcolor=fondo,
                        darkcolor=fondo, padding=(12, 7), relief="flat", focusthickness=0)
            e.map(nombre, background=[("active", hover), ("pressed", hover), ("disabled", p["campo"])],
                  bordercolor=[("active", hover)], lightcolor=[("active", hover)], darkcolor=[("active", hover)],
                  foreground=[("disabled", p["suave"])])
        for w in ("TEntry", "TCombobox", "TSpinbox"):
            e.configure(w, fieldbackground=p["campo"], foreground=p["texto"], bordercolor=p["borde"],
                        lightcolor=p["campo"], darkcolor=p["campo"], insertcolor=p["texto"], padding=6,
                        arrowcolor=p["suave"], background=p["boton"])
        e.map("TEntry", bordercolor=[("focus", p["acento"])])
        e.map("TCombobox", fieldbackground=[("readonly", p["campo"])], foreground=[("readonly", p["texto"])],
              selectbackground=[("readonly", p["campo"])], selectforeground=[("readonly", p["texto"])],
              bordercolor=[("focus", p["acento"])])
        for nombre, fondo in (("TCheckbutton", p["tarjeta"]), ("Fondo.TCheckbutton", p["fondo"])):
            e.configure(nombre, background=fondo, foreground=p["texto"], indicatorcolor=p["campo"],
                        focuscolor=fondo, bordercolor=p["borde"])
            e.map(nombre, background=[("active", fondo)],
                  indicatorcolor=[("selected", p["acento"]), ("pressed", p["acento2"])])
        e.configure("Horizontal.TScale", background=p["acento"], troughcolor=p["borde"], bordercolor=p["fondo"],
                    lightcolor=p["acento"], darkcolor=p["acento"])
        e.configure("TNotebook", background=p["fondo"], borderwidth=0, bordercolor=p["fondo"],
                    lightcolor=p["fondo"], darkcolor=p["fondo"], tabmargins=(0, 0, 0, 0))
        e.configure("TNotebook.Tab", background=p["fondo"], foreground=p["suave"], padding=(20, 10),
                    borderwidth=0, bordercolor=p["fondo"], lightcolor=p["fondo"], darkcolor=p["fondo"],
                    font=self.f_negrita)
        e.map("TNotebook.Tab", background=[("selected", p["tarjeta"]), ("active", p["boton"])],
              foreground=[("selected", p["texto"])], expand=[("selected", (0, 0, 0, 0))],
              bordercolor=[("selected", p["tarjeta"])], lightcolor=[("selected", p["tarjeta"])],
              darkcolor=[("selected", p["tarjeta"])])
        e.configure("Treeview", background=p["tarjeta"], fieldbackground=p["tarjeta"], foreground=p["texto"],
                    rowheight=30, borderwidth=0, bordercolor=p["tarjeta"], lightcolor=p["tarjeta"],
                    darkcolor=p["tarjeta"])
        e.configure("Treeview.Heading", background=p["campo"], foreground=p["suave"], relief="flat",
                    padding=(8, 7), font=self.f_negrita, bordercolor=p["campo"])
        e.map("Treeview", background=[("selected", p["acento"])], foreground=[("selected", "#ffffff")])
        e.map("Treeview.Heading", background=[("active", p["boton2"])])
        e.configure("Vertical.TScrollbar", background=p["boton"], troughcolor=p["tarjeta"],
                    bordercolor=p["tarjeta"], arrowcolor=p["suave"], lightcolor=p["boton"], darkcolor=p["boton"])

    def _pintar_extras(self):
        """Lo que no se pinta solo con el estilo: etiquetas de la tabla, menú contextual y listas desplegables."""
        p = self.pal
        self.raiz.configure(bg=p["fondo"])
        t = self.tabla
        t.tag_configure("par", background=p["tarjeta"])
        t.tag_configure("impar", background=p["franja"])
        t.tag_configure("fish", foreground=p["fish"])
        t.tag_configure("fija", foreground=p["fija"])
        t.tag_configure("xtts", foreground=p["fija"])
        t.tag_configure("auto", foreground=p["suave"])
        t.tag_configure("ign", foreground=p["mal"])
        self.menu_fila.configure(bg=p["tarjeta"], fg=p["texto"], activebackground=p["acento"],
                                 activeforeground="#ffffff", bd=0, relief="flat")
        for cb in self._combos:
            try:
                self.raiz.tk.eval(
                    f'set _pd [ttk::combobox::PopdownWindow {cb}]; $_pd.f.l configure -background "{p["campo"]}" '
                    f'-foreground "{p["texto"]}" -selectbackground "{p["acento"]}" -selectforeground "#ffffff" '
                    f'-borderwidth 0 -highlightthickness 0')
            except tk.TclError:
                pass

    def cambiar_tema(self):
        self.tema = "claro" if self.tema == "oscuro" else "oscuro"
        self._poner("tema", self.tema)
        self._estilos()
        self._pintar_extras()
        self.btn_tema.config(text="🌙" if self.tema == "claro" else "☀")

    def tarjeta(self, padre, titulo=None):
        marco = ttk.Frame(padre, style="Tarjeta.TFrame", padding=16)
        if titulo:
            ttk.Label(marco, text=titulo, style="TarjetaTitulo.TLabel").grid(
                row=0, column=0, columnspan=6, sticky="w", pady=(0, 12))
        return marco

    def _combo(self, padre, **kw):
        cb = ttk.Combobox(padre, **kw)
        self._combos.append(cb)
        return cb
