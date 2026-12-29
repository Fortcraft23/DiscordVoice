"""El panel: arma las piezas (estilos, cabecera, vistas) y coordina los eventos del lector con la ventana."""
import queue
import re
import threading
import tkinter as tk
from tkinter import messagebox

from .. import audio, config, tts
from ..registro import RegistroSesion
from ..texto import clave_autor
from ..voces import Voces
from .cabecera import CabeceraMixin
from .constantes import TODOS
from .estilos import EstilosMixin
from .tema import TEMAS, crear_icono
from .vista_ajustes import AjustesMixin
from .vista_idioma import IdiomaMixin
from .vista_voces import VistaVocesMixin
from ..i18n import tr


class Panel(EstilosMixin, CabeceraMixin, VistaVocesMixin, AjustesMixin, IdiomaMixin):
    """Cada «Mixin» aporta una parte de la ventana; aquí está el estado compartido y el ciclo de vida."""

    def __init__(self, raiz):
        self.raiz = raiz
        raiz.title(tr("DiscordVoz · control de voces"))

        self.cfg = config.cargar_config()
        self.raw = config.leer_config_usuario()
        tam = str(self.cfg.get("ventana", ""))
        raiz.geometry(tam if re.fullmatch(r"\d{3,4}x\d{3,4}", tam) else "1060x860")
        raiz.minsize(920, 760)
        self.tema = self.cfg.get("tema", "oscuro") if self.cfg.get("tema") in TEMAS else "oscuro"
        self._icono = crear_icono()
        try:
            raiz.iconphoto(True, self._icono)
        except tk.TclError:
            pass
        try:
            self.pool = tts.edge.armar_pool(self.cfg)
        except SystemExit as e:
            messagebox.showerror("DiscordVoz", str(e))
            raise
        self.voces = Voces(self.cfg, self.pool)
        self.voces_selector = self.pool + tts.sapi.nombres()  # Edge + las voces de Windows que se vean

        audio.iniciar_audio()
        self.msg_q, self.audio_q = queue.Queue(), queue.Queue(maxsize=3)
        threading.Thread(target=audio.hilo_sintetizador, args=(self.cfg, self.msg_q, self.audio_q), daemon=True).start()
        threading.Thread(target=audio.hilo_reproductor, args=(self.cfg, self.audio_q), daemon=True).start()
        audio.fijar_volumen(self.cfg.get("volumen", 100))
        audio.configurar_atajos(self.msg_q, self.audio_q, on_volumen=lambda d: self.eventos.put(("volumen", d)))

        self.registro = RegistroSesion(config.CARPETA_LOGS)
        self.eventos = queue.Queue()
        self.detener = None
        self.hilo = None
        self.usuarios_vistos = []   # nombres tal como salen en el chat, por orden de aparición
        self.canales_vistos = []
        self.filas = {}             # id de fila -> nombre
        self.tabla_sucia = True
        self._ignorar_sel = False   # evita que refrescar la tabla borre lo que estás escribiendo
        self.leidos = 0
        self._vol_previo = 100
        self._combos = []

        self._estilos()
        self._construir()
        self._pintar_extras()
        self._refrescar_tabla()
        raiz.protocol("WM_DELETE_WINDOW", self.cerrar)
        raiz.after(250, self._sondear)

    # ───────────── configuración (se guarda al momento) ─────────────

    def _guardar_raw(self):
        config.guardar_config_usuario(self.raw)

    def _poner(self, clave, valor):
        """Cambia un ajuste en vivo y en el archivo."""
        self.cfg[clave] = valor
        self.raw[clave] = valor
        self._guardar_raw()

    def _clave_cfg(self, nombre):
        """Clave del JSON que equivale a este nombre (misma forma normalizada y mismo tipo de coincidencia)."""
        c = clave_autor
        objetivo = (nombre.startswith("~"), c(nombre.lstrip("~")))
        for k in self.raw.get("usuarios", {}):
            if (k.startswith("~"), c(k.lstrip("~"))) == objetivo:
                return k
        return None

    def _quitar_usuario(self, nombre):
        k = self._clave_cfg(nombre)
        while k is not None:
            self.raw["usuarios"].pop(k, None)
            self.cfg["usuarios"].pop(k.lower(), None)
            k = self._clave_cfg(nombre)

    def _al_mensaje(self, info):
        if info.get("estado") == "leído":
            self.leidos += 1
        if self.cfg.get("registro_activo"):
            self.registro.agregar(info)

    def _sondear(self):
        c = clave_autor
        try:
            while True:
                tipo, dato = self.eventos.get_nowait()
                if tipo == "usuario":
                    if c(dato) not in {c(x) for x in self.usuarios_vistos}:
                        self.usuarios_vistos.append(dato)
                        self.tabla_sucia = True
                elif tipo == "canal":
                    if dato not in self.canales_vistos:
                        self.canales_vistos.append(dato)
                        self.combo_canal.configure(values=[tr(TODOS)] + self.canales_vistos)
                elif tipo == "estado":
                    self.estado.set(dato)
                elif tipo == "volumen":
                    self._cambiar_volumen(dato)
                elif tipo == "titulo":
                    self._aplicar_titulo(*dato)
                elif tipo == "fallo":
                    self.btn_inicio.config(text=tr("▶ Iniciar lectura"))
                    self.estado.set(tr("Detenido"))
                    messagebox.showerror("DiscordVoz", dato)
                elif tipo == "error":
                    messagebox.showerror("DiscordVoz", dato)
        except queue.Empty:
            pass
        if self.tabla_sucia:
            self._refrescar_tabla()
        corriendo = bool(self.hilo and self.hilo.is_alive())
        pausado = audio.PAUSADO.is_set()
        self.btn_pausa.config(text=tr("▶ Reanudar") if pausado else tr("⏸ Pausar"))
        self.btn_logs.config(text=tr("📂 Logs ({n})", n=self.registro.n))
        self.btn_inicio.config(text=tr("■ Detener") if corriendo else tr("▶ Iniciar lectura"),
                               style="Peligro.TButton" if corriendo else "Primario.TButton")
        texto, color = ((tr("En pausa"), "aviso") if pausado else (tr("Leyendo"), "ok")) if corriendo else (tr("Detenido"), "suave")
        self.pastilla.config(text=f"●  {texto}", foreground=self.pal[color])
        self.var_stats.set(tr("Leídos en voz alta: {leidos}   ·   Usuarios vistos: {usuarios}   ·   Mensajes en el registro: {registro}",
                              leidos=self.leidos, usuarios=len(self.usuarios_vistos), registro=self.registro.n))
        self.raiz.after(250, self._sondear)

    def cerrar(self):
        if self.detener:
            self.detener.set()
        ruta = self.registro.cerrar()
        if ruta:
            print(tr("Registro guardado en: {ruta} ({n} mensajes)", ruta=ruta, n=self.registro.n))
        try:
            w, h = self.raiz.winfo_width(), self.raiz.winfo_height()
            if w >= 920 and h >= 760:
                self._poner("ventana", f"{w}x{h}")
        except Exception:
            pass
        self.raiz.destroy()


def main():
    raiz = tk.Tk()
    Panel(raiz)
    raiz.mainloop()


if __name__ == "__main__":
    main()
