import ctypes
import logging
import random
from ctypes import wintypes

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

from darchenco.ajustes import Ajustes
from darchenco.estados import Estado
from darchenco.globo import ANCHO_MAXIMO, LETRAS_MAXIMAS, Globo
from darchenco.mascota import Mascota
from darchenco.superficies import Rect, Superficie
from darchenco.ventana import VentanaPerrito, es_caricia

AREA = Rect(0, 0, 1920, 1040)
SUELO = Superficie(0, 0, 1920, 1040)
IZQUIERDO, DERECHO, NINGUNO = Qt.LeftButton, Qt.RightButton, Qt.NoButton


class MascotaEspia(Mascota):
    """Apunta lo que le hace el ratón, además de hacerlo."""

    def __init__(self, ajustes):
        super().__init__(ajustes, AREA, random.Random(1))
        self.llamadas = []

    def clic(self):
        self.llamadas.append("clic")
        super().clic()

    def acariciar(self):
        self.llamadas.append("acariciar")
        super().acariciar()

    def agarrar(self):
        self.llamadas.append("agarrar")
        super().agarrar()

    def mover(self, x, y):
        self.llamadas.append("mover")
        super().mover(x, y)

    def soltar(self):
        self.llamadas.append("soltar")
        super().soltar()


class VentanaDePrueba(VentanaPerrito):
    """Cuenta las veces que se repinta y las que cambia de sitio."""

    def __init__(self, *args):
        self.pintadas = self.movidas = 0
        super().__init__(*args)

    def paintEvent(self, evento):
        self.pintadas += 1
        super().paintEvent(evento)

    def moveEvent(self, evento):
        self.movidas += 1
        super().moveEvent(evento)


class Reloj:
    def __init__(self):
        self.ahora = 100.0

    def __call__(self):
        return self.ahora


@pytest.fixture
def reloj():
    return Reloj()


@pytest.fixture
def mascota():
    return MascotaEspia(Ajustes(tamano=3))


@pytest.fixture
def ventana(qtbot, mascota, reloj):
    v = VentanaDePrueba(mascota, reloj)
    qtbot.addWidget(v)
    v.setWindowOpacity(0)  # ni se ve ni la toca el ratón de quien use el PC
    v.show()
    qtbot.waitExposed(v)
    QApplication.processEvents()
    return v


@pytest.fixture
def globo(qtbot):
    g = Globo()
    qtbot.addWidget(g)
    g.setWindowOpacity(0)
    return g


def raton(ventana, tipo, x, y, boton=NINGUNO, pulsados=NINGUNO):
    """Manda el suceso a la ventana, sin tocar el ratón de verdad."""
    punto = QPointF(x, y)
    local = QPointF(ventana.mapFromGlobal(punto))
    QApplication.sendEvent(
        ventana, QMouseEvent(tipo, local, punto, boton, pulsados, Qt.NoModifier))


def pulsar(ventana, x, y, boton=IZQUIERDO):
    raton(ventana, QEvent.MouseButtonPress, x, y, boton, boton)


def arrastrar(ventana, x, y):
    raton(ventana, QEvent.MouseMove, x, y, pulsados=IZQUIERDO)


def soltar(ventana, x, y, boton=IZQUIERDO):
    raton(ventana, QEvent.MouseButtonRelease, x, y, boton)


def pasar_por_encima(ventana, x, y):
    raton(ventana, QEvent.MouseMove, x, y)


def imagen(widget):
    return widget.grab().toImage()


# Ventana


def test_no_toma_el_foco_y_va_siempre_encima(ventana):
    for bandera in (Qt.WindowDoesNotAcceptFocus, Qt.WindowStaysOnTopHint,
                    Qt.FramelessWindowHint):
        assert ventana.windowFlags() & bandera
    assert ventana.windowType() == Qt.Tool  # sin botón en la barra de tareas
    assert ventana.testAttribute(Qt.WA_TranslucentBackground)
    assert ventana.testAttribute(Qt.WA_ShowWithoutActivating)


