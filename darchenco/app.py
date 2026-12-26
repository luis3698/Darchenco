"""Une las piezas y las pone en marcha: el perrito, su globo, el icono y los ajustes."""

import logging
import os
import random
import signal
import sys
import time
import traceback
import winsound
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import replace
from datetime import date, datetime
from getpass import getuser
from logging.handlers import RotatingFileHandler

from PySide6.QtCore import (QEvent, QLibraryInfo, QLocale, QLockFile, QObject, QPoint, QRect, Qt,
                            QTimer, QTranslator, QUrl)
from PySide6.QtGui import QDesktopServices
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QMessageBox

from darchenco import equipo, inicio
from darchenco.ajustes import Ajustes, apartar, cargar, carpeta_datos, guardar, perro_actual
from darchenco.estados import Estado
from darchenco.globo import Globo
from darchenco.habla.asistente import Asistente
from darchenco.habla.avisos import Agenda, aviso
from darchenco.icono import Icono
from darchenco.mascota import Mascota
from darchenco.panel import Panel
from darchenco.superficies import Rect, Ventana, calcular_superficies
from darchenco.ventana import VentanaPerrito
from darchenco.windows import hay_pantalla_completa, listar_ventanas

# Pasos por segundo
RITMO_MOVIMIENTO, RITMO_REPOSO, RITMO_DORMIDO = 30, 10, 4
EN_MOVIMIENTO = {Estado.CAMINAR, Estado.SALTAR, Estado.CAER, Estado.COLGADO}
SEGUNDOS_ATENTO = 1.0  # tras tocarlo con el ratón, al ritmo más alto
SEGUNDOS_ENTRE_VENTANAS = 0.2
# Al hacer doble clic en el icono puede acabar la pantalla completa y volver el
# perrito a mitad del gesto; durante este tiempo se entiende que se quería verlo.
SEGUNDOS_TRAS_PANTALLA_COMPLETA = 2.0
BYTES_REGISTRO = 1024 * 1024
_RATON = {QEvent.MouseButtonPress, QEvent.MouseButtonRelease, QEvent.MouseMove}

registro = logging.getLogger(__name__)


def nombre_servidor() -> str:
    """Por donde se encuentran dos copias. Las pruebas no se cruzan con la de verdad."""
    pruebas = "pruebas-" if os.environ.get("DARCHENCO_DATOS") else ""
    return f"darchenco-{pruebas}{getuser()}"


