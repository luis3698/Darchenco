"""Micrófono y altavoz a la vez, quitando del micrófono lo que suena por el altavoz.

Todo el audio es PCM de 16 bits, mono, a 16 kHz. `sounddevice` llama a los dos
callbacks desde sus propios hilos; ahí no se espera a nada y cualquier fallo se
guarda para lanzarlo en `leer()` y `reproducir()`.
"""
import logging
import threading
import time
from collections import Counter, deque

import sounddevice as sd
from livekit import rtc
from livekit.rtc.apm import AudioProcessingModule

FRECUENCIA = 16000
MUESTRAS_BLOQUE = 160  # 10 ms, lo que exige el cancelador de eco
BYTES_BLOQUE = MUESTRAS_BLOQUE * 2
ESPERA_MAXIMA = 2.0    # segundos sin señal del dispositivo para darlo por perdido
MAXIMO_SIN_LEER = 3000  # bloques (30 s); si nadie lee, se pierden los más viejos

_registro = logging.getLogger(__name__)


class MicrofonoNoDisponible(Exception):
    """El micrófono no existe, está ocupado o ha dejado de entregar audio."""


class AltavozNoDisponible(Exception):
    """La salida de audio no se puede abrir o ha dejado de pedir audio."""


class _Trozo:
    """Un audio en la cola de salida."""

    def __init__(self, audio: bytes):
        self.audio = audio
        self.enviado = 0  # bytes ya entregados al dispositivo
        self.instante = 0.0  # cuándo suena su primera muestra, en time.monotonic()
        self.salio = threading.Event()  # ha empezado a salir o ya no va a salir


class Audio:
    def __init__(self, entrada: int | None, eco: bool):
        """`entrada` es un índice de dispositivo de `sounddevice`; None, el predeterminado."""
        self.entrada = entrada
        self.eco = eco

    def __enter__(self) -> "Audio":
        self._apm = AudioProcessingModule(echo_cancellation=True) if self.eco else None
        self._retardo_ms = 0
        self._candado = threading.Lock()  # protege la cola de salida
        self._cola: deque[_Trozo] = deque()
        self._hay_bloque = threading.Condition()  # protege los bloques del micrófono
        self._bloques: deque[bytes] = deque(maxlen=MAXIMO_SIN_LEER)
        self._fallo: str | None = None
        self._avisos: Counter[str] = Counter()  # desbordamientos y cortes de PortAudio
        self._ultima_salida = 0.0  # última vez que el altavoz pidió audio
        self._suena_hasta = 0.0

        indice_wasapi, wasapi = _wasapi()
        micro = self.entrada
        if micro is None and wasapi:
            micro = wasapi["default_input_device"]
        altavoz = wasapi["default_output_device"] if wasapi else None

        try:
            self._entrada = _abrir(sd.RawInputStream, micro, indice_wasapi, self._al_captar)
        except (sd.PortAudioError, ValueError) as error:
            raise MicrofonoNoDisponible(_sin_microfono(error)) from error
        try:
            self._salida = _abrir(sd.RawOutputStream, altavoz, indice_wasapi, self._al_sonar)
        except (sd.PortAudioError, ValueError) as error:
            self._entrada.close()
            raise AltavozNoDisponible(f"No se puede abrir el altavoz: {error}") from error

        retardo = self._entrada.latency + self._salida.latency
        self._retardo_ms = min(round(retardo * 1000), 500)  # 500 ms es el tope del cancelador
        try:
            # El altavoz primero, para que el cancelador tenga referencia desde el principio.
            self._salida.start()
            self._entrada.start()
        except sd.PortAudioError as error:
            self._cerrar()
            raise MicrofonoNoDisponible(_sin_microfono(error)) from error
        return self

    def __exit__(self, *_) -> None:
        self._cerrar()
        self.callar()
        if self._avisos:
            _registro.warning("Cortes de audio durante la sesión: %s", dict(self._avisos))

    def leer(self) -> bytes:
        """Los siguientes 10 ms del micrófono, ya sin eco. Espera a que lleguen."""
        with self._hay_bloque:
            if not self._hay_bloque.wait_for(lambda: self._bloques or self._fallo, ESPERA_MAXIMA):
                raise MicrofonoNoDisponible("El micrófono ha dejado de entregar audio")
            self._comprobar_fallo()
            return self._bloques.popleft()

    def reproducir(self, pcm16k: bytes) -> float:
        """Pone el audio en la cola y vuelve cuando empieza a salir, sin esperar a que acabe.

        Devuelve el instante de `time.monotonic()` en que suena la primera muestra.
        Si `callar()` lo quita antes de empezar, vuelve con el instante del corte.
        """
        if not pcm16k:
            return time.monotonic()
        trozo = _Trozo(bytes(pcm16k))
        with self._candado:
            self._comprobar_fallo()
            self._cola.append(trozo)
        encolado = time.monotonic()
        while not trozo.salio.wait(0.05):
            if time.monotonic() - max(self._ultima_salida, encolado) > ESPERA_MAXIMA:
                raise AltavozNoDisponible("El altavoz ha dejado de pedir audio")
        self._comprobar_fallo()
        return trozo.instante

    def callar(self) -> None:
        """Vacía la cola. Lo ya entregado al dispositivo (unos milisegundos) aún suena."""
        with self._candado:
            for trozo in self._cola:
                if not trozo.enviado:
                    trozo.instante = time.monotonic()
                trozo.salio.set()
            self._cola.clear()

    @property
    def hablando(self) -> bool:
        return bool(self._cola) or time.monotonic() < self._suena_hasta

    def _al_captar(self, datos, muestras, tiempos, estado) -> None:
        """Callback del micrófono: limpia cada bloque y lo deja para `leer()`."""
        try:
            if estado:
                self._avisos[f"micrófono: {estado}"] += 1
            captado = bytes(datos)  # `datos` deja de valer al volver
            for i in range(0, len(captado), BYTES_BLOQUE):
                bloque = captado[i:i + BYTES_BLOQUE]
                if self._apm:
                    trama = _trama(bloque)
                    self._apm.set_stream_delay_ms(self._retardo_ms)
                    self._apm.process_stream(trama)
                    bloque = trama.data.tobytes()
                with self._hay_bloque:
                    self._bloques.append(bloque)
                    self._hay_bloque.notify()
        except Exception as error:
            self._fallar(f"Falló el micrófono: {error!r}")
            raise sd.CallbackAbort from error

    def _al_sonar(self, salida, muestras, tiempos, estado) -> None:
        """Callback del altavoz: saca la cola (o silencio) y se lo cuenta al cancelador."""
        try:
            if estado:
                self._avisos[f"altavoz: {estado}"] += 1
            ahora = time.monotonic()
            demora = tiempos.outputBufferDacTime - tiempos.currentTime
            if not 0 < demora < 1:  # hay controladores que no dan los tiempos
                demora = self._salida.latency
            dac = ahora + demora  # cuándo suena la primera muestra de este bloque

            total = len(salida)
            bloque = bytearray(total)  # lo que no llene la cola queda en silencio
            escrito = 0
            with self._candado:
                self._ultima_salida = ahora
                while escrito < total and self._cola:
                    trozo = self._cola[0]
                    if not trozo.enviado:
                        trozo.instante = dac + escrito / 2 / FRECUENCIA
                        trozo.salio.set()
                    parte = trozo.audio[trozo.enviado:trozo.enviado + total - escrito]
                    bloque[escrito:escrito + len(parte)] = parte
                    escrito += len(parte)
                    trozo.enviado += len(parte)
                    if trozo.enviado == len(trozo.audio):
                        self._cola.popleft()
                if escrito:
                    self._suena_hasta = dac + escrito / 2 / FRECUENCIA
            salida[:] = bloque

            if self._apm:
                for i in range(0, total, BYTES_BLOQUE):
                    # El cancelador modifica la trama: va una copia, ya enviada la original.
                    self._apm.process_reverse_stream(_trama(bloque[i:i + BYTES_BLOQUE]))
        except Exception as error:
            self._fallar(f"Falló el altavoz: {error!r}")
            raise sd.CallbackAbort from error

    def _fallar(self, mensaje: str) -> None:
        """Guarda el fallo de un callback y despierta a quien esté esperando."""
        self._fallo = mensaje
        self.callar()
        with self._hay_bloque:
            self._hay_bloque.notify_all()

    def _comprobar_fallo(self) -> None:
        if self._fallo:
            raise RuntimeError(self._fallo)

    def _cerrar(self) -> None:
        for flujo in (self._entrada, self._salida):
            flujo.abort()
            flujo.close()


