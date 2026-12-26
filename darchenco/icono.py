"""El icono junto al reloj y su menú."""

from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtGui import QAction, QIcon, QImage, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from darchenco.estados import Estado
from darchenco.juegos import Actividad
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
    Estado.ATRAPAR: "Atrapar",
    Estado.COMER: "Comer",
    Estado.BEBER: "Beber",
    Estado.RASCARSE: "Rascarse",
    Estado.BOSTEZAR: "Bostezar",
    Estado.PATA: "Dar la pata",
    Estado.RODAR: "Rodar",
    Estado.MUERTO: "Hacerse el muerto",
    Estado.ESCARBAR: "Escarbar",
    Estado.OLFATEAR: "Olfatear",
}


def _recortar(raza: str, color: str) -> QImage:
    """La cara de ese perro, recortada de su dibujo. Vacía si no está."""
    dibujo = QImage(str(DIBUJOS / raza / color / "quieto.png"))
    if dibujo.isNull():
        return dibujo
    # Mira a la derecha: la cabeza es la esquina superior derecha de lo pintado.
    opacos = [(x, y) for y in range(LADO_DIBUJO) for x in range(LADO_DIBUJO)
              if dibujo.pixelColor(x, y).alpha()]
    izquierda = max(x for x, _ in opacos) + 1 - LADO_CARA
    arriba = min(y for x, y in opacos if x >= izquierda)  # sin contar la cola
    recorte = dibujo.copy(QRect(izquierda, arriba, LADO_CARA, LADO_CARA))
    # Se amplía sin suavizar, para que al ajustar el tamaño no quede borroso.
    return recorte.scaled(recorte.size() * 8)


def _ajustar(grande: QImage, lado: int) -> QPixmap:
    return QPixmap.fromImage(
        grande.scaled(lado, lado, Qt.IgnoreAspectRatio, Qt.SmoothTransformation))


def cara(raza: str, color: str, lado: int) -> QPixmap:
    return _ajustar(_recortar(raza, color), lado)


def icono_de(raza: str, color: str) -> QIcon:
    icono, grande = QIcon(), _recortar(raza, color)
    for lado in TAMANOS:
        icono.addPixmap(_ajustar(grande, lado))
    return icono


class Icono(QSystemTrayIcon):
    """No decide nada: avisa de lo que se pide y enseña lo que se le dice."""

    visible_pedido = Signal(bool)  # mostrar u ocultar, según lo que ponga el menú
    doble_clic = Signal()
    no_molestar_pedido = Signal(bool)
    cambio_sueno_pedido = Signal()  # dormir o despertar
    animacion_pedida = Signal(Estado)
    actividad_pedida = Signal(Actividad)
    ajustes_pedidos = Signal()
    salida_pedida = Signal()

    def __init__(self):
        super().__init__()
        self.setToolTip("Darchenco")
        self._se_ve = True  # lo último que se le dijo
        self.menu = QMenu()
        self.ver = self.menu.addAction("Ocultar a Darchenco")
        self.ver.triggered.connect(lambda: self.visible_pedido.emit(not self._se_ve))
        self.no_molestar = self.menu.addAction("No molestar")
        self.no_molestar.setCheckable(True)
        self.no_molestar.triggered.connect(self.no_molestar_pedido)
        self.menu.addSeparator()
        self.jugar = self.menu.addMenu("Jugar")
        self._ofrecer(self.jugar, "Lanzar la pelota", Actividad.PELOTA)
        self._ofrecer(self.jugar, "Perseguir el cursor", Actividad.CURSOR)
        self.hueso = self._ofrecer(self.jugar, "Esconder un hueso", Actividad.HUESO)
        self.trucos = self.menu.addMenu("Trucos")
        self._ofrecer(self.trucos, "Dar la pata", Actividad.PATA)
        self._ofrecer(self.trucos, "Rodar", Actividad.RODAR)
        self._ofrecer(self.trucos, "Hacerse el muerto", Actividad.MUERTO)
        self.comer = self._ofrecer(self.menu, "Dar de comer", Actividad.COMER)
        self.beber = self._ofrecer(self.menu, "Dar agua", Actividad.BEBER)
        self.menu.addSeparator()
        self.cama = self._ofrecer(self.menu, "A la cama", Actividad.CAMA)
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

    def _ofrecer(self, menu: QMenu, texto: str, actividad: Actividad) -> QAction:
        return menu.addAction(texto, lambda: self.actividad_pedida.emit(actividad))

    def poner_cara(self, raza: str, color: str) -> None:
        self.setIcon(icono_de(raza, color))

    def hay_bandeja(self) -> bool:
        return self.isSystemTrayAvailable()

    def refrescar(self, se_ve: bool, volvera: bool, pantalla_completa: bool, ocultable: bool,
                  no_molestar: bool, duerme: bool, cama: bool, hueso_enterrado: bool) -> None:
        """Ajusta los textos a lo que pasa ahora. Lo que no serviría queda apagado.

        `volvera` es si solo lo esconde la pantalla completa, y no quien lo usa.
        """
        self._se_ve = se_ve
        if se_ve:
            texto = "Ocultar a Darchenco"
        elif volvera:
            texto = "Volverá al salir de la pantalla completa"
        elif pantalla_completa:
            texto = "Mostrar al salir de la pantalla completa"
        else:
            texto = "Mostrar a Darchenco"
        self.ver.setText(texto)
        self.ver.setEnabled(ocultable and not volvera)
        self.no_molestar.setChecked(no_molestar)
        self.no_molestar.setEnabled(ocultable)
        self.dormir.setText("Despertar" if duerme else "Dormir")
        self.cama.setVisible(cama)
        # El mismo juego hace las dos cosas, según haya hueso o no.
        self.hueso.setText("Buscar el hueso" if hueso_enterrado else "Esconder un hueso")
        for opcion in (self.jugar, self.trucos, self.comer, self.beber, self.cama, self.dormir,
                       self.animaciones):
            opcion.setEnabled(se_ve)

    def _al_pulsar(self, motivo) -> None:
        if motivo == QSystemTrayIcon.DoubleClick:
            self.doble_clic.emit()
