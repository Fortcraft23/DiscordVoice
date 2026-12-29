"""Utilidades de las pruebas: controles falsos de UI Automation, rutas temporales y un lector con ventanas simuladas."""
import json
import pathlib
import queue
import sys
import tempfile
import types

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from discordvoz import audio, config, i18n  # noqa: E402
from discordvoz.lector import lector as modulo_lector  # noqa: E402
from discordvoz.voces import Voces  # noqa: E402

i18n.usar("es-419")  # las pruebas comprueban los textos en español


class Ctl:
    """Control falso de UI Automation (lo mínimo que usa el programa)."""

    def __init__(self, name="", aid="", tipo="GroupControl", hijos=None, cls="", hwnd=0):
        self.Name, self.AutomationId, self.ControlTypeName, self.ClassName = name, aid, tipo, cls
        self.NativeWindowHandle = hwnd
        self.hijos, self.parent = hijos or [], None
        for h in self.hijos:
            h.parent = self

    def GetChildren(self):
        return list(self.hijos)

    def GetLastChildControl(self):
        return self.hijos[-1] if self.hijos else None

    def GetPreviousSiblingControl(self):
        if not self.parent:
            return None
        i = self.parent.hijos.index(self)
        return self.parent.hijos[i - 1] if i > 0 else None

    def add(self, h):
        h.parent = self
        self.hijos.append(h)

    def quitar(self, aid):
        self.hijos = [h for h in self.hijos if h.AutomationId != aid]


def mensaje(mid, autor, partes, etiqueta=None, canal=1):
    """partes: texto o lista con ('ping'|'enlace', texto). Los pings son botones SIN hijos, como en Discord."""
    hijos, plano = [], ""
    for p in [partes] if isinstance(partes, str) else partes:
        if isinstance(p, tuple):
            if p[0] == "ping":
                hijos.append(Ctl(name=p[1], tipo="ButtonControl"))
            else:
                hijos.append(Ctl(name=p[1], tipo="HyperlinkControl", hijos=[Ctl(name=p[1], tipo="TextControl")]))
            plano += p[1]
        else:
            hijos.append(Ctl(name=p, tipo="TextControl"))
            plano += p
    cont = Ctl(aid=f"message-content-{mid}", hijos=hijos)
    return Ctl(aid=f"chat-messages-{canal}-{mid}", tipo="ListItemControl",
               hijos=[Ctl(name=etiqueta or f"{autor} , {plano} , 19:25", hijos=[cont])])


def ventana(titulo="x - Discord", lista="Mensajes en #uno", hwnd=1):
    w = Ctl(name=titulo, cls="Chrome_WidgetWin_1", hwnd=hwnd)
    w.lista = Ctl(name=lista, tipo="ListControl")
    return w


def cfg_base(**extra):
    cfg = json.loads(json.dumps(config.DEFAULTS))
    cfg.update({"exigir_canal": False, **extra})
    cfg["usuarios"] = {}
    cfg["ignorar_usuarios"] = []
    return cfg


class Banco:
    """Un Lector con ventanas simuladas y una cola para ver qué se leería."""

    def __init__(self, cfg=None, usuarios=None, pool=("v1", "v2", "v3")):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.estado_original = config.STATE_PATH
        config.STATE_PATH = self.tmp / "estado.json"
        self.cfg = cfg or cfg_base()
        if usuarios:
            self.cfg["usuarios"] = usuarios
        self.cola = queue.Queue()
        self.vistos, self.canales, self.log = [], [], []
        self.voces = Voces(self.cfg, list(pool))
        self.lector = modulo_lector.Lector(
            self.cfg, self.voces, self.cola, on_usuario=self.vistos.append, on_canal=self.canales.append,
            on_estado=lambda t: None, on_mensaje=self.log.append)
        self.lector.auto = types.SimpleNamespace()
        self._orig = (modulo_lector.buscar_ventanas, modulo_lector.buscar_lista)

    def paso(self, *ventanas):
        modulo_lector.buscar_ventanas = lambda auto, rx: list(ventanas)
        modulo_lector.buscar_lista = lambda auto, win, rx: win.lista
        self.lector._actualizar_ventanas()
        for f in list(self.lector.fuentes.values()):
            self.lector._leer_fuente(f)

    def leidos(self):
        out = []
        while not self.cola.empty():
            out.append(self.cola.get().texto)
        return out

    def cerrar(self):
        modulo_lector.buscar_ventanas, modulo_lector.buscar_lista = self._orig
        config.STATE_PATH = self.estado_original
        audio.PAUSADO.clear()
