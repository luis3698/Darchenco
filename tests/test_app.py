import inspect
import logging
import os
import subprocess
import sys
import time
from dataclasses import replace
from datetime import date
from uuid import uuid4

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, Qt, QTimer
from PySide6.QtGui import QImage, QMouseEvent, QWheelEvent
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

from darchenco import ajustes as modulo_ajustes
from darchenco import app, compania, icono, panel, razas
from darchenco.ajustes import Ajustes, cargar, guardar
from darchenco.estados import Estado
from darchenco.globo import Globo
from darchenco.juegos import Actividad
from darchenco.razas import Raza
from darchenco.superficies import Rect, Ventana
from darchenco.ventana import VentanaPerrito
from darchenco.ventana_objeto import VentanaObjeto, leer_boca

NAVIDAD, SAN_ESTEBAN = date(2026, 12, 25), date(2026, 12, 26)
DOS_PERROS = {
    raza.id: raza for raza in (
        Raza("shiba", "Shiba", {"naranja": "Naranja", "crema": "Crema", "sin_dibujos": "Azul"},
             1.0, 1.0, 1.0),
        Raza("pug", "Pug", {"crema": "Crema"}, 1.0, 1.0, 1.0),
    )
}


def sin_verse(clase):
    """La misma ventana, sin llegar a la pantalla y sin pedir nunca el foco."""
    class SinVerse(clase):
        def __init__(self, *args):
            super().__init__(*args)
            self.setAttribute(Qt.WA_DontShowOnScreen)
            self.activaciones = 0

        def activateWindow(self):
            self.activaciones += 1
    return SinVerse


class PanelSinVerse(sin_verse(panel.Panel)):
    def __init__(self, *args):
        super().__init__(*args)
        self.confirmacion.setAttribute(Qt.WA_DontShowOnScreen)


class VentanaSinVerse(sin_verse(VentanaPerrito)):
    """Apunta qué perro se le pone: los dibujos de algunos no existen aún."""

    def __init__(self, *args):
        self.perros = []
        super().__init__(*args)

    def poner_perro(self, raza, color):
        self.perros.append((raza, color))
        if color == "sin_dibujos":
            return False
        super().poner_perro("shiba", "naranja")
        self.perro = raza, color
        return True


class Mundo:
    """Lo que rodea al programa: la hora, el día y lo que contesta Windows."""

    def __init__(self):
        self.ahora = 100.0
        self.dia = NAVIDAD
        self.ventanas = []
        self.listados = 0
        self.excluidas = set()
        self.pantalla_completa = False
        self.hora = 12
        self.puntero = (300.0, 200.0)

    def listar_ventanas(self, excluir):
        self.listados += 1
        self.excluidas = excluir
        if isinstance(self.ventanas, Exception):
            raise self.ventanas
        return self.ventanas

    def hay_pantalla_completa(self, excluir):
        self.excluidas_completa = excluir
        if isinstance(self.pantalla_completa, Exception):
            raise self.pantalla_completa
        return self.pantalla_completa


@pytest.fixture
def mundo():
    return Mundo()


@pytest.fixture
def arrancar(qapp, monkeypatch, tmp_path, mundo):
    """Pone en marcha el programa sin enseñar nada en el escritorio."""
    monkeypatch.setenv("DARCHENCO_DATOS", str(tmp_path))
    monkeypatch.setattr(app, "nombre_servidor", lambda nombre=f"darchenco-{uuid4()}": nombre)
    monkeypatch.setattr(app, "listar_ventanas", mundo.listar_ventanas)
    monkeypatch.setattr(app, "hay_pantalla_completa", mundo.hay_pantalla_completa)
    monkeypatch.setattr(app, "VentanaPerrito", VentanaSinVerse)
    monkeypatch.setattr(app, "Globo", sin_verse(Globo))
    monkeypatch.setattr(app, "Panel", PanelSinVerse)
    monkeypatch.setattr(compania, "VentanaObjeto", sin_verse(VentanaObjeto))
    monkeypatch.setattr(compania, "puntero", lambda: mundo.puntero)
    monkeypatch.setattr(icono.Icono, "setVisible", lambda self, ver: None)
    monkeypatch.setattr(icono.Icono, "hay_bandeja", lambda self: True)
    abiertas = []

    def arrancar(ajustes=None):
        if ajustes:
            guardar(ajustes)
        a = app.Aplicacion([], reloj=lambda: mundo.ahora, hoy=lambda: mundo.dia,
                           hora=lambda: mundo.hora)
        abiertas.append(a)
        assert a.reservar()
        a.preparar()
        return a

    yield arrancar
    for a in abiertas:
        a.cerrar()


@pytest.fixture
def darchenco(arrancar):
    return arrancar()


@pytest.fixture
def dos_perros(monkeypatch):
    for modulo in (razas, modulo_ajustes, panel):
        monkeypatch.setattr(modulo, "RAZAS", DOS_PERROS)


def pasar(a, mundo, segundos, dt=0.05):
    for _ in range(round(segundos / dt)):
        mundo.ahora += dt
        a.paso()


def textos(menu):
    return [accion.text() for accion in menu.actions() if not accion.isSeparator()]


def abrir_menu(a):
    a.icono.menu.aboutToShow.emit()
    return a.icono


def raton(a, tipo, boton=Qt.LeftButton, pulsados=Qt.NoButton):
    punto = QPointF(a.mascota.x, a.mascota.y - 20)
    QApplication.sendEvent(a.ventana, QMouseEvent(
        tipo, QPointF(a.ventana.mapFromGlobal(punto)), punto, boton, pulsados, Qt.NoModifier))


# Menú


def test_el_menu_tiene_todo_en_orden(darchenco):
    darchenco.aplicar(Ajustes(cama=True))
    menu = abrir_menu(darchenco).menu
    assert textos(menu) == [
        "Ocultar a Darchenco", "No molestar", "Jugar", "Trucos", "Dar de comer", "Dar agua",
        "A la cama", "Ver animaciones",
        "Micrófono (próximamente)", "Voz (próximamente)", "Permisos (próximamente)",
        "Ajustes", "Salir"]
    for accion in menu.actions():
        assert accion.isEnabled() != accion.text().endswith("(próximamente)")


def test_ver_animaciones_ofrece_todos_los_estados(darchenco):
    acciones = darchenco.icono.animaciones.actions()
    assert len(acciones) == len(Estado)
    assert len({a.text() for a in acciones}) == len(Estado)
    for accion, estado in zip(acciones, Estado):
        accion.trigger()
        assert darchenco.mascota.estado == estado


def test_dormir_y_despertar(darchenco):
    dormir = abrir_menu(darchenco).dormir
    dormir.trigger()
    assert darchenco.mascota.estado == Estado.DORMIR
    abrir_menu(darchenco)
    assert dormir.text() == "Despertar"
    dormir.trigger()
    assert darchenco.mascota.estado != Estado.DORMIR
    abrir_menu(darchenco)
    assert dormir.text() == "Dormir"


def test_doble_clic_en_el_icono_oculta_y_muestra(darchenco):
    darchenco.icono.activated.emit(QSystemTrayIcon.Trigger)
    assert darchenco.ventana.isVisible()
    darchenco.icono.activated.emit(QSystemTrayIcon.DoubleClick)
    assert not darchenco.ventana.isVisible()
    assert textos(abrir_menu(darchenco).menu)[0] == "Mostrar a Darchenco"
    assert not darchenco.icono.dormir.isEnabled()
    assert not darchenco.icono.animaciones.isEnabled()
    darchenco.icono.activated.emit(QSystemTrayIcon.DoubleClick)
    assert darchenco.ventana.isVisible()


def test_boton_derecho_en_el_perrito_abre_el_menu(darchenco, monkeypatch):
    sitios = []
    monkeypatch.setattr(darchenco.icono.menu, "popup", sitios.append)
    monkeypatch.setattr(darchenco.icono.menu, "activateWindow", lambda: None)
    darchenco.ventana.menu_pedido.emit(QPoint(30, 40))
    assert sitios == [QPoint(30, 40)]


def test_la_cara_del_icono_se_lee_en_todos_los_tamanos(darchenco):
    for lado in (16, 20, 24, 32, 48):
        cara = darchenco.icono.icon().pixmap(lado, lado).toImage()
        assert cara.width() == lado
        opacos = sum(cara.pixelColor(x, y).alpha() > 128
                     for x in range(lado) for y in range(lado))
        assert opacos > lado * lado * 0.6


def test_sin_bandeja_se_anota_y_el_perrito_sigue_a_la_vista(arrancar, monkeypatch, caplog):
    monkeypatch.setattr(icono.Icono, "hay_bandeja", lambda self: False)
    a = arrancar()
    assert "bandeja" in caplog.text
    a.ocultar()
    a.poner_no_molestar(True)
    assert a.ventana.isVisible()
    abrir_menu(a)
    assert not a.icono.ver.isEnabled()
    assert not a.icono.no_molestar.isEnabled()
    assert not a.icono.no_molestar.isChecked()


# Ajustes


@pytest.fixture
def ajustes_abiertos(darchenco):
    darchenco.abrir_ajustes()
    return darchenco.panel


def test_ajustes_se_abre_con_el_foco(darchenco):
    darchenco.icono.ajustes.trigger()
    assert darchenco.panel.isVisible()
    assert darchenco.panel.activaciones == 1


@pytest.mark.parametrize("tamano, lado", [(1, 48), (2, 96), (3, 144)])
def test_los_tres_tamanos_se_ven_y_se_guardan(darchenco, ajustes_abiertos, tamano, lado):
    ajustes_abiertos.tamano[3 if tamano == 1 else 1].click()
    ajustes_abiertos.tamano[tamano].click()
    assert darchenco.mascota.lado == darchenco.ventana.width() == lado
    assert cargar().tamano == tamano


