"""Modo consola:  python discord_voz_neural.py [--demo | --voces | --sapi | --fish ID | --dump]"""
import argparse
import asyncio
import queue
import sys
import threading

from . import audio, config, tts
from .lector import Lector
from .tts.fish import cfg_para_probar
from .lector.uia import buscar_lista, buscar_ventana, ultimos_hijos
from .voces import Voces
from .i18n import tr


def modo_dump(cfg):
    import uiautomation as auto

    win = buscar_ventana(auto)
    if not win:
        sys.exit(tr("No encuentro la ventana de Discord (¿está abierta y no minimizada?)."))

    def volcar(ctl, prof=0, maxp=14):
        if prof > maxp:
            return
        for ch in ctl.GetChildren():
            print("  " * prof + f"{ch.ControlTypeName} id={ch.AutomationId!r} name={(ch.Name or '')[:70]!r}")
            volcar(ch, prof + 1, maxp)

    lst = buscar_lista(auto, win, cfg["regex_lista_mensajes"])
    if lst:
        print(f"Lista de mensajes encontrada: {lst.Name!r}. Últimos 2 elementos:\n")
        for it in ultimos_hijos(lst, 2):
            print(f"== {it.ControlTypeName} id={it.AutomationId!r} name={(it.Name or '')[:120]!r}")
            volcar(it, 1)
    else:
        print(tr("No encontré la lista de mensajes. Listas visibles en la ventana:\n"))
        for c, d in auto.WalkControl(win, maxDepth=40):
            if c.ControlTypeName == "ListControl":
                print(f"  prof={d} name={(c.Name or '')[:80]!r} id={c.AutomationId!r}")


def probar_fish(cfg, ref_id):
    perfil = {"voz": f"fish:{ref_id}", "tono": "+0Hz", "velocidad": cfg["velocidad"]}
    try:
        audio.reproducir(tts.sintetizar(None, tr("Hola, así sueno en el chat de Discord."), perfil, cfg_para_probar(cfg)))
        print(tr("Listo: si se oyó bien, copia {voz} en el campo «Voz» de un usuario.", voz="fish:" + ref_id))
    except Exception as e:
        msg = str(e)
        pistas = {
            "HTTP 401": "la clave API es incorrecta o no se está leyendo",
            "HTTP 402": "sin saldo: si tu cuenta es gratuita usa el modelo s2.1-pro-free (ajuste 'fish_modelo')",
            "HTTP 403": "la clave no tiene permiso para ese modelo o esa voz",
            "HTTP 404": "no existe un modelo de voz con ese ID",
            "HTTP 422": "el ID o los datos enviados tienen un formato inválido",
            "HTTP 503": "Fish Audio está saturado; prueba de nuevo en un rato",
        }
        pista = next((v for k, v in pistas.items() if k in msg), "")
        print(tr("⚠ Fish Audio falló: {msg}", msg=msg) + (f" → {tr(pista)}" if pista else ""))


def modo_demo(cfg, voces):
    loop = asyncio.new_event_loop()
    for n in range(1, min(8, len(voces.pool)) + 1):
        perfil = {"voz": voces.pool[n - 1], "tono": "+0Hz", "velocidad": cfg["velocidad"]}
        print(f"{n}: {perfil['voz']}")
        audio.reproducir(tts.sintetizar(loop, tr("Hola, soy la voz número {n}. Así sueno en el chat.", n=n), perfil, cfg))


def listar_sapi():
    d = tts.sapi.diagnostico()
    print(d["texto"])
    for desc, fabricante in tts.sapi.listar():
        print(f"  sapi:{desc}" + (f"   ({fabricante})" if fabricante else ""))


def main():
    ap = argparse.ArgumentParser(description=tr("Lector de voz para el chat de Discord (Windows)."))
    ap.add_argument("--dump", action="store_true", help=tr("vuelca el árbol de accesibilidad para calibrar"))
    ap.add_argument("--voces", action="store_true", help=tr("lista las voces de Edge del idioma elegido"))
    ap.add_argument("--sapi", action="store_true", help=tr("lista las voces de Windows (SAPI), incluida Loquendo si se ve"))
    ap.add_argument("--demo", action="store_true", help=tr("prueba las primeras voces"))
    ap.add_argument("--fish", metavar="ID", help=tr("prueba una voz de Fish Audio por su ID"))
    args = ap.parse_args()

    cfg = config.cargar_config()
    if args.dump:
        return modo_dump(cfg)
    if args.sapi:
        return listar_sapi()
    pool = tts.edge.armar_pool(cfg)
    if args.voces:
        print("\n".join(pool))
        return
    voces = Voces(cfg, pool)

    audio.iniciar_audio()
    audio.fijar_volumen(cfg.get("volumen", 100))
    if args.fish:
        return probar_fish(cfg, args.fish)
    if args.demo:
        return modo_demo(cfg, voces)

    msg_q, audio_q = queue.Queue(), queue.Queue(maxsize=3)
    threading.Thread(target=audio.hilo_sintetizador, args=(cfg, msg_q, audio_q), daemon=True).start()
    threading.Thread(target=audio.hilo_reproductor, args=(cfg, audio_q), daemon=True).start()
    audio.configurar_atajos(msg_q, audio_q)
    print(tr("Listo con {n} voces. Ctrl+C para salir.", n=len(pool)))
    try:
        Lector(cfg, voces, msg_q).correr()
    except KeyboardInterrupt:
        print(tr("Hasta luego."))


if __name__ == "__main__":
    main()
