"""La ventana de ajustes.

No guarda nada: enseña los ajustes que recibe y avisa con los nuevos en cuanto
se cambia algo.
"""

import json
from dataclasses import replace

from PySide6.QtCore import QEvent, QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QImage, QPainter, QPalette, QPen
from PySide6.QtWidgets import (QComboBox, QAbstractButton, QApplication, QButtonGroup, QCheckBox,
                               QFocusFrame, QFormLayout, QFrame, QGridLayout, QHBoxLayout,
                               QLabel, QLineEdit, QMessageBox, QPushButton, QRadioButton,
                               QScrollArea, QSlider, QSpinBox, QVBoxLayout, QWidget)

import httpx

from darchenco import inicio
from darchenco.habla import en_linea
from darchenco.ajustes import Ajustes
from darchenco.estados import Estado
from darchenco.icono import cara, icono_de
from darchenco.mascota import LADO_DIBUJO
from darchenco.razas import RAZAS, Raza
from darchenco.ventana import DIBUJOS

COLUMNAS = 4
ANCHO = 660
ANCHO_TEXTO = 126  # en cada tarjeta
PIXEL = 3  # lado de cada píxel de los marcos, como el globo


def _partir(texto: str, letra: QFont, ancho: int) -> list[str]:
    """El texto en una línea o, si no cabe, en dos."""
    medidas = QFontMetrics(letra)
    primera, resto = texto, ""
    while medidas.horizontalAdvance(primera) > ancho and " " in primera:
        primera, _, palabra = primera.rpartition(" ")
        resto = f"{palabra} {resto}".strip()
    return [medidas.elidedText(linea, Qt.ElideRight, ancho) for linea in (primera, resto) if linea]


def _con_minuto(minutos: int) -> str:
    return " minuto" if minutos == 1 else " minutos"


class Tarjeta(QAbstractButton):
    """Un perro de la galería: animado y con sus nombres debajo."""

    def __init__(self, raza: Raza):
        super().__init__()
        self.setCheckable(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(140, 168)
        self.setAttribute(Qt.WA_Hover)
        self._raza = raza
        self._tira = QImage()
        self._color = None
        self._titulo = self._detalle = ""
        self._cuadro = 0

    def poner(self, color: str, nombre: str) -> None:
        if color != self._color:
            self._color = color
            self._tira = QImage(str(DIBUJOS / self._raza.id / color / f"{Estado.QUIETO}.png"))
        color_visible = self._raza.colores[color]
        self._titulo = nombre or self._raza.nombre
        self._detalle = f"{self._raza.nombre}, {color_visible}" if nombre else color_visible
        self.setAccessibleName(f"{self._titulo}. {self._detalle}")
        self.setToolTip(f"{self._titulo}\n{self._detalle}")
        self.update()

    def poner_cuadro(self, cuadro: int) -> None:
        self._cuadro = cuadro
        self.update()

    def paintEvent(self, evento) -> None:
        pintor = QPainter(self)
        oscuro = self.palette().color(QPalette.Window).lightness() < 128
        fondo = QColor("#352b27" if oscuro else "#fff8e7")
        texto = QColor("#fff3dc" if oscuro else "#2a1d18")
        suave = QColor("#cdbba9" if oscuro else "#6b554a")
        if self.isChecked():
            borde = QColor("#ffad42" if oscuro else "#c2560c")
        elif self.underMouse() and self.isEnabled():
            borde = suave
        else:
            borde = QColor("#57473f" if oscuro else "#dccbb0")
        if not self.isEnabled():
            pintor.setOpacity(0.5)
        caja = self.rect()
        grosor = PIXEL if self.isChecked() else 1
        self._marco(pintor, caja, borde)
        self._marco(pintor, caja.adjusted(grosor, grosor, -grosor, -grosor), fondo)
        lado = LADO_DIBUJO * 2
        pintor.drawImage(QRect((self.width() - lado) // 2, 6, lado, lado), self._tira,
                         QRect(self._cuadro * LADO_DIBUJO, 0, LADO_DIBUJO, LADO_DIBUJO))
        normal, negrita = self.font(), self.font()
        negrita.setBold(True)
        # Los nombres largos ocupan dos líneas; el conjunto queda centrado.
        lineas = [(negrita, texto, linea) for linea in _partir(self._titulo, negrita, ANCHO_TEXTO)]
        lineas += [(normal, suave, linea) for linea in _partir(self._detalle, normal, ANCHO_TEXTO)]
        alto = pintor.fontMetrics().height()
        y = 106 + (3 * alto - alto * min(len(lineas), 3)) // 2
        for letra, color, linea in lineas[:3]:
            pintor.setFont(letra)
            pintor.setPen(color)
            pintor.drawText(QRect(0, y, self.width(), alto), Qt.AlignCenter, linea)
            y += alto

    @staticmethod
    def _marco(pintor: QPainter, r: QRect, color: QColor) -> None:
        """Un rectángulo con las esquinas mordidas, como el globo."""
        pintor.fillRect(r.adjusted(PIXEL, 0, -PIXEL, 0), color)
        pintor.fillRect(r.adjusted(0, PIXEL, 0, -PIXEL), color)


class MarcoFoco(QFocusFrame):
    """Señala el control que tiene el teclado; el estilo de Windows apenas lo hace."""

    def paintEvent(self, evento) -> None:
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)
        pintor.setPen(QPen(self.palette().color(QPalette.WindowText), 2))
        pintor.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 4, 4)


