"""El asistente en marcha: escucha en segundo plano y avisa a la pantalla con señales."""
import logging
import queue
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


def afinar(texto: str, audio: bytes, preciso, dirigida: bool, sirve) -> str:
    """Si iba para él y no sale una orden clara, se vuelve a oír con el modelo preciso."""
    from darchenco.habla.nombre import contiene_nombre, quitar_nombre

    if not (dirigida or contiene_nombre(texto)) or sirve(quitar_nombre(texto)):
        return texto
    mejor = preciso(audio)
    # Sin el nombre ya no se le atendería: en ese caso vale lo primero.
    return mejor if mejor and (dirigida or contiene_nombre(mejor)) else texto


class Asistente(QObject):
    estado = Signal(str)  # "listo", "atento", "pensando", "hablando" o "reposo"
    oido = Signal(str)    # lo que se le dijo a él
    dicho = Signal(str)   # lo que contesta
    fallo = Signal(str)
    ciudad_pedida = Signal(str)

    def __init__(self, ajustes, agenda=None):
        super().__init__()
        self.agenda = agenda
        self._anuncios: queue.Queue[str] = queue.Queue()
        self.ajustes = ajustes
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

    def configurar(self, ajustes) -> None:
        """Toma los ajustes nuevos; cambiar el oído obliga a volver a cargar."""
        recargar = ajustes.oido_preciso != self.ajustes.oido_preciso
        self.ajustes = ajustes
        if recargar and self._hilo and self._hilo.is_alive():
            self.detener()
            self.iniciar()

    def _pensar(self, mensajes, cliente, internet):
        """El modelo en línea si está elegido y con clave; si falla, el local."""
        from darchenco.habla import cerebro, en_linea

        proveedor = self.ajustes.en_linea
        clave = en_linea.claves().get(proveedor)
        if proveedor and clave:
            algo = False
            try:
                for trozo in en_linea.responder(mensajes, proveedor, clave, internet):
                    algo = True
                    yield trozo
                return
            except cerebro.CerebroNoDisponible as error:
                registro.warning("Modelo en línea: %s", error)
                if algo:
                    return
                yield "El modelo en línea no contesta, uso el local. "
        yield from cerebro.responder(mensajes, cliente, self.ajustes.modelo_local)

    def anunciar(self, texto: str) -> bool:
        """Lo dirá en cuanto esté libre. Falso si ahora no puede hablar."""
        if not (self.ajustes.voz and self._conversacion):
            return False
        self._anuncios.put(texto)
        return True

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
        from darchenco.habla.ordenes import Sistema, se_entiende
        from darchenco.habla.voz import Voz

        preciso = Oido("small")
        oido = preciso if self.ajustes.oido_preciso else Oido("base")
        voz = Voz(rutas.VOZ)

        def sintetizar(texto: str) -> bytes:
            # Sin voz, un instante de silencio: la respuesta sale solo en el globo.
            return voz.sintetizar(texto) if self.ajustes.voz else bytes(3200)

        def mostrar(linea: str) -> None:
            self.estado.emit("hablando")
            self.dicho.emit(linea.removeprefix("Darchenco: "))

        with httpx.Client(base_url=cerebro.URL_OLLAMA,
                          timeout=httpx.Timeout(30, connect=3)) as cliente, \
                httpx.Client(timeout=httpx.Timeout(20, connect=5)) as internet:
            sistema = Sistema(lambda: self.ajustes.ciudad, self.ciudad_pedida.emit, self.agenda)
            responder = partial(contestar, sistema=sistema,
                                responder=partial(self._pensar, cliente=cliente, internet=internet))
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
                        if not conversacion.ocupado and not audio.hablando and not self._anuncios.empty():
                            audio.reproducir(voz.sintetizar(self._anuncios.get()))
                        oida = escucha.siguiente(0.2)
                        if oida is None:
                            continue
                        texto = oido.transcribir(oida.audio)
                        if not texto:
                            continue
                        if oido is not preciso:
                            texto = afinar(texto, oida.audio, preciso.transcribir,
                                           conversacion.en_ventana(oida.inicio),
                                           lambda frase: se_entiende(frase, sistema))
                        accion = conversacion.oir(texto, oida.inicio)
                        if accion is Accion.IGNORAR:
                            continue  # no iba con él: ni se enseña ni se guarda
                        registro.info("Oí: %s", texto)  # solo lo que iba para él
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