def test_las_patas_quedan_en_la_posicion_de_la_mascota(ventana):
    assert ventana.geometry() == QRect(960 - 72, 1040 - 144, 144, 144)


def test_cambiar_el_tamano_no_mueve_las_patas(ventana, mascota):
    mascota.ajustes.tamano = 2
    ventana.actualizar()
    assert ventana.geometry() == QRect(960 - 48, 1040 - 96, 96, 96)


def test_solo_repinta_y_mueve_si_algo_cambia(ventana, mascota, reloj):
    ventana.pintadas = ventana.movidas = 0
    for _ in range(5):
        reloj.ahora += 0.05
        ventana.actualizar()
        QApplication.processEvents()
    assert (ventana.pintadas, ventana.movidas) == (0, 0)
    reloj.ahora += 0.35
    ventana.actualizar()
    QApplication.processEvents()
    assert (ventana.pintadas, ventana.movidas) == (1, 0)
    mascota.x += 0.2  # no llega a otro píxel
    ventana.actualizar()
    assert ventana.movidas == 0
    mascota.x += 5
    ventana.actualizar()
    QApplication.processEvents()
    assert ventana.movidas == 1


def test_avanza_siempre_lo_mismo_aunque_caiga_en_medios_pixeles(ventana, mascota):
    xs = []
    for i in range(6):
        mascota.x = 900.5 + i
        ventana.actualizar()
        xs.append(ventana.x())
    assert [b - a for a, b in zip(xs, xs[1:])] == [1] * 5


def test_mirando_a_la_izquierda_se_voltea(ventana, mascota):
    derecha = imagen(ventana)
    mascota.direccion = -1
    ventana.actualizar()
    izquierda = imagen(ventana)
    assert izquierda != derecha
    assert izquierda == derecha.flipped(Qt.Horizontal)


def test_el_dibujo_se_amplia_sin_suavizar(ventana):
    foto = imagen(ventana)
    for x in range(0, 144, 3):
        for y in range(0, 144, 3):
            bloque = {foto.pixel(x + i, y + j) for i in range(3) for j in range(3)}
            assert len(bloque) == 1


# Animación


def test_cada_estado_empieza_por_su_primer_fotograma(ventana, mascota, reloj):
    reloj.ahora += 0.8
    ventana.actualizar()
    assert ventana.fotograma == 2
    mascota.mostrar(Estado.PENSAR)
    ventana.actualizar()
    assert ventana.fotograma == 0
    reloj.ahora += 0.4
    ventana.actualizar()
    assert ventana.fotograma == 1


def test_lo_que_no_repite_se_queda_en_el_ultimo(ventana, mascota, reloj):
    mascota.mostrar(Estado.MIRAR)
    ventana.actualizar()
    reloj.ahora += 60
    ventana.actualizar()
    assert ventana.fotograma == 3


def test_lo_que_repite_vuelve_a_empezar(ventana, reloj):
    reloj.ahora += 4 * 0.35
    ventana.actualizar()
    assert ventana.fotograma == 0


def andar(mascota, pixeles):
    """Lo que hace la mascota al dar un paso de ese largo."""
    mascota.x += pixeles
    mascota.andado += abs(pixeles)


@pytest.mark.parametrize("tamano, pixeles", [(3, 6), (2, 4)])
def test_al_caminar_el_paso_sigue_a_la_distancia(ventana, mascota, reloj, tamano, pixeles):
    mascota.ajustes.tamano = tamano
    mascota._destino = 1800.0
    ventana.actualizar()
    assert mascota.estado == Estado.CAMINAR
    reloj.ahora += 5  # el tiempo no cuenta
    ventana.actualizar()
    vistos = [ventana.fotograma]
    for _ in range(9):
        andar(mascota, pixeles / 2)
        ventana.actualizar()
        andar(mascota, pixeles / 2)
        ventana.actualizar()
        vistos.append(ventana.fotograma)
    assert vistos == [0, 1, 2, 3, 4, 5, 6, 7, 0, 1]