def test_de_fabrica_es_mediano():
    assert Ajustes().tamano == 2

def test_todos_los_ajustes_del_perrito_se_guardan(darchenco, ajustes_abiertos):
    p = ajustes_abiertos
    p.velocidad.setValue(120)
    p.paseo["mucho"].click()
    p.minutos.setValue(25)
    for casilla in (p.subir_ventanas, p.globo, p.esconder, p.caracter):
        casilla.click()
    p.nombre.setText("")
    p.nombre.textEdited.emit("  Canela ")
    assert cargar() == Ajustes(
        velocidad=120, paseo="mucho", minutos_dormir=25, subir_ventanas=False, globo=False,
        esconder_pantalla_completa=False, caracter=False, nombres={"shiba": "Canela"})
    assert darchenco.mascota.ajustes == cargar()


def test_el_panel_ensena_los_ajustes_guardados(arrancar):
    a = arrancar(Ajustes(tamano=3, velocidad=90, paseo="poco", minutos_dormir=1,
                         globo=False, nombres={"shiba": "Canela"}))
    a.abrir_ajustes()
    p = a.panel
    assert p.tamano[3].isChecked() and p.paseo["poco"].isChecked()
    assert (p.velocidad.value(), p.minutos.value(), p.minutos.text()) == (90, 1, "1 minuto")
    assert not p.globo.isChecked() and p.subir_ventanas.isChecked()
    assert p.nombre.text() == "Canela"
    assert p.galeria.tarjetas["shiba"].isChecked()


def test_escribir_el_nombre_no_pierde_los_espacios_ni_guarda_lo_que_no_se_ve(
        darchenco, ajustes_abiertos):
    nombre = ajustes_abiertos.nombre
    nombre.setText("Don ")
    nombre.textEdited.emit("Don ")
    assert nombre.text() == "Don "  # aún falta por escribir
    assert cargar().nombres == {"shiba": "Don"}
    nombre.textEdited.emit("Don\u200d Pepe")
    assert cargar().nombres == {"shiba": "Don Pepe"}
    nombre.textEdited.emit("  ")
    assert cargar().nombres == {}


def test_elegir_perro_y_color_sin_moverlo(dos_perros, darchenco, ajustes_abiertos):
    sitio = darchenco.mascota.x, darchenco.mascota.y
    ajustes_abiertos.galeria.tarjetas["pug"].click()
    assert darchenco.ventana.perros[-1] == ("pug", "crema")
    assert darchenco.mascota.raza == "pug"
    assert list(ajustes_abiertos.colores) == ["crema"]
    ajustes_abiertos.galeria.tarjetas["shiba"].click()
    ajustes_abiertos.colores["crema"].click()
    assert darchenco.ventana.perros[-1] == ("shiba", "crema")
    assert (cargar().raza, cargar().color) == ("shiba", "crema")
    assert (darchenco.mascota.x, darchenco.mascota.y) == sitio


def test_un_color_sin_dibujos_deja_todo_como_estaba(dos_perros, arrancar):
    a = arrancar(Ajustes(color="crema", nombres={"shiba": "Canela"}))
    a.abrir_ajustes()
    cara = a.icono.icon().cacheKey()
    a.panel.colores["sin_dibujos"].click()
    assert a.ventana.perro == ("shiba", "crema") and a.mascota.raza == "shiba"
    assert (cargar().raza, cargar().color) == ("shiba", "crema")
    assert a.panel.colores["crema"].isChecked()
    assert a.panel.nombre.text() == "Canela"
    assert a.icono.icon().cacheKey() == cara and not a.icono.icon().isNull()


def test_arranca_con_un_color_sin_dibujos(dos_perros, arrancar):
    a = arrancar(Ajustes(color="sin_dibujos", tamano=3))
    assert a.ventana.perro == ("shiba", "naranja")
    assert not a.icono.icon().isNull()
    a.abrir_ajustes()
    assert a.panel.colores["naranja"].isChecked()
    # El suyo sigue siendo el elegido, aunque cambie otras cosas.
    a.panel.velocidad.setValue(150)
    a.cerrar()
    assert cargar() == Ajustes(color="sin_dibujos", tamano=3, velocidad=150)


def test_con_su_perro_sin_dibujos_se_puede_elegir_otro_color(
        dos_perros, arrancar, monkeypatch):
    monkeypatch.setitem(
        DOS_PERROS, "pug", Raza("pug", "Pug", {"sin_dibujos": "Azul"}, 1.0, 1.0, 1.0))
    a = arrancar(Ajustes(raza="pug", color="sin_dibujos"))
    a.abrir_ajustes()
    intentos = len(a.ventana.perros)
    a.panel.velocidad.setValue(150)
    assert len(a.ventana.perros) == intentos  # no se reintenta a cada cambio
    a.panel.colores["crema"].click()
    assert a.ventana.perro == ("shiba", "crema")
    assert (cargar().raza, cargar().color) == ("shiba", "crema")


def test_la_sorpresa_sin_dibujos_no_se_reintenta_cada_segundo(
        dos_perros, arrancar, monkeypatch, mundo):
    a = arrancar(Ajustes(color="crema"))
    monkeypatch.setattr(modulo_ajustes, "raza_del_dia", lambda dia: ("shiba", "sin_dibujos"))
    a.aplicar(replace(a.ajustes, perro_sorpresa=True))
    puestos = len(a.ventana.perros)
    a.cada_segundo()
    assert len(a.ventana.perros) == puestos
    assert a.ventana.perro == ("shiba", "crema") and cargar().color == "crema"


def test_solo_cambiar_de_perro_rehace_los_iconos(
        dos_perros, darchenco, ajustes_abiertos, monkeypatch):
    hechos = []
    for modulo in (panel, icono):
        original = modulo.icono_de
        monkeypatch.setattr(modulo, "icono_de",
                            lambda *perro, f=original: hechos.append(perro) or f(*perro))
    ajustes_abiertos.velocidad.setValue(150)
    ajustes_abiertos.nombre.textEdited.emit("Canela")
    assert hechos == []
    ajustes_abiertos.colores["crema"].click()
    assert set(hechos) == {("shiba", "crema")}


def test_la_sorpresa_cambia_de_perro_a_medianoche(
        dos_perros, darchenco, ajustes_abiertos, mundo):
    p = ajustes_abiertos
    p.sorpresa.click()
    hoy = razas.raza_del_dia(NAVIDAD)
    assert not p.galeria.isEnabled()
    assert darchenco.ventana.perros[-1] == hoy and darchenco.mascota.raza == hoy[0]
    puestos = len(darchenco.ventana.perros)
    darchenco.cada_segundo()
    assert len(darchenco.ventana.perros) == puestos
    mundo.dia = SAN_ESTEBAN
    darchenco.cada_segundo()
    manana = razas.raza_del_dia(SAN_ESTEBAN)
    assert manana != hoy
    assert darchenco.ventana.perros[-1] == manana and darchenco.mascota.raza == manana[0]
    assert p.galeria.tarjetas[manana[0]].isChecked()
    p.sorpresa.click()
    assert p.galeria.isEnabled()
    assert darchenco.ventana.perros[-1] == ("shiba", "naranja")


def test_la_sorpresa_cambia_tambien_estando_oculto(dos_perros, arrancar, mundo):
    a = arrancar(Ajustes(perro_sorpresa=True))
    a.ocultar()
    mundo.dia = SAN_ESTEBAN
    a.cada_segundo()
    assert a.mascota.raza == razas.raza_del_dia(SAN_ESTEBAN)[0]
    assert not a.ventana.isVisible()


def test_restablecer_pide_confirmacion(arrancar):
    a = arrancar(Ajustes(tamano=3, nombres={"shiba": "Canela"}))
    a.abrir_ajustes()
    caja = a.panel.confirmacion
    a.panel.restablecer.click()
    assert caja.isVisible()
    caja.reject()  # Escape o la X
    assert a.ajustes.tamano == 3 and cargar().tamano == 3
    a.panel.restablecer.click()
    a.panel.no_restablecer.click()
    assert cargar().tamano == 3
    a.panel.restablecer.click()
    a.panel.si_restablecer.click()
    assert a.ajustes == cargar() == Ajustes()
    assert a.panel.tamano[2].isChecked() and a.panel.nombre.text() == ""


def test_abrir_carpeta_de_datos(darchenco, ajustes_abiertos, monkeypatch, tmp_path):
    abiertas = []
    monkeypatch.setattr(app.QDesktopServices, "openUrl",
                        lambda url: abiertas.append(url.toLocalFile()) or True)
    ajustes_abiertos.carpeta.click()
    assert [os.path.normpath(c) for c in abiertas] == [str(tmp_path)]


def test_cerrar_los_ajustes_no_cierra_el_programa(darchenco, ajustes_abiertos, qapp):
    ajustes_abiertos.close()
    assert not qapp.quitOnLastWindowClosed()
    assert darchenco.ventana.isVisible()


def test_la_galeria_solo_se_mueve_a_la_vista(darchenco, ajustes_abiertos):
    galeria = ajustes_abiertos.galeria
    assert galeria.reloj.isActive()
    ajustes_abiertos.close()
    assert not galeria.reloj.isActive()


def test_se_ve_donde_esta_el_teclado(ajustes_abiertos):
    p = ajustes_abiertos
    marco = p.findChild(panel.MarcoFoco)
    assert not marco.isVisible()
    p._marcar_foco(None, p.sorpresa)  # con el ratón
    assert not marco.isVisible()
    p.setAttribute(Qt.WA_KeyboardFocusChange)  # con el tabulador
    p._marcar_foco(None, p.sorpresa)
    assert marco.isVisible() and marco.widget() is p.sorpresa
    p._marcar_foco(p.sorpresa, None)
    assert not marco.isVisible()


