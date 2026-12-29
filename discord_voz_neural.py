#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DiscordVoz en modo consola (la ventana es panel_voces.py). El código está en la carpeta «discordvoz/».

    python discord_voz_neural.py             # arranca el lector
    python discord_voz_neural.py --demo      # prueba las primeras voces automáticas
    python discord_voz_neural.py --voces     # lista las voces en español de Edge
    python discord_voz_neural.py --sapi      # lista las voces de Windows (SAPI) y diagnostica Loquendo
    python discord_voz_neural.py --fish ID   # prueba una voz de Fish Audio
    python discord_voz_neural.py --dump      # vuelca el árbol de accesibilidad (para calibrar)

Atajos globales: Ctrl+Alt+S = saltar el mensaje actual · Ctrl+Alt+P = pausar / reanudar
"""
from discordvoz.cli import main

if __name__ == "__main__":
    main()