def test_hacia_la_izquierda_el_paso_tambien_avanza(ventana, mascota):
    mascota._destino = 100.0
    ventana.actualizar()
    andar(mascota, -13)
    ventana.actualizar()
    assert ventana.fotograma == 2


def test_si_lo_lleva_una_ventana_no_da_pasos_de_mas(ventana, mascota):
    mascota._destino = 1800.0
    ventana.actualizar()
    mascota.x += 300
    ventana.actualizar()
    assert ventana.fotograma == 0


# Cambiar de perro


@pytest.fixture
def otro_perro(tmp_path, monkeypatch):
    """Una copia de los dibujos con un segundo color, reconocible."""
    from shutil import copytree

    from darchenco import ventana as modulo

    carpeta = tmp_path / "dibujos"
    copytree(modulo.DIBUJOS, carpeta)
    copytree(carpeta / "shiba/naranja", carpeta / "shiba/prueba")
    (carpeta / "shiba/prueba/quieto.png").write_bytes(
        (carpeta / "shiba/naranja/pensar.png").read_bytes())
    monkeypatch.setattr(modulo, "DIBUJOS", carpeta)
    return carpeta


def test_poner_perro_cambia_al_momento_sin_moverlo(ventana, otro_perro):
    antes, sitio = imagen(ventana), ventana.geometry()
    assert ventana.perro == ("shiba", "naranja")
    assert ventana.poner_perro("shiba", "prueba")
    assert ventana.perro == ("shiba", "prueba")
    assert imagen(ventana) != antes
    assert ventana.geometry() == sitio


@pytest.mark.parametrize("falta", ["carpeta", "archivo", "dañado", "medida"])
def test_si_faltan_dibujos_sigue_el_mismo_perro(ventana, otro_perro, caplog, falta):
    antes = imagen(ventana)
    color = "prueba"
    if falta == "carpeta":
        color = "invisible"
    elif falta == "archivo":
        (otro_perro / "shiba/prueba/dormir.png").unlink()
    elif falta == "dañado":
        (otro_perro / "shiba/prueba/dormir.png").write_bytes(b"nada")
    else:  # una tira con dos fotogramas en vez de cuatro
        (otro_perro / "shiba/prueba/dormir.png").write_bytes(
            (otro_perro / "shiba/naranja/sentado.png").read_bytes())
    with caplog.at_level(logging.WARNING):
        assert not ventana.poner_perro("shiba", color)
    assert ventana.perro == ("shiba", "naranja")
    assert imagen(ventana) == antes
    assert color in caplog.text


@pytest.mark.parametrize("medidas, pixeles", [
    ('{"alcance": 0.5}', 3),
    ('{"alcance": 1.5}', 9),
    ('{"alcance": 2}', 6),  # fuera de lo que usan los dibujos
    ('{"alcance": 1.51}', 6),
    ('{"alcance": 0.49}', 6),
    (None, 6),
    ("{", 6),
    ("[]", 6),
    ("{}", 6),
    ('{"alcance": 0}', 6),
    ('{"alcance": -1}', 6),
    ('{"alcance": NaN}', 6),
    ('{"alcance": Infinity}', 6),
    ('{"alcance": true}', 6),
    ('{"alcance": "largo"}', 6),
])
def test_cada_raza_tiene_su_paso(ventana, mascota, otro_perro, medidas, pixeles):
    archivo = otro_perro / "shiba/medidas.json"
    archivo.unlink(missing_ok=True)
    if medidas is not None:
        archivo.write_text(medidas, "utf-8")
    ventana.poner_perro("shiba", "prueba")
    mascota._destino = 1800.0
    ventana.actualizar()
    vistos = []
    for _ in range(3):
        andar(mascota, pixeles - 1)
        ventana.actualizar()
        vistos.append(ventana.fotograma)
        andar(mascota, 1)
        ventana.actualizar()
        vistos.append(ventana.fotograma)
    assert vistos == [0, 1, 1, 2, 2, 3]


