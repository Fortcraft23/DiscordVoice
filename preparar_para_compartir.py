#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Prepara DiscordVoz para dárselo a otras personas.

Ejecútalo en la carpeta del proyecto (la que contiene «discordvoz/»):   python preparar_para_compartir.py
(con --sin-versiones, requirements.txt no fija versiones)

Crea DiscordVoz_para_compartir.zip con SOLO lo necesario:
  · el programa: la carpeta discordvoz/, panel_voces.py, discord_voz_neural.py y crear_acceso_directo.py
  · dos archivos .bat de comodidad (iniciar_discordvoz.bat y su versión con consola)
  · requirements.txt, LEEME.txt y SHA256.txt (para comprobar que nada fue alterado); al terminar te muestra
    el código SHA-256 del .zip, que debes pasar a la gente por otro canal
  · Guia_DiscordVoz.docx, si está en la carpeta

NUNCA incluye tu config_neural.json, tus voces asignadas, tus registros, tus pruebas (tests/) ni tu carpeta .venv.
Antes de empaquetar revisa TODO el código en busca de claves (por ejemplo la de Fish Audio): si encuentra
alguna, se detiene y te dice dónde está.
"""
import hashlib
import importlib.metadata as md
import re
import sys
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI / "DiscordVoz_para_compartir.zip"
PAQUETE = "discordvoz"
LANZADORES = ("panel_voces.py", "discord_voz_neural.py", "crear_acceso_directo.py")
OPCIONALES = ("Guia_DiscordVoz.docx",)  # si está en la carpeta, viaja en el paquete
PAQUETES = ("uiautomation", "edge-tts", "pygame-ce", "keyboard")
PATRONES_SECRETOS = (
    (re.compile(r"sk-[A-Za-z0-9_\-]{16,}"), "algo con forma de clave API (sk-…)"),
    (re.compile(r'"fish_api_key"\s*:\s*"[^"\s]+"'), "una clave de Fish Audio escrita en el código"),
    (re.compile(r"Bearer\s+[A-Za-z0-9_\-]{20,}"), "una cabecera Authorization con clave"),
)


def _bat(lineas):
    return ("\r\n".join(lineas) + "\r\n").encode("ascii")  # los .bat necesitan saltos de línea de Windows


BAT_SIN_CONSOLA = _bat([
    "@echo off",
    'cd /d "%~dp0"',
    'if not exist ".venv\\Scripts\\pythonw.exe" (',
    "  echo No encuentro la carpeta .venv junto a este archivo. Sigue el paso 4 de la guia.",
    "  pause",
    "  exit /b 1",
    ")",
    'start "" ".venv\\Scripts\\pythonw.exe" "panel_voces.py"',
])
BAT_CON_CONSOLA = _bat([
    "@echo off",
    'cd /d "%~dp0"',
    'if not exist ".venv\\Scripts\\python.exe" (',
    "  echo No encuentro la carpeta .venv junto a este archivo. Sigue el paso 4 de la guia.",
    "  pause",
    "  exit /b 1",
    ")",
    '".venv\\Scripts\\python.exe" panel_voces.py',
    "echo.",
    "echo El panel se cerro. Si hubo un error, esta arriba.",
    "pause",
])

LEEME = r"""DiscordVoz · lector de voz para el chat de Discord (Windows)
=============================================================
(La guía completa, con capturas y solución de problemas, está en Guia_DiscordVoz.docx.
Si es tu primera vez con Python, la terminal o VS Code, mira su Apéndice B.)

QUÉ ES
Lee en voz alta los mensajes de UN canal de Discord que tengas abierto (en la app de escritorio o en el
navegador). Cada persona puede tener su propia voz.

QUÉ NO HACE
- No usa tu token ni tu contraseña de Discord, no se conecta a Discord y no escribe nada por ti.
- No abre puertos ni recibe órdenes de nadie.
- Solo lee lo que Discord ya muestra en la ventana (la misma información que usa un lector de pantalla).

PRIVACIDAD (léelo antes de usarlo)
- El texto de los mensajes y los nombres se envían por internet para convertirlos en voz: al servicio de voces
  de Microsoft Edge y, solo si configuras voces de Fish Audio, a Fish Audio. No lo uses con canales privados
  ni con información sensible. (Las voces de Windows / Loquendo se generan en tu PC y no envían nada.)