class Galeria(QWidget):
    """Todos los perros del catálogo. Solo se anima mientras se ve."""

    elegida = Signal(str)

    def __init__(self):
        super().__init__()
        self.setAccessibleName("Elige tu perro")
        rejilla = QGridLayout(self)
        rejilla.setContentsMargins(4, 4, 4, 4)  # sitio para el marco del foco
        rejilla.setSpacing(10)
        rejilla.setColumnStretch(COLUMNAS, 1)
        self._grupo = QButtonGroup(self)
        self.tarjetas: dict[str, Tarjeta] = {}
        for i, raza in enumerate(RAZAS.values()):
            tarjeta = Tarjeta(raza)
            tarjeta.toggled.connect(
                lambda puesta, r=raza.id: self.elegida.emit(r) if puesta else None)
            self._grupo.addButton(tarjeta)
            rejilla.addWidget(tarjeta, i // COLUMNAS, i % COLUMNAS)
            self.tarjetas[raza.id] = tarjeta
        animacion = json.loads((DIBUJOS / "animaciones.json").read_text("utf-8"))[Estado.QUIETO]
        self._fotogramas = animacion["fotogramas"]
        self._cuadro = 0
        self.reloj = QTimer(self, interval=animacion["ms"])
        self.reloj.timeout.connect(self._avanzar)

    def poner(self, raza: str, color: str, nombres: dict[str, str]) -> None:
        for id_raza, tarjeta in self.tarjetas.items():
            suyo = color if id_raza == raza else next(iter(RAZAS[id_raza].colores))
            tarjeta.poner(suyo, nombres.get(id_raza, ""))
        self.tarjetas[raza].setChecked(True)

    def _avanzar(self) -> None:
        self._cuadro = (self._cuadro + 1) % self._fotogramas
        for tarjeta in self.tarjetas.values():
            tarjeta.poner_cuadro(self._cuadro)

    def showEvent(self, evento) -> None:
        self.reloj.start()
        super().showEvent(evento)

    def hideEvent(self, evento) -> None:  # también al minimizar
        self.reloj.stop()
        super().hideEvent(evento)


class Panel(QWidget):
    cambiado = Signal(Ajustes)
    carpeta_pedida = Signal()
    inicio_pedido = Signal(bool)

    def __init__(self, ajustes: Ajustes, perro: tuple[str, str]):
        super().__init__(None, Qt.Window)
        self.setWindowTitle("Ajustes de Darchenco")
        self._ajustes = ajustes
        self._raza: str | None = None  # la que se ve ahora
        self._color: str | None = None
        self._refrescando = False

        self.aviso = QLabel("No se han podido guardar los ajustes. Se volverá a intentar; "
                            "mientras tanto, los cambios valen hasta que cierres Darchenco.")
        self.aviso.setWordWrap(True)
        self.aviso.setContentsMargins(24, 12, 24, 12)
        self.aviso.hide()
        self.contenido = QWidget()
        columna = QVBoxLayout(self.contenido)
        columna.setContentsMargins(24, 20, 24, 24)
        columna.setSpacing(12)
        self._montar_perro(columna)
        self._separar(columna)
        self._montar_perrito(columna)
        self._separar(columna)
        self._montar_asistente(columna)
        self._separar(columna)
        self._montar_sistema(columna)
        columna.addStretch()

        self.zona = QScrollArea()
        self.zona.setFocusPolicy(Qt.NoFocus)
        self.zona.setWidgetResizable(True)
        self.zona.setFrameShape(QFrame.NoFrame)
        self.zona.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.zona.setWidget(self.contenido)
        todo = QVBoxLayout(self)
        todo.setContentsMargins(0, 0, 0, 0)
        todo.setSpacing(0)
        todo.addWidget(self.aviso)
        todo.addWidget(self.zona)
        self.setMinimumSize(ANCHO, 320)
        self._foco = MarcoFoco(self)
        self._foco.hide()
        QApplication.instance().focusChanged.connect(self._marcar_foco)
        self.refrescar(ajustes, perro)
        # El estilo de Windows crece un poco al enseñarse; así no sobra una barra.
        alto = self.contenido.sizeHint().height() + 12
        self.resize(ANCHO, min(alto, round(self.screen().availableGeometry().height() * 0.9)))

    # Montaje

    def _montar_perro(self, columna: QVBoxLayout) -> None:
        columna.addWidget(self._titulo("Tu perro"))
        self.galeria = Galeria()
        self.galeria.elegida.connect(self._elegir_raza)
        columna.addWidget(self.galeria)
        filas = self._formulario(columna)
        self.colores: dict[str, QRadioButton] = {}
        self._fila_colores = QWidget()
        self._fila_colores.setAccessibleName("Color")
        QHBoxLayout(self._fila_colores).setContentsMargins(0, 0, 0, 0)
        filas.addRow("Color", self._fila_colores)
        self.nombre = QLineEdit(maxLength=20, placeholderText="Sin nombre propio")
        self.nombre.setMaximumWidth(240)
        self.nombre.textEdited.connect(self._cambiar_nombre)
        filas.addRow("Nombre", self.nombre)
        self.caracter = self._casilla("Carácter propio", "caracter")
        self._poner_con_nota(columna, self.caracter,
                             "Cada raza pasea, corre y duerme a su manera.")
        self.sorpresa = self._casilla("Perro sorpresa cada día", "perro_sorpresa")
        self._poner_con_nota(
            columna, self.sorpresa,
            "Cada día sale un perro distinto y no hace falta elegirlo." if len(RAZAS) > 1
            else "Por ahora hay un solo perro, así que cada día cambia solo de color.")

    def _montar_perrito(self, columna: QVBoxLayout) -> None:
        columna.addWidget(self._titulo("Perrito"))
        filas = self._formulario(columna)
        self.tamano = self._opciones(filas, "Tamaño", "tamano",
                                     {1: "Pequeño", 2: "Mediano", 3: "Grande"})
        self.velocidad = QSlider(Qt.Horizontal, minimum=20, maximum=200, singleStep=10,
                                 pageStep=30)
        self.velocidad.setMaximumWidth(240)
        self.velocidad.setAccessibleName("Velocidad, de lento a rápido")
        self.velocidad.valueChanged.connect(lambda valor: self._cambiar(velocidad=valor))
        linea = QHBoxLayout(spacing=10)
        linea.addWidget(QLabel("Lento"))
        linea.addWidget(self.velocidad, 1)
        linea.addWidget(QLabel("Rápido"))
        linea.addStretch()
        filas.addRow("Velocidad", linea)
        self.paseo = self._opciones(filas, "Cuánto pasea", "paseo",
                                    {"poco": "Poco", "normal": "Normal", "mucho": "Mucho"})
        # Sin seguimiento: al escribir 120 no debe valer antes 1 y dormirse.
        self.minutos = QSpinBox(minimum=1, maximum=120, keyboardTracking=False)
        self.minutos.setFixedWidth(150)
        self.minutos.valueChanged.connect(self._cambiar_minutos)
        filas.addRow("Se duerme si no le haces caso en", self.minutos)
        for control in (self.velocidad, self.minutos):
            control.setFocusPolicy(Qt.StrongFocus)
            control.installEventFilter(self)
        self.subir_ventanas = self._casilla("Subirse a las ventanas", "subir_ventanas")
        self.globo = self._casilla("Mostrar lo que dice en un globo", "globo")
        self.esconder = self._casilla("Esconderse cuando algo ocupe toda la pantalla",
                                      "esconder_pantalla_completa")
        for casilla in (self.subir_ventanas, self.globo, self.esconder):
            columna.addWidget(casilla, 0, Qt.AlignLeft)

    def _montar_asistente(self, columna: QVBoxLayout) -> None:
        columna.addWidget(self._titulo("Asistente"))
        filas = self._formulario(columna)
        self.ciudad = QLineEdit(maxLength=60, placeholderText="Para el clima")
        self.ciudad.editingFinished.connect(
            lambda: self.ciudad.text().strip() != self._ajustes.ciudad
            and self._cambiar(ciudad=self.ciudad.text().strip()))
        filas.addRow("Tu ciudad", self.ciudad)
        self.modelo = QComboBox()
        self.modelo.textActivated.connect(lambda m: self._cambiar(modelo_local=m))
        filas.addRow("Modelo en tu PC", self.modelo)
        self.en_linea = QComboBox()
        self.en_linea.addItem("Ninguno (todo queda en tu PC)", "")
        for clave, (nombre, _, _) in en_linea.PROVEEDORES.items():
            self.en_linea.addItem(nombre, clave)
        self.en_linea.activated.connect(
            lambda _: self._cambiar(en_linea=self.en_linea.currentData()))
        filas.addRow("Modelo en internet", self.en_linea)
        self.clave = QLineEdit(echoMode=QLineEdit.Password,
                               placeholderText="Pega tu clave y pulsa Intro")
        self.clave.returnPressed.connect(self._guardar_clave)
        filas.addRow("Clave", self.clave)
        self.preciso = self._casilla("Usar siempre el oído preciso (más lento)", "oido_preciso")
        self.avisar = self._casilla("Avisar si la memoria o el disco se llenan", "avisar_equipo")
        columna.addWidget(self.avisar, 0, Qt.AlignLeft)
        self.inicio = QCheckBox("Iniciar con Windows")
        self.inicio.setChecked(inicio.activado())
        self.inicio.clicked.connect(self.inicio_pedido)
        columna.addWidget(self.preciso, 0, Qt.AlignLeft)
        columna.addWidget(self.inicio, 0, Qt.AlignLeft)

    def _guardar_clave(self) -> None:
        proveedor = self.en_linea.currentData()
        if proveedor and self.clave.text().strip():
            en_linea.guardar_clave(proveedor, self.clave.text())
            self.clave.clear()
            self.clave.setPlaceholderText("Clave guardada")

    def _montar_sistema(self, columna: QVBoxLayout) -> None:
        columna.addWidget(self._titulo("Sistema"))
        self.carpeta = QPushButton("Abrir carpeta de datos")
        self.carpeta.clicked.connect(self.carpeta_pedida)
        self.restablecer = QPushButton("Restablecer ajustes")
        self.confirmacion = QMessageBox(self)
        self.confirmacion.setWindowTitle("Restablecer ajustes")
        self.confirmacion.setText("¿Volver a los ajustes de fábrica?")
        self.confirmacion.setInformativeText(
            "También se borran los nombres de tus perros. No se puede deshacer.")
        self.si_restablecer = self.confirmacion.addButton(
            "Restablecer", QMessageBox.AcceptRole)
        self.no_restablecer = self.confirmacion.addButton("Cancelar", QMessageBox.RejectRole)
        self.confirmacion.setDefaultButton(self.no_restablecer)
        self.confirmacion.setEscapeButton(self.no_restablecer)
        self.si_restablecer.clicked.connect(lambda: self.cambiado.emit(Ajustes()))
        self.restablecer.clicked.connect(self.confirmacion.open)
        linea = QHBoxLayout()
        linea.addWidget(self.carpeta)
        linea.addWidget(self.restablecer)
        linea.addStretch()
        columna.addLayout(linea)

    def _titulo(self, texto: str) -> QLabel:
        titulo = QLabel(texto)
        letra = titulo.font()
        letra.setPixelSize(18)
        letra.setBold(True)
        titulo.setFont(letra)
        return titulo

    def _poner_con_nota(self, columna: QVBoxLayout, casilla: QCheckBox, texto: str) -> None:
        nota = QLabel(texto)
        nota.setWordWrap(True)
        nota.setContentsMargins(28, 0, 0, 0)  # bajo el texto de su casilla
        casilla.setAccessibleDescription(texto)
        juntas = QVBoxLayout(spacing=2)
        juntas.addWidget(casilla, 0, Qt.AlignLeft)
        juntas.addWidget(nota)
        columna.addLayout(juntas)

    def _separar(self, columna: QVBoxLayout) -> None:
        raya = QFrame(frameShape=QFrame.HLine, frameShadow=QFrame.Sunken)
        columna.addSpacing(4)
        columna.addWidget(raya)
        columna.addSpacing(4)

    def _formulario(self, columna: QVBoxLayout) -> QFormLayout:
        filas = QFormLayout(horizontalSpacing=16, verticalSpacing=12)
        filas.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        columna.addLayout(filas)
        return filas

    def _casilla(self, texto: str, campo: str) -> QCheckBox:
        casilla = QCheckBox(texto)
        casilla.toggled.connect(lambda puesta: self._cambiar(**{campo: puesta}))
        return casilla

    def _opciones(self, filas: QFormLayout, nombre: str, campo: str,
                  textos: dict) -> dict[object, QRadioButton]:
        """Una fila en la que se elige una sola opción."""
        fila = QWidget()
        fila.setAccessibleName(nombre)
        linea = QHBoxLayout(fila)
        linea.setContentsMargins(0, 0, 0, 0)
        botones = {}
        for valor, texto in textos.items():
            boton = QRadioButton(texto)
            boton.toggled.connect(
                lambda puesto, v=valor: self._cambiar(**{campo: v}) if puesto else None)
            linea.addWidget(boton)
            botones[valor] = boton
        linea.addStretch()
        filas.addRow(nombre, fila)
        return botones

    # Lo que cambia el usuario

    def _cambiar(self, **campos) -> None:
        if not self._refrescando:
            self.cambiado.emit(replace(self._ajustes, **campos))

    def _elegir_raza(self, raza: str) -> None:
        self._cambiar(raza=raza, color=next(iter(RAZAS[raza].colores)))

    def _cambiar_nombre(self, texto: str) -> None:
        nombres = dict(self._ajustes.nombres)
        nombres[self._raza] = _limpiar(texto)
        self._cambiar(nombres={raza: nombre for raza, nombre in nombres.items() if nombre})

    def _cambiar_minutos(self, minutos: int) -> None:
        self.minutos.setSuffix(_con_minuto(minutos))
        self._cambiar(minutos_dormir=minutos)

    # Lo que enseña

    def refrescar(self, ajustes: Ajustes, perro: tuple[str, str]) -> None:
        """Enseña esos ajustes y el perro que se ve ahora."""
        self._ajustes = ajustes
        raza, color = perro
        self._refrescando = True
        try:
            if perro != (self._raza, self._color):
                self.setWindowIcon(icono_de(raza, color))
            self._color = color
            if raza != self._raza:
                self._raza = raza
                self._montar_colores(RAZAS[raza])
            self.colores[color].setChecked(True)
            self.galeria.poner(raza, color, ajustes.nombres)
            self.galeria.setEnabled(not ajustes.perro_sorpresa)
            self._fila_colores.setEnabled(not ajustes.perro_sorpresa)
            nombre = ajustes.nombres.get(raza, "")
            # Mientras se escribe no se toca, o se perdería el espacio final.
            if _limpiar(self.nombre.text()) != nombre:
                self.nombre.setText(nombre)
            self.caracter.setChecked(ajustes.caracter)
            self.sorpresa.setChecked(ajustes.perro_sorpresa)
            self.tamano[ajustes.tamano].setChecked(True)
            self.velocidad.setValue(ajustes.velocidad)
            self.paseo[ajustes.paseo].setChecked(True)
            self.minutos.setSuffix(_con_minuto(ajustes.minutos_dormir))
            self.minutos.setValue(ajustes.minutos_dormir)
            self.subir_ventanas.setChecked(ajustes.subir_ventanas)
            self.globo.setChecked(ajustes.globo)
            self.esconder.setChecked(ajustes.esconder_pantalla_completa)
            if not self.ciudad.hasFocus():
                self.ciudad.setText(ajustes.ciudad)
            self.preciso.setChecked(ajustes.oido_preciso)
            self.avisar.setChecked(ajustes.avisar_equipo)
            self.en_linea.setCurrentIndex(self.en_linea.findData(ajustes.en_linea))
            modelos = _modelos_locales()
            if ajustes.modelo_local not in modelos:
                modelos.append(ajustes.modelo_local)
            self.modelo.clear()
            self.modelo.addItems(modelos)
            self.modelo.setCurrentText(ajustes.modelo_local)
        finally:
            self._refrescando = False

    def _montar_colores(self, raza: Raza) -> None:
        for boton in self.colores.values():
            self._fila_colores.layout().removeWidget(boton)
            boton.hide()
            boton.deleteLater()
        self.colores = {}
        while self._fila_colores.layout().takeAt(0):
            pass
        for color, texto in raza.colores.items():
            boton = QRadioButton(texto)
            boton.setIcon(cara(raza.id, color, 24))
            boton.setIconSize(QSize(24, 24))
            boton.toggled.connect(
                lambda puesto, c=color: self._cambiar(raza=raza.id, color=c) if puesto else None)
            self._fila_colores.layout().addWidget(boton)
            self.colores[color] = boton
        # Con el tabulador, después de la galería y antes del nombre.
        orden = [list(self.galeria.tarjetas.values())[-1], *self.colores.values(), self.nombre]
        for antes, despues in zip(orden, orden[1:]):
            self.setTabOrder(antes, despues)
        self._fila_colores.layout().addStretch()

    def eventFilter(self, control, evento) -> bool:
        # La rueda baja por la ventana; no cambia un ajuste sin querer.
        if evento.type() == QEvent.Wheel:
            evento.ignore()
            return True
        return super().eventFilter(control, evento)

    def _marcar_foco(self, _, control: QWidget | None) -> None:
        """Rodea el control al que se ha llegado con el teclado, y no con el ratón."""
        dentro = control is not None and self.contenido.isAncestorOf(control)
        con_teclado = self.testAttribute(Qt.WA_KeyboardFocusChange)
        self._foco.setWidget(control if dentro and con_teclado else None)
        if dentro and con_teclado:
            self.zona.ensureWidgetVisible(control)

    def terminar_de_escribir(self) -> None:
        """Lo escrito vale aunque no se pulse Intro."""
        self.minutos.interpretText()

    def closeEvent(self, evento) -> None:
        self.terminar_de_escribir()
        super().closeEvent(evento)


def _modelos_locales() -> list[str]:
    try:
        respuesta = httpx.get("http://127.0.0.1:11434/api/tags", timeout=0.5)
        return [m["name"] for m in respuesta.json()["models"]]
    except (httpx.HTTPError, ValueError, KeyError):
        return []


def _limpiar(nombre: str) -> str:
    """El nombre tal como lo admiten los ajustes."""
    return "".join(letra for letra in nombre if letra.isprintable()).strip()
