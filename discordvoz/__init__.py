"""
DiscordVoz · lector de voz en tiempo real para el chat de Discord (Windows).

Arquitectura (cada carpeta/archivo tiene una sola responsabilidad):

    config.py        valores por defecto, rutas de los archivos y carga de config_neural.json
    texto.py         limpieza de texto, nombres y canales (funciones puras, sin dependencias)
    voces.py         qué voz le toca a cada persona (automática o fija) y su memoria entre sesiones
    tts/             SÍNTESIS DE VOZ. El «router» (tts/__init__.py) elige el motor según el prefijo de la voz:
                       es-XX-…Neural → Edge · fish:ID → Fish Audio · xtts:ruta → XTTS · sapi:/loquendo: → Windows
    audio.py         reproducción, volumen, colas y los hilos que sintetizan y reproducen
    lector/          LECTURA DE LA PANTALLA: uia.py (acceso a la ventana de Discord) y lector.py (qué se lee y cuándo)
    registro.py      registro de mensajes para moderación
    ui/              VENTANA (tkinter): panel.py arma las piezas; tema, cabecera, vista_voces y vista_ajustes
    cli.py           modo consola (python discord_voz_neural.py)

Flujo de un mensaje:  pantalla de Discord → lector.uia → lector.Lector → audio (cola) → tts (router) → audio (reproducir)
"""

__version__ = "2.0.0"
