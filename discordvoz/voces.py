"""Qué voz le toca a cada persona: automática (por orden de aparición) o fija (la que tú le des)."""
import json

from . import config
from .texto import clave_autor


class Voces:
    """Asigna a cada usuario una voz distinta (por orden de aparición) y la recuerda entre sesiones."""

    def __init__(self, cfg, pool):
        self.cfg, self.pool = cfg, pool
        self.estado = {"asignadas": {}, "siguiente": 0}
        if config.STATE_PATH.exists():
            try:
                self.estado = json.loads(config.STATE_PATH.read_text(encoding="utf-8"))
            except Exception:
                pass
        # Limpieza: fuera entradas de "X respondiendo a Y" (error de versiones viejas) y voces que ya no existen;
        # y claves en la forma normalizada actual, para conservar la voz de quien ya la tenía.
        limpias = {}
        for k, v in self.estado.get("asignadas", {}).items():
            if "respondiendo" in k or not isinstance(v, dict) or v.get("voz") not in pool:
                continue
            limpias[clave_autor(k)] = v
        self.estado["asignadas"] = limpias

    def cambiar_pool(self, pool):
        """Al cambiar de idioma: voces nuevas; quien tenía una voz de otro idioma recibirá otra."""
        self.pool = list(pool)
        self.estado["asignadas"] = {k: v for k, v in self.estado["asignadas"].items() if v.get("voz") in self.pool}
        self._guardar()

    def _guardar(self):
        config.STATE_PATH.write_text(json.dumps(self.estado, ensure_ascii=False, indent=1), encoding="utf-8")

    def _override(self, autor):
        """Busca la configuración fija de un usuario por su nombre visible en el servidor.
        Coincide ignorando mayúsculas, comas y símbolos; con "~parte" coincide si el nombre CONTIENE esa parte."""
        k = clave_autor(autor)
        for nombre, datos in self.cfg["usuarios"].items():
            if not nombre.startswith("~") and clave_autor(nombre) == k:
                return datos
        for nombre, datos in self.cfg["usuarios"].items():
            if nombre.startswith("~"):
                parte = clave_autor(nombre[1:])
                if parte and parte in k:
                    return datos
        return {}

    def para(self, autor):
        clave = clave_autor(autor)
        ov = self._override(autor)
        if "voz" in ov:
            voz, tono = ov["voz"], ov.get("tono", "+0Hz")
        else:
            asign = self.estado["asignadas"].get(clave)
            if asign is None:
                i = self.estado["siguiente"]
                self.estado["siguiente"] = i + 1
                variantes = self.cfg["variantes_tono"]
                asign = {
                    "voz": self.pool[i % len(self.pool)],
                    "tono": variantes[(i // len(self.pool)) % len(variantes)],
                }
                self.estado["asignadas"][clave] = asign
                while len(self.estado["asignadas"]) > 1000:  # tope: los apodos cambian y el archivo no debe crecer sin fin
                    self.estado["asignadas"].pop(next(iter(self.estado["asignadas"])))
                self._guardar()
            voz, tono = asign["voz"], ov.get("tono", asign["tono"])
        return {
            "voz": voz,
            "tono": tono,
            "velocidad": ov.get("velocidad", self.cfg["velocidad"]),
            "leer_como": ov.get("leer_como"),
            "respaldo": {"voz": self.pool[0], "tono": "+0Hz"},  # si falla una voz externa (Fish/XTTS)
        }