- Hasta que no elijas un canal en Ajustes -> "Leer solo el canal", no lee nada (así no lee tus privados).
- El registro de mensajes viene APAGADO. Si lo activas, se guardan en tu PC los mensajes que veas; avisa a los
  demás antes y no compartas esa carpeta (logs).
- Si usas Fish Audio, tu clave queda en config_neural.json, en tu PC. No compartas ese archivo y no uses
  nunca un config_neural.json que te haya pasado otra persona.

INSTALACIÓN
1. Instala Python 3.12 o más nuevo (python.org). Marca "Add python.exe to PATH".
2. Descomprime esta carpeta donde quieras. Abre una terminal dentro de ella y ejecuta:
       python -m venv .venv
       .venv\Scripts\python.exe -m pip install -r requirements.txt
   Comprueba que todo quedó instalado (tkinter viene con Python; si falta, mira el Apéndice B.3 de la guía):
       .venv\Scripts\python.exe -c "import tkinter, uiautomation, edge_tts, pygame, keyboard; print('Todo en orden')"
3. Para abrir el programa, elige UNA de estas formas:
   a) (recomendada) Crea un acceso directo en el escritorio, una sola vez:
          .venv\Scripts\python.exe crear_acceso_directo.py
      y abre "DiscordVoz" con doble clic.
   b) Doble clic en iniciar_discordvoz.bat (o en iniciar_discordvoz_con_consola.bat si quieres ver
      los mensajes y los errores). Si Windows 11 lo bloquea (Control inteligente de aplicaciones),
      usa la opcion a) o haz clic derecho en el archivo -> Propiedades -> Desbloquear.
   c) A mano:
          .venv\Scripts\pythonw.exe panel_voces.py
(El idioma del panel se cambia en la pestaña 🌐.)
4. En el panel: pulsa "Iniciar lectura", ve a Ajustes, elige el canal y listo.

VOCES DE WINDOWS Y LOQUENDO (opcional)
- Se eligen escribiendo sapi:NOMBRE (o loquendo:NOMBRE) en el campo "Voz". En Ajustes -> Sonido,
  el botón "Buscar voces de Windows / Loquendo" dice cuáles ve tu programa.
- Loquendo es un programa comercial descontinuado, que NO se incluye ni se vende aquí. Si ya lo tienes
  instalado legalmente, casi seguro es de 32 bits y necesita Python de 32 bits (Apéndice D de la guía).

CÓMO ESTÁ ORGANIZADO (para quien quiera modificarlo)
- panel_voces.py ........ abre la ventana           · discord_voz_neural.py .. modo consola
- discordvoz/tts/ ....... motores de voz y su "router" (Edge, Fish Audio, XTTS, Windows/Loquendo)
- discordvoz/lector/ .... lectura de la ventana de Discord · discordvoz/ui/ .. la ventana
- config_neural.json .... se crea solo al abrir; NO lo compartas

COMPROBAR QUE EL ARCHIVO NO FUE ALTERADO
Antes de descomprimir, en PowerShell, en la carpeta donde guardaste el .zip:
       Get-FileHash DiscordVoz_para_compartir.zip -Algorithm SHA256
El código debe ser igual al que te pasó quien te dio el programa (mejor por otro canal, en un mensaje aparte).
Dentro del .zip, SHA256.txt tiene el código de cada archivo, por si quieres comprobarlos uno a uno.

AVISOS
- Los atajos globales (saltar, pausar, volumen) usan la librería "keyboard", que escucha el teclado de todo
  el sistema para detectar esas combinaciones. Algunos antivirus la marcan. Si no la quieres, no la instales:
  todo lo demás funciona sin ella.
