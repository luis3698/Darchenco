"""Pasar una frase de audio a texto con Whisper, en el procesador y sin red."""
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

MODELOS = Path(__file__).parent / "modelos"
# El nombre en frases enteras: con la palabra suelta, `base` se lo comía a menudo.
CONTEXTO = "Hola, Darchenco. ¿Cómo estás, Darchenco?"


class Oido:
    def __init__(self, modelo: str):
        """`modelo` es "base" o "small" y se lee de `modelos/whisper-<modelo>`."""
        carpeta = MODELOS / f"whisper-{modelo}"
        # Sin la carpeta, faster-whisper tomaría la ruta por un modelo que descargar.
        if not carpeta.is_dir():
            raise FileNotFoundError(f"Falta el modelo de Whisper: {carpeta}")
        self._whisper = WhisperModel(str(carpeta), device="cpu", compute_type="int8",
                                     local_files_only=True)

    def transcribir(self, audio: bytes) -> str:
        """El texto de un audio PCM de 16 bits, mono, a 16 kHz."""
        if not audio:
            return ""
        muestras = np.frombuffer(audio, np.int16).astype(np.float32) / 32768
        segmentos, _ = self._whisper.transcribe(muestras, language="es",
                                                initial_prompt=CONTEXTO)
        return " ".join(segmento.text.strip() for segmento in segmentos).strip()
