"""Pruebas de `audio.py` sin hardware: `sounddevice` se sustituye por un doble."""
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import sounddevice

import audio
from audio import Audio, MicrofonoNoDisponible

BLOQUE = audio.BYTES_BLOQUE
VOZ = Path(__file__).parent.parent / "modelos" / "voces" / "es_AR-daniela-high.onnx"
DISPOSITIVOS = [
    {"name": "Micrófono de sobremesa", "hostapi": 0, "max_input_channels": 2},
    {"name": "Cámara web", "hostapi": 0, "max_input_channels": 1},
    {"name": "Altavoces", "hostapi": 0, "max_input_channels": 0},
]


class FlujoFalso:
    """Guarda el callback para que la prueba lo llame a su ritmo."""

    def __init__(self, latencia: float, callback, **_):
        self.latency = latencia
        self.callback = callback

    def start(self): pass
    def abort(self): pass
    def close(self): pass


def sd_falso(monkeypatch, entrada=None):
    """Pone en `audio` un `sounddevice` falso y devuelve los flujos que se abran."""
    flujos = {}

    def abrir(nombre, latencia):
        def crear(**opciones):
            flujos[nombre] = FlujoFalso(latencia, **opciones)
            return flujos[nombre]
        return crear

    def dispositivos(indice=None):
        return DISPOSITIVOS if indice is None else DISPOSITIVOS[indice]

    monkeypatch.setattr(audio, "sd", SimpleNamespace(
        PortAudioError=sounddevice.PortAudioError,
        CallbackAbort=sounddevice.CallbackAbort,
        WasapiSettings=lambda **_: None,
        query_hostapis=lambda: [{"name": "Windows WASAPI",
                                 "default_input_device": 0,
                                 "default_output_device": 2}],
        query_devices=dispositivos,
        RawInputStream=entrada or abrir("entrada", 0.02),
        RawOutputStream=abrir("salida", 0.03),
    ))
    return flujos


def sonar(flujos) -> bytes:
    """Una vuelta del altavoz: devuelve los 10 ms que habrían salido."""
    salida = bytearray(BLOQUE)
    tiempos = SimpleNamespace(currentTime=100.0, outputBufferDacTime=100.03)
    flujos["salida"].callback(salida, audio.MUESTRAS_BLOQUE, tiempos, None)
    return bytes(salida)


def captar(flujos, bloque: bytes) -> None:
    flujos["entrada"].callback(bloque, audio.MUESTRAS_BLOQUE, None, None)


def en_otro_hilo(funcion, *argumentos):
    """Arranca la llamada y devuelve el hilo y la lista donde dejará el resultado."""
    resultado = []
    hilo = threading.Thread(target=lambda: resultado.append(funcion(*argumentos)), daemon=True)
    hilo.start()
    return hilo, resultado


def esperar(condicion):
    limite = time.monotonic() + 2
    while not condicion():
        assert time.monotonic() < limite, "no ha llegado a pasar"
        time.sleep(0.001)


def energia(pcm: bytes) -> float:
    return float(np.mean(np.frombuffer(pcm, np.int16).astype(np.float64) ** 2))


def test_microfono_ausente(monkeypatch):
    def no_hay(**_):
        raise sounddevice.PortAudioError("Error querying device -1")

    sd_falso(monkeypatch, entrada=no_hay)
    with pytest.raises(MicrofonoNoDisponible) as fallo:
        with Audio(None, eco=True):
            pass
    assert "Micrófono de sobremesa" in str(fallo.value)
    assert "Cámara web" in str(fallo.value)
    assert "Altavoces" not in str(fallo.value)


