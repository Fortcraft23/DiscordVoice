"""Configuración: valores por defecto, rutas de los archivos del usuario y carga del JSON."""
import json
from pathlib import Path

from .texto import clave_autor
from . import i18n
from .i18n import tr

RAIZ = Path(__file__).resolve().parent.parent  # carpeta que contiene «discordvoz/»: aquí viven config, estado y logs
CONFIG_PATH = RAIZ / "config_neural.json"
STATE_PATH = RAIZ / "estado_voces_neural.json"
CARPETA_LOGS = RAIZ / "logs"

DEFAULTS = {
    "idioma": "",                        # es-ES, es-419, en-US, en-GB o uno de la carpeta «idiomas»; vacío = el del sistema
    "velocidad": "+35%",                 # velocidad global (edge-tts: -50% .. +100%)
    "intervalo_lectura": 0.35,           # segundos entre revisiones de la ventana
    "max_caracteres": 200,               # mensajes más largos se ignoran
    "max_cola": 5,                       # si hay más pendientes, se descartan los más viejos
    "segundos_caducidad": 20,            # un mensaje que espera más que esto ya no se lee
    "decir_nombres": True,
    "ignorar_repetido_segundos": 4,      # el mismo texto del mismo autor dentro de este plazo se lee una sola vez (0 = no)
    "volumen": 100,                      # 0-200 %. Por encima de 100 se sube el volumen de la propia voz (puede distorsionar)
    "decir_respuesta": True,             # "Fulano respondiendo a Mengano: ..." cuando el mensaje es una respuesta
    "formato_nombre": "{nombre}: {texto}",
    "repetir_nombre_tras_segundos": 0,   # 0 = nunca repetir mientras sea la misma persona seguida
    "ignorar_enlaces": True,
    "exigir_canal": True,                # sin canal elegido no se lee nada (así no se leen privados ni otros canales por error)
    "registro_activo": False,            # guardar un registro de mensajes (moderación). Apagado por defecto: avisa al resto antes de activarlo
    "fish_max_caracteres_minuto": 1500,  # tope de texto enviado a Fish Audio por minuto (protege tu saldo); 0 = sin tope
    "ignorar_usuarios": [],              # nombres (como se ven en el chat) que nunca se leen
    "regiones": [],                      # p. ej. ["es-MX", "es-AR", "es-ES"]; vacío = todas
    "variantes_tono": ["+0Hz", "-8Hz", "+8Hz", "-14Hz", "+14Hz"],
    "regex_lista_mensajes": r"^(Messages in|Mensajes en|Messages dans|Nachrichten in|Mensagens em)\b",
    "prefijo_id_usuario": "message-username-",
    "prefijo_id_contenido": "message-content-",
    "ultimos_a_revisar": 25,
    "regex_titulo_ventana": "Discord",   # ventanas a vigilar: la app de Discord y/o el navegador con Discord
    "canales": [],                       # vacío = todos; si no, solo se leen los canales que contengan estos textos
    "fish_api_key": "",                  # o define la variable de entorno FISH_API_KEY
    "fish_modelo": "s2.1-pro-free",      # gratis: s2.1-pro-free, s3-pro-free · de pago: s3-pro, s2.1-pro, s2-pro
    "fish_url": "https://api.fish.audio/v1/tts",
    "fish_timeout": 15,                  # espera por Fish al leer antes de usar Edge (menor que segundos_caducidad)
    "usuarios": {
        "ejemplo_nombre_en_minusculas": {
            "voz": "es-AR-TomasNeural",   # o "fish:ID_DEL_MODELO" (Fish Audio) o "xtts:C:/voces/goku.wav"
            "velocidad": "+30%",
            "tono": "-4Hz",
            "leer_como": "Tomás",
        }
    },
}


def cargar_config():
    cfg = json.loads(json.dumps(DEFAULTS))
    if CONFIG_PATH.exists():
        datos = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        datos.setdefault("registro_activo", True)  # configuraciones anteriores ya guardaban registro: se respeta
        cfg.update(datos)
        i18n.usar(cfg.get("idioma") or i18n.BASE)
    else:
        cfg["idioma"] = i18n.detectar_idioma()
        CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        i18n.usar(cfg["idioma"])
        print(tr("Creé {archivo} con valores por defecto: edítalo a tu gusto.", archivo=CONFIG_PATH.name))
    cfg["usuarios"] = {k.lower(): v for k, v in cfg["usuarios"].items()}
    cfg["ignorar_usuarios"] = [clave_autor(u) for u in cfg["ignorar_usuarios"]]
    return cfg


def leer_config_usuario():
    """El JSON tal cual lo tiene el usuario (sin los valores por defecto ni los datos derivados)."""
    try:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def guardar_config_usuario(datos):
    CONFIG_PATH.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
