"""Un objeto del perrito en pantalla. La pelota se puede coger y lanzar.

Igual que la del perrito, no tiene temporizador: quien la usa llama a actualizar().
"""

import time
from collections.abc import Callable
from ctypes import wintypes

from PySide6.QtCore import QPoint, QPointF, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QImage, QPixmap

from darchenco.mascota import LADO_DIBUJO, Mascota
from darchenco.objetos import MEDIDAS, Objeto, Pelota
from darchenco.ventana import (DIBUJOS, VentanaSuelta, entre, esquina, leer_medida, redondear)

SEGUNDOS_DE_VUELO = 0.1  # lo último del gesto, que es lo que da la velocidad
GESTO_MINIMO = 0.01
# Windows quita la captura del ratón justo antes de avisar de que se ha soltado el
# botón. Solo si el aviso no llega en este tiempo es que se ha perdido de verdad.
ESPERA_SOLTAR = 50  # ms
BOCA = (42, 25)  # la del shiba, por si falta la de una raza
# El centro, en el dibujo del perrito, de lo que va siempre junto a él: el cuenco,
# bajo el hocico; la tierra, saliendo de las patas.
X_JUNTO = {"cuenco_comida": 44, "cuenco_agua": 44, "tierra": 48}
FOTOGRAMAS = {"tierra": 4}  # los demás tienen uno

_WM_NCHITTEST = 0x0084
_HTTRANSPARENT = -1


def leer_boca(raza: str) -> tuple[float, float]:
    """El centro de lo que lleva esa raza en la boca, en su dibujo y mirando a la derecha."""
    x, y = leer_medida(
        raza, "boca",
        lambda b: isinstance(b, list) and len(b) == 2 and all(
            entre(v, 0, LADO_DIBUJO) for v in b),
        BOCA)
    return x, y


