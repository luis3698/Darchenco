import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget

from darchenco import windows
from darchenco.superficies import Rect
from darchenco.windows import a_logico, cubre, es_util, hay_pantalla_completa, listar_ventanas

UTIL = dict(visible=True, minimizada=False, oculta_dwm=False, titulo="Notas",
            clase="Notepad", rect=Rect(100, 100, 800, 600))
MONITOR = Rect(0, 0, 1920, 1080)


def test_ventana_normal_es_util():
    assert es_util(**UTIL)


@pytest.mark.parametrize("cambio", [
    {"visible": False},
    {"minimizada": True},
    {"oculta_dwm": True},
    {"titulo": ""},
    {"clase": "Progman"},
    {"clase": "WorkerW"},
    {"clase": "Shell_TrayWnd"},
    {"rect": Rect(100, 100, 199, 600)},
    {"rect": Rect(100, 100, 800, 99)},
])
def test_ventanas_que_no_sirven(cambio):
    assert not es_util(**UTIL | cambio)


def test_tamano_minimo_justo():
    assert es_util(**UTIL | {"rect": Rect(100, 100, 200, 100)})


@pytest.mark.parametrize("rect", [MONITOR, Rect(-8, -8, 1936, 1096)])
def test_pantalla_completa_cubre(rect):
    assert cubre(rect, MONITOR, "Juego")


@pytest.mark.parametrize("rect", [
    Rect(0, 0, 1920, 1040),  # maximizada: deja ver la barra de tareas
    Rect(1, 0, 1919, 1080),
    Rect(0, 1, 1920, 1079),
    Rect(0, 0, 1919, 1080),
    Rect(1920, 0, 1920, 1080),  # en otro monitor
])
def test_si_queda_algo_a_la_vista_no_cubre(rect):
    assert not cubre(rect, MONITOR, "Juego")


@pytest.mark.parametrize("clase", ["Progman", "WorkerW"])
def test_el_escritorio_no_cubre(clase):
    assert not cubre(MONITOR, MONITOR, clase)


@pytest.mark.parametrize("escala, esperado", [
    (1.0, Rect(300, 150, 600, 450)),
    (1.25, Rect(240, 120, 480, 360)),
    (1.5, Rect(200, 100, 400, 300)),
])
def test_a_pixeles_de_qt(escala, esperado):
    assert a_logico(Rect(300, 150, 600, 450), MONITOR, escala) == esperado


def test_a_pixeles_de_qt_en_el_segundo_monitor():
    # Qt conserva la esquina de cada monitor y solo escala lo que hay dentro.
    monitor = Rect(1920, 0, 2880, 1620)
    assert a_logico(Rect(2220, 150, 600, 450), monitor, 1.5) == Rect(2120, 100, 400, 300)


def test_los_bordes_contiguos_siguen_juntos_al_redondear():
    izquierda = a_logico(Rect(0, 0, 303, 300), MONITOR, 1.5)
    derecha = a_logico(Rect(303, 0, 303, 300), MONITOR, 1.5)
    assert izquierda.derecha == derecha.x


def _abrir(qtbot) -> QWidget:
    """Una ventana propia, sin marco y sin quitar el teclado a nadie."""
    ventana = QWidget()
    ventana.setWindowTitle("prueba de Darchenco")
    ventana.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus)
    ventana.setAttribute(Qt.WA_ShowWithoutActivating)
    ventana.setGeometry(200, 200, 400, 300)
    qtbot.addWidget(ventana)
    ventana.show()
    return ventana


def _buscar(id_ventana: int, excluir: set[int] = frozenset()):
    return next((v for v in listar_ventanas(excluir) if v.id == id_ventana), None)


def test_ventana_real_aparece_y_desaparece(qtbot):
    ventana = _abrir(qtbot)
    id_ventana = int(ventana.winId())
    qtbot.waitUntil(lambda: _buscar(id_ventana) is not None, timeout=2000)

    rect, esperado = _buscar(id_ventana).rect, ventana.geometry()
    assert abs(rect.x - esperado.x()) <= 2
    assert abs(rect.y - esperado.y()) <= 2
    assert abs(rect.ancho - 400) <= 2
    assert abs(rect.alto - 300) <= 2
    assert _buscar(id_ventana, {id_ventana}) is None

    ventana.close()
    qtbot.waitUntil(lambda: _buscar(id_ventana) is None, timeout=2000)


def test_ventana_que_ya_no_existe_se_omite(qtbot):
    ventana = _abrir(qtbot)
    id_ventana = int(ventana.winId())
    ventana.destroy()
    assert windows._leer_ventana(id_ventana) is None


def test_hay_pantalla_completa_responde(qapp):
    assert isinstance(hay_pantalla_completa(set()), bool)
