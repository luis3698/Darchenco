import logging

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget

from darchenco import windows
from darchenco.superficies import Rect
from darchenco.windows import (a_logico, cubre, es_capa, es_pantalla_completa, es_util,
                               hay_pantalla_completa, listar_ventanas)

UTIL = dict(visible=True, minimizada=False, oculta_dwm=False, titulo="Notas",
            clase="Notepad", rect=Rect(100, 100, 800, 600))
MONITOR = Rect(0, 0, 1920, 1080)
CON_BARRA_DE_TITULO = 0x00C00000  # WS_CAPTION
SOLO_BORDE = 0x00800000  # WS_BORDER: la mitad de WS_CAPTION


def test_ventana_normal_es_util():
    assert es_util(**UTIL)


@pytest.mark.parametrize("cambio", [
    {"visible": False},
    {"minimizada": True},
    {"oculta_dwm": True},
    {"es_capa": True},
    {"titulo": ""},
    {"clase": "Progman"},
    {"clase": "WorkerW"},
    {"clase": "Shell_TrayWnd"},
    {"rect": Rect(100, 100, 199, 600)},
    {"rect": Rect(100, 100, 800, 99)},
])
def test_ventanas_que_no_sirven(cambio):
    assert not es_util(**UTIL | cambio)


@pytest.mark.parametrize("estilo, capa", [
    (0x8080080, True),  # la capa de NVIDIA: invisible y del tamaño de la pantalla
    (0x08000000, True),  # WS_EX_NOACTIVATE
    (0x20, True),  # WS_EX_TRANSPARENT
    (0x80080, False),  # translúcida y de herramientas, pero se puede usar
    (0x100, False),
    (0, False),
])
def test_una_capa_se_reconoce_por_su_estilo(estilo, capa):
    assert es_capa(estilo) is capa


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


COMPLETA = dict(rect=MONITOR, monitor=MONITOR, clase="Juego", maximizada=False,
                estilo=0, es_capa=False)


@pytest.mark.parametrize("cambio", [
    {},
    {"estilo": CON_BARRA_DE_TITULO},  # ocupa todo sin estar maximizada
    {"maximizada": True},  # juego maximizado sin barra de título
    {"maximizada": True, "estilo": SOLO_BORDE},
])
def test_es_pantalla_completa(cambio):
    assert es_pantalla_completa(**COMPLETA | cambio)


@pytest.mark.parametrize("cambio", [
    # Con la barra de tareas oculta, o en un monitor sin ella.
    {"maximizada": True, "estilo": CON_BARRA_DE_TITULO},
    {"es_capa": True},
    {"rect": Rect(0, 0, 1920, 1040)},
    {"clase": "Progman"},
])
def test_no_es_pantalla_completa(cambio):
    assert not es_pantalla_completa(**COMPLETA | cambio)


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


@pytest.fixture
def abrir(qtbot):
    """Abre ventanas propias, sin marco y sin quitar el teclado a nadie."""
    abiertas = []  # qtbot no las retiene: sin esto se destruirían al momento

    def _abrir(mas_opciones=Qt.WindowType(0)) -> QWidget:
        ventana = QWidget()
        ventana.setWindowTitle("prueba de Darchenco")
        ventana.setWindowFlags(Qt.FramelessWindowHint | mas_opciones)
        ventana.setAttribute(Qt.WA_ShowWithoutActivating)
        ventana.setGeometry(200, 200, 400, 300)
        ventana.setWindowOpacity(0)  # ni se ve ni la toca el ratón de quien use el PC
        qtbot.addWidget(ventana)
        ventana.show()
        abiertas.append(ventana)
        return ventana

    return _abrir


def _buscar(id_ventana: int, excluir: set[int] = frozenset()):
    return next((v for v in listar_ventanas(excluir) if v.id == id_ventana), None)


def test_ventana_real_aparece_y_desaparece(abrir, qtbot):
    ventana = abrir()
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


CAPAS = [Qt.WindowTransparentForInput, Qt.WindowDoesNotAcceptFocus | Qt.Tool]


@pytest.mark.parametrize("opcion", CAPAS)
def test_no_cuenta_las_capas(abrir, qtbot, opcion):
    normal = int(abrir().winId())
    capa = int(abrir(opcion).winId())
    qtbot.waitUntil(lambda: _buscar(normal) is not None, timeout=2000)
    assert _buscar(capa) is None


def _sin_respuesta(hwnd):
    return None


def _con_error(hwnd):
    raise OSError("fallo de prueba")


def _estropear_bordes(monkeypatch, id_ventana: int, fallo) -> None:
    leer = windows._bordes
    monkeypatch.setattr(
        windows, "_bordes", lambda h: fallo(h) if h == id_ventana else leer(h))


@pytest.mark.parametrize("fallo", [_sin_respuesta, _con_error])
def test_si_falla_la_lectura_solo_se_omite_esa_ventana(abrir, qtbot, monkeypatch, fallo):
    # La mala se abre la última: queda delante y el recorrido tiene que seguir.
    buena, mala = int(abrir().winId()), int(abrir().winId())
    # waitUntil da por buena una respuesta None: hay que devolverle un booleano.
    qtbot.waitUntil(lambda: None not in (_buscar(buena), _buscar(mala)), timeout=2000)

    _estropear_bordes(monkeypatch, mala, fallo)
    ids = [v.id for v in listar_ventanas(set())]
    assert buena in ids
    assert mala not in ids


