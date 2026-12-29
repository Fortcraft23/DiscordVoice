"""Texto: limpieza de mensajes, nombres de personas y canales. Funciones puras (no dependen de nada del paquete)."""
import re
from .i18n import tr

RE_URL = re.compile(
    r"(?:https?://|www\.|discord\.gg/)\S+|\b[\w-]+\.(?:com|net|org|gg|io|tv|be|ly|app|xyz)(?:/\S*)?",
    re.I,
)


RE_EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200d]")


RE_EMOJI_CUSTOM = re.compile(r":[A-Za-z_][A-Za-z0-9_]+:")


def limpiar_texto(texto, cfg):
    t = (texto or "")[:5000]  # tope: nadie debe poder atascar la limpieza con un mensaje enorme
    if cfg["ignorar_enlaces"]:
        t = RE_URL.sub(" ", t)
    t = re.sub(r"(?i)@everyone\b", tr("todos"), t)
    t = re.sub(r"(?i)@here\b", tr("aquí"), t)
    t = t.replace("@", "")                                              # el ping se lee como el nombre
    t = RE_EMOJI_CUSTOM.sub(" ", t)
    t = RE_EMOJI.sub(" ", t)
    t = re.sub(r"[*_~`|>#]+", " ", t)                                   # restos de markdown
    t = re.sub(r"(?i)\b(?:ja|je|ji|jo|ju){3,}\b", "jajaja", t)          # risas largas
    t = re.sub(r"(?i)\b(?:ha){3,}h?\b", "hahaha", t)                   # risas largas en inglés
    t = re.sub(r"(?i)\b(?:js|jz){2,}\b", "jaja", t)
    t = re.sub(r"(?i)([a-záéíóúüñ])\1{2,}", r"\1\1", t)                  # holaaaaa -> holaa
    t = re.sub(r"\s+", " ", t).strip()
    return t if re.search(r"\w", t) else ""


def clave_autor(a):
    """Forma comparable de un nombre (sin mayúsculas, espacios ni símbolos) para saber si es la misma persona."""
    a = a or ""
    return re.sub(r"[\W_]+", "", a.casefold()) or a.casefold().strip()


def mismo_autor_seguido(autor, a_ant, autor_hablado):
    k = clave_autor(autor)
    return bool(k) and k == clave_autor(a_ant) == clave_autor(autor_hablado)


def nombre_hablado(autor, perfil):
    if perfil.get("leer_como"):
        return perfil["leer_como"]
    n = re.sub(r"[_\-.]+", " ", autor)
    n = re.sub(r"[^\w\s]", "", n)
    n = re.sub(r"\d{3,}", "", n)
    return re.sub(r"\s+", " ", n).strip()[:24] or tr("alguien")


RE_PREFIJO_CANAL = re.compile(r"^(?:Messages in|Mensajes en|Messages dans|Nachrichten in|Mensagens em)\s+", re.I)


def canal_corto(nombre):
    """'Mensajes en #general' -> '#general'."""
    return RE_PREFIJO_CANAL.sub("", nombre or "").strip()


def canal_permitido(cfg, nombre_canal):
    """Sin filtro se leen todos; con filtro, solo canales cuyo nombre contenga alguno de los textos."""
    canales = cfg.get("canales") or []
    if not canales:
        return not cfg.get("exigir_canal", False)
    k = clave_autor(canal_corto(nombre_canal))
    return any(clave_autor(c) and clave_autor(c) in k for c in canales)
