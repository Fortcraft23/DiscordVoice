"""Audio: colas de mensajes, hilos que sintetizan y reproducen, volumen, pausa y atajos de teclado."""
import asyncio
import io
import queue
import threading
import time
from dataclasses import dataclass

from . import tts
from .i18n import tr

PAUSADO = threading.Event()  # la pausa afecta a todo el programa


VOLUMEN_PCT = 100


def fijar_volumen(pct):
    """Volumen del reproductor (0-100 %: lo aplica aquí; 100-200 %: se pide más volumen al sintetizar)."""
    global VOLUMEN_PCT
    VOLUMEN_PCT = max(0, min(200, int(pct)))
    try:
        import pygame

        pygame.mixer.music.set_volume(min(1.0, VOLUMEN_PCT / 100))
    except Exception:
        pass


@dataclass
class Msg:
    t: float
    texto: str
    perfil: dict


def encolar(q, m, maxn):
    while q.qsize() >= maxn:
        try:
            q.get_nowait()
        except queue.Empty:
            break
    q.put(m)


def vaciar(q):
    while True:
        try:
            q.get_nowait()
        except queue.Empty:
            return


def reproducir(datos):
    import pygame

    pygame.mixer.music.load(io.BytesIO(datos), "wav" if datos[:4] == b"RIFF" else "mp3")
    pygame.mixer.music.set_volume(min(1.0, VOLUMEN_PCT / 100))
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        time.sleep(0.02)


def hilo_sintetizador(cfg, msg_q, audio_q):
    loop = asyncio.new_event_loop()
    while True:
        m = msg_q.get()
        if time.time() - m.t > cfg["segundos_caducidad"]:
            continue
        try:
            datos = tts.sintetizar(loop, m.texto, m.perfil, cfg)
        except Exception as e:
            print(tr("⚠ Error de síntesis ({voz}): {e}", voz=m.perfil["voz"], e=e))
            respaldo = m.perfil.get("respaldo")
            if not respaldo or not tts.necesita_respaldo(m.perfil["voz"]):
                continue
            try:  # se lee igual, con una voz de Edge, para no perder el mensaje
                datos = tts.sintetizar(loop, m.texto, {**m.perfil, **respaldo}, cfg)
            except Exception as e2:
                print(tr("⚠ Tampoco funcionó la voz de respaldo: {e}", e=e2))
                continue
        if datos:
            audio_q.put((m.t, datos))


def hilo_reproductor(cfg, audio_q):
    while True:
        t, datos = audio_q.get()
        if time.time() - t > cfg["segundos_caducidad"]:
            continue
        try:
            reproducir(datos)
        except Exception as e:
            print(tr("⚠ Error de reproducción: {e}", e=e))


def configurar_atajos(msg_q, audio_q, on_volumen=None):
    try:
        import keyboard
        import pygame
    except ImportError:
        print(tr("(opcional) pip install keyboard para los atajos Ctrl+Alt+S / Ctrl+Alt+P"))
        return

    def pausar():
        if PAUSADO.is_set():
            PAUSADO.clear()
            print(tr("▶ reanudado"))
        else:
            PAUSADO.set()
            vaciar(msg_q)
            vaciar(audio_q)
            pygame.mixer.music.stop()
            print(tr("⏸ pausado"))

    keyboard.add_hotkey("ctrl+alt+s", pygame.mixer.music.stop)
    keyboard.add_hotkey("ctrl+alt+p", pausar)
    if on_volumen:
        keyboard.add_hotkey("ctrl+alt+up", lambda: on_volumen(+10))
        keyboard.add_hotkey("ctrl+alt+down", lambda: on_volumen(-10))


def iniciar_audio():
    """Enciende el reproductor (pygame)."""
    import pygame

    pygame.mixer.init()


def detener_reproduccion():
    import pygame

    pygame.mixer.music.stop()