def test_el_tabulador_recorre_los_controles_en_orden(ajustes_abiertos):
    p = ajustes_abiertos
    control, orden = list(p.galeria.tarjetas.values())[-1], []
    while control is not p.nombre:
        if control.focusPolicy() & Qt.TabFocus:
            orden.append(control)
        control = control.nextInFocusChain()
        assert len(orden) < 20
    assert orden[1:] == list(p.colores.values())


def test_la_rueda_no_cambia_ajustes(darchenco, ajustes_abiertos):
    for control in (ajustes_abiertos.velocidad, ajustes_abiertos.minutos,
                    ajustes_abiertos.sitio_cama):
        QApplication.sendEvent(control, QWheelEvent(
            QPointF(5, 5), QPointF(5, 5), QPoint(), QPoint(0, 120), Qt.NoButton, Qt.NoModifier,
            Qt.NoScrollPhase, False))
    assert darchenco.ajustes == Ajustes()


@pytest.mark.parametrize("cuantos", [1, 12])
def test_el_panel_cabe_a_lo_ancho_con_cualquier_numero_de_perros(
        monkeypatch, arrancar, cuantos):
    muchas = {f"r{i}": Raza(f"r{i}", "Golden retriever", {"naranja": "Naranja"}, 1, 1, 1)
              for i in range(cuantos - 1)}
    muchas["shiba"] = DOS_PERROS["shiba"]
    monkeypatch.setattr(panel, "RAZAS", muchas)
    a = arrancar()
    a.abrir_ajustes()
    assert len(a.panel.galeria.tarjetas) == cuantos
    assert a.panel.contenido.minimumSizeHint().width() <= a.panel.zona.viewport().width()
    assert a.panel.height() <= a.panel.screen().availableGeometry().height()


def test_si_no_se_puede_guardar_se_avisa_y_se_reintenta(
        darchenco, ajustes_abiertos, monkeypatch):
    def falla(_):
        raise PermissionError
    monkeypatch.setattr(app, "guardar", falla)
    ajustes_abiertos.tamano[3].click()
    assert darchenco.mascota.lado == 144
    assert ajustes_abiertos.aviso.isVisible()
    monkeypatch.setattr(app, "guardar", guardar)
    darchenco.cada_segundo()
    assert cargar().tamano == 3
    assert not ajustes_abiertos.aviso.isVisible()


@pytest.fixture
def ilegibles(monkeypatch):
    """Unos ajustes guardados que no se dejan leer ni copiar hasta que se diga."""
    guardar_de_verdad, estado = app.apartar, {"copiable": False}

    def cargar_falla():
        raise PermissionError("en uso")

    def apartar():
        if not estado["copiable"]:
            raise PermissionError("en uso")
        guardar_de_verdad()

    monkeypatch.setattr(app, "cargar", cargar_falla)
    monkeypatch.setattr(app, "apartar", apartar)
    return estado


SUYOS = Ajustes(tamano=3, nombres={"shiba": "Canela"})


def test_unos_ajustes_que_no_se_leen_no_se_pierden_al_salir(arrancar, ilegibles, caplog):
    a = arrancar(SUYOS)
    assert a.ajustes == Ajustes() and "ajustes" in caplog.text
    a.abrir_ajustes()
    a.cada_segundo()
    a.cerrar()
    assert cargar() == SUYOS


def test_si_no_se_leyeron_se_apartan_antes_de_guardar(arrancar, ilegibles, tmp_path):
    a = arrancar(SUYOS)
    a.abrir_ajustes()
    a.panel.velocidad.setValue(150)
    assert cargar() == SUYOS  # sin copia no se pisan...
    assert a.panel.aviso.isVisible()  # ...y se dice
    ilegibles["copiable"] = True
    a.cada_segundo()
    assert cargar() == Ajustes(velocidad=150)
    assert not a.panel.aviso.isVisible()
    a.panel.velocidad.setValue(160)
    [copia] = tmp_path.glob("ajustes.danado*.json")
    assert '"Canela"' in copia.read_text("utf-8")


# Esconderse


def test_pantalla_completa_esconde_y_luego_muestra(darchenco, mundo):
    mundo.pantalla_completa = True
    darchenco.cada_segundo()
    assert not darchenco.ventana.isVisible() and not darchenco.globo.isVisible()
    mundo.pantalla_completa = False
    darchenco.cada_segundo()
    assert darchenco.ventana.isVisible()


def test_oculto_a_mano_sigue_oculto_tras_la_pantalla_completa(darchenco, mundo):
    darchenco.ocultar()
    for completa in (True, False):
        mundo.pantalla_completa = completa
        darchenco.cada_segundo()
        assert not darchenco.ventana.isVisible()


def test_pantalla_completa_no_esconde_si_no_se_quiere(arrancar, mundo):
    a = arrancar(Ajustes(esconder_pantalla_completa=False))
    mundo.pantalla_completa = True
    a.cada_segundo()
    assert a.ventana.isVisible()


def test_apagar_el_ajuste_en_pantalla_completa_lo_muestra(darchenco, mundo):
    mundo.pantalla_completa = True
    darchenco.cada_segundo()
    darchenco.aplicar(replace(darchenco.ajustes, esconder_pantalla_completa=False))
    assert darchenco.ventana.isVisible()


def test_si_falla_la_consulta_de_pantalla_completa_no_se_queda_escondido(darchenco, mundo):
    mundo.pantalla_completa = True
    darchenco.cada_segundo()
    mundo.pantalla_completa = OSError("no contesta")
    darchenco.cada_segundo()
    assert darchenco.ventana.isVisible()


def test_no_molestar(darchenco):
    no_molestar = darchenco.icono.no_molestar
    no_molestar.trigger()
    assert not darchenco.ventana.isVisible() and not darchenco.globo.isVisible()
    abrir_menu(darchenco)
    assert no_molestar.isChecked()
    no_molestar.trigger()
    assert darchenco.ventana.isVisible()
    darchenco.ocultar()
    darchenco.poner_no_molestar(True)
    darchenco.poner_no_molestar(False)
    assert not darchenco.ventana.isVisible()


def test_mostrar_a_mano_termina_no_molestar(darchenco):
    darchenco.poner_no_molestar(True)
    darchenco.mostrar()
    assert darchenco.ventana.isVisible()
    abrir_menu(darchenco)
    assert not darchenco.icono.no_molestar.isChecked()


def test_oculto_no_da_pasos(darchenco):
    assert darchenco.temporizador.isActive()
    darchenco.ocultar()
    assert not darchenco.temporizador.isActive()
    assert darchenco.segundero.isActive()
    darchenco.mostrar()
    assert darchenco.temporizador.isActive()


def test_el_menu_dice_lo_que_se_ve_en_pantalla_completa(darchenco, mundo):
    mundo.pantalla_completa = True
    darchenco.cada_segundo()
    i = abrir_menu(darchenco)
    assert i.ver.text() == "Volverá al salir de la pantalla completa"
    assert not i.ver.isEnabled()
    assert not i.animaciones.isEnabled() and not i.dormir.isEnabled()
    # Con el menú abierto deja de haber pantalla completa y vuelve él solo.
    mundo.pantalla_completa = False
    darchenco.cada_segundo()
    i.ver.trigger()
    assert darchenco.ventana.isVisible()
    abrir_menu(darchenco)
    assert i.ver.isEnabled() and i.ver.text() == "Ocultar a Darchenco"


@pytest.mark.parametrize("esconder", [
    lambda a: a.ocultar(), lambda a: a.poner_no_molestar(True)])
def test_oculto_a_mano_en_pantalla_completa_se_puede_pedir_que_vuelva(
        darchenco, mundo, esconder):
    esconder(darchenco)
    mundo.pantalla_completa = True
    darchenco.cada_segundo()
    i = abrir_menu(darchenco)
    assert i.ver.text() == "Mostrar al salir de la pantalla completa" and i.ver.isEnabled()
    i.ver.trigger()
    assert not darchenco.ventana.isVisible()
    abrir_menu(darchenco)
    assert i.ver.text() == "Volverá al salir de la pantalla completa"
    mundo.pantalla_completa = False
    darchenco.cada_segundo()
    assert darchenco.ventana.isVisible()


@pytest.mark.parametrize("completa", [True, False])
def test_mientras_se_cambia_de_ventana_sigue_como_estaba(darchenco, mundo, completa):
    mundo.pantalla_completa = completa
    darchenco.cada_segundo()
    mundo.pantalla_completa = None  # Alt+Tab: Windows no lo sabe
    darchenco.cada_segundo()
    assert darchenco.ventana.isVisible() is not completa


@pytest.mark.parametrize("vuelve_entre_medias", [False, True])
def test_doble_clic_en_pantalla_completa_no_lo_deja_oculto(
        darchenco, mundo, vuelve_entre_medias):
    mundo.pantalla_completa = True
    darchenco.cada_segundo()
    if vuelve_entre_medias:  # el primer clic ya saca de la pantalla completa
        mundo.pantalla_completa = False
        darchenco.cada_segundo()
        mundo.ahora += 0.3
    darchenco.icono.activated.emit(QSystemTrayIcon.DoubleClick)
    mundo.pantalla_completa = False
    darchenco.cada_segundo()
    assert darchenco.ventana.isVisible()
    mundo.ahora += 5
    darchenco.icono.activated.emit(QSystemTrayIcon.DoubleClick)
    assert not darchenco.ventana.isVisible()


