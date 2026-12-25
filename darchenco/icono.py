"""El icono junto al reloj y su menú."""

from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtGui import QAction, QIcon, QImage, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from darchenco.estados import Estado
from darchenco.mascota import LADO_DIBUJO
from darchenco.ventana import DIBUJOS

LADO_CARA = 26  # píxeles del dibujo que ocupa la cabeza con las orejas
TAMANOS = (16, 20, 24, 32, 48, 64)  # los que pide Windows según la escala
ANIMACIONES = {
    Estado.QUIETO: "Quieto",
    Estado.PARPADEO: "Parpadear",
    Estado.MIRAR: "Mirar alrededor",
    Estado.CAMINAR: "Caminar",
    Estado.SALTAR: "Saltar",
    Estado.CAER: "Caer",
    Estado.ESCUCHAR: "Escuchar",
    Estado.PENSAR: "Pensar",
    Estado.HABLAR: "Hablar",
    Estado.FELIZ: "Feliz",
    Estado.CONFUNDIDO: "Confundido",
    Estado.DORMIR: "Durmiendo",
    Estado.GAFITAS: "Con gafitas",
    Estado.COLGADO: "Colgado",
    Estado.SENTADO: "Sentado",
}


def cara(raza: str, color: str, lado: int) -> QPixmap:
    """La cara de ese perro, recortada de su dibujo. Vacía si no está."""
    dibujo = QImage(str(DIBUJOS / raza / color / "quieto.png"))
    if dibujo.isNull():
        return QPixmap()
    # Mira a la derecha: la cabeza es la esquina superior derecha de lo pintado.
    opacos = [(x, y) for y in range(LADO_DIBUJO) for x in range(LADO_DIBUJO)
              if dibujo.pixelColor(x, y).alpha()]
    izquierda = max(x for x, _ in opacos) + 1 - LADO_CARA
    arriba = min(y for x, y in opacos if x >= izquierda)  # sin contar la cola
    recorte = dibujo.copy(QRect(izquierda, arriba, LADO_CARA, LADO_CARA))
    # Primero se amplía sin suavizar, para que al ajustar no quede borroso.
    grande = recorte.scaled(recorte.size() * 8)
    return QPixmap.fromImage(
        grande.scaled(lado, lado, Qt.IgnoreAspectRatio, Qt.SmoothTransformation))


def icono_de(raza: str, color: str) -> QIcon:
    icono = QIcon()
    for lado in TAMANOS:
        icono.addPixmap(cara(raza, color, lado))
    return icono


class Icono(QSystemTrayIcon):
    """No decide nada: avisa de lo que se pide y enseña lo que se le dice."""

    cambio_visible_pedido = Signal()  # mostrar u ocultar
    no_molestar_pedido = Signal(bool)
    cambio_sueno_pedido = Signal()  # dormir o despertar
    animacion_pedida = Signal(Estado)
    ajustes_pedidos = Signal()
    salida_pedida = Signal()

    def __init__(self):
        super().__init__()
        self.setToolTip("Darchenco")
        self.menu = QMenu()
        self.ver = self._accion("Ocultar a Darchenco", self.cambio_visible_pedido)
        self.no_molestar = self.menu.addAction("No molestar")
        self.no_molestar.setCheckable(True)
        self.no_molestar.triggered.connect(self.no_molestar_pedido)
        self.menu.addSeparator()
        self.dormir = self._accion("Dormir", self.cambio_sueno_pedido)
        self.animaciones = self.menu.addMenu("Ver animaciones")
        for estado in Estado:
            self.animaciones.addAction(
                ANIMACIONES[estado], lambda e=estado: self.animacion_pedida.emit(e))
        self.menu.addSeparator()
        for nombre in ("Micrófono", "Voz", "Permisos"):
            self.menu.addAction(f"{nombre} (próximamente)").setEnabled(False)
        self.menu.addSeparator()
        self.ajustes = self._accion("Ajustes", self.ajustes_pedidos)
        self.salir = self._accion("Salir", self.salida_pedida)
        self.setContextMenu(self.menu)
        self.activated.connect(self._al_pulsar)

    def _accion(self, texto: str, pedido: Signal) -> QAction:
        accion = self.menu.addAction(texto)
        accion.triggered.connect(pedido)
        return accion

    def poner_cara(self, raza: str, color: str) -> None:
        self.setIcon(icono_de(raza, color))

    def hay_bandeja(self) -> bool:
        return self.isSystemTrayAvailable()

    def refrescar(self, se_ve: bool, ocultable: bool, no_molestar: bool, duerme: bool) -> None:
        """Ajusta los textos a lo que pasa ahora. Lo que no serviría queda apagado."""
        self.ver.setText("Ocultar a Darchenco" if se_ve else "Mostrar a Darchenco")
        self.ver.setEnabled(ocultable)
        self.no_molestar.setChecked(no_molestar)
        self.no_molestar.setEnabled(ocultable)
        self.dormir.setText("Despertar" if duerme else "Dormir")
        self.dormir.setEnabled(se_ve)
        self.animaciones.setEnabled(se_ve)

    def _al_pulsar(self, motivo) -> None:
        if motivo == QSystemTrayIcon.DoubleClick:
            self.cambio_visible_pedido.emit()
