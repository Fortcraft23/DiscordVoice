"""Registro de mensajes para moderación (texto simple, una línea por mensaje)."""
import re
import threading
import time
from pathlib import Path
from .i18n import tr


class RegistroSesion:
    """Registro de moderación en texto: hora, canal, autor y mensaje, una línea por mensaje.
    Mientras la app está abierta se va guardando en un archivo '.parcial' (por si el programa se cierra mal);
    al cerrar se crea el archivo final con la fecha y las horas de inicio y fin en la cabecera."""

    def __init__(self, carpeta):
        self.carpeta = Path(carpeta)
        self.ruta = None
        self.n = 0
        self._inicio = time.time()
        self._lineas = []
        self._f = None
        self._ultimo_dia = None
        self._cerrado = False
        self._lock = threading.Lock()
        self._nombre = "sesion_" + time.strftime("%Y-%m-%d_%H-%M-%S", time.localtime(self._inicio))
        self._rescatar_parciales()

    def _rescatar_parciales(self):
        """Si una sesión anterior se cortó, su archivo parcial se conserva como 'sesión interrumpida'."""
        try:
            for p in self.carpeta.glob("*.parcial.txt"):
                destino = p.with_name(p.name.replace(".parcial.txt", " (sesión interrumpida).txt"))
                if not destino.exists():
                    p.rename(destino)
        except OSError:
            pass

    def _escribir(self, linea):
        self._lineas.append(linea)
        if self._f is None:
            self.carpeta.mkdir(parents=True, exist_ok=True)
            self._f = open(self.carpeta / f"{self._nombre}.parcial.txt", "w", encoding="utf-8")
        self._f.write(linea + "\n")
        self._f.flush()

    def agregar(self, info):
        with self._lock:
            if self._cerrado:
                return
            t = time.localtime(info["hora"])
            dia = time.strftime("%d/%m/%Y", t)
            if self._ultimo_dia is not None and dia != self._ultimo_dia:
                self._escribir(f"--- {dia} ---")
            self._ultimo_dia = dia
            autor = info["autor"] + (tr(" (responde a {destino})", destino=info["destino"]) if info["destino"] else "")
            texto = re.sub(r"\s*\n\s*", " / ", (info["texto"] or "").strip()) or tr("(sin texto: imagen, adjunto u otro)")
            if info["enlaces"]:
                texto += tr(" [enlaces: {lista}]", lista=", ".join(info["enlaces"]))
            self._escribir(f"{time.strftime('%H:%M:%S', t)} [{info['canal']}] {autor}: {texto}")
            self.n += 1

    @staticmethod
    def _duracion(seg):
        seg = int(seg)
        h, m, s = seg // 3600, seg % 3600 // 60, seg % 60
        return " ".join(x for x in (f"{h} h" if h else "", f"{m} min" if m else "", f"{s} s" if (s and not h) else "") if x) or tr("0 s")

    def cerrar(self):
        with self._lock:
            if self._cerrado:
                return self.ruta
            self._cerrado = True
            fin = time.time()
            if self._f:
                self._f.close()
                self._f = None
            if not self._lineas:
                return None
            d0 = time.strftime("%d/%m/%Y", time.localtime(self._inicio))
            d1 = time.strftime("%d/%m/%Y", time.localtime(fin))
            h0 = time.strftime("%H:%M:%S", time.localtime(self._inicio))
            h1 = time.strftime("%H:%M:%S", time.localtime(fin))
            if d0 == d1:
                cabecera = [tr("Fecha: {fecha}", fecha=d0), tr("Desde las {h0} hasta las {h1} ({duracion})", h0=h0, h1=h1, duracion=self._duracion(fin - self._inicio))]
            else:
                cabecera = [tr("Desde el {d0} a las {h0} hasta el {d1} a las {h1} ({duracion})", d0=d0, h0=h0, d1=d1, h1=h1,
                               duracion=self._duracion(fin - self._inicio))]
            texto = "\n".join(
                [tr("DiscordVoz · registro de sesión"), *cabecera, tr("Mensajes registrados: {n}", n=self.n), "=" * 60, *self._lineas]
            ) + "\n"
            self.ruta = self.carpeta / f"{self._nombre}.txt"
            self.ruta.write_text(texto, encoding="utf-8")
            try:
                (self.carpeta / f"{self._nombre}.parcial.txt").unlink()
            except OSError:
                pass
            return self.ruta
