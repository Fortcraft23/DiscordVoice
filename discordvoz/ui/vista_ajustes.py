"""Pestaña «Ajustes»: canal, velocidad, límites, Fish Audio, voces de Windows y Discord."""
import asyncio
import os
import subprocess
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

from .. import audio, tts
from ..tts.fish import cfg_para_probar
from .constantes import MODELOS_FISH, OPCIONES_DISCORD, RE_VEL, TODOS
from ..i18n import tr


class AjustesMixin:
    def _tab_ajustes(self, tab):
        tab.columnconfigure(0, weight=1)
        tab.columnconfigure(1, weight=1)

        # Lectura
        lec = self.tarjeta(tab, tr("Lectura"))
        lec.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=(0, 10))
        lec.columnconfigure(1, weight=1)
        ttk.Label(lec, text=tr("Leer solo el canal"), style="Tarjeta.TLabel").grid(row=1, column=0, sticky="w", pady=4)
        actuales = self.cfg.get("canales") or []
        self.var_canal = tk.StringVar(value=actuales[0] if actuales else tr(TODOS))
        self.combo_canal = self._combo(lec, textvariable=self.var_canal, values=[tr(TODOS)])
        self.combo_canal.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=4)
        for ev in ("<<ComboboxSelected>>", "<Return>", "<FocusOut>"):
            self.combo_canal.bind(ev, self._aplicar_canal)
        ttk.Label(lec, text=tr("Velocidad global"), style="Tarjeta.TLabel").grid(row=2, column=0, sticky="w", pady=4)
        self.var_velg = tk.StringVar(value=self.cfg["velocidad"])
        e = ttk.Entry(lec, textvariable=self.var_velg, width=8)
        e.grid(row=2, column=1, sticky="w", padx=(10, 0), pady=4)
        for ev in ("<Return>", "<FocusOut>"):
            e.bind(ev, self._aplicar_velocidad)
        ttk.Label(lec, text=tr("Máx. caracteres"), style="Tarjeta.TLabel").grid(row=3, column=0, sticky="w", pady=4)
        self.var_max = tk.IntVar(value=self.cfg["max_caracteres"])
        sp = ttk.Spinbox(lec, from_=20, to=1000, increment=10, textvariable=self.var_max, width=7, command=self._aplicar_max)
        sp.grid(row=3, column=1, sticky="w", padx=(10, 0), pady=4)
        sp.bind("<Return>", self._aplicar_max)
        sp.bind("<FocusOut>", self._aplicar_max)
        ttk.Label(lec, text=tr("Ignorar repetidos (seg.)"), style="Tarjeta.TLabel").grid(row=4, column=0, sticky="w", pady=4)
        self.var_rep = tk.IntVar(value=int(self.cfg.get("ignorar_repetido_segundos", 4)))
        sr = ttk.Spinbox(lec, from_=0, to=30, textvariable=self.var_rep, width=7, command=self._aplicar_repetido)
        sr.grid(row=4, column=1, sticky="w", padx=(10, 0), pady=4)
        sr.bind("<Return>", self._aplicar_repetido)
        sr.bind("<FocusOut>", self._aplicar_repetido)
        self.var_nombres = tk.BooleanVar(value=self.cfg["decir_nombres"])
        self.var_enlaces = tk.BooleanVar(value=self.cfg["ignorar_enlaces"])
        self.var_resp = tk.BooleanVar(value=self.cfg.get("decir_respuesta", True))
        self.var_reg = tk.BooleanVar(value=bool(self.cfg.get("registro_activo")))
        for k, (txt, var, clave) in enumerate((
            (tr("Decir el nombre de quien escribe"), self.var_nombres, "decir_nombres"),
            (tr("Decir «respondiendo a …»"), self.var_resp, "decir_respuesta"),
            (tr("Ignorar mensajes con enlaces"), self.var_enlaces, "ignorar_enlaces"),
            (tr("Guardar registro de mensajes (moderación; avisa a los demás)"), self.var_reg, "registro_activo"),
        ), start=5):
            ttk.Checkbutton(lec, text=txt, variable=var,
                            command=lambda v=var, c=clave: self._poner(c, v.get())).grid(
                row=k, column=0, columnspan=2, sticky="w", pady=2)

        # Sonido
        son = self.tarjeta(tab, tr("Sonido"))
        son.grid(row=0, column=1, sticky="nsew", pady=(0, 10))
        ttk.Button(son, text=tr("🔊 Probar volumen"), command=self.probar_volumen).grid(row=1, column=0, sticky="w")
        ttk.Label(son, style="TarjetaSuave.TLabel", justify="left", wraplength=380, text=(
            tr("El control de volumen está arriba, siempre a la vista.\n\n"
            "De 0 a 100 % baja el volumen de las voces; de 100 a 200 % lo sube (puede distorsionar un poco) y "
            "se nota en los mensajes nuevos.\n\n"
            "Con el juego abierto: Ctrl+Alt+↑ / ↓ cambian el volumen, Ctrl+Alt+S salta el mensaje actual y "
            "Ctrl+Alt+P pausa.")
        )).grid(row=2, column=0, sticky="w", pady=(12, 0))
        ttk.Button(son, text=tr("🔄 Buscar voces de Windows / Loquendo"), command=self.buscar_voces_windows).grid(
            row=3, column=0, sticky="w", pady=(16, 0))
        self.var_sapi = tk.StringVar(value=tr("Voces locales, sin internet: se eligen como sapi:… o loquendo:… (guía, Apéndice D)."))
        ttk.Label(son, textvariable=self.var_sapi, style="TarjetaSuave.TLabel", justify="left", wraplength=380).grid(
            row=4, column=0, sticky="w", pady=(8, 0))

        # Fish Audio
        fish = self.tarjeta(tab, tr("Fish Audio"))
        fish.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        fish.columnconfigure(1, weight=1)
        ttk.Label(fish, text=tr("Clave API"), style="Tarjeta.TLabel").grid(row=1, column=0, sticky="w", pady=4)
        self.var_fish = tk.StringVar(value=self.cfg.get("fish_api_key", ""))
        self.entrada_fish = ttk.Entry(fish, textvariable=self.var_fish, show="•")
        self.entrada_fish.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=4)
        self.var_ver = tk.BooleanVar(value=False)
        ttk.Checkbutton(fish, text=tr("Mostrar la clave"), variable=self.var_ver,
                        command=lambda: self.entrada_fish.configure(show="" if self.var_ver.get() else "•")).grid(
            row=2, column=1, sticky="w", padx=(10, 0))
        ttk.Label(fish, text=tr("Modelo"), style="Tarjeta.TLabel").grid(row=3, column=0, sticky="w", pady=4)
        self.var_modelo = tk.StringVar(value=self.cfg.get("fish_modelo", "s2.1-pro-free"))
        c_modelo = self._combo(fish, textvariable=self.var_modelo, values=MODELOS_FISH, width=16)
        c_modelo.grid(row=3, column=1, sticky="w", padx=(10, 0), pady=4)
        for w_ in (self.entrada_fish, c_modelo):
            for ev in ("<Return>", "<FocusOut>", "<<ComboboxSelected>>"):
                w_.bind(ev, self._aplicar_fish)
        ttk.Label(fish, style="TarjetaSuave.TLabel", justify="left", wraplength=380, text=(
            tr("Gratis: modelo s2.1-pro-free (puede ser lento; si tarda, ese mensaje se lee con una voz de Edge). "
            "Hay un tope de texto por minuto para proteger tu saldo.")
        )).grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))

        # Discord
        dis = self.tarjeta(tab, tr("Discord"))
        dis.grid(row=1, column=1, sticky="nsew")
        ttk.Button(dis, text=tr("🔄 Reiniciar Discord (modo segundo plano)"), command=self.reiniciar_discord).grid(
            row=1, column=0, sticky="w")
        ttk.Label(dis, style="TarjetaSuave.TLabel", justify="left", wraplength=380, text=(
            tr("Cierra Discord y lo abre con opciones para que siga actualizándose aunque otra ventana lo tape "
            "(no sirve si lo minimizas).\n\n"
            "Para escuchar un canal mientras estás en otro chat, ábrelo en Discord del navegador (otra ventana) "
            "y elígelo en «Leer solo el canal».")
        )).grid(row=2, column=0, sticky="w", pady=(12, 0))

    def _aplicar_canal(self, _=None):
        t = self.var_canal.get().strip()
        canales = [] if (not t or t == tr(TODOS)) else [t]
        if canales != (self.cfg.get("canales") or []):
            self._poner("canales", canales)

    def _aplicar_velocidad(self, _=None):
        v = self.var_velg.get().strip()
        if RE_VEL.match(v):
            self._poner("velocidad", v)
        else:
            self.var_velg.set(self.cfg["velocidad"])

    def _aplicar_fish(self, _=None):
        clave, modelo = self.var_fish.get().strip(), self.var_modelo.get().strip() or "s2.1-pro-free"
        if clave != self.cfg.get("fish_api_key", ""):
            self._poner("fish_api_key", clave)
        if modelo != self.cfg.get("fish_modelo"):
            self._poner("fish_modelo", modelo)

    def reiniciar_discord(self):
        if not messagebox.askyesno(
            "DiscordVoz",
            tr("Esto cierra Discord (se corta cualquier llamada de voz) y lo vuelve a abrir con opciones para que "
            "siga actualizándose aunque otra ventana lo tape.\n\nNo funciona si lo minimizas.\n\n¿Continuar?"),
        ):
            return
        update = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Discord", "Update.exe")
        if not os.path.exists(update):
            messagebox.showerror("DiscordVoz", tr("No encuentro Discord en:\n{ruta}", ruta=update))
            return
        try:
            subprocess.run(["taskkill", "/IM", "Discord.exe", "/F"], capture_output=True)
            time.sleep(2)
            subprocess.Popen([update, "--processStart", "Discord.exe", "--process-start-args", OPCIONES_DISCORD])
        except Exception as e:
            messagebox.showerror("DiscordVoz", tr("No se pudo reiniciar Discord: {e}", e=e))

    def _aplicar_repetido(self, _=None):
        try:
            v = max(0, min(30, int(self.var_rep.get())))
        except (tk.TclError, ValueError):
            v = self.cfg.get("ignorar_repetido_segundos", 4)
        self.var_rep.set(v)
        if v != self.cfg.get("ignorar_repetido_segundos", 4):
            self._poner("ignorar_repetido_segundos", v)

    def _aplicar_max(self, _=None):
        try:
            v = max(20, min(1000, int(self.var_max.get())))
        except (tk.TclError, ValueError):
            v = self.cfg["max_caracteres"]
        self.var_max.set(v)
        if v != self.cfg["max_caracteres"]:
            self._poner("max_caracteres", v)

    def buscar_voces_windows(self):
        """Diagnóstico de las voces SAPI (Windows / Loquendo): cuántas se ven con este Python y si Loquendo aparece."""
        self.var_sapi.set(tts.sapi.diagnostico()["texto"])
        self.voces_selector = self.pool + tts.sapi.nombres()
        self.combo_voz.configure(values=self.voces_selector)

    def probar_volumen(self):
        perfil = {"voz": self.pool[0], "tono": "+0Hz", "velocidad": self.cfg["velocidad"]}
        texto = tr("Prueba de volumen. Si me oyes bien con el juego de fondo, déjalo así.")

        def hilo():
            try:
                audio.reproducir(tts.sintetizar(asyncio.new_event_loop(), texto, perfil, cfg_para_probar(self.cfg)))
            except Exception as e:
                self.eventos.put(("error", tr("No se pudo probar el volumen: {e}", e=e)))

        threading.Thread(target=hilo, daemon=True).start()
