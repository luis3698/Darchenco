"""Lo que `probar.py` calcula y decide, sin tocar micrófono, altavoz ni modelos.

Todos los instantes son de `time.monotonic()`, el reloj que usa `Audio.reproducir`.
"""
import queue
import re
import threading
import time
import unicodedata
from collections.abc import Callable, Iterable, Iterator
from contextlib import closing
from dataclasses import dataclass
from enum import Enum, auto

from darchenco.habla.audio import FRECUENCIA, AltavozNoDisponible
from darchenco.habla.cerebro import CerebroNoDisponible, cortar_oraciones
from darchenco.habla.nombre import contiene_nombre, quitar_nombre
from darchenco.habla.segmentador import MAXIMO, PREVIO, SILENCIO_FINAL, UMBRAL_VOZ, Segmentador

BYTES_SEGUNDO = FRECUENCIA * 2
LATENCIA_MAXIMA = 3.0    # segundos hasta que empieza a hablar
QUIETUD = 1.0            # silencio que da por terminada una frase dicha con pausas
VENTANA = 8.0            # segundos en los que se le habla sin decir su nombre
MAXIMO_HISTORIAL = 10    # mensajes
MARGEN_ALTAVOZ = 2.0     # lo que puede retrasarse un audio antes de darlo por atascado


# --- Metas ---

def meta_nueve_de_diez(aciertos: int, total: int) -> bool:
    return total > 0 and aciertos * 10 >= total * 9


def meta_eco(activaciones: int) -> bool:
    return activaciones == 0


def a_tiempo(totales: Iterable[float]) -> int:
    """Cuántas respuestas empezaron a sonar dentro del plazo."""
    return sum(total <= LATENCIA_MAXIMA for total in totales)


# --- Escuchar ---

@dataclass
class Oida:
    """Una frase captada y cuándo se dijo."""
    audio: bytes
    inicio: float   # aproximado: cuándo empezó la voz
    fin_voz: float


class Escucha:
    """Lee el micrófono en su propio hilo, para no perder audio ni instantes
    mientras el resto del programa transcribe, piensa o habla."""

    def __init__(self, audio, detector, reloj: Callable[[], float] = time.monotonic):
        self._audio = audio
        self._detector = detector
        self._reloj = reloj
        self._ahora = 0.0
        self.ultima_voz = float("-inf")
        self._tamano = detector.chunk_bytes()
        self._segmentador = Segmentador(self._prob_voz, self._tamano,
                                        self._tamano / BYTES_SEGUNDO)
        self._pendiente = bytearray()
        self._cola: queue.Queue[Oida | Exception] = queue.Queue()
        self._parar = threading.Event()
        self._hilo = threading.Thread(target=self._leer, daemon=True)

    def __enter__(self) -> "Escucha":
        self._hilo.start()
        return self

    def __exit__(self, *_) -> None:
        self._parar.set()
        self._hilo.join(3)

    def siguiente(self, espera: float) -> Oida | None:
        """La próxima frase, o None si no llega en `espera` segundos."""
        try:
            oida = self._cola.get(timeout=espera)
        except queue.Empty:
            return None
        if isinstance(oida, Exception):
            raise oida
        return oida

    def recoger(self) -> list[Oida]:
        """Las frases que ya hayan llegado, sin esperar."""
        oidas = []
        while not self._cola.empty():
            oidas.append(self.siguiente(0.1))
        return oidas

    def esperar_frase(self, plazo: float) -> Oida | None:
        """La primera frase que empiece a partir de ahora, o None si nadie habla en `plazo`.

        Lo que empezó antes se descarta, y a quien ya está hablando no se le corta.
        """
        desde = self._reloj()
        while True:
            oida = self.siguiente(0.05)
            if oida and oida.inicio >= desde:
                return oida
            ahora = self._reloj()
            hablando = ahora - self.ultima_voz < SILENCIO_FINAL + 0.2
            if ahora - desde >= plazo and not hablando:
                return None

    def esperar_frase_entera(self, plazo: float) -> Oida | None:
        """Como `esperar_frase`, pero une lo que siga hasta que haya un segundo de silencio."""
        entera = self.esperar_frase(plazo)
        while entera:
            oida = self.siguiente(0.05)
            ahora = self._reloj()
            if oida:
                entera = Oida(entera.audio + oida.audio, entera.inicio, oida.fin_voz)
            elif ahora - self.ultima_voz >= QUIETUD or ahora - entera.inicio > MAXIMO:
                break  # el tope evita quedarse aquí si hay una tele de fondo
        return entera

    def procesar(self, bloque: bytes, ahora: float) -> Oida | None:
        """Reagrupa los bloques del micrófono al tamaño que pide el detector."""
        self._pendiente += bloque
        if len(self._pendiente) < self._tamano:
            return None
        trozo = bytes(self._pendiente[:self._tamano])
        del self._pendiente[:self._tamano]
        # Lo que sobra se captó después de este trozo.
        self._ahora = ahora - len(self._pendiente) / BYTES_SEGUNDO
        frase = self._segmentador.procesar(trozo, self._ahora)
        if not frase:
            return None
        inicio = self._ahora - len(frase.audio) / BYTES_SEGUNDO + PREVIO
        return Oida(frase.audio, inicio, frase.fin_voz)

    def _prob_voz(self, trozo: bytes) -> float:
        probabilidad = self._detector(trozo)
        if probabilidad >= UMBRAL_VOZ:
            self.ultima_voz = self._ahora
        return probabilidad

    def _leer(self) -> None:
        try:
            while not self._parar.is_set():
                bloque = self._audio.leer()
                oida = self.procesar(bloque, self._reloj())
                if oida:
                    self._cola.put(oida)
        except Exception as error:  # se lanza en el hilo que pida la frase
            self._cola.put(error)


