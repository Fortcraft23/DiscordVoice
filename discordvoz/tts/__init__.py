"""Síntesis de voz: el ROUTER.

Cada voz se escribe con un prefijo que decide qué motor la genera:

    es-AR-TomasNeural          → Edge   (gratis, en línea; es el comodín)
    fish:8f2a…  (o solo el ID) → Fish Audio (en línea, con tu clave)
    xtts:C:/voces/goku.wav     → XTTS (clonación local, necesita GPU)
    sapi:Microsoft Sabina      → voces de Windows (locales) · loquendo:Jorge → Loquendo, si está instalada

Para añadir un motor nuevo: crea tts/<nombre>.py con una clase que herede de Backend y añádela a BACKENDS.
El orden importa: Edge va el último porque acepta cualquier cosa.
"""
from . import base, edge, fish, sapi, xtts
from .base import Backend  # noqa: F401
from .edge import EdgeBackend
from .fish import FishBackend
from .sapi import SapiBackend
from .xtts import XttsBackend

__all__ = ["BACKENDS", "Backend", "base", "edge", "enrutar", "fish", "necesita_respaldo", "sapi", "sintetizar", "xtts"]

BACKENDS = (FishBackend(), XttsBackend(), SapiBackend(), EdgeBackend())


def enrutar(voz):
    """El motor que debe generar esta voz."""
    for b in BACKENDS:
        if b.acepta(voz):
            return b
    return BACKENDS[-1]


def sintetizar(loop, texto, perfil, cfg):
    voz = perfil["voz"]
    return enrutar(voz).sintetizar(texto, voz, perfil, cfg, loop)


def necesita_respaldo(voz):
    """Las voces que no son de Edge pueden fallar (sin clave, sin saldo, no instalada): se lee con Edge."""
    return enrutar(voz).nombre != "edge"