def test_un_error_del_programa_se_apunta_una_sola_vez(abrir, qtbot, monkeypatch, caplog):
    id_ventana = int(abrir().winId())
    qtbot.waitUntil(lambda: _buscar(id_ventana) is not None, timeout=2000)
    monkeypatch.setattr(windows, "_fallo_apuntado", False)
    _estropear_bordes(monkeypatch, id_ventana, _con_error)

    with caplog.at_level(logging.WARNING, logger="darchenco.windows"):
        listar_ventanas(set())
        listar_ventanas(set())

    [apunte] = caplog.records
    assert apunte.exc_info[0] is OSError
    assert "prueba de Darchenco" not in caplog.text


@pytest.fixture
def activa_a_pantalla_completa(abrir, qtbot, monkeypatch):
    """Hace creer que una ventana propia es la activa y llena el monitor.

    No se cubre ni se enfoca nada: solo cambian las respuestas de Windows.
    """
    id_ventana = int(abrir().winId())
    monitor, _ = windows._monitor(id_ventana)
    monkeypatch.setattr(windows._user32, "GetForegroundWindow", lambda: id_ventana)
    monkeypatch.setattr(windows, "_bordes", lambda h: monitor)
    return id_ventana


def test_avisa_de_la_pantalla_completa(activa_a_pantalla_completa):
    assert hay_pantalla_completa(set())


def test_la_excluida_no_cuenta_como_pantalla_completa(activa_a_pantalla_completa):
    assert not hay_pantalla_completa({activa_a_pantalla_completa})


def test_maximizada_con_barra_de_titulo_no_es_pantalla_completa(
        activa_a_pantalla_completa, monkeypatch):
    monkeypatch.setattr(windows._user32, "IsZoomed", lambda h: True)
    monkeypatch.setattr(windows._user32, "GetWindowLongW", lambda h, i: CON_BARRA_DE_TITULO)
    assert not hay_pantalla_completa(set())


@pytest.mark.parametrize("opcion", CAPAS)
def test_una_capa_no_es_pantalla_completa(
        abrir, qtbot, activa_a_pantalla_completa, monkeypatch, opcion):
    capa = int(abrir(opcion).winId())
    monkeypatch.setattr(windows._user32, "GetForegroundWindow", lambda: capa)
    assert not hay_pantalla_completa(set())


def test_al_cambiar_de_ventana_con_el_teclado_no_se_sabe(
        activa_a_pantalla_completa, monkeypatch):
    monkeypatch.setattr(windows, "_clase", lambda h: "XamlExplorerHostIslandWindow")
    assert hay_pantalla_completa(set()) is None


def test_el_selector_de_ventanas_no_tapa_a_las_demas():
    assert not es_util(**UTIL | {"clase": "XamlExplorerHostIslandWindow"})


def test_hay_pantalla_completa_responde(qapp):
    assert hay_pantalla_completa(set()) in (True, False, None)


# Orden de las ventanas propias


@pytest.fixture
def cuatro(qtbot):
    """Fondo, perrito, delante y una ajena, siempre encima y sin enseñar ninguna."""
    ventanas = []
    for _ in range(4):
        v = QWidget(None, Qt.Tool | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus)
        v.setAttribute(Qt.WA_ShowWithoutActivating)
        v.setWindowOpacity(0)
        qtbot.addWidget(v)
        v.show()
        ventanas.append(v)
    return ventanas


def de_delante_a_atras(*ventanas):
    """Los índices de esas ventanas en el orden en que las tiene Windows."""
    propias = [int(v.winId()) for v in ventanas]
    orden = []

    def visitar(hwnd, _):
        if hwnd in propias:
            orden.append(propias.index(hwnd))
        return True
    windows._user32.EnumWindows(windows._AL_VISITAR(visitar), 0)
    return orden


def subir(ventana):
    """La pone delante de todas, sin activarla."""
    windows._user32.SetWindowPos(int(ventana.winId()), -1, 0, 0, 0, 0, 0x13)


@pytest.mark.parametrize("revuelto", [(0,), (1,), (2, 1), (0, 1, 2), (2, 1, 0), (1, 0)])
def test_cada_cosa_vuelve_a_su_sitio_respecto_al_perrito(cuatro, revuelto):
    fondo, perrito, delante, _ = cuatro
    for i in revuelto:
        subir(cuatro[i])
    activa = windows._user32.GetForegroundWindow()
    windows.ordenar([int(fondo.winId())], int(perrito.winId()), [int(delante.winId())])
    assert de_delante_a_atras(fondo, perrito, delante) == [2, 1, 0]
    assert windows._user32.GetForegroundWindow() == activa


def test_varias_detras_y_varias_delante_en_su_orden(cuatro):
    ids = [int(v.winId()) for v in cuatro]
    for v in (cuatro[2], cuatro[0], cuatro[3], cuatro[1]):
        subir(v)
    windows.ordenar(ids[:2], ids[2], ids[3:])
    assert de_delante_a_atras(*cuatro) == [3, 2, 1, 0]
    subir(cuatro[0])
    windows.ordenar(ids[:1], ids[1], ids[2:])
    assert de_delante_a_atras(*cuatro) == [3, 2, 1, 0]


def test_si_ya_estan_en_orden_no_mueve_nada_ni_pelea_con_otras(cuatro, monkeypatch):
    fondo, perrito, delante, ajena = cuatro
    subir(ajena)  # otro programa que también va siempre encima
    ids = [int(v.winId()) for v in cuatro]
    windows.ordenar(ids[:1], ids[1], ids[2:3])
    movidas = []
    monkeypatch.setattr(windows, "_poner_tras", lambda *a: movidas.append(a))
    windows.ordenar(ids[:1], ids[1], ids[2:3])
    assert movidas == []
    assert de_delante_a_atras(*cuatro)[0] == 3


def test_ordenar_una_ventana_que_ya_no_existe_no_falla(cuatro):
    windows.ordenar([999_999_998], int(cuatro[1].winId()), [999_999_999])
    windows.ordenar([int(cuatro[0].winId())], 999_999_997, [])