def esperar_fin(audio, pcm: bytes, cortado: threading.Event | None = None) -> None:
    """Espera a que acabe de sonar `pcm`, que ya ha empezado."""
    limite = time.monotonic() + len(pcm) / BYTES_SEGUNDO + MARGEN_ALTAVOZ
    while audio.hablando and not (cortado and cortado.is_set()):
        if time.monotonic() > limite:
            raise AltavozNoDisponible("El altavoz se ha quedado atascado")
        time.sleep(0.02)


# --- Latencia ---

@dataclass
class Medida:
    """Segundos de cada parte, desde que Luis calla hasta que suena la respuesta."""
    silencio: float
    transcripcion: float
    ia: float
    voz: float
    salida: float
    total: float


def contestar_midiendo(oida: Oida, transcribir, responder, sintetizar, audio, mostrar,
                       reloj: Callable[[], float] = time.monotonic
                       ) -> tuple[str, Medida | None]:
    """Contesta a una pregunta entera. Devuelve lo oído y la medida, o None si no hubo respuesta."""
    recibida = reloj()
    texto = transcribir(oida.audio)
    transcrita = reloj()
    mostrar(f"  Oigo: {texto or '(nada)'}")
    pregunta = quitar_nombre(texto)
    if not pregunta:
        return texto, None

    medida = None
    pcm = b""
    with closing(responder([{"role": "user", "content": pregunta}])) as trozos:
        for oracion in cortar_oraciones(trozos):
            pensada = reloj()
            audio_oracion = sintetizar(oracion)
            if not audio_oracion:
                continue
            pcm = audio_oracion
            sintetizada = reloj()
            instante = audio.reproducir(pcm)
            mostrar(f"  Darchenco: {oracion}")
            if medida is None:
                medida = Medida(silencio=recibida - oida.fin_voz,
                                transcripcion=transcrita - recibida,
                                ia=pensada - transcrita,
                                voz=sintetizada - pensada,
                                salida=instante - sintetizada,
                                total=instante - oida.fin_voz)
    esperar_fin(audio, pcm)
    return texto, medida


# --- Charla ---

class Accion(Enum):
    IGNORAR = auto()
    CALLAR = auto()
    ATENDER = auto()    # solo dijo el nombre: queda a la escucha
    CONTESTAR = auto()
    SALIR = auto()


def _palabras(texto: str) -> set[str]:
    """Las palabras distintas del texto, en minúsculas y sin acentos."""
    descompuesto = unicodedata.normalize("NFKD", texto.lower())
    return set(re.findall(r"\w+", "".join(c for c in descompuesto
                                          if not unicodedata.combining(c))))


def decidir(texto: str, ocupado: bool, en_ventana: bool) -> Accion:
    """Qué hacer con una frase. `ocupado` es que está pensando o hablando."""
    nombrado = contiene_nombre(texto)
    resto = _palabras(quitar_nombre(texto))
    if resto == {"para"}:
        return Accion.CALLAR if ocupado else Accion.IGNORAR
    if not nombrado and (ocupado or not en_ventana):
        return Accion.IGNORAR
    if nombrado and resto == {"adios"}:
        return Accion.SALIR
    if not resto:
        return Accion.ATENDER if nombrado else Accion.IGNORAR
    return Accion.CONTESTAR


class _Turno:
    def __init__(self):
        self.cortado = threading.Event()
        self.hilo: threading.Thread | None = None


