"""El perrito en pantalla: dibuja a la Mascota y le pasa lo que hace el ratón.

No tiene temporizador: quien la usa llama a actualizar() después de cada
avance de la mascota. Las posiciones van en píxeles de Qt.
"""

import json
import logging
import time
from collections.abc import Callable
from ctypes import wintypes
from math import floor
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, QRect, QSize, Qt, Signal
from PySide6.QtGui import QImage, QPainter, QPixmap
from PySide6.QtWidgets import QWidget

from darchenco.ajustes import Ajustes
from darchenco.estados import Estado
from darchenco.mascota import LADO_DIBUJO, Mascota

DIBUJOS = Path(__file__).parent / "dibujos"
ARRASTRE_MINIMO = 6  # píxeles; hasta aquí es un clic
# El paso está dibujado para que las patas no resbalen a este tamaño y velocidad.
LADO_DEL_PASO, VELOCIDAD_DEL_PASO = 144, 60
ALCANCE_MINIMO, ALCANCE_MAXIMO = 0.5, 1.5  # los que usan los dibujos

CAMBIOS_CARICIA = 3
RECORRIDO_CARICIA = 10  # píxeles en cada sentido
SEGUNDOS_CARICIA = 1.5

_WM_CAPTURECHANGED = 0x0215
_MARGEN = 1e-6  # para que 0,1 + 0,2 cuente como 0,3

_registro = logging.getLogger(__name__)


def es_caricia(puntos: list[tuple[float, float]]) -> bool:
    """Si los últimos puntos (segundo, x) son un vaivén sobre el perrito."""
    if not puntos:
        return False
    desde = puntos[-1][0] - SEGUNDOS_CARICIA
    xs = [x for segundo, x in puntos if segundo >= desde]
    cambios = 0
    sentido = 0  # todavía no se sabe
    menor = mayor = xs[0]  # extremos del tramo actual
    for x in xs:
        menor, mayor = min(menor, x), max(mayor, x)
        if sentido <= 0 and x - menor >= RECORRIDO_CARICIA:
            cambios += sentido != 0
            sentido, mayor = 1, x
        elif sentido >= 0 and mayor - x >= RECORRIDO_CARICIA:
            cambios += sentido != 0
            sentido, menor = -1, x
    return cambios >= CAMBIOS_CARICIA


def _leer_tiras(raza: str, color: str, animaciones: dict) -> dict[Estado, QImage]:
    """Los dibujos de ese perro. Lanza ValueError si alguno falta o no mide lo que debe."""
    tiras = {}
    for estado in Estado:
        ruta = DIBUJOS / raza / color / f"{estado}.png"
        tiras[estado] = QImage(str(ruta))
        medida = QSize(animaciones[estado]["fotogramas"] * LADO_DIBUJO, LADO_DIBUJO)
        if tiras[estado].size() != medida:  # también si no se ha podido leer
            raise ValueError(f"{ruta} falta, está dañado o no mide lo que debe")
    return tiras


def leer_medida(raza: str, nombre: str, vale: Callable[[object], bool], normal):
    """Esa medida de los dibujos de la raza o, si no está o no vale, la normal."""
    ruta = DIBUJOS / raza / "medidas.json"
    try:
        medida = json.loads(ruta.read_text("utf-8"))[nombre]
        if vale(medida):
            return medida
    except FileNotFoundError:
        return normal
    except (OSError, ValueError, KeyError, TypeError):
        pass
    _registro.warning("%s: %s no vale; se usa lo normal", ruta, nombre)
    return normal


def entre(valor, minimo: float, maximo: float) -> bool:
    return type(valor) in (int, float) and minimo <= valor <= maximo


def _leer_alcance(raza: str) -> float:
    """Lo largo que es el paso de esa raza, comparado con el del shiba."""
    return leer_medida(raza, "alcance", lambda a: entre(a, ALCANCE_MINIMO, ALCANCE_MAXIMO), 1.0)


def redondear(valor: float) -> int:
    """Los medios siempre hacia arriba; round() los reparte y el andar sale a tirones."""
    return floor(valor + 0.5)


def esquina(mascota: Mascota) -> QPoint:
    """La de arriba a la izquierda de su dibujo en la pantalla."""
    return QPoint(redondear(mascota.x - mascota.lado / 2), redondear(mascota.y) - mascota.lado)


