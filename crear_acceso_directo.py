#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Crea un acceso directo «DiscordVoz» en tu escritorio que abre el panel con un doble clic (sin ventana negra).

Úsalo una sola vez, dentro de la carpeta del programa:
    .venv\\Scripts\\python.exe crear_acceso_directo.py

Es la alternativa a un archivo .bat: el Control inteligente de aplicaciones de Windows 11 puede bloquear
los .bat descargados de internet, pero un acceso directo creado en tu propio PC no se bloquea.
"""
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PANEL = AQUI / "panel_voces.py"


def ps(texto):
    """Texto entre comillas simples de PowerShell (las comillas simples se duplican)."""
    return "'" + str(texto).replace("'", "''") + "'"


def script_powershell(pythonw, panel, carpeta):
    argumentos = '"' + str(panel) + '"'  # entre comillas, por si la ruta tiene espacios
    return "\n".join([
        "$ErrorActionPreference = 'Stop'",
        "$escritorio = [Environment]::GetFolderPath('Desktop')",  # respeta un escritorio movido a OneDrive
        "$ruta = Join-Path $escritorio 'DiscordVoz.lnk'",
        "$acceso = (New-Object -ComObject WScript.Shell).CreateShortcut($ruta)",
        f"$acceso.TargetPath = {ps(pythonw)}",
        f"$acceso.Arguments = {ps(argumentos)}",
        f"$acceso.WorkingDirectory = {ps(carpeta)}",
        "$acceso.Description = 'DiscordVoz - lector de voz para el chat de Discord'",
        "$acceso.Save()",
        "Write-Output $ruta",
    ])


def main():
    if sys.platform != "win32":
        sys.exit("Esto solo funciona en Windows.")
    if not PANEL.exists():
        sys.exit(f"No encuentro {PANEL.name} junto a este archivo.")
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    if not pythonw.exists():
        sys.exit(
            "No encuentro pythonw.exe. Ejecuta este archivo con el Python de la carpeta .venv:\n"
            "    .venv\\Scripts\\python.exe crear_acceso_directo.py"
        )
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script_powershell(pythonw, PANEL, AQUI)],
            capture_output=True, text=True,
        )
    except FileNotFoundError:
        sys.exit("No encuentro PowerShell. Crea el acceso directo a mano (paso 6 de la guía, opción C).")
    if r.returncode != 0:
        sys.exit("No se pudo crear el acceso directo:\n" + (r.stderr or r.stdout).strip()
                 + "\nPuedes crearlo a mano (paso 6 de la guía, opción C).")
    print(f"Listo: se creó el acceso directo en {r.stdout.strip()}")
    print("Ábrelo con doble clic. Puedes moverlo, renombrarlo o anclarlo a la barra de tareas.")


if __name__ == "__main__":
    main()