- Las voces de Edge usan un servicio no oficial de Microsoft; puede dejar de funcionar sin aviso.
- Este programa no está afiliado a Discord. Úsalo bajo tu responsabilidad y respeta las normas del servidor.
"""


def buscar_secretos(nombre, texto):
    hallazgos = []
    for n, linea in enumerate(texto.splitlines(), 1):
        for patron, que in PATRONES_SECRETOS:
            if patron.search(linea):
                hallazgos.append(f"  · {nombre}, línea {n}: {que}")
    return hallazgos


def requisitos(fijar=True):
    lineas, faltan = [], []
    for p in PAQUETES:
        if not fijar:
            lineas.append(p)
            continue
        try:
            lineas.append(f"{p}=={md.version(p)}")
        except md.PackageNotFoundError:
            lineas.append(p)
            faltan.append(p)
    return "\n".join(lineas) + "\n", faltan


def archivos_del_programa():
    """{ruta dentro del zip: ruta real} de todo el código que viaja."""
    base = AQUI / PAQUETE
    if not (base / "__init__.py").exists():
        sys.exit(f"No encuentro la carpeta «{PAQUETE}/» junto a este script. Ejecútalo en la carpeta del proyecto.")
    faltan = [n for n in LANZADORES if not (AQUI / n).exists()]
    if faltan:
        sys.exit("Faltan en esta carpeta: " + ", ".join(faltan))
    rutas = {}
    for p in sorted([*base.rglob("*.py"), *base.rglob("*.json")]):  # código e idiomas incluidos
        if "__pycache__" not in p.parts:
            rutas[p.relative_to(AQUI).as_posix()] = p
    for n in LANZADORES:
        rutas[n] = AQUI / n
    return rutas


def main():
    archivos = archivos_del_programa()
    contenidos, problemas = {}, []
    for destino, origen in archivos.items():
        texto = origen.read_text(encoding="utf-8")
        contenidos[destino] = texto
        problemas += buscar_secretos(destino, texto)
    if "class Lector" not in contenidos.get(f"{PAQUETE}/lector/lector.py", ""):
        sys.exit(f"{PAQUETE}/lector/lector.py no parece la versión actual (no tiene 'Lector'). Actualízalo antes de empaquetar.")
    if problemas:
        print("NO se creó el paquete: encontré datos que parecen secretos.\n")
        print("\n".join(problemas))
        print('\nBórralos (deja el valor vacío, por ejemplo "fish_api_key": "") y vuelve a ejecutar este script.')
        print("Si esa clave ya la compartiste o la viste en alguna captura, créala de nuevo en Fish Audio.")
        sys.exit(1)

    reqs, faltan = requisitos(fijar="--sin-versiones" not in sys.argv)
    contenidos["requirements.txt"] = reqs
    contenidos["LEEME.txt"] = LEEME
    contenidos["iniciar_discordvoz.bat"] = BAT_SIN_CONSOLA
    contenidos["iniciar_discordvoz_con_consola.bat"] = BAT_CON_CONSOLA
    for extra in OPCIONALES:
        for carpeta in (AQUI, AQUI / "docs"):  # la guía puede estar en la raíz o en docs/
            if (carpeta / extra).exists():
                contenidos[extra] = (carpeta / extra).read_bytes()  # no se revisa como texto
                break
    hashes = "\n".join(
        f"{hashlib.sha256(c if isinstance(c, bytes) else c.encode('utf-8')).hexdigest()}  {n}"
        for n, c in contenidos.items()
    ) + "\n"
    contenidos["SHA256.txt"] = hashes

    with zipfile.ZipFile(SALIDA, "w", zipfile.ZIP_DEFLATED) as z:
        for nombre, texto in contenidos.items():
            z.writestr(nombre, texto)

    print(f"Listo: {SALIDA.name}  ({len(contenidos)} archivos)")
    print("Contiene:", ", ".join(contenidos))
    print("No contiene: tu configuración, tus voces asignadas, tus registros, tus pruebas ni tu .venv.")
    if faltan and "--sin-versiones" not in sys.argv:
        print(f"Aviso: no tengo la versión instalada de {', '.join(faltan)}; quedan sin versión fija en requirements.txt.")
    codigo_zip = hashlib.sha256(SALIDA.read_bytes()).hexdigest()
    print("\nCódigo SHA-256 del .zip (pásaselo a la gente por OTRO canal, por ejemplo en un mensaje aparte):")
    print(codigo_zip)
    print("\n(El detalle de cada archivo está dentro del .zip, en SHA256.txt.)")


if __name__ == "__main__":
    main()