def test_arranca_con_el_de_fabrica_si_el_elegido_no_tiene_dibujos(qtbot, ventana, caplog):
    otra = VentanaPerrito(MascotaEspia(Ajustes(tamano=3, raza="gato", color="verde")))
    qtbot.addWidget(otra)
    assert imagen(otra) == imagen(ventana)
    assert otra.perro == ("shiba", "naranja")
    assert "gato" in caplog.text


def test_los_dibujos_no_dependen_de_la_carpeta_de_trabajo(qtbot, tmp_path, monkeypatch, caplog):
    monkeypatch.chdir(tmp_path)
    qtbot.addWidget(VentanaPerrito(MascotaEspia(Ajustes())))
    assert not caplog.records


# Ratón


def test_clic_simple(ventana, mascota):
    pulsar(ventana, 960, 1000)
    arrastrar(ventana, 966, 1000)  # 6 px todavía es un clic
    soltar(ventana, 966, 1000)
    assert mascota.llamadas == ["clic"]


def test_doble_clic_son_dos_clics(ventana, mascota):
    pulsar(ventana, 960, 1000)
    soltar(ventana, 960, 1000)
    raton(ventana, QEvent.MouseButtonDblClick, 960, 1000, IZQUIERDO, IZQUIERDO)
    soltar(ventana, 960, 1000)
    assert mascota.llamadas == ["clic", "clic"]


def test_arrastrar(ventana, mascota):
    pulsar(ventana, 960, 1000)
    for x in range(965, 1001, 5):
        arrastrar(ventana, x, 1000)
    assert mascota.estado == Estado.COLGADO
    soltar(ventana, 1000, 1000)
    llamadas = mascota.llamadas
    assert llamadas[0] == "agarrar" and llamadas[-1] == "soltar"
    assert set(llamadas[1:-1]) == {"mover"}
    assert mascota.estado == Estado.CAER


def test_al_arrastrar_el_punto_agarrado_sigue_bajo_el_puntero(ventana, mascota):
    antes = ventana.pos()
    pulsar(ventana, 930, 950)
    arrastrar(ventana, 700, 420)
    assert (mascota.x, mascota.y) == (960 - 230, 1040 - 530)
    # Sin esperar al siguiente avance, que en reposo tarda.
    assert ventana.pos() - antes == QPoint(-230, -530)


def quitar_captura(ventana):
    mensaje = wintypes.MSG(message=0x0215)  # WM_CAPTURECHANGED
    ventana.nativeEvent(b"windows_generic_MSG", ctypes.addressof(mensaje))


@pytest.mark.parametrize("perder", [
    lambda v: v.hide(),
    quitar_captura,
    lambda v: pasar_por_encima(v, 905, 905),  # se soltó donde no podíamos verlo
], ids=["ocultar", "captura", "sin_boton"])
def test_si_se_pierde_el_raton_el_perrito_se_suelta(ventana, mascota, perder):
    pulsar(ventana, 960, 1000)
    arrastrar(ventana, 900, 900)
    perder(ventana)
    assert mascota.estado == Estado.CAER
    soltar(ventana, 900, 900)  # si llega tarde, no cuenta
    assert mascota.llamadas.count("soltar") == 1 and "clic" not in mascota.llamadas


def test_soltar_la_captura_no_estropea_un_clic(ventana, mascota):
    pulsar(ventana, 960, 1000)
    quitar_captura(ventana)  # Windows avisa también al soltar el botón
    soltar(ventana, 960, 1000)
    assert mascota.llamadas == ["clic"]


