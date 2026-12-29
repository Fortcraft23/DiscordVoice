"""Piezas comunes de los motores de voz."""

class Backend:
    """Un motor de voz. Cada motor se reconoce por el PREFIJO que lleva la voz («fish:», «xtts:», «sapi:»…).
    Edge es el comodín: se usa para cualquier voz que ningún otro motor reclame."""

    nombre = ""
    prefijos = ()       # prefijos que reclama, sin los dos puntos
    local = False       # True si el texto NO sale del PC

    def acepta(self, voz):
        v = voz.strip().lower()
        return any(v.startswith(p + ":") for p in self.prefijos)

    def sintetizar(self, texto, voz, perfil, cfg, loop):
        """Devuelve el audio (bytes de mp3 o wav)."""
        raise NotImplementedError

    def voces(self, cfg):
        """Voces que este motor ofrece para el selector del panel (puede ser una lista vacía)."""
        return []


def factor_velocidad(velocidad):
    """'+35%' -> 1.35 (limitado a 0.5-2.0)."""
    try:
        return max(0.5, min(2.0, 1 + int(velocidad.strip("%+")) / 100))
    except ValueError:
        return 1.0


def ganancia(cfg):
    return max(0, min(200, cfg.get("volumen", 100))) / 100
