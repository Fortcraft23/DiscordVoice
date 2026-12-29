"""Idiomas de la interfaz.

El texto ORIGINAL (escrito en español) es la clave de cada traducción: tr("Iniciar lectura").
Si un idioma no traduce un texto, se usa el de su idioma de respaldo («respaldo» en _meta) y, al final, el original.
Así un idioma a medias nunca rompe nada.

Los idiomas son archivos JSON:
    discordvoz/locales/<codigo>.json    los que vienen con el programa
    idiomas/<codigo>.json               los que añade cada persona (junto a config_neural.json); si el código
                                        coincide con uno incluido, gana el de la carpeta «idiomas»

Formato:  {"_meta": {"codigo": "fr", "nombre": "Français", "respaldo": "en-US",
                     "voces": ["fr-"], "voces_primero": ["fr-FR"], "autor": "…"},
           "▶ Iniciar lectura": "▶ Démarrer", ...}
"""
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_INCLUIDOS = Path(__file__).resolve().parent / "locales"
CARPETA_USUARIO = RAIZ / "idiomas"
BASE = "es-419"      # idioma en el que está escrito el programa (sus textos son las claves)
MAESTRO = "en-US"    # catálogo completo que sirve de plantilla para idiomas nuevos

_actual = BASE
_catalogos = {}      # código -> {"_meta": {...}, "texto original": "traducción"}


def _leer_carpeta(carpeta):
    out = {}
    if not carpeta.is_dir():
        return out
    for ruta in sorted(carpeta.glob("*.json")):
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8-sig"))  # admite archivos guardados con BOM
            meta = dict(datos.get("_meta") or {})
            codigo = str(meta.get("codigo") or ruta.stem).strip()
            meta["codigo"] = codigo
            meta["nombre"] = str(meta.get("nombre") or codigo)
            textos = {k: v for k, v in datos.items() if k != "_meta" and isinstance(v, str)}
            out[codigo] = {**textos, "_meta": meta}
        except (OSError, ValueError, AttributeError, TypeError) as e:
            print(f"⚠ {ruta.name}: no se pudo leer este idioma / could not read this language ({e})", file=sys.stderr)
    return out


def cargar():
    """(Re)lee los idiomas incluidos y los de la carpeta «idiomas» del usuario."""
    _catalogos.clear()
    _catalogos.update(_leer_carpeta(CARPETA_INCLUIDOS))
    _catalogos.update(_leer_carpeta(CARPETA_USUARIO))
    if BASE not in _catalogos:
        _catalogos[BASE] = {"_meta": {"codigo": BASE, "nombre": "Español (Latinoamérica)", "voces": ["es-"]}}


def idiomas():
    """[(código, nombre)] de los idiomas disponibles, ordenados por nombre."""
    return sorted(((c, d["_meta"]["nombre"]) for c, d in _catalogos.items()), key=lambda x: x[1].casefold())


def actual():
    return _actual


def usar(codigo):
    """Cambia el idioma. Devuelve el que quedó activo (si no existe, el original)."""
    global _actual
    _actual = codigo if codigo in _catalogos else BASE
    return _actual


def _cadena(codigo):
    cadena, visto = [], set()
    while isinstance(codigo, str) and codigo not in visto and codigo in _catalogos:
        cadena.append(codigo)
        visto.add(codigo)
        codigo = _catalogos[codigo]["_meta"].get("respaldo", "")
    return cadena


def _huecos(texto):
    return set(re.findall(r"\{(\w+)\}", texto))


def t(texto, **datos):
    """Traduce un texto (escrito en español). Con datos, rellena los {huecos}."""
    final = texto
    for codigo in _cadena(_actual):
        traducido = _catalogos[codigo].get(texto)
        # una traducción con huecos distintos se ignora (y nunca puede acceder a atributos de los datos)
        if traducido and (not datos or (_huecos(traducido) == _huecos(texto)
                                        and traducido.count("{") == len(re.findall(r"\{\w+\}", traducido)))):
            final = traducido
            break
    if not datos:
        return final
    try:
        return final.format(**datos)
    except (KeyError, IndexError, ValueError):
        return texto.format(**datos)


tr = t  # nombre corto que usan los demás módulos (no choca con variables «t» ni «_»)


def voces_del_idioma():
    """(prefijos de voces permitidas, prefijos que van primero) para el idioma activo."""
    for codigo in _cadena(_actual):
        meta = _catalogos[codigo]["_meta"]
        if meta.get("voces"):
            return [str(v) for v in meta["voces"]], [str(v) for v in meta.get("voces_primero", [])]
    return ["es-"], []


def detectar_idioma():
    """El idioma del sistema, si está disponible; si no, inglés (EE. UU.)."""
    codigo = ""
    try:
        if sys.platform == "win32":
            import ctypes

            buf = ctypes.create_unicode_buffer(85)
            ctypes.windll.kernel32.GetUserDefaultLocaleName(buf, 85)
            codigo = buf.value
        else:
            import locale

            codigo = (locale.getlocale()[0] or "").replace("_", "-")
    except Exception:
        pass
    reserva = MAESTRO if MAESTRO in _catalogos else BASE
    m = re.match(r"([A-Za-z]{2,3})(?:[-_]([A-Za-z0-9]{2,4}))?", codigo)
    if not m:
        return reserva
    lengua, region = m.group(1).lower(), (m.group(2) or "").upper()
    if lengua == "es":
        return "es-ES" if region == "ES" and "es-ES" in _catalogos else BASE
    if lengua == "en":
        return "en-GB" if region in ("GB", "IE", "AU", "NZ", "ZA", "IN") and "en-GB" in _catalogos else reserva
    for c in _catalogos:  # otro idioma añadido por alguien (por ejemplo «fr» o «fr-CA»)
        if c.lower() in (f"{lengua}-{region}".lower(), lengua):
            return c
    return next((c for c in _catalogos if c.lower().startswith(lengua + "-")), reserva)


def textos_maestros():
    """Todos los textos traducibles (las claves del catálogo completo)."""
    return [k for k in _catalogos.get(MAESTRO, {}) if k != "_meta"]


def plantilla(codigo, nombre):
    """Archivo de idioma nuevo, listo para traducir: trae todos los textos en inglés para ir sustituyéndolos."""
    lengua = codigo.split("-")[0].lower()
    datos = {"_meta": {"codigo": codigo, "nombre": nombre, "respaldo": MAESTRO, "voces": [lengua + "-"],
                       "voces_primero": [codigo] if "-" in codigo else [], "autor": ""}}
    for k in textos_maestros():
        datos[k] = _catalogos[MAESTRO][k]
    return datos


def guardar_plantilla(codigo, nombre):
    """Crea idiomas/<codigo>.json (sin pisar uno existente) y devuelve su ruta."""
    codigo = codigo.strip()
    if not re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,4})?", codigo):
        raise ValueError(tr("El código debe ser como «fr», «pt-BR» o «de»."))
    CARPETA_USUARIO.mkdir(parents=True, exist_ok=True)
    ruta = CARPETA_USUARIO / f"{codigo}.json"
    if ruta.exists():
        raise FileExistsError(str(ruta))
    ruta.write_text(json.dumps(plantilla(codigo, nombre.strip() or codigo), ensure_ascii=False, indent=2), encoding="utf-8")
    return ruta


cargar()
