"""Pasar una frase de audio a texto con Whisper, en el procesador y sin red."""

import numpy as np
from faster_whisper import WhisperModel

from darchenco.habla.rutas import MODELOS
# El nombre en frases enteras (suelto, `base` se lo comía) y un ejemplo de cada tipo de orden,
# que mejora mucho lo que entiende.
CONTEXTO = ("Darchenco, abre Google Chrome. Sube el volumen. ¿Qué clima hace? Pon un temporizador "
            "de 10 minutos. Recuérdame a las 8 de la noche. Pon una alarma. Cierra la ventana del "
            "navegador.")
# Sin voz, Whisper repite el contexto: se descarta por la probabilidad de que no haya voz.
UMBRAL_SIN_VOZ = 0.3  # medido: hasta 0,04 con voz y desde 0,50 con ruido
UMBRAL_CONFIANZA = None  # con un valor, conservaría el ruido que cree entender bien
TEMPERATURA = 0  # un solo intento: los de repuesto tardan más y varían el resultado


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
        segmentos, _ = self._whisper.transcribe(
            muestras, language="es", initial_prompt=CONTEXTO, temperature=TEMPERATURA,
            no_speech_threshold=UMBRAL_SIN_VOZ, log_prob_threshold=UMBRAL_CONFIANZA)
        return " ".join(segmento.text.strip() for segmento in segmentos).strip()
