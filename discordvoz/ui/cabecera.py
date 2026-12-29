"""Cabecera (estado, botones, volumen), pestañas y control de la lectura."""
import os
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from .. import audio, config
from ..lector import Lector
from ..i18n import tr


class CabeceraMixin:
    def _construir(self):
        r = self.raiz
        r.columnconfigure(0, weight=1)
        r.rowconfigure(2, weight=1)
        self.menu_fila = tk.Menu(r, tearoff=0)
        self.menu_fila.add_command(label=tr("🔊  Probar esta voz"), command=self.probar)
        self.menu_fila.add_command(label=tr("🚫  Ignorar / permitir"), command=self.alternar_ignorado)
        self.menu_fila.add_command(label=tr("🗑  Quitar voz fija"), command=self.quitar_voz)

        # ── cabecera: título, estado y botones principales
        cab = ttk.Frame(r, padding=(18, 16, 18, 4))
        cab.grid(row=0, column=0, sticky="ew")
        cab.columnconfigure(1, weight=1)
        izq = ttk.Frame(cab)
        izq.grid(row=0, column=0, sticky="w")
        ttk.Label(izq, text="DiscordVoz", style="Titulo.TLabel").pack(side="left")
        self.pastilla = ttk.Label(izq, text=tr("●  Detenido"), style="Pastilla.TLabel")
        self.pastilla.pack(side="left", padx=16)
        botones = ttk.Frame(cab)
        botones.grid(row=0, column=2, sticky="e")
        self.btn_inicio = ttk.Button(botones, text=tr("▶ Iniciar lectura"), style="Primario.TButton",
                                     command=self.alternar_lectura, width=17)
        self.btn_pausa = ttk.Button(botones, text=tr("⏸ Pausar"), command=self.alternar_pausa, width=11)
        self.btn_logs = ttk.Button(botones, text=tr("📂 Logs (0)"), command=self.abrir_logs, width=11)
        self.btn_tema = ttk.Button(botones, text="🌙" if self.tema == "claro" else "☀", command=self.cambiar_tema, width=3)
        for b in (self.btn_inicio, self.btn_pausa, self.btn_logs, self.btn_tema):
            b.pack(side="left", padx=(8, 0))

        # ── segunda fila: estado en texto, volumen y "siempre encima"
        sub = ttk.Frame(r, padding=(18, 0, 18, 10))
        sub.grid(row=1, column=0, sticky="ew")
        sub.columnconfigure(0, weight=1)
        self.estado = tk.StringVar(value=tr("Detenido"))
        ttk.Label(sub, textvariable=self.estado, style="Suave.TLabel", wraplength=480, justify="left").grid(
            row=0, column=0, sticky="w")
        vol = ttk.Frame(sub)
        vol.grid(row=0, column=1, sticky="e")
        self.var_vol = tk.IntVar(value=int(self.cfg.get("volumen", 100)))
        self.btn_mute = ttk.Button(vol, text="🔊", width=3, command=self.alternar_mute)
        self.btn_mute.pack(side="left")
        self.etq_vol = ttk.Label(vol, text=f"{self.var_vol.get()}%", width=5, anchor="e")  # antes que la escala: ésta la usa
        self.escala_vol = ttk.Scale(vol, from_=0, to=200, orient="horizontal", length=200, command=self._mover_volumen)
        self.escala_vol.set(self.var_vol.get())
        self.escala_vol.pack(side="left", padx=8)
        self.escala_vol.bind("<ButtonRelease-1>", lambda _e: self._guardar_volumen())
        self.etq_vol.pack(side="left")
        self.var_arriba = tk.BooleanVar(value=False)
        ttk.Checkbutton(vol, text=tr("Siempre encima"), style="Fondo.TCheckbutton", variable=self.var_arriba,
                        command=lambda: self.raiz.attributes("-topmost", self.var_arriba.get())).pack(side="left", padx=(16, 0))

        # ── pestañas
        self.libreta = ttk.Notebook(r)
        self.libreta.grid(row=2, column=0, sticky="nsew", padx=18, pady=(0, 6))
        tab_voces = ttk.Frame(self.libreta, padding=(0, 14, 0, 0))
        tab_aj = ttk.Frame(self.libreta, padding=(0, 14, 0, 0))
        self.libreta.add(tab_voces, text=tr("🎙  Voces"))
        self.libreta.add(tab_aj, text=tr("⚙  Ajustes"))
        self._tab_voces(tab_voces)
        self._tab_ajustes(tab_aj)
        tab_idioma = ttk.Frame(self.libreta, padding=(0, 14, 0, 0))
        self.libreta.add(tab_idioma, text="🌐  " + tr("Idioma"))
        self._tab_idioma(tab_idioma)

        # ── barra inferior
        self.var_stats = tk.StringVar()
        ttk.Label(r, textvariable=self.var_stats, style="Suave.TLabel", padding=(20, 2, 20, 10)).grid(
            row=3, column=0, sticky="w")

    def _mover_volumen(self, valor):
        v = int(round(float(valor) / 5) * 5)
        self.var_vol.set(v)
        self.etq_vol.config(text=f"{v}%")
        self.btn_mute.config(text="🔇" if v == 0 else "🔊")
        self.cfg["volumen"] = v
        audio.fijar_volumen(v)

    def _guardar_volumen(self):
        self._poner("volumen", self.var_vol.get())

    def _cambiar_volumen(self, delta):
        v = max(0, min(200, self.var_vol.get() + delta))
        self.escala_vol.set(v)       # dispara _mover_volumen
        self._guardar_volumen()

    def alternar_mute(self):
        if self.var_vol.get() > 0:
            self._vol_previo = self.var_vol.get()
            destino = 0
        else:
            destino = self._vol_previo or 100
        self.escala_vol.set(destino)
        self._guardar_volumen()

    def alternar_lectura(self):
        if self.hilo and self.hilo.is_alive():
            self.detener.set()
            self.btn_inicio.config(text=tr("▶ Iniciar lectura"))
            self.estado.set(tr("Detenido"))
            return
        self.detener = threading.Event()
        ev = self.eventos
        lector = Lector(
            self.cfg, self.voces, self.msg_q, detener=self.detener,
            on_usuario=lambda a: ev.put(("usuario", a)),
            on_canal=lambda c: ev.put(("canal", c)),
            on_estado=lambda t: ev.put(("estado", t)),
            on_mensaje=self._al_mensaje,
        )

        def correr():
            try:
                lector.correr()
            except Exception as e:
                ev.put(("fallo", tr("El lector se detuvo: {e}", e=e)))

        self.hilo = threading.Thread(target=correr, daemon=True)
        self.hilo.start()
        self.btn_inicio.config(text=tr("■ Detener"))
        self.estado.set(tr("Buscando la ventana de Discord…"))

    def alternar_pausa(self):
        if audio.PAUSADO.is_set():
            audio.PAUSADO.clear()
        else:
            audio.PAUSADO.set()
            audio.vaciar(self.msg_q)
            audio.vaciar(self.audio_q)
            import pygame

            pygame.mixer.music.stop()

    def abrir_logs(self):
        config.CARPETA_LOGS.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(config.CARPETA_LOGS)
        except AttributeError:  # no es Windows
            messagebox.showinfo("DiscordVoz", tr("Los registros se guardan en:\n{ruta}", ruta=config.CARPETA_LOGS))
