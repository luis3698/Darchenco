"""El asistente en marcha: escucha en segundo plano y avisa a la pantalla con señales."""
import logging
import threading

import httpx
from PySide6.QtCore import QObject, Signal

registro = logging.getLogger(__name__)


def contestar(mensajes, sistema, responder, silenciado=lambda: False):
    """Primero las reglas; si no es una orden, la IA. Los fallos de la IA se dicen."""
    from darchenco.habla import ordenes
    from darchenco.habla.cerebro import CerebroNoDisponible

    try:
        respuesta = ordenes.atender(mensajes[-1]["content"], sistema)
    except OSError:
        registro.exception("Una orden ha fallado")
        respuesta = "No he podido hacerlo."
    if respuesta:
        yield respuesta
        return
    try:
        yield from responder(mensajes)
    except CerebroNoDisponible as error:
        registro.warning("La IA no contesta: %s", error)
        yield "Ahora no puedo pensar: comprueba que Ollama esté abierto."


class Asistente(QObject):
    estado = Signal(str)  # "listo", "atento", "pensando", "hablando" o "reposo"
    oido = Signal(str)    # lo que se le dijo a él
    dicho = Signal(str)   # lo que contesta
    fallo = Signal(str)

    def __init__(self, con_voz: bool = True):
        super().__init__()
        self.con_voz = con_voz
        self._parar = threading.Event()
        self._hilo: threading.Thread | None = None
        self._conversacion = None

    def iniciar(self) -> None:
        if self._hilo and self._hilo.is_alive():
            return
        self._parar = threading.Event()
        self._hilo = threading.Thread(target=self._vivir, args=(self._parar,), daemon=True)
        self._hilo.start()

    def detener(self) -> None:
        """Suelta el micrófono. No espera más de unos segundos."""
        self._parar.set()
        if self._hilo:
            self._hilo.join(3)

    def atender(self) -> None:
        """Como si se hubiera dicho su nombre: lo siguiente que se diga es para él."""
        if self._conversacion:
            self._conversacion.callar()
            self.estado.emit("atento")

    def _vivir(self, parar: threading.Event) -> None:
        try:
            self._escuchar(parar)
        except Exception as error:
            registro.exception("El asistente se ha detenido")
            self.fallo.emit(str(error))

    def _escuchar(self, parar: threading.Event) -> None:
        # Se cargan aquí: tardan unos segundos y el perrito no debe esperarlos.
        from functools import partial

        from pysilero_vad import SileroVoiceActivityDetector

        from darchenco.habla import cerebro, rutas
        from darchenco.habla.audio import Audio
        from darchenco.habla.conversacion import Accion, Conversacion, Escucha
        from darchenco.habla.oido import Oido
        from darchenco.habla.ordenes import Sistema
        from darchenco.habla.voz import Voz

        oido = Oido("base")
        voz = Voz(rutas.VOZ)

        def sintetizar(texto: str) -> bytes:
            # Sin voz, un instante de silencio: la respuesta sale solo en el globo.
            return voz.sintetizar(texto) if self.con_voz else bytes(3200)

        def mostrar(linea: str) -> None:
            self.estado.emit("hablando")
            self.dicho.emit(linea.removeprefix("Darchenco: "))

        with httpx.Client(base_url=cerebro.URL_OLLAMA,
                          timeout=httpx.Timeout(30, connect=3)) as cliente:
            responder = partial(contestar, sistema=Sistema(),
                                responder=partial(cerebro.responder, cliente=cliente))
            with Audio(None, eco=True) as audio, Escucha(audio, SileroVoiceActivityDetector()) as escucha:
                self._conversacion = conversacion = Conversacion(responder, sintetizar, audio, mostrar)
                self.estado.emit("listo")
                ocupado = False
                try:
                    while not parar.is_set():
                        conversacion.comprobar()
                        if ocupado and not conversacion.ocupado:
                            ocupado = False
                            self.estado.emit("reposo")
                        oida = escucha.siguiente(0.2)
                        if oida is None:
                            continue
                        texto = oido.transcribir(oida.audio)
                        if not texto:
                            continue
                        accion = conversacion.oir(texto, oida.inicio)
                        if accion is Accion.IGNORAR:
                            continue  # no iba con él: ni se enseña ni se guarda
                        self.oido.emit(texto)
                        if accion is Accion.CONTESTAR:
                            ocupado = True
                            self.estado.emit("pensando")
                        elif accion is Accion.ATENDER:
                            self.estado.emit("atento")
                        else:  # "para" o "adiós": se calla, pero sigue escuchando
                            ocupado = False
                            self.estado.emit("reposo")
                finally:
                    self._conversacion = None
                    conversacion.callar()
                    conversacion.esperar(2)