def test_la_pantalla_completa_no_cuenta_las_ventanas_propias(darchenco, mundo):
    darchenco.cada_segundo()
    assert mundo.excluidas_completa == {
        int(darchenco.ventana.winId()), int(darchenco.globo.winId())}


# Ritmo y pasos


def test_ritmo_segun_lo_que_hace(darchenco, mundo):
    def intervalo():
        darchenco.paso()
        return darchenco.temporizador.interval()

    assert intervalo() == 100
    darchenco.mascota.dormir()
    assert intervalo() == 250
    darchenco.mascota.mostrar(Estado.CAMINAR)
    assert intervalo() == 33


def test_ensenar_durmiendo_dura_lo_mismo_que_los_demas(darchenco, mundo):
    darchenco.icono.animaciones.actions()[list(Estado).index(Estado.DORMIR)].trigger()
    desde = mundo.ahora
    while darchenco.mascota.estado == Estado.DORMIR:
        mundo.ahora += darchenco.temporizador.interval() / 1000
        darchenco.paso()
    assert 2.9 <= mundo.ahora - desde <= 3.2


def test_el_reloj_de_fabrica_es_el_preciso(qapp):
    # monotonic avanza a saltos de 15 ms en Windows y el paso saldría desigual.
    for clase in (app.Aplicacion, VentanaPerrito):
        assert inspect.signature(clase).parameters["reloj"].default is time.perf_counter


def test_si_se_cierra_su_ventana_dormido_cae_a_30_pasos(darchenco, mundo):
    m = darchenco.mascota
    mundo.ventanas = [Ventana(7, Rect(200, 500, 800, 300))]
    m.agarrar()
    m.mover(600, 480)
    pasar(darchenco, mundo, 0.3)
    m.soltar()
    pasar(darchenco, mundo, 1)
    assert m.y == 500
    m.dormir()
    pasar(darchenco, mundo, 0.1)
    assert darchenco.temporizador.interval() == 250
    mundo.ventanas = []
    pasar(darchenco, mundo, 0.25, dt=0.25)
    assert m.estado == Estado.CAER
    assert darchenco.temporizador.interval() == 33


def test_un_clic_despierta_y_se_ve_al_momento(darchenco, qtbot):
    darchenco.mascota.dormir()
    darchenco.paso()
    raton(darchenco, QEvent.MouseButtonPress, pulsados=Qt.LeftButton)
    raton(darchenco, QEvent.MouseButtonRelease)
    qtbot.waitUntil(lambda: darchenco.temporizador.interval() == 33, timeout=200)
    assert darchenco.mascota.estado != Estado.DORMIR


def test_mira_las_ventanas_cada_200_ms(darchenco, mundo):
    antes = mundo.listados
    pasar(darchenco, mundo, 2, dt=0.04)
    assert 9 <= mundo.listados - antes <= 10
    assert mundo.excluidas >= {int(darchenco.ventana.winId()), int(darchenco.globo.winId())}


def test_sin_subir_a_ventanas_no_las_mira(arrancar, mundo):
    a = arrancar(Ajustes(subir_ventanas=False))
    pasar(a, mundo, 1)
    assert mundo.listados == 0


def test_un_fallo_repetido_se_anota_una_vez_y_el_perrito_sigue(darchenco, mundo, caplog):
    mundo.ventanas = OSError("no contesta")
    darchenco.mascota.agarrar()
    darchenco.mascota.mover(600, 100)
    darchenco.mascota.soltar()
    pasar(darchenco, mundo, 3)
    assert darchenco.mascota.estado != Estado.CAER
    assert caplog.text.count("no contesta") == 1


def test_sigue_a_la_zona_visible_si_cambia_la_pantalla(darchenco, mundo, monkeypatch):
    monkeypatch.setattr(darchenco, "_zona", lambda: QRect(0, 0, 1000, 600))
    pasar(darchenco, mundo, 0.1)
    assert darchenco.mascota.y == 600 and darchenco.mascota.x <= 1000


# Globo


@pytest.mark.parametrize("nombres, saludo", [
    ({}, "¡Hola, Luis! Ya estoy aquí."),
    ({"shiba": "Canela"}, "¡Hola, Luis! Soy Canela y ya estoy aquí."),
    ({"pug": "Bruno"}, "¡Hola, Luis! Ya estoy aquí."),
])
def test_saluda_al_iniciar(dos_perros, arrancar, nombres, saludo):
    a = arrancar(Ajustes(nombres=nombres))
    assert a.globo.isVisible() and a.globo.texto == saludo


def test_sin_globo_no_saluda(arrancar):
    assert not arrancar(Ajustes(globo=False)).globo.isVisible()


def test_quitar_el_globo_lo_esconde(darchenco):
    darchenco.aplicar(replace(darchenco.ajustes, globo=False))
    assert not darchenco.globo.isVisible()


def test_el_globo_sigue_al_perrito_sin_durar_mas(darchenco, mundo):
    x = darchenco.globo.x()
    darchenco.mascota.agarrar()
    darchenco.mascota.mover(darchenco.mascota.x - 100, 500)
    pasar(darchenco, mundo, 1)
    darchenco.mascota.mover(darchenco.mascota.x - 200, 500)
    pasar(darchenco, mundo, 0.05)
    assert darchenco.globo.x() == x - 300
    assert darchenco.globo._cierre.interval() <= 3000 + 50


# Arranque y cierre


def test_otra_copia_termina_bien_y_la_primera_se_muestra(darchenco, qtbot):
    darchenco.ocultar()
    otra = app.Aplicacion([])
    assert otra.iniciar() == 0
    assert not hasattr(otra, "ventana")
    qtbot.waitUntil(darchenco.ventana.isVisible, timeout=1000)


def test_otra_copia_en_otro_proceso(darchenco, qtbot, tmp_path):
    darchenco.ocultar()
    codigo = ("import sys; from darchenco import app; "
              f"app.nombre_servidor = lambda: {app.nombre_servidor()!r}; "
              "sys.exit(app.Aplicacion(sys.argv).iniciar())")
    # offscreen: si fallara, tampoco se vería nada.
    otra = subprocess.run([sys.executable, "-c", codigo], timeout=20, check=False,
                          env=os.environ | {"QT_QPA_PLATFORM": "offscreen"})
    assert otra.returncode == 0
    qtbot.waitUntil(darchenco.ventana.isVisible, timeout=1000)


def test_una_copia_que_murio_de_golpe_no_impide_arrancar(arrancar):
    codigo = ("import os; from PySide6.QtNetwork import QLocalServer; s = QLocalServer(); "
              f"print(s.listen({app.nombre_servidor()!r}), flush=True); os._exit(1)")
    copia = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True,
                           timeout=20, check=False)
    assert (copia.stdout.strip(), copia.returncode) == ("True", 1)
    a = arrancar()
    assert a.ventana.isVisible() and a.servidor.isListening()


def test_el_nombre_del_servidor_solo_lleva_el_usuario(monkeypatch):
    monkeypatch.setattr(app, "getuser", lambda: "ana")
    monkeypatch.delenv("DARCHENCO_DATOS", raising=False)
    assert app.nombre_servidor() == "darchenco-ana"
    monkeypatch.setenv("DARCHENCO_DATOS", r"C:\algo\privado")
    assert app.nombre_servidor() == "darchenco-pruebas-ana"


def test_salir_para_guarda_y_quita_el_icono(darchenco, monkeypatch, tmp_path, qtbot):
    visto = []
    monkeypatch.setattr(icono.Icono, "setVisible", lambda self, ver: visto.append(ver))
    QTimer.singleShot(0, darchenco.icono.salir.trigger)
    assert darchenco.qt.exec() == 0
    assert not darchenco.temporizador.isActive() and not darchenco.segundero.isActive()
    assert visto == [False]
    assert not (tmp_path / "ajustes.json").exists()  # no cambió nada que guardar
    assert not darchenco.ventana.isVisible() and not darchenco.servidor.isListening()


@pytest.mark.parametrize("oculto", [False, True])
def test_salir_con_algo_a_medio_escribir_lo_guarda_y_no_reaparece(
        darchenco, ajustes_abiertos, oculto):
    if oculto:
        darchenco.ocultar()
    vistos = []
    darchenco.ventana.showEvent = lambda evento: vistos.append(evento)
    minutos = ajustes_abiertos.minutos
    minutos.lineEdit().setText("45")
    darchenco.cerrar()
    assert cargar().minutos_dormir == 45
    assert vistos == []
    # Nada de lo que llegue tarde lo vuelve a enseñar.
    darchenco.mostrar()
    darchenco.aplicar(replace(darchenco.ajustes, tamano=3))
    assert not darchenco.ventana.isVisible() and not darchenco.temporizador.isActive()


SIN_VENTANA = getattr(subprocess, "CREATE_NO_WINDOW", 0)
PULSAR_CTRL_C = """
import ctypes, sys, time
k = ctypes.WinDLL("kernel32", use_last_error=True)
k.FreeConsole()
assert k.AttachConsole(int(sys.argv[1])), ctypes.get_last_error()
k.SetConsoleCtrlHandler(None, True)  # a esta no le afecta
assert k.GenerateConsoleCtrlEvent(0, 0), ctypes.get_last_error()
time.sleep(0.2)
"""


