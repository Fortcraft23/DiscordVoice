"""Edge (Microsoft): voces neuronales gratuitas en español. Es el motor por defecto."""
import asyncio
import sys
from itertools import zip_longest

from .base import Backend, ganancia
from .. import i18n
from ..i18n import tr


_TODAS = []  # la lista de voces de Edge se pide una sola vez


def _intercalar(voces):
    """Alterna mujer/hombre para que las voces vecinas suenen distinto."""
    f = sorted(v["ShortName"] for v in voces if v["Gender"] == "Female")
    m = sorted(v["ShortName"] for v in voces if v["Gender"] != "Female")
    return [x for par in zip_longest(f, m) for x in par if x]


def armar_pool(cfg):
    """Voces de Edge para el idioma elegido (las de su variante primero). «regiones» en la configuración manda."""
    if not _TODAS:
        import edge_tts

        _TODAS.extend(asyncio.run(edge_tts.list_voices()))
    prefijos, primero = i18n.voces_del_idioma()
    validas = [v for v in _TODAS if v["Locale"].lower().startswith(tuple(p.lower() for p in prefijos))]
    if cfg.get("regiones"):
        de_region = [v for v in validas if v["Locale"] in cfg["regiones"]]
        validas = de_region or validas  # regiones de otro idioma: se ignoran
    delante = [v for v in validas if v["Locale"].lower().startswith(tuple(p.lower() for p in primero))] if primero else []
    resto = [v for v in validas if v not in delante]
    pool = _intercalar(delante) + _intercalar(resto)
    if not pool:
        sys.exit(tr("No encontré voces para este idioma (¿hay internet?)."))
    return pool


async def edge_sintetizar(texto, voz, velocidad, tono, volumen="+0%"):
    import edge_tts

    com = edge_tts.Communicate(texto, voz, rate=velocidad, pitch=tono, volume=volumen)
    buf = bytearray()
    async for chunk in com.stream():
        if chunk["type"] == "audio":
            buf += chunk["data"]
    return bytes(buf)


class EdgeBackend(Backend):
    nombre = "edge"

    def acepta(self, voz):  # comodín: lo que nadie reclama es una voz de Edge
        return True

    def sintetizar(self, texto, voz, perfil, cfg, loop):
        g = ganancia(cfg)
        vol = f"+{min(100, round((g - 1) * 100))}%" if g > 1 else "+0%"  # 200 % = el doble de amplitud
        return loop.run_until_complete(edge_sintetizar(texto, voz, perfil["velocidad"], perfil["tono"], vol))

    def voces(self, cfg):
        return armar_pool(cfg)