def test_sin_captura_no_empieza_un_arrastre(ventana, mascota):
    pulsar(ventana, 960, 1000)
    quitar_captura(ventana)
    arrastrar(ventana, 900, 900)
    arrastrar(ventana, 960, 1000)
    soltar(ventana, 960, 1000)
    assert mascota.llamadas == []
    pulsar(ventana, 960, 1000)  # al volver a pulsar, todo funciona
    arrastrar(ventana, 900, 900)
    assert mascota.estado == Estado.COLGADO


def test_boton_derecho_pide_el_menu(qtbot, ventana, mascota):
    with qtbot.waitSignal(ventana.menu_pedido) as pedido:
        pulsar(ventana, 950, 990, DERECHO)
        soltar(ventana, 950, 990, DERECHO)
    assert pedido.args == [QPoint(950, 990)]
    assert mascota.llamadas == []


def test_boton_derecho_no_interrumpe_un_arrastre(qtbot, ventana, mascota):
    pulsar(ventana, 960, 1000)
    arrastrar(ventana, 900, 900)
    with qtbot.assertNotEmitted(ventana.menu_pedido):
        raton(ventana, QEvent.MouseButtonPress, 900, 900, DERECHO, IZQUIERDO | DERECHO)
        raton(ventana, QEvent.MouseButtonRelease, 900, 900, DERECHO, IZQUIERDO)
    assert mascota.estado == Estado.COLGADO


# Caricias


def test_es_caricia():
    assert es_caricia([(0, 0), (.2, 30), (.4, 5), (.6, 35), (.8, 8)])
    assert not es_caricia([(0, 0), (.4, 30), (.8, 60)])


@pytest.mark.parametrize("puntos", [
    [],
    [(0, 0)],
    [(0, 0), (.2, 30), (.4, 5), (.6, 35)],  # dos cambios
    [(0, 0), (.2, 9), (.4, 0), (.6, 9), (.8, 0), (1, 9)],  # temblor de la mano
    [(0, 0), (.6, 30), (1.2, 5), (1.8, 35), (2.4, 8)],  # demasiado lento
])
def test_no_es_caricia(puntos):
    assert not es_caricia(puntos)


def test_es_caricia_con_muchos_puntos_seguidos():
    ida, vuelta = range(0, 31, 3), range(30, -1, -3)
    xs = [*ida, *vuelta, *ida, *vuelta]
    assert es_caricia([(i * 0.02, x) for i, x in enumerate(xs)])


def frotar(ventana, reloj, xs, pulsados=NINGUNO):
    for x in xs:
        reloj.ahora += 0.1
        raton(ventana, QEvent.MouseMove, x, 1000, pulsados=pulsados)


def test_un_gesto_cuenta_una_sola_caricia(ventana, mascota, reloj):
    frotar(ventana, reloj, [940, 970, 945, 975, 948, 950])
    assert mascota.llamadas == ["acariciar"]


def test_con_un_boton_pulsado_no_es_caricia(ventana, mascota, reloj):
    frotar(ventana, reloj, [940, 970, 945, 975, 948], pulsados=DERECHO)
    assert mascota.llamadas == []


def test_un_clic_a_medias_corta_la_caricia(ventana, mascota, reloj):
    frotar(ventana, reloj, [940, 970, 945])
    pulsar(ventana, 945, 1000)
    soltar(ventana, 945, 1000)
    frotar(ventana, reloj, [975, 948])
    assert mascota.llamadas == ["clic"]


# Globo

AREA_QT = QRect(0, 0, 1920, 1040)
FRASE = "¡Hola, Luis! Ya estoy aquí."