def test_ctrl_c_cierra_como_salir(tmp_path):
    # En su propia consola, invisible: la señal no llega a nadie más.
    codigo = f"""
import ctypes, sys
from PySide6.QtCore import QTimer
from darchenco import app
ctypes.WinDLL("kernel32").SetConsoleCtrlHandler(None, False)
app.nombre_servidor = lambda: "darchenco-{uuid4()}"
a = app.Aplicacion(sys.argv)
QTimer.singleShot(300, lambda: print("listo", flush=True))
codigo = a.iniciar()
print("cerrada", a._cerrada, a.temporizador.isActive(), flush=True)
sys.exit(codigo)
"""
    entorno = os.environ | {"QT_QPA_PLATFORM": "offscreen", "DARCHENCO_DATOS": str(tmp_path)}
    otra = subprocess.Popen(
        [sys.executable, "-c", codigo], env=entorno, text=True, creationflags=SIN_VENTANA,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        assert otra.stdout.readline().strip() == "listo"
        subprocess.run([sys.executable, "-c", PULSAR_CTRL_C, str(otra.pid)], check=True,
                       timeout=20, creationflags=SIN_VENTANA)
        salida, errores = otra.communicate(timeout=5)
    finally:
        otra.kill()
    assert (salida.strip(), otra.returncode) == ("cerrada True False", 0)
    assert "Traceback" not in errores and "KeyboardInterrupt" not in errores


def test_el_registro_va_a_la_carpeta_y_no_crece_sin_fin(darchenco, tmp_path):
    logging.getLogger("darchenco.prueba").warning("algo raro")
    assert "algo raro" in (tmp_path / "registro.log").read_text("utf-8")
    assert darchenco.archivo_registro.maxBytes == 1024 * 1024


def test_un_error_inesperado_acaba_en_el_registro(darchenco, tmp_path):
    try:
        raise ValueError("inesperado")
    except ValueError as error:
        for _ in range(3):
            darchenco.apuntar(error)
    assert (tmp_path / "registro.log").read_text("utf-8").count("ValueError: inesperado") == 1


@pytest.fixture
def cajas(monkeypatch):
    """Lo que dirían los avisos, sin enseñarlos."""
    vistas = []
    monkeypatch.setattr(app.QMessageBox, "exec", lambda self: vistas.append(
        f"{self.text()} {self.informativeText()}"))
    return vistas


def test_si_no_puede_arrancar_lo_anota_y_dice_donde(arrancar, cajas, monkeypatch, tmp_path):
    def falla(*_):
        raise RuntimeError("sin dibujos")
    monkeypatch.setattr(app, "VentanaPerrito", falla)
    assert app.Aplicacion([]).iniciar() == 1
    ruta = tmp_path / "registro.log"
    assert "sin dibujos" in ruta.read_text("utf-8")
    assert len(cajas) == 1
    assert "no ha podido arrancar" in cajas[0] and str(ruta) in cajas[0]


def test_lo_que_falle_al_buscar_otra_copia_queda_en_el_registro(
        arrancar, cajas, monkeypatch, tmp_path):
    def falla():
        raise RuntimeError("sin usuario")
    monkeypatch.setattr(app, "nombre_servidor", falla)
    assert app.Aplicacion([]).iniciar() == 1
    assert "sin usuario" in (tmp_path / "registro.log").read_text("utf-8")
    assert len(cajas) == 1


def test_un_error_en_marcha_llega_al_registro_y_sigue(arrancar, tmp_path):
    def falla():
        raise ValueError("en un clic")
    antes = sys.excepthook
    a = app.Aplicacion([])
    for ms in (0, 10):
        QTimer.singleShot(ms, falla)
    QTimer.singleShot(100, lambda: a.salir())
    assert a.iniciar() == 0
    assert (tmp_path / "registro.log").read_text("utf-8").count("ValueError: en un clic") == 1
    assert sys.excepthook is antes


def test_la_cara_se_recorta_de_su_propio_dibujo():
    cara = icono.cara("shiba", "naranja", 26).toImage()
    original = QImage(str(icono.DIBUJOS / "shiba" / "naranja" / "quieto.png"))
    # Un píxel de la frente, opaco en los dos.
    assert cara.pixelColor(12, 8).alpha() == 255
    assert cara.pixelColor(12, 8) == original.pixelColor(32, 11)


# Juegos y objetos


SOLO = Ajustes(juegos=False, pide_cosas=False, minutos_dormir=120)  # nada por su cuenta


def objetos(a):
    """Los nombres de los objetos que se ven, según sus ventanas."""
    return sorted(v.nombre for v in a.compania.ventanas if v.isVisible())


def objeto(a, nombre):
    return next(o for o in a.compania.juegos.objetos if o.nombre == nombre)


def hasta(a, mundo, listo, segundos=60):
    for _ in range(segundos * 20):
        if listo():
            return
        pasar(a, mundo, 0.05)
    pytest.fail(f"no ocurrió en {segundos} s")


def segundos(a, mundo, cuantos):
    """Pasa el tiempo solo para lo que se mira cada segundo."""
    for _ in range(cuantos):
        mundo.ahora += 1
        a.cada_segundo()


def pedir(a, que):
    """Le entran ganas de algo ahora mismo."""
    a.compania.vida._anterior = None
    a.compania.vida._azar.choice = lambda _: que
    a.compania.vida._resta = 0
    a.cada_segundo()


def clic(a):
    raton(a, QEvent.MouseButtonPress, pulsados=Qt.LeftButton)
    raton(a, QEvent.MouseButtonRelease)


def opciones(i):
    """Cada opción del menú y la actividad que inicia."""
    return dict(zip(Actividad, (
        i.jugar.actions()[1], i.jugar.actions()[0], i.hueso, i.comer, i.beber, i.dormir,
        *i.trucos.actions())))


def test_el_menu_de_juegos_y_trucos(arrancar):
    i = abrir_menu(arrancar(SOLO))
    assert textos(i.jugar) == ["Lanzar la pelota", "Perseguir el cursor", "Esconder un hueso"]
    assert textos(i.trucos) == ["Dar la pata", "Rodar", "Hacerse el muerto"]


@pytest.mark.parametrize("actividad", Actividad)
def test_cada_opcion_del_menu_inicia_su_actividad(arrancar, actividad):
    a = arrancar(replace(SOLO, cama=True))
    opciones(abrir_menu(a))[actividad].trigger()
    assert a.compania.juegos.actividad == actividad
    assert a.temporizador.interval() == 33


def test_escondido_no_se_ofrece_nada(arrancar):
    a = arrancar(SOLO)
    i = abrir_menu(a)
    assert i.comer.isEnabled()
    a.ocultar()
    abrir_menu(a)
    for cosa in (i.jugar, i.trucos, i.comer, i.beber, i.dormir):
        assert not cosa.isEnabled()


def test_con_un_hueso_enterrado_se_ofrece_buscarlo(arrancar, mundo):
    a = arrancar(SOLO)
    abrir_menu(a).hueso.trigger()
    hasta(a, mundo, lambda: a.compania.juegos.actividad is None)
    assert objetos(a) == ["monton"]
    assert abrir_menu(a).hueso.text() == "Buscar el hueso"
    a.icono.hueso.trigger()
    hasta(a, mundo, lambda: a.compania.juegos.actividad is None)
    assert objetos(a) == [] and abrir_menu(a).hueso.text() == "Esconder un hueso"


def test_lo_que_se_pide_en_el_aire_empieza_al_caer(arrancar, mundo):
    a = arrancar(SOLO)
    a.mascota.agarrar()
    a.mascota.mover(600, 300)
    a.mascota.soltar()
    a.compania.empezar(Actividad.PATA)
    pasar(a, mundo, 0.1)
    assert a.compania.juegos.actividad is None
    hasta(a, mundo, lambda: a.mascota.estado == Estado.PATA, 5)


def test_lanzar_la_pelota_con_el_raton(arrancar, mundo):
    a = arrancar(SOLO)
    abrir_menu(a).jugar.actions()[0].trigger()
    pasar(a, mundo, 0.1)
    [ventana] = a.compania.ventanas
    pelota = objeto(a, "pelota")
    inicio = QPointF(pelota.x, pelota.y - 5)

    def raton_en(tipo, punto, boton, pulsados):
        QApplication.sendEvent(ventana, QMouseEvent(
            tipo, QPointF(ventana.mapFromGlobal(punto)), punto, boton, pulsados, Qt.NoModifier))
    raton_en(QEvent.MouseButtonPress, inicio, Qt.LeftButton, Qt.LeftButton)
    for i in range(1, 5):
        mundo.ahora += 0.03
        raton_en(QEvent.MouseMove, inicio - QPointF(20 * i, 30 * i), Qt.NoButton, Qt.LeftButton)
        a.paso()
    assert pelota.agarrada
    raton_en(QEvent.MouseButtonRelease, inicio - QPointF(80, 120), Qt.LeftButton, Qt.NoButton)
    assert not pelota.agarrada
    x = pelota.x
    pasar(a, mundo, 0.1)
    assert pelota.x < x - 30
    hasta(a, mundo, lambda: pelota.en_boca)


def test_jugando_va_a_30_pasos_aunque_este_quieto(arrancar, mundo):
    a = arrancar(SOLO)
    a.compania.empezar(Actividad.PELOTA)
    pasar(a, mundo, 5)
    assert a.mascota.estado == Estado.QUIETO and a.temporizador.interval() == 33
    pasar(a, mundo, 17)
    assert a.temporizador.interval() == 100


def test_dormido_con_la_cama_a_la_vista_sigue_a_4_pasos(arrancar, mundo):
    a = arrancar(replace(SOLO, cama=True))
    a.mascota.agarrar()
    a.mascota.mover(a._area.width() * 0.9, 9999)
    a.mascota.soltar()
    pasar(a, mundo, 0.1)
    a.mascota.dormir()
    pasar(a, mundo, 1)
    assert a.temporizador.interval() == 250 and objetos(a) == ["cama"]


def volando(a, mundo):
    a.compania.empezar(Actividad.PELOTA)
    pasar(a, mundo, 0.1)
    a.compania.juegos.lanzar_pelota(200, -900)
    pasar(a, mundo, 0.1)
    assert objetos(a) == ["cama", "pelota"]


def completa(a, mundo):
    mundo.pantalla_completa = True
    a.cada_segundo()


def volver(a, mundo):
    mundo.pantalla_completa = False
    a.mostrar()


@pytest.mark.parametrize("esconder", [
    lambda a, mundo: a.ocultar(), lambda a, mundo: a.poner_no_molestar(True), completa,
], ids=["ocultar", "no_molestar", "pantalla_completa"])
def test_al_esconderse_se_van_las_cosas_y_al_volver_solo_queda_la_cama(
        arrancar, mundo, esconder):
    a = arrancar(replace(SOLO, cama=True))
    volando(a, mundo)
    objeto(a, "pelota").agarrada = True
    esconder(a, mundo)
    assert not a.ventana.isVisible() and a.compania.ventanas == []
    assert a.compania.juegos.actividad is None and a.mascota.ocupado is False
    volver(a, mundo)
    assert a.ventana.isVisible() and objetos(a) == ["cama"]
    assert a.compania.juegos.actividad is None


@pytest.mark.parametrize("opcion", ["comer", "dormir"])
def test_si_se_esconde_con_el_menu_abierto_la_opcion_ya_no_vale(arrancar, mundo, opcion):
    a = arrancar(replace(SOLO, cama=True))
    i = abrir_menu(a)
    completa(a, mundo)
    getattr(i, opcion).trigger()
    assert a.compania.juegos.actividad is None
    volver(a, mundo)
    pasar(a, mundo, 0.1)
    assert a.compania.juegos.actividad is None and objetos(a) == ["cama"]


def test_los_objetos_no_salen_antes_que_el_perrito(arrancar, mundo):
    a = arrancar(replace(SOLO, cama=True))
    a.ocultar()
    a.paso()  # uno que llegue tarde
    a.aplicar(replace(a.ajustes, cama_x=0.2))
    assert a.compania.ventanas == []


def test_al_salir_no_queda_ninguna_ventana(arrancar, mundo, qapp):
    a = arrancar(replace(SOLO, cama=True))
    volando(a, mundo)
    a.abrir_ajustes()
    a.cerrar()
    a.mostrar()
    assert [v for v in qapp.topLevelWidgets() if v.isVisible()] == []


def test_otra_copia_a_mitad_de_un_juego_no_lo_corta(arrancar, mundo):
    a = arrancar(SOLO)
    a.compania.empezar(Actividad.PELOTA)
    a.mostrar()
    assert a.compania.juegos.actividad == Actividad.PELOTA


def test_las_ventanas_de_los_objetos_son_propias(arrancar, mundo):
    a = arrancar(replace(SOLO, cama=True))
    volando(a, mundo)
    pasar(a, mundo, 0.3)
    a.cada_segundo()
    suyas = {int(v.winId()) for v in a.compania.ventanas}
    assert len(suyas) == 2
    assert suyas < mundo.excluidas and suyas < mundo.excluidas_completa


def test_al_cambiar_de_perro_el_juego_sigue_en_la_boca_nueva(arrancar, mundo):
    a = arrancar(SOLO)
    a.compania.empezar(Actividad.HUESO)
    pasar(a, mundo, 0.1)
    a.aplicar(replace(a.ajustes, raza="salchicha", color="negro_y_fuego"))
    [ventana] = a.compania.ventanas
    assert a.compania.juegos.actividad == Actividad.HUESO and a.mascota.raza == "salchicha"
    assert ventana._boca == leer_boca("salchicha") != leer_boca("shiba")
    assert a.ventana.geometry().intersects(ventana.geometry())


def test_cambiar_de_tamano_a_mitad_de_un_juego(arrancar, mundo):
    a = arrancar(replace(SOLO, cama=True))
    volando(a, mundo)
    for tamano in (3, 1):
        a.aplicar(replace(a.ajustes, tamano=tamano))
        assert {v.nombre: v.width() for v in a.compania.ventanas} == {
            "cama": 56 * tamano, "pelota": 12 * tamano}
    assert a.compania.juegos.actividad == Actividad.PELOTA


def test_restablecer_los_ajustes_recoge_la_cama_y_no_corta_el_juego(arrancar, mundo):
    a = arrancar(replace(SOLO, cama=True, tamano=3))
    volando(a, mundo)
    a.aplicar(Ajustes())
    assert objetos(a) == ["pelota"] and a.compania.juegos.actividad == Actividad.PELOTA


def test_si_encoge_la_pantalla_todo_queda_dentro(arrancar, mundo, monkeypatch):
    a = arrancar(replace(SOLO, cama=True, cama_x=1.0))
    volando(a, mundo)
    zona = QRect(0, 0, 800, 500)
    monkeypatch.setattr(a, "_zona", lambda: zona)
    pasar(a, mundo, 0.1)
    assert len(a.compania.ventanas) == 2
    for v in (a.ventana, *a.compania.ventanas):
        assert zona.contains(v.geometry())


@pytest.mark.parametrize("cuando", ["siempre", "a_medias"])
def test_un_fallo_en_los_juegos_se_apunta_y_el_perrito_sigue(
        arrancar, mundo, monkeypatch, caplog, cuando):
    a = arrancar(replace(SOLO, paseo="mucho"))
    a.compania.empezar(Actividad.COMER)
    pasar(a, mundo, 0.2)

    def falla(*_):
        raise RuntimeError("juego roto")
    monkeypatch.setattr(a.compania.juegos,
                        "avanzar" if cuando == "siempre" else "_seguir_guion", falla)
    pasar(a, mundo, 40)
    assert caplog.text.count("juego roto") == 2  # el mensaje y su traza, una vez
    assert a.mascota.ocupado is False and a.mascota.andado > 0
    assert a.ventana.isVisible() and objetos(a) == []


def test_un_objeto_sin_dibujo_se_apunta_una_vez_y_se_sigue_sin_el(
        arrancar, mundo, monkeypatch, caplog):
    a = arrancar(replace(SOLO, cama=True))
    pasar(a, mundo, 0.1)
    original = compania.VentanaObjeto

    def sin_cuenco(objeto, *resto):
        if objeto.nombre == "cuenco_comida":
            raise ValueError("cuenco_comida.png falta")
        return original(objeto, *resto)
    monkeypatch.setattr(compania, "VentanaObjeto", sin_cuenco)
    for _ in range(2):
        a.compania.empezar(Actividad.COMER)
        pasar(a, mundo, 0.3)
        assert a.mascota.estado == Estado.COMER and objetos(a) == ["cama"]
        pasar(a, mundo, 7)
    assert caplog.text.count("cuenco_comida.png falta") == 2  # el mensaje y su traza


def test_cada_cosa_se_ordena_detras_o_delante_del_perrito(arrancar, mundo, monkeypatch):
    ordenes = []
    monkeypatch.setattr(compania, "ordenar", lambda *a: ordenes.append(a))
    a = arrancar(replace(SOLO, cama=True))
    volando(a, mundo)
    hwnd = {v.nombre: int(v.winId()) for v in a.compania.ventanas}
    assert ordenes[-1] == ([hwnd["cama"]], int(a.ventana.winId()), [hwnd["pelota"]])
    cuantas = len(ordenes)
    pasar(a, mundo, 0.5)
    assert len(ordenes) == cuantas  # no en cada paso
    clic(a)
    assert len(ordenes) == cuantas + 1
    a.cada_segundo()
    assert len(ordenes) == cuantas + 2


# Lo que hace por su cuenta


def paseos(a, veces=400):
    return [a.mascota.al_pasear() and a.compania.juegos.actividad for _ in range(veces)]


def test_uno_de_cada_cuatro_paseos_es_un_juego(arrancar):
    a = arrancar(replace(SOLO, juegos=True))
    a.compania._azar.seed(1)
    hechos = paseos(a)
    assert {h for h in hechos if h} == {Actividad.CURSOR, Actividad.HUESO}
    assert 70 <= sum(map(bool, hechos)) <= 130


def test_sin_jugar_por_su_cuenta_solo_pasea(arrancar):
    a = arrancar(SOLO)
    assert not any(paseos(a))
    assert a.compania.juegos.actividad is None


def test_un_fallo_al_elegir_juego_no_le_quita_el_paseo(arrancar, mundo, monkeypatch, caplog):
    a = arrancar(replace(SOLO, juegos=True, paseo="mucho"))

    def falla(*_, **__):
        raise RuntimeError("sin suerte")
    monkeypatch.setattr(a.compania.juegos, "empezar", falla)
    a.compania._azar.random = lambda: 0.0
    pasar(a, mundo, 120)
    assert a.mascota.andado > 0 and "sin suerte" in caplog.text


# Cama


def en_la_cama(a):
    return a.mascota.estado == Estado.DORMIR and a.mascota.x == pytest.approx(
        a._area.x() + a.ajustes.cama_x * a._area.width(), abs=1)


def test_al_dormirse_va_antes_a_la_cama(arrancar, mundo):
    a = arrancar(replace(SOLO, cama=True, cama_x=0.7, minutos_dormir=1, paseo="poco"))
    hasta(a, mundo, lambda: a.compania.juegos.actividad == Actividad.CAMA, 65)
    assert a.mascota.estado == Estado.CAMINAR
    hasta(a, mundo, lambda: en_la_cama(a))
    pasar(a, mundo, 60)
    assert en_la_cama(a) and a.compania.juegos.actividad is None


def test_mandarlo_a_dormir_con_cama_lo_lleva_a_ella(arrancar, mundo):
    a = arrancar(replace(SOLO, cama=True, cama_x=0.6))
    abrir_menu(a).dormir.trigger()
    assert a.mascota.estado == Estado.CAMINAR
    hasta(a, mundo, lambda: en_la_cama(a))
    abrir_menu(a).dormir.trigger()
    pasar(a, mundo, 1)
    assert a.mascota.estado != Estado.DORMIR


def test_si_se_duerme_en_una_ventana_baja_a_la_cama(arrancar, mundo):
    a = arrancar(replace(SOLO, cama=True, cama_x=0.5))
    mundo.ventanas = [Ventana(7, Rect(200, 500, 800, 300))]
    a.mascota.agarrar()
    a.mascota.mover(600, 480)
    pasar(a, mundo, 0.3)
    a.mascota.soltar()
    pasar(a, mundo, 1)
    assert a.mascota.y == 500
    a.mascota.dormir()
    hasta(a, mundo, lambda: en_la_cama(a))
    assert a.mascota.y == a._area.y() + a._area.height()


def test_si_no_llega_a_la_cama_se_duerme_donde_este(arrancar, mundo, monkeypatch):
    monkeypatch.setattr("darchenco.juegos.LIMITE_PASO", 0.5)
    a = arrancar(replace(SOLO, cama=True, cama_x=1.0, velocidad=20))
    a.mascota.dormir()
    pasar(a, mundo, 1)
    assert a.mascota.estado == Estado.DORMIR and not en_la_cama(a)
    x = a.mascota.x
    pasar(a, mundo, 30)
    assert a.mascota.estado == Estado.DORMIR and a.mascota.x == x


def test_ensenar_durmiendo_no_lo_manda_a_la_cama(arrancar, mundo):
    a = arrancar(replace(SOLO, cama=True))
    a.icono.animaciones.actions()[list(Estado).index(Estado.DORMIR)].trigger()
    pasar(a, mundo, 1)
    assert a.mascota.estado == Estado.DORMIR and a.compania.juegos.actividad is None


# Humor, horario y peticiones


@pytest.mark.parametrize("que, estado", [
    (Actividad.COMER, Estado.COMER), (Actividad.BEBER, Estado.BEBER), (Actividad.PELOTA, None)])
def test_un_clic_atiende_lo_que_pide(darchenco, mundo, que, estado):
    pedir(darchenco, que)
    assert darchenco.globo.isVisible() and darchenco.globo.texto == compania.FRASES[que]
    clic(darchenco)
    pasar(darchenco, mundo, 0.1)
    assert darchenco.compania.juegos.actividad == que
    assert estado in (None, darchenco.mascota.estado)
    assert darchenco.compania.vida.peticion is None and not darchenco.globo.isVisible()


def test_darselo_desde_el_menu_tambien_atiende_la_peticion(darchenco):
    pedir(darchenco, Actividad.COMER)
    abrir_menu(darchenco).beber.trigger()
    assert darchenco.compania.vida.peticion == Actividad.COMER
    darchenco.icono.comer.trigger()
    assert darchenco.compania.vida.peticion is None


def test_no_pide_lo_que_ya_esta_haciendo(darchenco):
    darchenco.globo.hide()
    darchenco.compania.empezar(Actividad.PELOTA)
    pedir(darchenco, Actividad.PELOTA)
    assert darchenco.compania.vida.peticion is None and not darchenco.globo.isVisible()


@pytest.mark.parametrize("cambio", [{"globo": False}, {"pide_cosas": False}])
def test_sin_globo_o_sin_pedir_cosas_no_hay_peticion(arrancar, mundo, cambio):
    a = arrancar(replace(Ajustes(), **cambio))
    a.globo.hide()
    pedir(a, Actividad.COMER)
    assert a.compania.vida.peticion is None and not a.globo.isVisible()
    clic(a)
    assert a.compania.juegos.actividad is None


def test_apagar_las_peticiones_olvida_la_pendiente(darchenco):
    pedir(darchenco, Actividad.COMER)
    darchenco.aplicar(replace(darchenco.ajustes, pide_cosas=False))
    darchenco.cada_segundo()
    assert darchenco.compania.vida.peticion is None


def test_no_molestar_no_deja_pedir_nada(darchenco, mundo):
    darchenco.poner_no_molestar(True)
    segundos(darchenco, mundo, 3 * 3600)
    assert darchenco.compania.vida.peticion is None and not darchenco.globo.isVisible()


def test_escondido_el_tiempo_corre_una_sola_vez(darchenco, mundo, monkeypatch):
    pasados = []
    monkeypatch.setattr(darchenco.compania.vida, "avanzar",
                        lambda dt, despierto, visible: pasados.append((dt, despierto, visible)))
    pasar(darchenco, mundo, 1)
    assert pasados == []  # los pasos no cuentan
    darchenco.ocultar()
    segundos(darchenco, mundo, 2)
    assert pasados == [(pytest.approx(2), True, False), (pytest.approx(1), True, False)]


def test_los_puntos_de_humor(arrancar, mundo):
    a = arrancar(SOLO)
    vida = a.compania.vida
    vida.humor = 10
    clic(a)
    assert vida.humor == 15
    a.ventana.caricia.emit()
    assert vida.humor == 30
    a.compania.empezar(Actividad.COMER)
    pasar(a, mundo, 1)
    assert vida.humor == 30  # al acabar bien, y no antes
    hasta(a, mundo, lambda: a.compania.juegos.actividad is None)
    assert vida.humor == 50
    a.compania.empezar(Actividad.PATA)
    hasta(a, mundo, lambda: a.compania.juegos.actividad is None)
    assert vida.humor == 50  # un truco no es un juego
    a.compania.empezar(Actividad.COMER)
    pasar(a, mundo, 1)
    a.mascota.agarrar()
    pasar(a, mundo, 1)
    assert vida.humor == 50


@pytest.mark.parametrize("hora, activo, espera", [
    (12, True, (1.2, 1.0)), (23, True, (0.6, 2.0)), (23, False, (1.0, 1.0))])
def test_de_noche_mas_tranquilo(arrancar, mundo, hora, activo, espera):
    mundo.hora = hora
    a = arrancar(replace(SOLO, dia_noche=activo))
    assert (a.mascota.energia, a.mascota.sopor) == espera


def test_triste_se_acerca_al_puntero_sin_taparlo_y_mira(arrancar, mundo):
    a = arrancar(SOLO)
    a.compania.vida.humor = 10
    mundo.puntero = (a.mascota.x - 400, 300.0)
    a.cada_segundo()
    assert a.mascota.estado == Estado.CAMINAR and a.compania.juegos.actividad is None
    hasta(a, mundo, lambda: a.mascota.estado != Estado.CAMINAR)
    pasar(a, mundo, 0.1)
    assert a.mascota.estado == Estado.MIRAR and a.mascota.direccion == -1
    lado = a.mascota.lado
    assert lado / 2 < a.mascota.x - mundo.puntero[0] <= lado + 1
    pasar(a, mundo, 10)
    segundos(a, mundo, 60)
    assert a.mascota.estado != Estado.CAMINAR  # como mucho cada media hora


def test_si_no_esta_libre_no_gasta_la_vez_de_los_mimos(arrancar, mundo):
    a = arrancar(SOLO)
    a.compania.vida.humor = 10
    a.compania.empezar(Actividad.COMER)
    a.cada_segundo()
    a.compania.juegos.parar()
    a.mascota.dormir()
    a.cada_segundo()
    assert a.mascota.estado == Estado.DORMIR
    a.ocultar()
    a.cada_segundo()
    a.mascota.clic()
    a.mostrar()
    pasar(a, mundo, 2)
    a.cada_segundo()
    assert a.mascota.estado == Estado.CAMINAR


def test_un_clic_por_el_camino_corta_los_mimos(arrancar, mundo):
    a = arrancar(SOLO)
    a.compania.vida.humor = 10
    a.cada_segundo()
    pasar(a, mundo, 0.3)
    clic(a)
    pasar(a, mundo, 1.6)
    assert a.mascota.estado not in (Estado.CAMINAR, Estado.MIRAR)


# Sus ajustes


@pytest.mark.parametrize("campo, casilla, texto", [
    ("juegos", "juegos", "Juega por su cuenta"),
    ("pide_cosas", "pide_cosas", "Pide cosas de vez en cuando"),
    ("dia_noche", "dia_noche", "Más tranquilo de noche"),
    ("cama", "cama", "Tiene cama"),
])
def test_cada_casilla_nueva_se_ve_y_se_guarda(darchenco, ajustes_abiertos, campo, casilla, texto):
    control = getattr(ajustes_abiertos, casilla)
    assert control.isVisibleTo(ajustes_abiertos) and control.text() == texto
    assert control.isChecked() is getattr(Ajustes(), campo)
    control.click()
    assert getattr(cargar(), campo) is not getattr(Ajustes(), campo)
    assert control.isChecked() is getattr(cargar(), campo)


def test_la_cama_se_pone_se_mueve_y_se_quita_desde_los_ajustes(darchenco, ajustes_abiertos):
    p = ajustes_abiertos
    assert not p.sitio_cama.isEnabled() and p.sitio_cama.value() == 90
    p.cama.click()
    assert objetos(darchenco) == ["cama"] and p.sitio_cama.isEnabled()
    p.sitio_cama.setValue(25)
    assert cargar().cama_x == 0.25
    [ventana] = darchenco.compania.ventanas
    centro = ventana.x() + ventana.width() / 2
    assert centro == pytest.approx(darchenco._area.width() * 0.25, abs=1)
    p.cama.click()
    assert objetos(darchenco) == []


def test_abrir_los_ajustes_no_cambia_el_sitio_de_la_cama(arrancar):
    a = arrancar(Ajustes(cama=True, cama_x=0.333))
    a.abrir_ajustes()
    a.panel.velocidad.setValue(100)
    assert cargar().cama_x == 0.333


# Sin que nadie le haga caso, con los ajustes de fábrica


def sin_tocarlo(a, mundo, segundos, dt=0.1):
    """Pasa ese tiempo como en el programa, con lo de cada paso y lo de cada segundo."""
    for n in range(round(segundos / dt)):
        mundo.ahora += dt
        a.paso()
        if n % round(1 / dt) == 0:
            a.cada_segundo()
        yield (n + 1) * dt


def de_fabrica(arrancar, semilla, **cambios):
    a = arrancar(replace(Ajustes(), **cambios))
    for azar in (a.mascota._azar, a.compania._azar):
        azar.seed(semilla)
    return a


def dormido(a):
    return a.mascota.estado == Estado.DORMIR and not a.mascota.mostrando


UNA_ACTIVIDAD = 60


@pytest.mark.parametrize("raza, color, hora, minutos", [
    ("shiba", "naranja", 12, 10), ("shiba", "naranja", 23, 5),
    ("husky", "gris", 12, 10 / 0.6), ("husky", "gris", 23, 5 / 0.6)])
@pytest.mark.parametrize("semilla", [1, 2])
def test_de_fabrica_se_duerme_a_su_hora_aunque_juegue_solo(
        arrancar, mundo, raza, color, hora, minutos, semilla):
    mundo.hora = hora
    a = de_fabrica(arrancar, semilla, raza=raza, color=color)
    jugadas = set()
    for t in sin_tocarlo(a, mundo, minutos * 60 + UNA_ACTIVIDAD):
        jugadas.add(a.compania.juegos.actividad)
        if dormido(a):
            break
    assert dormido(a) and t >= minutos * 60 - 1
    if hora == 12:
        assert jugadas & {Actividad.CURSOR, Actividad.HUESO}  # si no, no prueba nada


@pytest.mark.parametrize("raza, color, minutos", [
    ("shiba", "naranja", 10), ("husky", "gris", 10 / 0.6)])
def test_de_fabrica_con_cama_acaba_en_ella(arrancar, mundo, raza, color, minutos):
    a = de_fabrica(arrancar, 1, raza=raza, color=color, cama=True, cama_x=0.6)
    for _ in sin_tocarlo(a, mundo, minutos * 60 + 2 * UNA_ACTIVIDAD):
        pass
    assert en_la_cama(a)


def test_de_fabrica_en_dos_horas_baja_el_humor(arrancar, mundo):
    a = de_fabrica(arrancar, 1, minutos_dormir=120)
    for _ in sin_tocarlo(a, mundo, 2 * 3600):
        pass
    assert a.compania.vida.humor == pytest.approx(60 - 12, abs=1)


@pytest.mark.parametrize("pedido, humor", [(True, 80), (False, 60)])
def test_solo_alegra_el_juego_que_se_le_pide(darchenco, mundo, pedido, humor):
    if pedido:
        darchenco.compania.empezar(Actividad.HUESO)
    else:
        darchenco.compania._azar.random = lambda: 0.0
        darchenco.compania._azar.choice = lambda _: Actividad.HUESO
        assert darchenco.mascota.al_pasear()
    hasta(darchenco, mundo, lambda: darchenco.compania.juegos.actividad is None)
    assert darchenco.compania.vida.humor == pytest.approx(humor, abs=0.1)


@pytest.mark.parametrize("gesto", ["clic", "acariciar"])
@pytest.mark.parametrize("pedida", [False, True])
def test_hacerle_caso_de_camino_a_la_cama(arrancar, mundo, gesto, pedida):
    a = arrancar(Ajustes(cama=True, cama_x=1.0))
    if pedida:
        abrir_menu(a).dormir.trigger()
    else:
        a.mascota.dormir()  # le ha entrado sueño
    pasar(a, mundo, 0.5)
    assert a.compania.juegos.actividad == Actividad.CAMA
    getattr(a.mascota, gesto)()
    pasar(a, mundo, 0.1)
    assert a.mascota.estado == Estado.FELIZ  # en los dos casos se le nota
    pasar(a, mundo, 4)
    assert (a.compania.juegos.actividad == Actividad.CAMA) is pedida
    assert a.mascota.estado != Estado.DORMIR


def test_un_clic_en_un_juego_que_se_le_pidio_no_atiende_lo_que_pide(darchenco, mundo):
    darchenco.compania.empezar(Actividad.PELOTA)
    pasar(darchenco, mundo, 0.2)
    pedir(darchenco, Actividad.COMER)
    clic(darchenco)
    pasar(darchenco, mundo, 0.1)
    assert darchenco.compania.juegos.actividad == Actividad.PELOTA
    assert darchenco.compania.vida.peticion == Actividad.COMER
    hasta(darchenco, mundo, lambda: darchenco.compania.juegos.actividad is None)
    clic(darchenco)
    assert darchenco.compania.juegos.actividad == Actividad.COMER


def test_un_clic_en_un_juego_suyo_si_atiende_lo_que_pide(darchenco, mundo):
    assert darchenco.compania.juegos.empezar(Actividad.HUESO, pedida=False)
    pasar(darchenco, mundo, 0.2)
    pedir(darchenco, Actividad.COMER)
    clic(darchenco)
    assert darchenco.compania.juegos.actividad == Actividad.COMER


def test_ensenar_durmiendo_no_acaba_el_juego(darchenco, mundo):
    darchenco.compania.empezar(Actividad.PELOTA)
    pasar(darchenco, mundo, 0.5)
    darchenco.icono.animaciones.actions()[list(Estado).index(Estado.DORMIR)].trigger()
    pasar(darchenco, mundo, 1)
    assert darchenco.mascota.estado == Estado.DORMIR
    assert darchenco.compania.juegos.actividad == Actividad.PELOTA
    assert abrir_menu(darchenco).dormir.text() == "Dormir"  # solo lo enseña
    pasar(darchenco, mundo, 3)
    assert darchenco.mascota.estado == Estado.QUIETO
    assert darchenco.compania.juegos.actividad == Actividad.PELOTA


def test_una_sola_opcion_para_dormir(darchenco, mundo):
    i = abrir_menu(darchenco)
    assert i.dormir.text() == "Dormir"
    darchenco.aplicar(Ajustes(cama=True, cama_x=0.5))
    assert abrir_menu(darchenco).dormir.text() == "A la cama"
    i.dormir.trigger()
    hasta(darchenco, mundo, lambda: dormido(darchenco))
    assert abrir_menu(darchenco).dormir.text() == "Despertar"
    assert not {"Dormir", "A la cama"} & set(textos(i.menu))


@pytest.mark.parametrize("x, y", [(400, 3000), (-900, 300), (9000, 300)],
                         ids=["barra", "izquierda", "derecha"])
def test_la_pelota_en_la_mano_no_se_mueve_fuera_de_la_zona(darchenco, mundo, x, y):
    darchenco.compania.empezar(Actividad.PELOTA)
    pasar(darchenco, mundo, 0.1)
    [ventana] = darchenco.compania.ventanas
    pelota = objeto(darchenco, "pelota")

    def raton_en(tipo, punto, boton, pulsados):
        QApplication.sendEvent(ventana, QMouseEvent(
            tipo, QPointF(ventana.mapFromGlobal(punto)), punto, boton, pulsados, Qt.NoModifier))
    raton_en(QEvent.MouseButtonPress, QPointF(pelota.x, pelota.y), Qt.LeftButton, Qt.LeftButton)
    raton_en(QEvent.MouseMove, QPointF(x, y), Qt.NoButton, Qt.LeftButton)
    sitio = ventana.pos()
    for _ in range(3):
        pasar(darchenco, mundo, 0.05)
        assert ventana.pos() == sitio and (pelota.x, pelota.y) == (x, y)
    raton_en(QEvent.MouseButtonRelease, QPointF(x, y), Qt.LeftButton, Qt.NoButton)
    pasar(darchenco, mundo, 0.05)
    assert darchenco._area.contains(ventana.geometry())


@pytest.mark.parametrize("enterrado", [False, True])
def test_la_tierra_salta_solo_mientras_escarba(darchenco, mundo, enterrado):
    a = darchenco
    if enterrado:
        a.compania.empezar(Actividad.HUESO)
        hasta(a, mundo, lambda: a.compania.juegos.actividad is None)
    a.compania.empezar(Actividad.HUESO)
    vistos = set()
    while a.compania.juegos.actividad:
        pasar(a, mundo, 0.05)
        assert ("tierra" in objetos(a)) is (a.mascota.estado == Estado.ESCARBAR)
        if "tierra" in objetos(a):
            assert "monton" in objetos(a)
            [tierra] = [v for v in a.compania.ventanas if v.nombre == "tierra"]
            assert tierra.fotograma == a.ventana.fotograma
            vistos.add(tierra.fotograma)
    assert vistos == {0, 1, 2, 3}


def test_un_clic_mientras_escarba_quita_la_tierra_y_luego_vuelve(darchenco, mundo):
    a = darchenco
    a.compania.empezar(Actividad.HUESO)
    hasta(a, mundo, lambda: a.mascota.estado == Estado.ESCARBAR)
    clic(a)
    pasar(a, mundo, 0.1)
    assert a.mascota.estado == Estado.FELIZ and "tierra" not in objetos(a)
    hasta(a, mundo, lambda: "tierra" in objetos(a), 3)


def test_ensenar_escarbar_no_levanta_tierra(darchenco, mundo):
    darchenco.icono.animaciones.actions()[list(Estado).index(Estado.ESCARBAR)].trigger()
    pasar(darchenco, mundo, 0.2)
    assert darchenco.mascota.estado == Estado.ESCARBAR and objetos(darchenco) == []