class VentanaObjeto(VentanaSuelta):
    lanzada = Signal(float, float)  # en píxeles por segundo

    def __init__(self, objeto: Objeto, mascota: Mascota,
                 reloj: Callable[[], float] = time.perf_counter,
                 fotograma: Callable[[], int] = lambda: 0):
        """fotograma() dice cuál toca, si tiene varios.

        Lanza ValueError si falta su dibujo o no mide lo que debe.
        """
        super().__init__()
        self.nombre = objeto.nombre
        self._objeto = objeto
        self._mascota = mascota
        self._reloj = reloj
        ruta = DIBUJOS / "objetos" / f"{objeto.nombre}.png"
        self._original = QImage(str(ruta))
        self._medidas = QSize(*MEDIDAS[objeto.nombre])
        self._fotogramas = FOTOGRAMAS.get(objeto.nombre, 1)
        if self._original.size() != QSize(
                self._medidas.width() * self._fotogramas, self._medidas.height()):
            raise ValueError(f"{ruta} falta, está dañado o no mide lo que debe")
        self._es_pelota = isinstance(objeto, Pelota)
        self.setWindowFlag(Qt.WindowTransparentForInput, not self._es_pelota)
        self._que_fotograma = fotograma
        self.fotograma = 0
        self._ampliados: dict[tuple[int, int, bool], QPixmap] = {}
        self._raza: str | None = None  # la dueña de esa boca
        self._boca = BOCA
        self._gesto: list[tuple[float, QPointF]] = []  # por dónde va el puntero
        self._sin_aviso = QTimer(self, singleShot=True, interval=ESPERA_SOLTAR)
        self._sin_aviso.timeout.connect(self._olvidar_boton)
        self.actualizar()

    def actualizar(self) -> None:
        """La pone donde esté el objeto, si algo ha cambiado."""
        self.fotograma = self._que_fotograma() % self._fotogramas
        self._ensenar(self._ampliar(), QRect(self._sitio(), QSize(*self._objeto.medidas)))

    def _ampliar(self) -> QPixmap:
        """Lo que toca enseñar, a su tamaño. Cada dibujo se amplía una sola vez."""
        volteado = self._fotogramas > 1 and self._mascota.direccion < 0
        clave = self._objeto.tamano, self.fotograma, volteado
        if clave not in self._ampliados:
            ancho, alto = self._medidas.toTuple()
            dibujo = self._original.copy(self.fotograma * ancho, 0, ancho, alto)
            if volteado:
                dibujo = dibujo.flipped(Qt.Horizontal)
            self._ampliados[clave] = QPixmap.fromImage(dibujo.scaled(
                QSize(*self._objeto.medidas), Qt.IgnoreAspectRatio, Qt.FastTransformation))
        return self._ampliados[clave]

    def _sitio(self) -> QPoint:
        objeto = self._objeto
        ancho, alto = objeto.medidas
        if objeto.en_boca:
            centro = self._en_el_perrito(*self._mirar_boca())
            return QPoint(redondear(centro.x() - ancho / 2), redondear(centro.y() - alto / 2))
        x = objeto.x
        if objeto.nombre in X_JUNTO:
            x = self._en_el_perrito(X_JUNTO[objeto.nombre], 0).x()
        return QPoint(redondear(x - ancho / 2), redondear(objeto.y) - alto)

    def _mirar_boca(self) -> tuple[float, float]:
        if self._mascota.raza != self._raza:
            self._raza = self._mascota.raza
            self._boca = leer_boca(self._raza)
        return self._boca

    def _en_el_perrito(self, x: float, y: float) -> QPointF:
        """Un punto de su dibujo, llevado a la pantalla."""
        if self._mascota.direccion < 0:
            x = LADO_DIBUJO - x
        return QPointF(esquina(self._mascota)) + QPointF(x, y) * self._mascota.ajustes.tamano

    # Ratón. Solo le llega a la pelota.

    def nativeEvent(self, tipo, mensaje):
        # Mientras la lleva en la boca, los clics son para el perrito.
        if self._objeto.en_boca and (
                wintypes.MSG.from_address(int(mensaje)).message == _WM_NCHITTEST):
            return True, _HTTRANSPARENT
        return super().nativeEvent(tipo, mensaje)

    def mousePressEvent(self, evento) -> None:
        if not self._es_pelota or self._objeto.en_boca:
            return
        super().mousePressEvent(evento)
        if evento.button() == Qt.LeftButton:
            self._sin_aviso.stop()
            self._objeto.agarrar()
            self._gesto = [(self._reloj(), self._pulsado)]

    def mouseReleaseEvent(self, evento) -> None:
        # Un clic sin moverla no la lanza, ni soltarla cuando ya no la tenía.
        lanza = (evento.button() == Qt.LeftButton and self._arrastrando
                 and self._objeto.agarrada)
        velocidad = self._medir_velocidad(evento.globalPosition()) if lanza else None
        super().mouseReleaseEvent(evento)
        if velocidad:
            self.lanzada.emit(*velocidad)

    def _arrastrar(self, puntero: QPointF) -> None:
        if self._objeto.agarrada:  # el juego se la puede haber quitado
            self._gesto.append((self._reloj(), puntero))
            super()._arrastrar(puntero)

    def _medir_velocidad(self, puntero: QPointF) -> tuple[float, float]:
        ahora = self._reloj()
        desde = ahora - SEGUNDOS_DE_VUELO
        # Si estaba quieto al empezar ese rato, lo último que se sabe es de antes.
        segundo, inicio = next((p for p in reversed(self._gesto) if p[0] <= desde),
                               self._gesto[0])
        duracion = max(ahora - max(segundo, desde), GESTO_MINIMO)
        return (puntero.x() - inicio.x()) / duracion, (puntero.y() - inicio.y()) / duracion

    def _sujeto(self) -> QPointF:
        return QPointF(self._objeto.x, self._objeto.y)

    def _al_empezar(self) -> None:
        pass  # ya la tiene desde que se pulsó

    def _al_llevar(self, x: float, y: float) -> None:
        self._objeto.x, self._objeto.y = x, y

    def _al_dejar(self) -> None:
        pass

    def _al_perder_captura(self) -> None:
        self._sin_aviso.start()

    def _olvidar_boton(self) -> None:
        self._sin_aviso.stop()
        if self._es_pelota and self._pulsado is not None:
            self._objeto.agarrada = False
        super()._olvidar_boton()