class VentanaSuelta(QWidget):
    """Un dibujo suelto por la pantalla, encima de todo y sin quitar el foco.

    Se puede llevar con el botón izquierdo. Quien hereda dice qué se mueve:
    _sujeto() da su posición y _al_empezar(), _al_llevar() y _al_dejar() lo mueven.
    """

    def __init__(self):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                         | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMouseTracking(True)
        self._dibujo = QPixmap()  # lo que se ve ahora
        self._pulsado: QPointF | None = None  # dónde se pulsó el botón izquierdo
        self._agarre = QPointF()  # del puntero a lo que se lleva, al pulsar
        self._arrastrando = False
        self._sin_captura = False  # Windows ya no avisará si se suelta fuera

    def _ensenar(self, dibujo: QPixmap, sitio: QRect) -> None:
        """Solo repinta o mueve lo que haya cambiado."""
        if dibujo is not self._dibujo:
            self._dibujo = dibujo
            self.update()
        if sitio != self.geometry():
            self.setGeometry(sitio)

    def paintEvent(self, evento) -> None:
        QPainter(self).drawPixmap(0, 0, self._dibujo)

    # Ratón. Las posiciones son las de la pantalla, porque la ventana se mueve.

    def mousePressEvent(self, evento) -> None:
        if evento.button() == Qt.LeftButton:
            self._sin_captura = False
            self._pulsado = evento.globalPosition()
            self._agarre = self._sujeto() - self._pulsado

    def mouseMoveEvent(self, evento) -> None:
        if evento.buttons() & Qt.LeftButton:
            self._arrastrar(evento.globalPosition())
        else:
            self._olvidar_boton()  # si se soltó fuera, aquí se nota

    def mouseReleaseEvent(self, evento) -> None:
        if evento.button() == Qt.LeftButton:
            self._olvidar_boton()

    def hideEvent(self, evento) -> None:
        self._olvidar_boton()
        super().hideEvent(evento)

    def nativeEvent(self, tipo, mensaje):
        # Otra ventana se ha quedado el ratón y no llegará el aviso de soltar.
        # También ocurre al soltar el botón con normalidad, justo antes del aviso.
        if self._pulsado is not None and (
                wintypes.MSG.from_address(int(mensaje)).message == _WM_CAPTURECHANGED):
            self._sin_captura = True
            self._al_perder_captura()
        return False, 0

    def _al_perder_captura(self) -> None:
        if self._arrastrando:
            self._olvidar_boton()

    def _arrastrar(self, puntero: QPointF) -> None:
        if self._pulsado is None:
            return
        if not self._arrastrando:
            movido = puntero - self._pulsado
            if QPointF.dotProduct(movido, movido) <= ARRASTRE_MINIMO ** 2:
                return
            if self._sin_captura:
                self._pulsado = None  # hasta que se vuelva a pulsar
                return
            self._arrastrando = True
            self._al_empezar()
        sitio = puntero + self._agarre
        self._al_llevar(sitio.x(), sitio.y())
        self.actualizar()

    def _olvidar_boton(self) -> None:
        """El botón ya no está pulsado: si se arrastraba algo, lo suelta."""
        self._pulsado = None
        if self._arrastrando:
            self._arrastrando = False
            self._al_dejar()


