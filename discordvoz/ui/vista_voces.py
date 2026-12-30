"""Pestaña «Voces»: lista de usuarios, filtros y formulario de la voz de cada persona."""
import asyncio
import re
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from .. import audio, tts
from ..texto import clave_autor, nombre_hablado
from ..tts.fish import cfg_para_probar, es_fish
from .constantes import FILTROS, RE_TONO, RE_VEL
from ..i18n import tr


class VistaVocesMixin:
    def _tab_voces(self, tab):
        tab.columnconfigure(0, weight=3)
        tab.columnconfigure(1, weight=2)
        tab.rowconfigure(0, weight=1)

        # tarjeta izquierda: buscador, filtro y tabla
        izq = self.tarjeta(tab, tr("Usuarios"))
        izq.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        izq.columnconfigure(0, weight=1)
        izq.rowconfigure(2, weight=1)
        barra = ttk.Frame(izq, style="Tarjeta.TFrame")
        barra.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        ttk.Label(barra, text="🔎", style="Tarjeta.TLabel").pack(side="left")
        self.var_buscar = tk.StringVar()
        ttk.Entry(barra, textvariable=self.var_buscar, width=18).pack(side="left", padx=(6, 12))
        self.var_buscar.trace_add("write", lambda *_a: self._refrescar_tabla())
        self.var_filtro = tk.StringVar(value=tr(FILTROS[0]))
        cb = self._combo(barra, textvariable=self.var_filtro, values=[tr(x) for x in FILTROS], state="readonly", width=17)
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", lambda _e: self._refrescar_tabla())
        self.resumen = tk.StringVar()

        self.tabla = ttk.Treeview(izq, columns=("usuario", "voz", "estado"), show="headings", selectmode="browse")
        for c, t, w in (("usuario", tr("Nombre en el chat"), 200), ("voz", tr("Voz"), 170), ("estado", tr("Tipo"), 120)):
            self.tabla.heading(c, text=t)
            self.tabla.column(c, width=w, anchor="w")
        sb = ttk.Scrollbar(izq, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=sb.set)
        self.tabla.grid(row=2, column=0, sticky="nsew")
        sb.grid(row=2, column=1, sticky="ns")
        ttk.Label(izq, textvariable=self.resumen, style="TarjetaSuave.TLabel").grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(10, 0))
        self.tabla.bind("<<TreeviewSelect>>", self._al_seleccionar)
        self.tabla.bind("<Double-1>", lambda _e: self.probar())
        self.tabla.bind("<Button-3>", self._menu_contextual)
        self.vacio = ttk.Label(self.tabla, style="TarjetaSuave.TLabel", justify="center")

        # tarjeta derecha: formulario de la voz
        der = self.tarjeta(tab, tr("Voz del usuario"))
        der.grid(row=0, column=1, sticky="nsew")
        der.columnconfigure(1, weight=1)
        self.var_sel = tk.StringVar(value=tr("Elige a alguien de la lista"))
        ttk.Label(der, textvariable=self.var_sel, style="TarjetaSuave.TLabel", wraplength=330).grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(0, 10))
        self.var_clave, self.var_voz = tk.StringVar(), tk.StringVar()
        self.var_vel, self.var_tono, self.var_leer = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.var_voz_nombre = tk.StringVar()
        marco_nombre = ttk.Frame(der, style="Tarjeta.TFrame")
        marco_nombre.columnconfigure(0, weight=1)
        ttk.Entry(marco_nombre, textvariable=self.var_voz_nombre).grid(row=0, column=0, sticky="ew")
        ttk.Button(marco_nombre, text=tr("🔎 Buscar"), command=self.buscar_nombre_voz, width=9).grid(
            row=0, column=1, padx=(6, 0))
        self.combo_voz = self._combo(der, textvariable=self.var_voz, values=self.voces_selector)
        campos = (
            (tr("Nombre / clave"), ttk.Entry(der, textvariable=self.var_clave)),
            (tr("Voz"), self.combo_voz),
            (tr("Nombre de la voz"), marco_nombre),
            (tr("Velocidad"), ttk.Entry(der, textvariable=self.var_vel)),
            (tr("Tono (Edge)"), ttk.Entry(der, textvariable=self.var_tono)),
            (tr("Leer como"), ttk.Entry(der, textvariable=self.var_leer)),
        )
        for k, (txt, w) in enumerate(campos, start=2):
            ttk.Label(der, text=txt, style="Tarjeta.TLabel").grid(row=k, column=0, sticky="w", pady=4)
            w.grid(row=k, column=1, sticky="ew", padx=(10, 0), pady=4)
        ttk.Label(der, style="TarjetaSuave.TLabel", justify="left", wraplength=430, text=(
            tr("Voz: nombre de Edge, fish:ID, sapi:… (Windows), loquendo:… o xtts:ruta.wav\n"
            "Nombre de la voz: cómo se ve en la lista; el ID solo aparece al elegir a la persona.\n"
            "Velocidad: +30%   ·   Tono: -4Hz   (vacío = automático)\n"
            "Una clave con ~ delante (~ana) coincide si el nombre CONTIENE esa parte.")
        )).grid(row=8, column=0, columnspan=2, sticky="w", pady=(8, 12))
        fila = ttk.Frame(der, style="Tarjeta.TFrame")
        fila.grid(row=9, column=0, columnspan=2, sticky="ew")
        fila.columnconfigure(0, weight=1)
        fila.columnconfigure(1, weight=1)
        for txt, cmd, f, c, span, est in (
            (tr("🔊 Probar"), self.probar, 0, 0, 1, "TButton"),
            (tr("💾 Guardar voz fija"), self.guardar_voz, 0, 1, 1, "Primario.TButton"),
            (tr("🗑 Quitar voz fija"), self.quitar_voz, 1, 0, 1, "Peligro.TButton"),
            (tr("🚫 Ignorar / permitir"), self.alternar_ignorado, 1, 1, 1, "TButton"),
            (tr("👥 Misma persona que…"), self.misma_persona, 2, 0, 2, "TButton"),
        ):
            ttk.Button(fila, text=txt, command=cmd, style=est).grid(
                row=f, column=c, columnspan=span, sticky="ew", padx=3, pady=3)

    def _nombres_en_tabla(self):
        c = clave_autor
        nombres = list(self.usuarios_vistos)
        vistos = {c(x) for x in nombres}
        for k in self.raw.get("usuarios", {}):
            if k.lower().startswith("ejemplo"):
                continue
            if k.startswith("~") or c(k) not in vistos:
                nombres.append(k)
                vistos.add(c(k))
        return nombres

    def _describir(self, nombre):
        """(voz que se muestra, tipo de voz: fish/xtts/fija/auto, ¿ignorado?)"""
        c = clave_autor
        ign = c(nombre) in self.cfg["ignorar_usuarios"]
        ov = self.voces._override(nombre)
        if "voz" in ov:
            voz = ov["voz"].strip()
            nombre_voz = str(ov.get("voz_nombre") or "").strip()  # «Personaje»: así se ve en la lista; el ID, solo al elegirla
            if es_fish(voz):
                return (nombre_voz or tts.fish.normalizar(voz)), "fish", ign
            return (nombre_voz or voz), ("xtts" if voz.lower().startswith("xtts:") else "fija"), ign
        asign = self.voces.estado["asignadas"].get(c(nombre))
        return (asign["voz"] if asign else tr("(automática)")), "auto", ign

    def buscar_nombre_voz(self):
        """Botón «Buscar»: pide a Fish Audio el nombre de la voz escrita en el formulario."""
        voz = self.var_voz.get().strip()
        if not es_fish(voz):
            messagebox.showinfo("DiscordVoz", tr("Esto solo sirve con voces de Fish Audio (fish:ID)."))
            return
        self.estado.set(tr("Buscando el nombre de la voz en Fish Audio…"))
        self._buscar_titulo(voz, None)

    def _buscar_titulo(self, voz, destino, silencioso=False):
        cfg = self.cfg

        def hilo():
            try:
                self.eventos.put(("titulo", (destino, voz, tts.fish.titulo_modelo(voz, cfg))))
            except Exception as e:
                if not silencioso:
                    self.eventos.put(("error", tr("No se pudo buscar el nombre de la voz: {e}", e=e)))

        threading.Thread(target=hilo, daemon=True).start()

    def _aplicar_titulo(self, destino, voz, titulo):
        if destino is None:  # botón «Buscar»: solo rellena el campo
            self.var_voz_nombre.set(titulo)
            return
        k = self._clave_cfg(destino)
        datos = self.raw.get("usuarios", {}).get(k) if k else None
        if datos and not datos.get("voz_nombre") and es_fish(datos.get("voz", "")) \
                and tts.fish.normalizar(datos["voz"]) == tts.fish.normalizar(voz):
            datos["voz_nombre"] = titulo
            self.cfg["usuarios"][k.lower()] = dict(datos)
            self._guardar_raw()
            self._refrescar_tabla()

    def _pasa_filtro(self, tipo, ign):
        f = {tr(x): x for x in FILTROS}.get(self.var_filtro.get(), FILTROS[0])  # la etiqueta se traduce
        if f == "Con voz de Fish":
            return tipo == "fish"
        if f == "Con otra voz fija":
            return tipo in ("fija", "xtts")
        if f == "Automáticos":
            return tipo == "auto"
        if f == "Ignorados":
            return ign
        return True

    def _refrescar_tabla(self):
        sel = self.nombre_sel()
        self._ignorar_sel = True
        self.raiz.after_idle(lambda: setattr(self, "_ignorar_sel", False))
        self.tabla.delete(*self.tabla.get_children())
        self.filas = {}
        cuenta = {"fish": 0, "otra": 0, "auto": 0, "ign": 0}
        c = clave_autor
        buscar = self.var_buscar.get().strip().lower()
        kb = c(buscar) if buscar else ""
        hay = False
        for i, nombre in enumerate(self._nombres_en_tabla()):
            voz, tipo, ign = self._describir(nombre)
            hay = True
            cuenta["fish" if tipo == "fish" else "otra" if tipo in ("fija", "xtts") else "auto"] += 1
            cuenta["ign"] += ign
            if not self._pasa_filtro(tipo, ign):
                continue
            if buscar and buscar not in nombre.lower() and buscar not in voz.lower() and not (kb and kb in c(nombre)):
                continue
            iid = str(i)
            raya = "par" if len(self.filas) % 2 == 0 else "impar"
            self.filas[iid] = nombre
            self.tabla.insert("", "end", iid=iid, values=(nombre, voz, tr(tipo) + (tr(" · ignorado") if ign else "")),
                              tags=(raya, tipo, "ign") if ign else (raya, tipo))
            if nombre == sel:
                self.tabla.selection_set(iid)
        if self.filas:
            self.vacio.place_forget()
        else:
            self.vacio.configure(text=(tr("Ningún usuario coincide con el filtro o la búsqueda.") if hay else
                                       tr("Aún no hay usuarios.\nInicia la lectura: aparecerán cuando alguien escriba.")))
            self.vacio.place(relx=0.5, rely=0.45, anchor="center")
        self.resumen.set(tr("Con voz de Fish: {fish}   ·   otras fijas: {otra}   ·   automáticas: {auto}   ·   ignorados: {ign}",
                           fish=cuenta["fish"], otra=cuenta["otra"], auto=cuenta["auto"], ign=cuenta["ign"]))
        self.tabla_sucia = False

    def nombre_sel(self):
        s = self.tabla.selection()
        return self.filas.get(s[0]) if s else None

    def _al_seleccionar(self, _=None):
        if self._ignorar_sel:
            return
        nombre = self.nombre_sel()
        if not nombre:
            return
        ov = self.voces._override(nombre)
        self.var_sel.set(nombre)
        self.var_clave.set(nombre)
        self.var_voz.set(ov.get("voz", ""))
        self.var_voz_nombre.set(ov.get("voz_nombre", ""))
        self.var_vel.set(ov.get("velocidad", ""))
        self.var_tono.set(ov.get("tono", ""))
        self.var_leer.set(ov.get("leer_como", ""))

    def _datos_formulario(self):
        voz, vel = self.var_voz.get().strip(), self.var_vel.get().strip()
        if re.fullmatch(r"[0-9a-fA-F]{32}", voz):  # ID de Fish Audio pegado sin "fish:"
            voz = "fish:" + voz
            self.var_voz.set(voz)
        tono, leer = self.var_tono.get().strip(), self.var_leer.get().strip()
        if vel and not RE_VEL.match(vel):
            messagebox.showwarning("DiscordVoz", tr("La velocidad debe verse así: +30% o -10%"))
            return None
        if tono and not RE_TONO.match(tono):
            messagebox.showwarning("DiscordVoz", tr("El tono debe verse así: +4Hz o -6Hz"))
            return None
        datos = {"voz": voz}
        if vel:
            datos["velocidad"] = vel
        if tono:
            datos["tono"] = tono
        if leer:
            datos["leer_como"] = leer
        nombre_voz = self.var_voz_nombre.get().strip()
        if nombre_voz:
            datos["voz_nombre"] = nombre_voz[:60]
        return datos

    def guardar_voz(self):
        clave = self.var_clave.get().strip()
        datos = self._datos_formulario()
        if datos is None:
            return
        if not clave or not datos["voz"]:
            messagebox.showwarning("DiscordVoz", tr("Escribe el nombre y elige una voz."))
            return
        voz = datos["voz"]
        if voz not in self.pool and not voz.lower().startswith(("fish:", "xtts:")):
            if not messagebox.askyesno("DiscordVoz", tr("Esa voz no está en la lista de Edge ni empieza con fish: o xtts:.\n¿Guardar de todos modos?")):
                return
        self._quitar_usuario(clave)
        self.raw.setdefault("usuarios", {})[clave] = datos
        self.cfg["usuarios"][clave.lower()] = dict(datos)
        self._guardar_raw()
        self._refrescar_tabla()
        if es_fish(voz) and not datos.get("voz_nombre"):
            self._buscar_titulo(voz, clave, silencioso=True)  # si hay clave, pone solo el nombre («Personaje»)

    def quitar_voz(self):
        clave = self.var_clave.get().strip()
        if not clave or self._clave_cfg(clave) is None:
            messagebox.showinfo("DiscordVoz", tr("Ese usuario no tiene voz fija."))
            return
        self._quitar_usuario(clave)
        self._guardar_raw()
        self._refrescar_tabla()

    def alternar_ignorado(self):
        nombre = self.var_clave.get().strip()
        if not nombre:
            return
        c = clave_autor
        lista = self.raw.setdefault("ignorar_usuarios", [])
        if c(nombre) in self.cfg["ignorar_usuarios"]:
            lista[:] = [u for u in lista if c(u) != c(nombre)]
        else:
            lista.append(nombre)
        self.cfg["ignorar_usuarios"] = [c(u) for u in lista]
        self._guardar_raw()
        self._refrescar_tabla()

    def misma_persona(self):
        nombre = self.var_clave.get().strip()
        if not nombre:
            messagebox.showinfo("DiscordVoz", tr("Primero elige en la lista al usuario con el nombre nuevo."))
            return
        con_voz = [k for k in self.raw.get("usuarios", {}) if not k.lower().startswith("ejemplo")]
        if not con_voz:
            messagebox.showinfo("DiscordVoz", tr("Todavía no hay ninguna voz fija para copiar."))
            return
        d = tk.Toplevel(self.raiz)
        d.title(tr("Misma persona que…"))
        d.configure(bg=self.pal["fondo"])
        d.transient(self.raiz)
        d.grab_set()
        ttk.Label(d, text=tr("«{nombre}» usará la misma voz fija que:", nombre=nombre), padding=14).pack()
        var = tk.StringVar(value=con_voz[0])
        self._combo(d, textvariable=var, values=con_voz, state="readonly", width=42).pack(padx=14)

        def aceptar():
            datos = dict(self.raw["usuarios"][var.get()])
            self._quitar_usuario(nombre)
            self.raw["usuarios"][nombre] = datos
            self.cfg["usuarios"][nombre.lower()] = dict(datos)
            self._guardar_raw()
            d.destroy()
            self._refrescar_tabla()

        ttk.Button(d, text=tr("Aceptar"), style="Primario.TButton", command=aceptar).pack(pady=14)
        self._pintar_extras()

    def probar(self):
        datos = self._datos_formulario()
        if datos is None:
            return
        perfil = {
            "voz": datos["voz"] or self.pool[0],
            "tono": datos.get("tono", "+0Hz"),
            "velocidad": datos.get("velocidad", self.cfg["velocidad"]),
        }
        nombre = datos.get("leer_como") or nombre_hablado(self.var_clave.get() or tr("alguien"), {})
        texto = tr("Hola, soy {nombre}. Así sueno en el chat.", nombre=nombre)

        def hilo():
            try:
                loop = asyncio.new_event_loop()
                audio.reproducir(tts.sintetizar(loop, texto, perfil, cfg_para_probar(self.cfg)))
            except Exception as e:
                self.eventos.put(("error", tr("No se pudo probar la voz: {e}", e=e)))

        threading.Thread(target=hilo, daemon=True).start()

    def _menu_contextual(self, ev):
        iid = self.tabla.identify_row(ev.y)
        if not iid:
            return
        self.tabla.selection_set(iid)
        self.raiz.update_idletasks()
        try:
            self.menu_fila.tk_popup(ev.x_root, ev.y_root)
        finally:
            self.menu_fila.grab_release()
