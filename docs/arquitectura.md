# Arquitectura

El código está dividido por responsabilidades: cada carpeta hace una sola cosa, así que un cambio en un sitio no
rompe el resto.

| Archivo o carpeta | Qué hace |
|---|---|
| `panel_voces.py` | Abre la ventana (lanzador de una línea). |
| `discord_voz_neural.py` | Modo consola (`--demo`, `--voces`, `--sapi`, `--fish ID`, `--dump`). |
| `crear_acceso_directo.py` | Crea el acceso directo del escritorio. |
| `preparar_para_compartir.py` | Crea el `.zip` para repartir (revisa que no haya claves). |
| `discordvoz/config.py` | Valores por defecto, rutas de los archivos y carga de `config_neural.json`. |
| `discordvoz/texto.py` | Limpieza de mensajes, nombres y canales (funciones puras). |
| `discordvoz/voces.py` | Qué voz le toca a cada persona y su memoria entre sesiones. |
| `discordvoz/tts/` | Síntesis de voz. `__init__.py` es el **router**. |
| `discordvoz/tts/edge.py`, `fish.py`, `xtts.py`, `sapi.py` | Un archivo por motor. |
| `discordvoz/audio.py` | Colas, reproducción, volumen, pausa y los hilos que sintetizan y reproducen. |
| `discordvoz/lector/` | `uia.py` accede a la ventana de Discord; `lector.py` decide qué se lee y cuándo. |
| `discordvoz/registro.py` | Registro de mensajes para moderación. |
| `discordvoz/ui/` | La ventana: `panel.py` la arma con piezas (tema, cabecera, vista de voces, vista de ajustes). |
| `tests/` | Pruebas automáticas. |

## El camino de un mensaje

```
pantalla de Discord → lector/uia.py → lector/lector.py → audio.py (cola) → tts/__init__.py (router) → audio.py (reproduce)
```

## El router de voces

Cada voz se escribe con un prefijo que decide qué motor la genera. Edge es el comodín: recibe todo lo que nadie
más reclama.

| Voz | Motor |
|---|---|
| `es-AR-TomasNeural` | Edge |
| `fish:ID` (o solo el ID) | Fish Audio |
| `xtts:ruta.wav` | XTTS |
| `sapi:…` · `loquendo:…` · `windows:…` | Voces de Windows |

Si un motor que no es Edge falla (sin clave, sin saldo, voz no instalada), el mensaje se lee con una voz de Edge.

## Añadir un motor de voz

1. Crea `discordvoz/tts/mi_motor.py` con una clase que herede de `Backend` (`tts/base.py`): define `nombre`,
   `prefijos` y el método `sintetizar(texto, voz, perfil, cfg, loop)`, que devuelve el audio (mp3 o wav).
2. En `discordvoz/tts/__init__.py`, impórtala y añádela a `BACKENDS`, **antes** de `EdgeBackend` (siempre el último).
3. Escribe pruebas en `tests/`.

## Lo que depende de Discord

Todo lo que sabe cómo está hecha la página de Discord está en `discordvoz/lector/uia.py` (los identificadores de los
mensajes, de los nombres y del contenido). Si Discord cambia su diseño, es el único archivo que debería hacer falta tocar.
`python discord_voz_neural.py --dump` vuelca el árbol de accesibilidad para investigarlo.

## Ventana

`ui/panel.py` reúne cuatro piezas (*mixins*): `estilos.py` (tema y tarjetas), `cabecera.py` (estado, volumen y control de la
lectura), `vista_voces.py` y `vista_ajustes.py`. Los eventos del lector llegan al panel por una cola (`self.eventos`) y se
procesan en el hilo de la ventana: nada toca tkinter desde otros hilos.