class VentanaPerrito(VentanaSuelta):
    menu_pedido = Signal(QPoint)  # dónde abrirlo, en la pantalla
    clic = Signal()  # después de decírselo a la mascota
    caricia = Signal()

    def __init__(self, mascota: Mascota, reloj: Callable[[], float] = time.perf_counter):
        super().__init__()
        self._mascota = mascota
        self._reloj = reloj

        self._animaciones = json.loads((DIBUJOS / "animaciones.json").read_text("utf-8"))
        self._tiras: dict[Estado, QImage] = {}
        self._ampliados: dict[tuple[Estado, int, int], QPixmap] = {}
        self._alcance = 1.0
        self._lado = mascota.lado
        self._estado: Estado | None = None
        self._desde = 0.0  # cuándo empezó el estado
        self._recorrido = 0.0  # lo andado desde entonces
        self._andado_previo = mascota.andado
        self.perro: tuple[str, str] | None = None  # raza y color que se ven
        self.fotograma = 0

        self._roces: list[tuple[float, float]] = []  # el puntero pasando por encima

        if not self.poner_perro(mascota.ajustes.raza, mascota.ajustes.color):
            self.poner_perro(Ajustes.raza, Ajustes.color)

    def poner_perro(self, raza: str, color: str) -> bool:
        """Cambia los dibujos al momento. Si no están, sigue el que había y da falso."""
        try:
            self._tiras = _leer_tiras(raza, color, self._animaciones)
        except ValueError as error:
            _registro.warning("No se puede poner el perro %s %s: %s", raza, color, error)
            return False
        self.perro = raza, color
        self._alcance = _leer_alcance(raza)
        self._ampliados.clear()
        self.actualizar()
        return True

    def actualizar(self) -> None:
        """Pone en pantalla el estado actual de la mascota, si algo ha cambiado."""
        if not self._tiras:
            return
        mascota = self._mascota
        if mascota.lado != self._lado:
            self._lado = mascota.lado
            self._ampliados.clear()
        self.fotograma = self._elegir_fotograma()
        self._ensenar(self._ampliar(mascota.estado, self.fotograma, mascota.direccion),
                      QRect(esquina(mascota), QSize(self._lado, self._lado)))

    def _elegir_fotograma(self) -> int:
        mascota, ahora = self._mascota, self._reloj()
        # Lo que da de paso él; si lo lleva una ventana, las patas no corren.
        avance, self._andado_previo = mascota.andado - self._andado_previo, mascota.andado
        if mascota.estado != self._estado:
            self._estado = mascota.estado
            self._desde = ahora
            self._recorrido = 0.0
        else:
            self._recorrido += avance
        animacion = self._animaciones[self._estado]
        if self._estado == Estado.CAMINAR and not mascota.mostrando:
            # Según lo andado y no según el tiempo, para que las patas no resbalen.
            paso = (VELOCIDAD_DEL_PASO * animacion["ms"] / 1000
                    * self._lado / LADO_DEL_PASO * self._alcance)
            pasados = int(self._recorrido / paso + _MARGEN)
        else:
            pasados = int((ahora - self._desde) * 1000 / animacion["ms"] + _MARGEN)
        if animacion["repite"]:
            return pasados % animacion["fotogramas"]
        return min(pasados, animacion["fotogramas"] - 1)

    def _ampliar(self, estado: Estado, fotograma: int, direccion: int) -> QPixmap:
        """El fotograma a su tamaño en pantalla. Cada uno se amplía una sola vez."""
        clave = estado, fotograma, direccion
        if clave not in self._ampliados:
            original = self._tiras[estado].copy(
                fotograma * LADO_DIBUJO, 0, LADO_DIBUJO, LADO_DIBUJO)
            if direccion < 0:
                original = original.flipped(Qt.Horizontal)
            self._ampliados[clave] = QPixmap.fromImage(original.scaled(
                self._lado, self._lado, Qt.KeepAspectRatio, Qt.FastTransformation))
        return self._ampliados[clave]

    # Ratón

    def mousePressEvent(self, evento) -> None:
        self._roces.clear()
        super().mousePressEvent(evento)

    def mouseMoveEvent(self, evento) -> None:
        super().mouseMoveEvent(evento)
        if evento.buttons() == Qt.NoButton:
            self._rozar(evento.globalPosition().x())

    def mouseReleaseEvent(self, evento) -> None:
        es_clic = self._pulsado is not None and not self._arrastrando
        if evento.button() == Qt.RightButton and not self._arrastrando:
            self.menu_pedido.emit(evento.globalPosition().toPoint())
        super().mouseReleaseEvent(evento)
        if evento.button() == Qt.LeftButton and es_clic:
            self._mascota.clic()
            self.clic.emit()

    def _sujeto(self) -> QPointF:
        return QPointF(self._mascota.x, self._mascota.y)

    def _al_empezar(self) -> None:
        self._mascota.agarrar()

    def _al_llevar(self, x: float, y: float) -> None:
        self._mascota.mover(x, y)

    def _al_dejar(self) -> None:
        self._mascota.soltar()

    def _rozar(self, x: float) -> None:
        ahora = self._reloj()
        self._roces = [r for r in self._roces if r[0] >= ahora - SEGUNDOS_CARICIA]
        self._roces.append((ahora, x))
        if es_caricia(self._roces):
            self._roces.clear()
            self._mascota.acariciar()
            self.caricia.emit()