class Aplicacion(QObject):
    def __init__(self, argv: list[str], reloj: Callable[[], float] = time.perf_counter,
                 hoy: Callable[[], date] = date.today):
        qt = QApplication.instance() or QApplication(argv)
        super().__init__()
        self.qt = qt
        self.servidor = QLocalServer(self)
        self.panel: Panel | None = None  # se crea la primera vez que se abre
        self.asistente: Asistente | None = None  # solo al arrancar de verdad
        self.archivo_registro: logging.Handler | None = None
        self._reloj = reloj
        self._hoy = hoy
        self._apuntados: set[tuple] = set()
        self._gancho_anterior = None
        self._senal_anterior = None
        self._preparada = False
        self._cerrada = False

    def iniciar(self) -> int:
        """Vive hasta que se elige Salir. Si ya hay otra copia, la enseña y termina."""
        self._gancho_anterior, sys.excepthook = sys.excepthook, self._al_fallar
        # Ctrl+C en la consola. Python lo atiende al ejecutar algo suyo: como mucho,
        # al dar el siguiente segundo. Se sale desde el bucle, no a mitad de un paso.
        self._senal_anterior = signal.signal(
            signal.SIGINT, lambda *_: QTimer.singleShot(0, self.salir))
        try:
            if not self.reservar():
                self.cerrar()
                return 0
            self.preparar()
            self.iniciar_asistente()
        except Exception:
            registro.exception("Darchenco no ha podido arrancar")
            self.cerrar()
            self._avisar_de_fallo()
            return 1
        return self.qt.exec()

    def reservar(self) -> bool:
        """Abre el registro y se queda como única copia. Falso si ya había otra."""
        self._abrir_registro()
        return self._ser_la_unica()

    def preparar(self) -> None:
        """Crea todo y saluda, sin quedarse esperando."""
        self.qt.setApplicationName("Darchenco")
        self.qt.setQuitOnLastWindowClosed(False)
        self._traducir()

        self._sin_apartar = False  # hay unos ajustes sin leer que no se deben pisar
        try:
            self.ajustes = cargar()
        except OSError:
            registro.warning("No se han podido leer los ajustes; se usan los de fábrica",
                             exc_info=True)
            self.ajustes = Ajustes()
            self._sin_apartar = True
        self._por_guardar = False  # hay cambios que aún no están en el archivo
        self._oculto = False  # a mano
        self._no_molestar = False
        self._pantalla_completa = False
        self._fin_completa = -SEGUNDOS_TRAS_PANTALLA_COMPLETA
        self._area = self._zona()
        self._ventanas: list[Ventana] = []
        self._ultima_mirada = -SEGUNDOS_ENTRE_VENTANAS
        self._ultimo_paso = self._reloj()
        self._atento_hasta = 0.0
        self._globo_hasta = 0.0
        self._sitio_globo: tuple[QRect, QRect] | None = None

        self.mascota = Mascota(self.ajustes, _a_rect(self._area), random.Random())
        self.ventana = VentanaPerrito(self.mascota, self._reloj)
        self.ventana.menu_pedido.connect(self._abrir_menu)
        self.ventana.tocado.connect(self._al_tocar)
        self.ventana.installEventFilter(self)
        self.globo = Globo()
        self.icono = Icono()
        self.icono.visible_pedido.connect(self._poner_visible)
        self.icono.doble_clic.connect(self._alternar_visible)
        self.icono.no_molestar_pedido.connect(self.poner_no_molestar)
        self.icono.cambio_sueno_pedido.connect(self._alternar_sueno)
        self.icono.animacion_pedida.connect(self._ensenar)
        self.icono.ajustes_pedidos.connect(self.abrir_ajustes)
        self.icono.salida_pedida.connect(self.salir)
        self.icono.microfono_pedido.connect(self.poner_microfono)
        self.icono.voz_pedida.connect(self.poner_voz)
        self.icono.hablarle_pedido.connect(self._hablarle)
        self.icono.inicio_pedido.connect(self.poner_inicio)
        self.icono.menu.aboutToShow.connect(self._refrescar_menu)
        self._perro: tuple[str, str] | None = None  # el que se ve
        self._rechazado: tuple[str, str] | None = None  # al que le faltan dibujos
        if self.ventana.perro is None:
            raise RuntimeError("No se han encontrado los dibujos del perrito")
        self._poner_perro()

        self.temporizador = QTimer(self, timerType=Qt.PreciseTimer)
        self.temporizador.timeout.connect(self.paso)
        self.segundero = QTimer(self, interval=1000)
        self.segundero.timeout.connect(self.cada_segundo)
        # Tras un gesto del ratón, un paso en cuanto la ventana lo haya atendido.
        self._tras_raton = QTimer(self, singleShot=True, interval=0)
        self._tras_raton.timeout.connect(self.paso)
        self.servidor.newConnection.connect(self._atender_copia)
        self.qt.aboutToQuit.connect(self.cerrar)
        self.qt.applicationStateChanged.connect(self._al_cambiar_de_programa)
        self._preparada = True

        if not self.icono.hay_bandeja():
            registro.warning("No hay bandeja junto al reloj; el perrito se queda a la vista")
        self.icono.setVisible(True)
        self.segundero.start()
        self.cada_segundo()
        nombre = self.ajustes.nombres.get(self._perro[0])
        self.decir(f"¡Hola, Luis! Soy {nombre} y ya estoy aquí." if nombre
                   else "¡Hola, Luis! Ya estoy aquí.")

    def salir(self) -> None:
        self.cerrar()
        self.qt.quit()

    def cerrar(self) -> None:
        """Lo para todo y guarda lo que falte. También si Windows cierra la sesión."""
        if self._cerrada:
            return
        if self.panel:
            with self._sin_parar():
                self.panel.terminar_de_escribir()
        self._cerrada = True  # desde aquí nada vuelve a mostrarse
        if self.asistente:
            self.asistente.detener()
        self.servidor.close()
        if self._preparada:
            for temporizador in (self.temporizador, self.segundero, self._tras_raton):
                temporizador.stop()
            if self._por_guardar:
                self._guardar()
            self.icono.setVisible(False)
            for ventana in (self.ventana, self.globo, self.panel):
                if ventana:
                    ventana.hide()
        if self._gancho_anterior:
            sys.excepthook = self._gancho_anterior
        if self._senal_anterior:
            signal.signal(signal.SIGINT, self._senal_anterior)
        if self.archivo_registro:
            logging.getLogger("darchenco").removeHandler(self.archivo_registro)
            self.archivo_registro.close()

    # Una sola copia

    def _ser_la_unica(self) -> bool:
        """Se queda con el nombre, o avisa a la copia que ya lo tenga."""
        nombre = nombre_servidor()
        # Dos copias abiertas a la vez pasan por aquí de una en una. Si no se
        # consigue el candado se sigue: es peor quedarse sin perrito.
        candado = QLockFile(str(self._carpeta() / "arranque.lock"))
        candado.tryLock(3000)
        try:
            aviso = QLocalSocket()
            aviso.connectToServer(nombre)
            if aviso.waitForConnected(500):
                aviso.disconnectFromServer()
                return False
            QLocalServer.removeServer(nombre)  # por si quedó de un cierre brusco
            self.servidor.setSocketOptions(QLocalServer.UserAccessOption)
            if not self.servidor.listen(nombre):
                registro.warning("No se podrá saber si se abre otra copia: %s",
                                 self.servidor.errorString())
            return True
        finally:
            candado.unlock()

    def _atender_copia(self) -> None:
        while conexion := self.servidor.nextPendingConnection():
            conexion.deleteLater()
        self.mostrar()

    # Registro y errores

    def _carpeta(self):
        carpeta = carpeta_datos()
        try:
            carpeta.mkdir(parents=True, exist_ok=True)
        except OSError:
            registro.warning("No se puede crear la carpeta de datos", exc_info=True)
        return carpeta

    def _abrir_registro(self) -> None:
        try:
            self.archivo_registro = RotatingFileHandler(
                self._carpeta() / "registro.log", maxBytes=BYTES_REGISTRO, backupCount=1,
                encoding="utf-8", delay=True)
        except OSError:
            registro.warning("No se puede escribir el registro", exc_info=True)
            return
        self.archivo_registro.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        logging.getLogger("darchenco").addHandler(self.archivo_registro)
        logging.getLogger("darchenco").setLevel(logging.INFO)

    def _avisar_de_fallo(self) -> None:
        caja = QMessageBox(QMessageBox.Critical, "Darchenco", "Darchenco no ha podido arrancar.")
        ruta = self.archivo_registro and self.archivo_registro.baseFilename
        if ruta and os.path.exists(ruta):
            caja.setInformativeText(f"Los detalles están en este archivo:\n{ruta}")
        caja.addButton("Cerrar", QMessageBox.AcceptRole)
        caja.exec()

    def apuntar(self, error: BaseException) -> None:
        """Anota el error la primera vez; repetido en el mismo sitio no aporta nada."""
        tramos = traceback.extract_tb(error.__traceback__)
        sitio = (tramos[-1].filename, tramos[-1].lineno) if tramos else None
        if (type(error), sitio) in self._apuntados:
            return
        self._apuntados.add((type(error), sitio))
        registro.error("Error inesperado; el perrito sigue", exc_info=error)

    def _al_fallar(self, tipo, error, traza) -> None:
        """Lo que no recoge nadie más, como un fallo al atender un clic."""
        if issubclass(tipo, Exception):
            self.apuntar(error.with_traceback(traza))
        else:
            self._gancho_anterior(tipo, error, traza)

    @contextmanager
    def _sin_parar(self):
        try:
            yield
        except Exception as error:
            self.apuntar(error)

    def _traducir(self) -> None:
        """Los textos propios de Qt, como el menú de copiar y pegar, en español."""
        self._traductor = QTranslator(self)
        if self._traductor.load(QLocale(QLocale.Spanish), "qtbase", "_",
                                QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
            self.qt.installTranslator(self._traductor)

    # Pasos

    def paso(self) -> None:
        """Avanza y dibuja. Si una parte falla, las demás siguen."""
        ahora = self._reloj()
        dt, self._ultimo_paso = ahora - self._ultimo_paso, ahora
        with self._sin_parar():
            self._area = self._zona()
            self._mirar_ventanas(ahora)
        with self._sin_parar():
            area = _a_rect(self._area)
            self.mascota.avanzar(
                dt, calcular_superficies(self._ventanas, area, self.mascota.lado), area)
        self._dibujar()

    def _dibujar(self) -> None:
        with self._sin_parar():
            self.ventana.actualizar()
            self._acompanar_globo()
        self._ajustar_ritmo()

    def cada_segundo(self) -> None:
        """Lo que hay que vigilar también cuando está escondido."""
        if self._cerrada:
            return
        completa = False  # si Windows no contesta, mejor a la vista
        with self._sin_parar():
            if self.ajustes.esconder_pantalla_completa:
                completa = hay_pantalla_completa(self._propias())
                if completa is None:  # está cambiando de ventana: sigue como estaba
                    completa = self._pantalla_completa
        if self._pantalla_completa and not completa:
            self._fin_completa = self._reloj()
        self._pantalla_completa = completa
        with self._sin_parar():
            if self._poner_perro() and self.panel:
                self.panel.refrescar(self.ajustes, self._perro)
        if self._por_guardar:
            self._guardar()
        self._revisar_visible()
        if self.asistente:
            with self._sin_parar():
                self.revisar_avisos(datetime.now())

    def _zona(self) -> QRect:
        """La pantalla principal sin la barra de tareas."""
        return self.qt.primaryScreen().availableGeometry()

    def _propias(self) -> set[int]:
        return {int(self.ventana.winId()), int(self.globo.winId())}

    def _mirar_ventanas(self, ahora: float) -> None:
        if not self.ajustes.subir_ventanas:
            self._ventanas = []
        elif ahora - self._ultima_mirada >= SEGUNDOS_ENTRE_VENTANAS:
            self._ultima_mirada = ahora
            self._ventanas = listar_ventanas(self._propias())

    def _ajustar_ritmo(self) -> None:
        estado = self.mascota.estado
        if estado in EN_MOVIMIENTO or self._reloj() < self._atento_hasta:
            ritmo = RITMO_MOVIMIENTO
        elif estado == Estado.DORMIR and not self.mascota.mostrando:
            ritmo = RITMO_DORMIDO
        else:
            ritmo = RITMO_REPOSO
        intervalo = round(1000 / ritmo)
        if intervalo != self.temporizador.interval():
            self.temporizador.setInterval(intervalo)

    def eventFilter(self, objeto, evento) -> bool:
        if evento.type() in _RATON:
            self._atento_hasta = self._reloj() + SEGUNDOS_ATENTO
            # Al moverlo ya va deprisa: basta con el paso siguiente.
            if evento.type() != QEvent.MouseMove or (
                    self.temporizador.interval() > 1000 / RITMO_MOVIMIENTO):
                self._tras_raton.start()
        return False

    # Verse o no

    def mostrar(self) -> None:
        """A la vista, aunque se hubiera ocultado o puesto No molestar."""
        self._oculto = self._no_molestar = False
        self.cada_segundo()

    def ocultar(self) -> None:
        if self._se_puede_ocultar():
            self._oculto = True
            self._revisar_visible()

    def poner_no_molestar(self, puesto: bool) -> None:
        if not puesto or self._se_puede_ocultar():
            self._no_molestar = puesto
            self._revisar_visible()

    def _se_puede_ocultar(self) -> bool:
        """Sin icono no habría desde dónde volver a mostrarlo."""
        return self.icono.hay_bandeja()

    def _poner_visible(self, ver: bool) -> None:
        if ver:
            self.mostrar()
        else:
            self.ocultar()

    def _alternar_visible(self) -> None:
        recien_vuelto = (
            self._reloj() - self._fin_completa < SEGUNDOS_TRAS_PANTALLA_COMPLETA)
        self._poner_visible(not self.ventana.isVisible() or recien_vuelto)

    def _revisar_visible(self) -> None:
        ver = not (self._oculto or self._no_molestar or self._pantalla_completa)
        if self._cerrada or ver == self.ventana.isVisible():
            return
        if ver:
            self._ultimo_paso = self._reloj()
            self._ultima_mirada = -SEGUNDOS_ENTRE_VENTANAS
            self.paso()  # se coloca antes de verse
            self.ventana.show()
            self.temporizador.start()
        else:
            self.temporizador.stop()
            self._tras_raton.stop()
            self.globo.hide()
            self.ventana.hide()

    # Globo

    def decir(self, texto: str, segundos: float = 4.0) -> None:
        if self.ajustes.globo and self.ventana.isVisible():
            self._globo_hasta = self._reloj() + segundos
            self._sitio_globo = self.ventana.geometry(), self._area
            self.globo.decir(texto, *self._sitio_globo, segundos)

    def _acompanar_globo(self) -> None:
        """Lleva el globo con el perrito, sin que dure más por ello."""
        sitio = self.ventana.geometry(), self._area
        resta = self._globo_hasta - self._reloj()
        if self.globo.isVisible() and resta > 0 and sitio != self._sitio_globo:
            self._sitio_globo = sitio
            self.globo.decir(self.globo.texto, *sitio, resta)

    # Asistente

    def iniciar_asistente(self) -> None:
        if os.environ.get("DARCHENCO_SIN_VOZ"):
            return
        self.agenda = Agenda(self._carpeta() / "avisos.json")
        self.vigia = equipo.Vigia()
        self._segundos = 0
        self.asistente = Asistente(self.ajustes, self.agenda)
        self.asistente.ciudad_pedida.connect(
            lambda ciudad: self.aplicar(replace(self.ajustes, ciudad=ciudad)))
        self.asistente.estado.connect(self._al_cambiar_asistente)
        self.asistente.dicho.connect(self._al_decir)
        self.asistente.fallo.connect(self._al_fallar_asistente)
        if self.ajustes.microfono:
            self.asistente.iniciar()

    def revisar_avisos(self, ahora: datetime) -> None:
        """Lo que toca ya: recordatorios y, cada minuto, la memoria y el disco."""
        for pendiente in self.agenda.vencidos(ahora):
            self._avisar(aviso(pendiente, ahora), hablar=True)
        self._segundos += 1
        if self.ajustes.avisar_equipo and self._segundos % 60 == 10:
            for texto in self.vigia.revisar(*equipo.medir()):
                self._avisar(texto, hablar=False)  # sin voz, para no interrumpir un juego

    def _avisar(self, texto: str, hablar: bool) -> None:
        self.icono.showMessage("Darchenco", texto, self.icono.icon(), 15000)
        self.decir(texto, 12.0)
        if hablar and not self.asistente.anunciar(texto):
            winsound.MessageBeep(winsound.MB_ICONASTERISK)

    def _al_cambiar_asistente(self, estado: str) -> None:
        if self._cerrada:
            return
        if estado == "listo":
            self.decir("Ya te escucho. Di «Darchenco».")
            return
        gesto, segundos = {"atento": (Estado.ESCUCHAR, 8.0), "pensando": (Estado.PENSAR, 30.0),
                           "hablando": (Estado.HABLAR, 30.0),
                           "reposo": (Estado.QUIETO, 0.1)}[estado]
        self._ensenar(gesto, segundos)
        if estado == "atento":
            self.decir("Dime.")

    def _al_decir(self, texto: str) -> None:
        if not self._cerrada:
            self.decir(texto, max(4.0, len(texto) / 14))

    def _al_fallar_asistente(self, mensaje: str) -> None:
        if not self._cerrada:
            self.decir(f"No puedo escuchar. {mensaje}", 10.0)

    def poner_microfono(self, puesto: bool) -> None:
        self.ajustes = replace(self.ajustes, microfono=puesto)
        self._guardar()
        if self.panel:
            self.panel.refrescar(self.ajustes, self._perro)
        if self.asistente:
            self.asistente.iniciar() if puesto else self.asistente.detener()

    def poner_voz(self, puesta: bool) -> None:
        self.ajustes = replace(self.ajustes, voz=puesta)
        self._guardar()
        if self.panel:
            self.panel.refrescar(self.ajustes, self._perro)
        if self.asistente:
            self.asistente.configurar(self.ajustes)

    def _al_tocar(self) -> None:
        if self.asistente and self.ajustes.microfono:
            self.asistente.atender()

    def poner_inicio(self, puesto: bool) -> None:
        try:
            inicio.poner(puesto)
        except OSError:
            registro.warning("No se ha podido cambiar el inicio con Windows", exc_info=True)
            self.decir("No he podido cambiarlo.")
        if self.panel:
            self.panel.inicio.setChecked(inicio.activado())

    def _hablarle(self) -> None:
        if not self.ajustes.microfono:
            self.decir("Tengo el micrófono apagado.")
        elif self.asistente:
            self.asistente.atender()

    # Menú

    def _refrescar_menu(self) -> None:
        self.icono.microfono.setChecked(self.ajustes.microfono)
        self.icono.voz.setChecked(self.ajustes.voz)
        self.icono.inicio.setChecked(inicio.activado())
        self.icono.refrescar(
            se_ve=self.ventana.isVisible(),
            volvera=self._pantalla_completa and not (self._oculto or self._no_molestar),
            pantalla_completa=self._pantalla_completa,
            ocultable=self._se_puede_ocultar(),
            no_molestar=self._no_molestar,
            duerme=self.mascota.estado == Estado.DORMIR)

    def _abrir_menu(self, punto: QPoint) -> None:
        self.icono.menu.popup(punto)
        self.icono.menu.activateWindow()  # para que se cierre al pulsar en otro sitio

    def _al_cambiar_de_programa(self, estado) -> None:
        if estado != Qt.ApplicationActive:
            self.icono.menu.close()

    def _alternar_sueno(self) -> None:
        if self.mascota.estado == Estado.DORMIR:
            self.mascota.clic()  # dormido, un clic solo lo despierta
        else:
            self.mascota.dormir()
        self._dibujar()

    def _ensenar(self, estado: Estado, segundos: float = 3.0) -> None:
        self.mascota.mostrar(estado, segundos)
        self._dibujar()

    # Ajustes

    def abrir_ajustes(self) -> None:
        if self.panel is None:
            self.panel = Panel(self.ajustes, self._perro)
            self.panel.cambiado.connect(self.aplicar)
            self.panel.carpeta_pedida.connect(self._abrir_carpeta)
            self.panel.inicio_pedido.connect(self.poner_inicio)
            self.panel.aviso.setVisible(self._por_guardar)
        if self.panel.isMinimized():
            self.panel.showNormal()
        else:
            self.panel.show()
        self.panel.raise_()
        self.panel.activateWindow()

    def aplicar(self, ajustes: Ajustes) -> None:
        """Pone en marcha esos ajustes y los guarda."""
        if self._cerrada:
            return
        anteriores = self.ajustes
        self.ajustes = self.mascota.ajustes = ajustes
        if _elegido(ajustes) != _elegido(anteriores):
            self._rechazado = None  # por si ya tiene sus dibujos
            self._poner_perro()
            if self._rechazado and not ajustes.perro_sorpresa:
                ajustes = replace(ajustes, raza=anteriores.raza, color=anteriores.color)
                self.ajustes = self.mascota.ajustes = ajustes
        self._guardar()
        if self.asistente:
            self.asistente.configurar(ajustes)
        if not ajustes.globo:
            self.globo.hide()
        if not ajustes.esconder_pantalla_completa:
            self._pantalla_completa = False
        self._revisar_visible()
        if self.ventana.isVisible():
            self._dibujar()
        if self.panel:
            self.panel.refrescar(ajustes, self._perro)

    def _guardar(self) -> None:
        try:
            if self._sin_apartar:
                apartar()
                self._sin_apartar = False
            guardar(self.ajustes)
            self._por_guardar = False
        except OSError as error:
            self._por_guardar = True  # se reintenta cada segundo
            self.apuntar(error)
        if self.panel:
            self.panel.aviso.setVisible(self._por_guardar)

    def _poner_perro(self) -> bool:
        """El elegido o el que toque hoy. Devuelve si ha cambiado.

        Si le faltan dibujos, sigue a la vista el que había.
        """
        pedido = perro_actual(self.ajustes, self._hoy())
        if pedido not in (self.ventana.perro, self._rechazado):
            if not self.ventana.poner_perro(*pedido):
                self._rechazado = pedido
        raza, color = perro = self.ventana.perro
        if perro == self._perro:
            return False
        self._perro = perro
        self.mascota.raza = raza
        self.icono.poner_cara(raza, color)
        return True

    def _abrir_carpeta(self) -> None:
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._carpeta()))):
            registro.warning("No se ha podido abrir la carpeta de datos")


def _elegido(ajustes: Ajustes) -> tuple[str, str, bool]:
    """Lo que decide qué perro se ve."""
    return ajustes.raza, ajustes.color, ajustes.perro_sorpresa


def _a_rect(r: QRect) -> Rect:
    return Rect(r.x(), r.y(), r.width(), r.height())