@pytest.mark.parametrize("x", [0, 888, 1920 - 144])
@pytest.mark.parametrize("y", [0, 500, 1040 - 144])
@pytest.mark.parametrize("texto", [FRASE, "palabra " * 38])
def test_el_globo_queda_dentro_y_no_tapa_al_perrito(globo, x, y, texto):
    ancla = QRect(x, y, 144, 144)
    globo.decir(texto, ancla, AREA_QT)
    assert AREA_QT.contains(globo.geometry())
    assert not globo.geometry().intersects(ancla)
    if y:
        assert globo.geometry().bottom() < ancla.top()


def test_el_globo_respeta_un_area_que_no_empieza_en_cero(globo):
    area = QRect(-1280, 200, 1280, 700)
    globo.decir(FRASE, QRect(-1280, 756, 144, 144), area)
    assert area.contains(globo.geometry())


@pytest.mark.parametrize("texto", ["palabra " * 37 + "fin.", "x" * 300,
                                   "https://ejemplo.es/" + "ruta-larga/" * 26])
def test_un_texto_de_300_letras_no_se_corta(globo, texto):
    globo.decir(texto, QRect(888, 896, 144, 144), AREA_QT)
    assert globo.width() <= ANCHO_MAXIMO
    assert globo.texto == texto
    # Todo el texto cabe en el hueco donde se escribe.
    escrito = globo.documento.size()
    assert escrito.width() <= globo.hueco.width() and escrito.height() <= globo.hueco.height()
    assert globo.rect().contains(globo.hueco)
    assert globo.documento.idealWidth() <= globo.hueco.width()


def test_el_globo_corto_se_ajusta_al_texto(globo):
    globo.decir("Sí.", QRect(888, 896, 144, 144), AREA_QT)
    assert globo.width() < 100