class Conversacion:
    """Piensa y habla en otro hilo, para poder callarlo mientras tanto."""

    def __init__(self, responder: Callable[[list[dict]], Iterator[str]],
                 sintetizar: Callable[[str], bytes], audio, mostrar: Callable[[str], None],
                 reloj: Callable[[], float] = time.monotonic):
        self._responder = responder
        self._sintetizar = sintetizar
        self._audio = audio
        self._mostrar = mostrar
        self._reloj = reloj
        self.historial: list[dict] = []
        self._candado = threading.Lock()  # protege `_turno` y `_libre_desde`
        self._turno: _Turno | None = None  # el que está en marcha
        self._ultimo_hilo: threading.Thread | None = None
        self._libre_desde = float("-inf")  # cuándo acabó de hablar
        self._error: Exception | None = None

    @property
    def ocupado(self) -> bool:
        return self._turno is not None

    def en_ventana(self, inicio: float) -> bool:
        """Si una frase empezada entonces se atiende sin decir su nombre."""
        return 0 <= inicio - self._libre_desde <= VENTANA

    def comprobar(self) -> None:
        """Lanza aquí el fallo que haya tenido el hilo que piensa y habla."""
        if self._error:
            raise self._error

    def oir(self, texto: str, inicio: float) -> Accion:
        """Actúa según una frase que empezó en `inicio`."""
        with self._candado:
            ocupado = self.ocupado
            # Cuenta cuándo empezó a hablar Luis, no cuándo se acabó de transcribir.
            en_ventana = 0 <= inicio - self._libre_desde <= VENTANA
        accion = decidir(texto, ocupado, en_ventana)
        if accion is Accion.ATENDER:
            # "Darchenco... ¿qué hora es?": lo que sigue pudo empezar mientras se transcribía.
            self.callar(ventana_desde=inicio)
        elif accion in (Accion.CALLAR, Accion.SALIR):
            self.callar()
        elif accion is Accion.CONTESTAR:
            self._empezar(quitar_nombre(texto))
        return accion

    def callar(self, ventana_desde: float | None = None) -> None:
        """Corta lo que esté pensando o diciendo y abre la ventana, si no se indica, ahora."""
        with self._candado:
            turno, self._turno = self._turno, None
            self._libre_desde = self._reloj() if ventana_desde is None else ventana_desde
            if turno:
                turno.cortado.set()
        if turno:
            self._audio.callar()

    def esperar(self, segundos: float) -> None:
        """Espera a que termine el último turno."""
        if self._ultimo_hilo:
            self._ultimo_hilo.join(segundos)

    def _empezar(self, pregunta: str) -> None:
        if self.ocupado:
            self.callar()
        turno = _Turno()
        turno.hilo = threading.Thread(target=self._contestar, daemon=True,
                                      args=(turno, pregunta, self._ultimo_hilo))
        self._ultimo_hilo = turno.hilo
        with self._candado:
            self._turno = turno
        turno.hilo.start()

    def _contestar(self, turno: _Turno, pregunta: str,
                   anterior: threading.Thread | None) -> None:
        try:
            if anterior:
                anterior.join()  # un turno cortado tarda un poco en soltar el modelo
            dichas = self._pensar_y_hablar(turno.cortado, pregunta)
            if dichas:
                self.historial += [{"role": "user", "content": pregunta},
                                   {"role": "assistant", "content": " ".join(dichas)}]
                del self.historial[:-MAXIMO_HISTORIAL]
        except CerebroNoDisponible as error:
            if not turno.cortado.is_set():
                self._error = error
        except Exception as error:  # se lanza en `comprobar`
            self._error = error
        finally:
            with self._candado:
                if self._turno is turno:
                    self._turno = None
                    self._libre_desde = self._reloj()

    def _pensar_y_hablar(self, cortado: threading.Event, pregunta: str) -> list[str]:
        """Dice la respuesta y devuelve las oraciones que llegaron a sonar."""
        dichas: list[str] = []
        pcm = b""
        if cortado.is_set():
            return dichas
        mensajes = [*self.historial, {"role": "user", "content": pregunta}]
        # Cerrar la respuesta corta la conexión, y Ollama deja de generar.
        with closing(self._responder(mensajes)) as trozos:
            for oracion in cortar_oraciones(_hasta_corte(trozos, cortado)):
                if cortado.is_set():
                    break
                audio_oracion = self._sintetizar(oracion)
                if cortado.is_set():
                    break
                if not audio_oracion:
                    continue
                pcm = audio_oracion
                self._audio.reproducir(pcm)
                if cortado.is_set():
                    # Pudo entrar en la cola justo después de vaciarla.
                    self._audio.callar()
                    break
                self._mostrar(f"Darchenco: {oracion}")
                dichas.append(oracion)
        esperar_fin(self._audio, pcm, cortado)
        return dichas


def _hasta_corte(trozos: Iterable[str], cortado: threading.Event) -> Iterator[str]:
    for trozo in trozos:
        if cortado.is_set():
            return
        yield trozo
