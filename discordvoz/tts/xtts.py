"""XTTS (opcional, sin probar): voces clonadas de personajes con Coqui XTTS-v2. Necesita GPU NVIDIA."""
import os
import tempfile
from pathlib import Path

from .base import Backend, factor_velocidad


class XTTS:
    """OPCIONAL (sin probar): voces clonadas de personajes con Coqui XTTS-v2 a partir de un WAV de
    referencia (6-15 s). Requiere `pip install coqui-tts torch` y una GPU NVIDIA para ir en tiempo real."""
    _tts = None

    @classmethod
    def sintetizar(cls, texto, ref_wav, velocidad):
        if cls._tts is None:
            import torch
            from TTS.api import TTS

            cls._tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(
                "cuda" if torch.cuda.is_available() else "cpu"
            )
        factor = factor_velocidad(velocidad)
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            ruta = f.name
        try:
            try:
                cls._tts.tts_to_file(text=texto, speaker_wav=ref_wav, language="es", file_path=ruta, speed=factor)
            except TypeError:
                cls._tts.tts_to_file(text=texto, speaker_wav=ref_wav, language="es", file_path=ruta)
            return Path(ruta).read_bytes()
        finally:
            os.unlink(ruta)


class XttsBackend(Backend):
    nombre = "xtts"
    prefijos = ("xtts",)
    local = True

    def sintetizar(self, texto, voz, perfil, cfg, loop):
        return XTTS.sintetizar(texto, voz.split(":", 1)[1], perfil["velocidad"])
