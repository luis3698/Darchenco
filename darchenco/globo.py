"""El globo de texto que sale encima del perrito."""

import re
from bisect import bisect_left
from math import ceil

from PySide6.QtCore import QRect, QRectF, Qt, QTimer
from PySide6.QtGui import QAbstractTextDocumentLayout, QColor, QPainter, QPalette, QTextDocument
from PySide6.QtWidgets import QWidget

ANCHO_MAXIMO = 280
LETRAS_MAXIMAS = 3000  # más no cabe en la pantalla, y medirlo es muy lento
PIXEL = 3  # lado de cada píxel del dibujo, como el perrito a su tamaño de fábrica
MARGEN = 4 * PIXEL  # del borde al texto
PICO = 4 * PIXEL  # alto del pico que señala al perrito
# Lo que se mete la esquina en cada fila de píxeles, desde el borde.
ESQUINA = (3, 1, 1)
LADO_A_PICO = (len(ESQUINA) + 4) * PIXEL  # lo más cerca que está el pico de un lado
ANCHO_MINIMO = 2 * LADO_A_PICO + 2 * PIXEL
LETRA = 14  # píxeles
FONDO, BORDE, TEXTO = QColor("#fff8e7"), QColor("#3a2a24"), QColor("#2a1d18")


class Globo(QWidget):
    def __init__(self):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                         | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput
                         | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.texto = ""
        self.documento = QTextDocument(self)
        self.documento.setDocumentMargin(0)
        letra = self.font()
        letra.setPixelSize(LETRA)
        self.documento.setDefaultFont(letra)
        self.hueco = QRect()  # donde se escribe el texto
        self._escrito: tuple[str, int] | None = None  # texto y alto ya medidos
        self._pico_x = 0
        self._pico_arriba = False
        self._cierre = QTimer(self, singleShot=True)
        self._cierre.timeout.connect(self.hide)

    def decir(self, texto: str, ancla: QRect, area: QRect, segundos: float = 4.0) -> None:
        """Enseña el texto junto al ancla (el perrito), sin salirse del área.

        Sin texto, esconde el globo.
        """
        self.texto = texto
        if not texto.strip():
            self._cierre.stop()
            self.hide()
            return
        self._escribir(texto, area.height() - 2 * MARGEN - PICO)
        ancho = max(self.hueco.width() + 2 * MARGEN, ANCHO_MINIMO)
        alto = self.hueco.height() + 2 * MARGEN + PICO
        # Encima del perrito; si no cabe, debajo.
        self._pico_arriba = (ancla.top() - alto < area.top()
                             and ancla.top() + ancla.height() + alto <= area.top() + area.height())
        y = ancla.top() + ancla.height() if self._pico_arriba else ancla.top() - alto
        centro = ancla.left() + ancla.width() // 2
        x = _encajar(centro - ancho // 2, area.left(), area.width() - ancho)
        y = _encajar(y, area.top(), area.height() - alto)
        # El pico señala al centro del perrito, sin llegar a las esquinas.
        self._pico_x = _encajar(centro - x, LADO_A_PICO, ancho - 2 * LADO_A_PICO)
        self.hueco.moveTo((ancho - self.hueco.width()) // 2,
                          MARGEN + (PICO if self._pico_arriba else 0))
        self.setGeometry(x, y, ancho, alto)
        self.update()
        self.show()
        self._cierre.start(round(segundos * 1000))

    def _escribir(self, texto: str, alto: int) -> None:
        """Pone el texto y, si no cabe en ese alto, lo corta en una palabra."""
        if (texto, alto) == self._escrito:
            return  # solo ha cambiado de sitio
        self._escrito = texto, alto
        if len(texto) > LETRAS_MAXIMAS:
            texto = texto[:LETRAS_MAXIMAS].rstrip() + "…"
        self._medir(texto)
        if self.hueco.height() <= alto:
            return

        def no_cabe(corte: int) -> bool:
            self._medir(texto[:corte].rstrip() + "…")
            return self.hueco.height() > alto

        finales = [palabra.end() for palabra in re.finditer(r"\S+", texto)]
        # Si no cabe ni la primera palabra, se corta por letras.
        cortes = range(len(texto)) if no_cabe(finales[0]) else finales
        ultimo = bisect_left(cortes, True, key=no_cabe) - 1
        self._medir(texto[:cortes[max(ultimo, 0)]].rstrip() + "…")

    def _medir(self, texto: str) -> None:
        self.documento.setPlainText(texto)
        # Sin límite para saber cuánto ocupa; las palabras largas se parten.
        self.documento.setTextWidth(-1)
        ancho = min(ceil(self.documento.idealWidth()), ANCHO_MAXIMO - 2 * MARGEN)
        self.documento.setTextWidth(ancho)
        self.hueco = QRect(0, 0, ancho, ceil(self.documento.size().height()))

    def paintEvent(self, evento) -> None:
        pintor = QPainter(self)
        cuerpo = QRect(0, PICO if self._pico_arriba else 0, self.width(), self.height() - PICO)
        self._pintar_forma(pintor, cuerpo, BORDE, 0)
        self._pintar_forma(pintor, cuerpo, FONDO, PIXEL)
        self._pintar_texto(pintor)

    def _pintar_forma(self, pintor: QPainter, cuerpo: QRect, color: QColor, dentro: int) -> None:
        """Cuerpo y pico. Con `dentro`, encogidos para dejar ver el borde."""
        c = cuerpo.adjusted(dentro, dentro, -dentro, -dentro)
        for fila, entrante in enumerate(ESQUINA):
            alto, quita = fila * PIXEL, entrante * PIXEL
            pintor.fillRect(c.adjusted(quita, alto, -quita, -alto), color)
        alto = len(ESQUINA) * PIXEL
        pintor.fillRect(c.adjusted(0, alto, 0, -alto), color)
        for fila in range(PICO // PIXEL):
            medio = (PICO // PIXEL - fila) * PIXEL - dentro
            if medio <= 0:
                break
            y = (cuerpo.top() - (fila + 1) * PIXEL + dentro if self._pico_arriba
                 else cuerpo.top() + cuerpo.height() + fila * PIXEL - dentro)
            pintor.fillRect(self._pico_x - medio, y, 2 * medio, PIXEL, color)

    def _pintar_texto(self, pintor: QPainter) -> None:
        # El color va aquí para no heredar el del tema oscuro de Windows.
        contexto = QAbstractTextDocumentLayout.PaintContext()
        paleta = QPalette()
        paleta.setColor(QPalette.Text, TEXTO)
        contexto.palette = paleta
        contexto.clip = QRectF(0, 0, self.hueco.width(), self.hueco.height())
        pintor.translate(self.hueco.topLeft())
        self.documento.documentLayout().draw(pintor, contexto)


def _encajar(valor: int, minimo: int, holgura: int) -> int:
    """El valor más cercano entre mínimo y mínimo + holgura."""
    return max(minimo, min(valor, minimo + holgura))
