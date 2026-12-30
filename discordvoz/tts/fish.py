"""Fish Audio: voces en línea (incluidas voces de personajes). Necesita una clave API propia."""
import collections
import json
import math
import os
import re
import time

from .base import Backend, factor_velocidad, ganancia
from ..i18n import tr


RE_ID_FISH = re.compile(r"[0-9a-fA-F]{32}")


FISH_USO = collections.deque()  # (hora, caracteres) del último minuto


def url_fish_valida(url):
    """Solo la dirección oficial: así una configuración ajena no puede desviar tu clave a otro servidor."""
    from urllib.parse import urlparse

    u = urlparse(str(url))
    return u.scheme == "https" and u.hostname == "api.fish.audio"


def fish_presupuesto(cfg, caracteres):
    tope = cfg.get("fish_max_caracteres_minuto", 1500)
    if not tope:
        return
    ahora = time.time()
    while FISH_USO and ahora - FISH_USO[0][0] > 60:
        FISH_USO.popleft()
    if sum(c for _, c in FISH_USO) + caracteres > tope:
        raise RuntimeError(tr("tope de Fish Audio por minuto alcanzado (se usa una voz de Edge)"))
    FISH_USO.append((ahora, caracteres))


def fish_sintetizar(texto, reference_id, velocidad, cfg):
    """Fish Audio (servicio externo, requiere clave API): usa un modelo de voz por su ID."""
    import urllib.error
    import urllib.request

    if not url_fish_valida(cfg.get("fish_url", "")):
        raise RuntimeError(tr("la dirección de Fish Audio de la configuración no es la oficial (api.fish.audio): no se usa"))
    clave = cfg.get("fish_api_key") or os.environ.get("FISH_API_KEY")
    if not clave:
        raise RuntimeError(tr("falta la clave de Fish Audio (variable FISH_API_KEY o 'fish_api_key' en el JSON)"))
    fish_presupuesto(cfg, len(texto))
    modelo = str(cfg.get("fish_modelo") or "").strip()
    payload = {
        "text": texto,
        "reference_id": reference_id,
        "format": "mp3",
    }
    if modelo not in ("s3-pro-free", "s2.1-pro-free"):  # los gratuitos solo aceptan velocidad y volumen por defecto
        g = ganancia(cfg)
        db_extra = round(20 * math.log10(g), 1) if g > 1 else 0  # >100 %: subir el volumen de la voz (en dB)
        payload["prosody"] = {"speed": factor_velocidad(velocidad), "volume": db_extra}
    cuerpo = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        cfg["fish_url"],
        data=cuerpo,
        headers={
            "Authorization": f"Bearer {clave}",
            "Content-Type": "application/json",
            "model": cfg["fish_modelo"],
            "User-Agent": "DiscordVoz/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=cfg.get("fish_timeout", 15)) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        detalle = e.read().decode("utf-8", "replace")[:200]
        raise RuntimeError(tr("HTTP {codigo} de Fish Audio: {detalle}", codigo=e.code, detalle=detalle)) from None


def cfg_para_probar(cfg):
    """Al probar una voz no hay mensaje que caduque: se puede esperar más a Fish que al leer el chat."""
    return {**cfg, "fish_timeout": max(float(cfg.get("fish_timeout", 15)), 90)}


def es_fish(voz):
    return voz.lower().startswith("fish:") or bool(re.fullmatch(r"[0-9a-fA-F]{32}", voz.strip()))


def normalizar(voz):
    """'8f2a…' (solo el ID) → 'fish:8f2a…'."""
    voz = voz.strip()
    return voz if voz.lower().startswith("fish:") else "fish:" + voz


def titulo_modelo(ref_id, cfg):
    """Nombre público de una voz de Fish Audio (para mostrar «Personaje» en vez del ID)."""
    import urllib.error
    import urllib.request
    from urllib.parse import urlparse

    ref_id = ref_id.strip()
    if ref_id.lower().startswith("fish:"):
        ref_id = ref_id[5:].strip()
    if not RE_ID_FISH.fullmatch(ref_id):
        raise ValueError(tr("el ID de Fish Audio debe tener 32 letras y números"))
    if not url_fish_valida(cfg.get("fish_url", "")):
        raise RuntimeError(tr("la dirección de Fish Audio de la configuración no es la oficial (api.fish.audio): no se usa"))
    clave = cfg.get("fish_api_key") or os.environ.get("FISH_API_KEY")
    if not clave:
        raise RuntimeError(tr("falta la clave de Fish Audio (Ajustes → Fish Audio)"))
    u = urlparse(cfg["fish_url"])
    req = urllib.request.Request(
        f"{u.scheme}://{u.netloc}/model/{ref_id}",
        headers={"Authorization": f"Bearer {clave}", "User-Agent": "DiscordVoz/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=cfg.get("fish_timeout", 8)) as r:
            datos = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(tr("HTTP {codigo} de Fish Audio al buscar el nombre de la voz", codigo=e.code)) from None
    titulo = re.sub(r"[\x00-\x1f]+", " ", str(datos.get("title", ""))).strip()
    if not titulo:
        raise RuntimeError(tr("Fish Audio no devolvió el nombre de esa voz"))
    return titulo[:60]


class FishBackend(Backend):
    nombre = "fish"
    prefijos = ("fish",)

    def acepta(self, voz):
        return super().acepta(voz) or bool(RE_ID_FISH.fullmatch(voz.strip()))  # también un ID suelto

    def sintetizar(self, texto, voz, perfil, cfg, loop):
        return fish_sintetizar(texto, normalizar(voz)[5:], perfil["velocidad"], cfg)