@pytest.mark.skipif(not VOZ.is_file(), reason=f"falta la voz de Piper: {VOZ}")
def test_eco_reduce(monkeypatch):
    from voz import Voz

    texto = ("Buenos días, Luis. He revisado la agenda y hoy tienes dos reuniones por la "
             "mañana. Después queda la tarde libre para terminar el informe, contestar los "
             "correos pendientes y salir a pasear un rato si no llueve.")
    referencia = Voz(VOZ).sintetizar(texto)[:500 * BLOQUE]
    assert len(referencia) == 500 * BLOQUE, "hacen falta 5 s de voz"
    flujos = sd_falso(monkeypatch)  # latencias de 20 y 30 ms: los 50 ms del eco

    sonado, micro, limpio = bytearray(), bytearray(), bytearray()
    retardo = bytes(800 * 2)  # 50 ms de silencio por delante
    with Audio(None, eco=True) as equipo:
        hilo, _ = en_otro_hilo(equipo.reproducir, referencia)
        esperar(lambda: equipo.hablando)
        for n in range(500):
            sonado += sonar(flujos)
            eco = (np.frombuffer(retardo + sonado, np.int16) // 2).tobytes()
            bloque = eco[n * BLOQUE:(n + 1) * BLOQUE]
            captar(flujos, bloque)
            micro += bloque
            limpio += equipo.leer()
        hilo.join(2)

    assert bytes(sonado) == referencia
    ultimo = 100 * BLOQUE
    reduccion = 10 * np.log10(energia(micro[-ultimo:]) / max(energia(limpio[-ultimo:]), 1e-9))
    print(f"eco reducido {reduccion:.1f} dB")
    assert reduccion >= 15


def test_reproducir_encola_y_da_el_instante_de_salida(monkeypatch):
    flujos = sd_falso(monkeypatch)
    # Reloj fijo: el real avanza a saltos de 16 ms en Windows.
    reloj = [1000.0]
    monkeypatch.setattr(audio, "time", SimpleNamespace(monotonic=lambda: reloj[0]))
    primero, segundo = b"\x01\x00" * 240, b"\x02\x00" * 160  # 15 ms y 10 ms
    with Audio(None, eco=False) as equipo:
        assert not equipo.hablando
        hilo_1, instante_1 = en_otro_hilo(equipo.reproducir, primero)
        esperar(lambda: equipo.hablando)
        hilo_2, instante_2 = en_otro_hilo(equipo.reproducir, segundo)
        esperar(lambda: len(equipo._cola) == 2)

        sonado = sonar(flujos) + sonar(flujos) + sonar(flujos)
        hilo_1.join(2)
        hilo_2.join(2)

        assert sonado == primero + segundo + bytes(3 * BLOQUE - 800)
        # El primero sale a los 30 ms del DAC; el segundo, 15 ms detrás en el audio.
        assert instante_1[0] == pytest.approx(1000.03)
        assert instante_2[0] == pytest.approx(1000.035)
        assert equipo.hablando  # entregado al dispositivo pero todavía sonando
        reloj[0] += 1
        assert not equipo.hablando


def test_callar_vacia_la_cola_y_suelta_a_quien_espera(monkeypatch):
    flujos = sd_falso(monkeypatch)
    with Audio(None, eco=False) as equipo:
        hilo, _ = en_otro_hilo(equipo.reproducir, b"\x01\x00" * 16000)
        esperar(lambda: equipo.hablando)
        equipo.callar()
        hilo.join(1)
        assert not hilo.is_alive()
        assert not equipo.hablando
        assert sonar(flujos) == bytes(BLOQUE)


def test_leer_sin_microfono_no_se_cuelga(monkeypatch):
    sd_falso(monkeypatch)
    monkeypatch.setattr(audio, "ESPERA_MAXIMA", 0.05)
    with Audio(None, eco=False) as equipo:
        with pytest.raises(MicrofonoNoDisponible):
            equipo.leer()


def test_fallo_en_el_altavoz_llega_a_quien_usa_el_audio(monkeypatch):
    flujos = sd_falso(monkeypatch)
    with Audio(None, eco=True) as equipo:
        with pytest.raises(sounddevice.CallbackAbort):
            # Un bloque de salida que no es múltiplo de 10 ms rompe el cancelador.
            flujos["salida"].callback(bytearray(100), 50, SimpleNamespace(
                currentTime=0.0, outputBufferDacTime=0.0), None)
        with pytest.raises(RuntimeError, match="altavoz"):
            equipo.reproducir(b"\x01\x00" * 160)
        with pytest.raises(RuntimeError, match="altavoz"):
            equipo.leer()
