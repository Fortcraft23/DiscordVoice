"""Constantes de la interfaz."""
import re

FILTROS = ("Todos", "Con voz de Fish", "Con otra voz fija", "Automáticos", "Ignorados")


TODOS = "(todos los canales)"


MODELOS_FISH = ["s3-pro-free", "s3-pro", "s2.1-pro-free", "s2.1-pro", "s2-pro"]


OPCIONES_DISCORD = ("--force-renderer-accessibility --disable-features=CalculateNativeWinOcclusion "
                    "--disable-backgrounding-occluded-windows")


RE_VEL = re.compile(r"^[+-]\d{1,3}%$")


RE_TONO = re.compile(r"^[+-]\d{1,3}Hz$")
