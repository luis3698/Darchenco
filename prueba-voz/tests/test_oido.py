"""Pruebas de `oido.py` con el modelo `base` de verdad: el ruido no debe sonar a su nombre."""
import numpy as np
import pytest

from audio import FRECUENCIA
from nombre import contiene_nombre
from oido import MODELOS, Oido
from voz import Voz

WHISPER = MODELOS / "whisper-base" / "model.bin"
VOZ = MODELOS / "voces" / "es_AR-daniela-high.onnx"
MUESTRAS = 2 * FRECUENCIA

pytestmark = pytest.mark.skipif(not WHISPER.is_file(), reason=f"falta el modelo {WHISPER}")


@pytest.fixture(scope="module")
def oido():
    return Oido("base")


def silencio(azar) -> np.ndarray:
    return np.zeros(MUESTRAS)


def ruido_blanco(azar) -> np.ndarray:
    return azar.standard_normal(MUESTRAS) * 1000


def zumbido_grave(azar) -> np.ndarray:
    """Ruido por debajo de 120 Hz, como un ventilador o un camión."""
    espectro = np.fft.rfft(azar.standard_normal(MUESTRAS))
    espectro[np.fft.rfftfreq(MUESTRAS, 1 / FRECUENCIA) > 120] = 0
    grave = np.fft.irfft(espectro, MUESTRAS)
    return grave / np.abs(grave).max() * 8000


def teclado(azar) -> np.ndarray:
    """Unos ocho golpes secos por segundo sobre un fondo casi mudo."""
    audio = azar.standard_normal(MUESTRAS) * 20
    largo = FRECUENCIA // 50
    caida = np.exp(-np.arange(largo) / (largo / 6))
    for inicio in azar.integers(0, MUESTRAS - largo, 16):
        audio[inicio:inicio + largo] += azar.standard_normal(largo) * caida * 8000
    return audio


RUIDOS = [silencio, ruido_blanco, zumbido_grave, teclado]


def pcm(ruido) -> bytes:
    audio = ruido(np.random.default_rng(0))
    return audio.clip(-32768, 32767).astype(np.int16).tobytes()


@pytest.mark.parametrize("ruido", RUIDOS)
def test_el_ruido_no_dice_su_nombre(oido, ruido):
    texto = oido.transcribir(pcm(ruido))
    assert not contiene_nombre(texto), texto


@pytest.mark.skipif(not VOZ.is_file(), reason=f"falta la voz {VOZ}")
def test_la_voz_con_su_nombre_se_conserva(oido):
    # Como lo entrega el segmentador: algo de audio previo y el silencio que cierra la frase.
    voz = Voz(VOZ).sintetizar("Darchenco, ¿qué hora es?")
    audio = bytes(int(0.3 * FRECUENCIA) * 2) + voz + bytes(int(0.6 * FRECUENCIA) * 2)
    texto = oido.transcribir(audio)
    assert contiene_nombre(texto), texto