def _trama(bloque: bytes) -> rtc.AudioFrame:
    return rtc.AudioFrame(bytearray(bloque), FRECUENCIA, 1, MUESTRAS_BLOQUE)


def _wasapi() -> tuple[int | None, dict | None]:
    """Índice y datos de WASAPI, o (None, None) donde no lo haya."""
    for indice, api in enumerate(sd.query_hostapis()):
        if api["name"] == "Windows WASAPI":
            return indice, api
    return None, None


def _abrir(clase, dispositivo: int | None, indice_wasapi: int | None, callback):
    ajustes = None
    # Los ajustes de WASAPI solo valen para sus dispositivos.
    if (indice_wasapi is not None and dispositivo is not None and dispositivo >= 0
            and sd.query_devices(dispositivo)["hostapi"] == indice_wasapi):
        ajustes = sd.WasapiSettings(auto_convert=True)
    return clase(samplerate=FRECUENCIA, blocksize=MUESTRAS_BLOQUE, device=dispositivo,
                 channels=1, dtype="int16", latency="low", extra_settings=ajustes,
                 callback=callback)


def _sin_microfono(error: Exception) -> str:
    """Mensaje con el fallo y los micrófonos que sí hay, con su índice."""
    indice_wasapi, _ = _wasapi()
    nombres = [f"  {i}: {d['name']}" for i, d in enumerate(sd.query_devices())
               if d["max_input_channels"] > 0
               and (indice_wasapi is None or d["hostapi"] == indice_wasapi)]
    lista = "\n".join(nombres) or "  (ninguno)"
    return f"No se puede usar el micrófono: {error}\nMicrófonos disponibles:\n{lista}"
