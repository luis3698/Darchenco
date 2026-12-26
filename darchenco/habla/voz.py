"""Leer un texto con una voz de Piper, a 16 kHz."""
from pathlib import Path

from livekit import rtc
from piper_tts import PiperVoice

from darchenco.habla.audio import FRECUENCIA


class Voz:
    def __init__(self, ruta: Path):
        """`ruta` es el `.onnx` de la voz; su `.onnx.json` tiene que estar al lado."""
        self._voz = PiperVoice.load(ruta)

    def sintetizar(self, texto: str) -> bytes:
        """El texto hablado, en PCM de 16 bits, mono, a 16 kHz."""
        pcm = b"".join(trozo.audio_int16_bytes for trozo in self._voz.synthesize(texto))
        origen = self._voz.config.sample_rate
        if not pcm or origen == FRECUENCIA:
            return pcm
        remuestreador = rtc.AudioResampler(origen, FRECUENCIA,
                                           quality=rtc.AudioResamplerQuality.HIGH)
        tramas = remuestreador.push(bytearray(pcm)) + remuestreador.flush()
        return b"".join(trama.data.tobytes() for trama in tramas)
