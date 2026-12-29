"""Voces de Windows (SAPI 5), incluidas las de Loquendo si las tienes instaladas.

Todo se genera en tu PC, sin internet: el texto no sale del ordenador.

OJO con los 32 bits: Loquendo (y muchas voces antiguas) son de 32 bits. Un Python de 64 bits NO puede usarlas;
hace falta instalar Python de 32 bits (ver el Apéndice D de la guía). Las voces de Microsoft (Sabina, Helena…)
funcionan con cualquiera de los dos.
"""
import math
import os
import struct
import sys
import tempfile
import threading
from pathlib import Path

from .base import Backend, factor_velocidad
from ..i18n import tr

PREFIJOS = ("sapi", "loquendo", "windows")
_SSFM_CREAR_ESCRITURA = 3       # constantes de SAPI (así no hace falta generar la biblioteca de tipos)
_SAFT_22KHZ_16BIT_MONO = 22
_hilo = threading.local()       # los objetos COM solo se pueden usar en el hilo que los creó
_cache = None


def bits_de_python():
    return struct.calcsize("P") * 8


def _com():
    import comtypes
    import comtypes.client

    if not getattr(_hilo, "listo", False):
        try:
            comtypes.CoInitialize()
        except OSError:
            pass  # este hilo ya estaba inicializado
        _hilo.listo = True
    return comtypes.client


def _motor():
    if getattr(_hilo, "motor", None) is None:
        _hilo.motor = _com().CreateObject("SAPI.SpVoice")
    return _hilo.motor


def _texto(token, atributo=None):
    try:
        return (token.GetAttribute(atributo) if atributo else token.GetDescription()) or ""
    except Exception:
        return ""


def listar(refrescar=False):
    """[(descripción, fabricante)] de las voces SAPI que ESTE Python puede usar."""
    global _cache
    if sys.platform != "win32":
        return []
    if _cache is None or refrescar:
        try:
            tokens = _motor().GetVoices()
            _cache = [(_texto(tokens.Item(i)), _texto(tokens.Item(i), "Vendor")) for i in range(tokens.Count)]
        except Exception:
            _cache = []
    return list(_cache)


def nombres():
    """Las voces como se escriben en la configuración: «sapi:Microsoft Sabina Desktop»."""
    return ["sapi:" + d for d, _ in listar() if d]


def buscar_indice(consulta, voces):
    """Primera voz cuya descripción/fabricante contiene TODAS las palabras de la consulta (sin mayúsculas)."""
    palabras = consulta.casefold().split()
    for i, (desc, fabricante) in enumerate(voces):
        texto = f"{desc} {fabricante}".casefold()
        if palabras and all(p in texto for p in palabras):
            return i
    return None


def ritmo(velocidad):
    """'+35%' → ritmo SAPI (-10…10, escala logarítmica: 10 ≈ el triple de rápido)."""
    return max(-10, min(10, round(10 * math.log(factor_velocidad(velocidad)) / math.log(3))))


def sintetizar_wav(texto, consulta, velocidad):
    motor = _motor()
    tokens = motor.GetVoices()
    descripciones = [(_texto(tokens.Item(i)), _texto(tokens.Item(i), "Vendor")) for i in range(tokens.Count)]
    indice = buscar_indice(consulta, descripciones)
    if indice is None:
        raise RuntimeError(
            tr("no encuentro la voz de Windows «{voz}»: ¿está instalada y es de {bits} bits como tu Python?",
               voz=consulta, bits=bits_de_python())
        )
    flujo = _com().CreateObject("SAPI.SpFileStream")
    fd, ruta = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        try:
            flujo.Format.Type = _SAFT_22KHZ_16BIT_MONO
        except Exception:
            pass
        flujo.Open(ruta, _SSFM_CREAR_ESCRITURA)
        motor.AudioOutputStream = flujo
        motor.Voice = tokens.Item(indice)
        motor.Rate = ritmo(velocidad)
        motor.Volume = 100
        motor.Speak(texto, 0)  # 0 = síncrono: vuelve cuando el audio ya está escrito
        flujo.Close()
        datos = Path(ruta).read_bytes()
    finally:
        try:
            flujo.Close()
        except Exception:
            pass
        try:
            os.unlink(ruta)
        except OSError:
            pass
    if len(datos) < 100:
        raise RuntimeError(tr("la voz «{voz}» no generó audio", voz=consulta))
    return datos


def diagnostico():
    """Texto para el panel: cuántas voces de Windows se ven y si Loquendo está entre ellas."""
    bits = bits_de_python()
    if sys.platform != "win32":
        return {"bits": bits, "total": 0, "loquendo": False, "texto": tr("Las voces de Windows (SAPI) solo existen en Windows.")}
    try:
        import comtypes  # noqa: F401
    except ImportError:
        return {"bits": bits, "total": 0, "loquendo": False,
                "texto": tr("Falta la pieza «comtypes» (se instala junto con uiautomation).")}
    voces = listar(refrescar=True)
    loquendo = any("loquendo" in f"{d} {f}".casefold() for d, f in voces)
    if loquendo:
        texto = tr("Python de {bits} bits: se ven {n} voces de Windows, incluida Loquendo.", bits=bits, n=len(voces))
    else:
        texto = (tr("Python de {bits} bits: se ven {n} voces de Windows. Loquendo no aparece: si la tienes instalada, "
                   "casi seguro es de 32 bits y hace falta Python de 32 bits (Apéndice D de la guía).", bits=bits, n=len(voces)))
    return {"bits": bits, "total": len(voces), "loquendo": loquendo, "texto": texto}


class SapiBackend(Backend):
    nombre = "sapi"
    prefijos = PREFIJOS
    local = True

    def sintetizar(self, texto, voz, perfil, cfg, loop):
        prefijo, _, consulta = voz.partition(":")
        if prefijo.strip().lower() == "loquendo":
            consulta = "loquendo " + consulta  # «loquendo:Jorge» = una voz de Loquendo que se llame Jorge
        return sintetizar_wav(texto, consulta.strip(), perfil["velocidad"])

    def voces(self, cfg):
        return nombres()