def test_un_globo_minimo_conserva_su_forma(globo):
    globo.decir("i", QRect(888, 896, 144, 144), AREA_QT)
    foto = imagen(globo)
    cuerpo = globo.height() - 12  # sin el pico
    borde = foto.pixelColor(globo.width() // 2, 0)
    for y in (cuerpo - 1, 0):  # bajo las esquinas inferiores hay borde, no pico
        assert foto.pixelColor(10, y) == borde
        assert foto.pixelColor(globo.width() - 11, y) == borde
    assert foto.pixelColor(10, cuerpo + 1).alpha() == 0


@pytest.mark.parametrize("texto", ["", "  \n "])
def test_sin_texto_no_hay_globo(globo, texto):
    ancla = QRect(888, 896, 144, 144)
    globo.decir(FRASE, ancla, AREA_QT)
    globo.decir(texto, ancla, AREA_QT)
    assert not globo.isVisible()


@pytest.mark.parametrize("texto", ["palabra " * 600, "x" * 20000])
def test_un_texto_larguisimo_se_corta_y_cabe_en_el_area(globo, texto):
    globo.decir(texto, QRect(888, 896, 144, 144), AREA_QT)
    assert AREA_QT.contains(globo.geometry())
    assert globo.height() > AREA_QT.height() - 40  # aprovecha el sitio
    assert globo.documento.size().height() <= globo.hueco.height()
    visto = globo.documento.toPlainText()
    assert visto.endswith("…") and texto.startswith(visto[:-1])
    if " " in texto:
        assert visto.endswith("palabra…")


class DocumentoEspia:
    """Apunta lo que se manda medir."""

    def __init__(self, documento):
        self._documento = documento
        self.medidos = []

    def __getattr__(self, nombre):
        return getattr(self._documento, nombre)

    def setPlainText(self, texto):
        self.medidos.append(len(texto))
        self._documento.setPlainText(texto)


@pytest.mark.parametrize("texto", ["x" * 200_000, "hola " * 40_000])
def test_un_texto_enorme_se_recorta_antes_de_medirlo(globo, texto):
    globo.documento = DocumentoEspia(globo.documento)
    globo.decir(texto, QRect(888, 896, 144, 144), AREA_QT)
    assert max(globo.documento.medidos) <= LETRAS_MAXIMAS + 2  # y los puntos suspensivos
    assert globo.documento.toPlainText().endswith("…")


def test_un_texto_recortado_lo_dice_aunque_quepa(globo):
    globo.decir("i" * 5000, QRect(888, 4896, 144, 144), QRect(0, 0, 1920, 5040))
    visto = globo.documento.toPlainText()
    assert visto == "i" * LETRAS_MAXIMAS + "…"


def test_al_seguir_al_perrito_no_se_vuelve_a_medir(globo):
    globo.documento = DocumentoEspia(globo.documento)
    globo.decir(FRASE, QRect(888, 896, 144, 144), AREA_QT)
    medidos = len(globo.documento.medidos)
    x = globo.x()
    globo.decir(FRASE, QRect(788, 896, 144, 144), AREA_QT)
    assert globo.x() == x - 100 and len(globo.documento.medidos) == medidos


def punta_del_pico(globo, fila):
    """La x, en la pantalla, del centro de lo que hay pintado en esa fila."""
    foto = imagen(globo)
    xs = [x for x in range(foto.width()) if foto.pixelColor(x, fila).alpha()]
    assert len(xs) < 12  # solo la punta, no el cuerpo
    return globo.x() + (xs[0] + xs[-1] + 1) / 2


@pytest.mark.parametrize("x", [0, 888, 1920 - 144])
@pytest.mark.parametrize("y", [0, 1040 - 144])
@pytest.mark.parametrize("texto", [FRASE, "palabra " * 38])
def test_el_pico_senala_al_perrito(globo, x, y, texto):
    globo.decir(texto, QRect(x, y, 144, 144), AREA_QT)
    debajo = y == 0
    fila = 0 if debajo else globo.height() - 1
    assert abs(punta_del_pico(globo, fila) - (x + 72)) <= 1


def test_el_texto_nunca_es_html(globo):
    globo.decir("<b>hola</b> &amp;", QRect(888, 896, 144, 144), AREA_QT)
    assert globo.documento.toPlainText() == "<b>hola</b> &amp;"


def test_el_globo_se_esconde_solo_y_otro_texto_reinicia_el_tiempo(qtbot, globo):
    ancla = QRect(888, 896, 144, 144)
    globo.decir("uno", ancla, AREA_QT, 0.3)
    qtbot.wait(200)
    globo.decir("dos", ancla, AREA_QT, 0.3)
    qtbot.wait(200)
    assert globo.isVisible() and globo.texto == "dos"
    qtbot.waitUntil(lambda: not globo.isVisible(), timeout=1000)


def test_el_globo_no_recibe_clics_ni_foco(globo):
    for bandera in (Qt.WindowTransparentForInput, Qt.WindowDoesNotAcceptFocus,
                    Qt.WindowStaysOnTopHint, Qt.FramelessWindowHint):
        assert globo.windowFlags() & bandera
    assert globo.testAttribute(Qt.WA_ShowWithoutActivating)


def test_el_globo_tiene_esquinas_recortadas_y_texto_oscuro_sobre_claro(globo):
    globo.decir(FRASE, QRect(888, 896, 144, 144), AREA_QT)
    foto = imagen(globo)
    assert foto.pixelColor(0, 0).alpha() == 0
    dentro = globo.hueco
    luces = [foto.pixelColor(x, y).lightness()
             for x in range(dentro.left(), dentro.right())
             for y in range(dentro.top(), dentro.bottom())]
    assert max(luces) > 230 and min(luces) < 80


def test_caminar_en_ver_animaciones_mueve_las_patas_sin_andar(ventana, mascota, reloj):
    mascota.mostrar(Estado.CAMINAR)
    ventana.actualizar()
    x = mascota.x
    vistos = set()
    for _ in range(8):
        reloj.ahora += 0.1
        ventana.actualizar()
        vistos.add(ventana.fotograma)
    assert vistos == set(range(8))
    assert mascota.x == x
