from datetime import datetime

import pytest

from darchenco.habla import avisos, ordenes
from darchenco.habla.asistente import afinar, contestar
from darchenco.habla.cerebro import CerebroNoDisponible

AHORA = datetime(2026, 12, 25, 15, 30)


class Falso:
    def __init__(self):
        self.hecho = []
        self.colocadas = []
        self.minimizadas = []

    def tecla(self, codigo):
        self.hecho.append(("tecla", codigo))

    def abrir(self, que):
        self.hecho.append(("abrir", que))

    def programas(self, de_nuevo=False):
        return {"google chrome": "chrome.lnk", "spotify": "spotify.lnk",
                "desinstalar spotify": "malo.lnk", "steam": "steam.lnk",
                "adobe premiere pro": "premiere", "whatsapp": "whatsapp"}

    def lanzar(self, identificador):
        self.hecho.append(("abrir", identificador))

    def ventanas(self):
        return [(1, "Canción - Spotify Premium", "Spotify"), (2, "Gmail - Google Chrome", "chrome"),
                (3, "carta.docx - Word", "WINWORD"), (4, "Steam", "steamwebhelper")]

    def cerrar(self, hwnd):
        self.hecho.append(("cerrar", hwnd))

    def colocar(self, hwnd, como):
        self.colocadas.append((hwnd, como))

    def ventana_activa(self):
        return 9

    def ciudad(self):
        return self.mi_ciudad

    mi_ciudad = "Medellín"

    @property
    def agenda(self):
        if not hasattr(self, "_agenda"):
            self._agenda = avisos.Agenda()
        return self._agenda

    def poner_ciudad(self, ciudad):
        self.hecho.append(("ciudad", ciudad))

    def clima(self, ciudad, manana):
        return f"{ciudad}:{manana}"

    def bloquear(self):
        self.hecho.append(("bloquear", None))

    def estado(self):
        return "Todo bien."


@pytest.mark.parametrize("frase, respuesta", [
    ("¿Qué hora es?", "Son las 3 y media de la tarde."),
    ("Dime la hora, por favor.", "Son las 3 y media de la tarde."),
    ("¿Qué día es hoy?", "Hoy es viernes 25 de diciembre de 2026."),
    ("¿Cómo está el PC?", "Todo bien."),
    ("¿Cómo estás? ¿Cómo está el equipo?", "Todo bien."),
])
def test_contesta_datos(frase, respuesta):
    assert ordenes.atender(frase, Falso(), AHORA) == respuesta


@pytest.mark.parametrize("frase, hecho", [
    ("Sube el volumen.", [("tecla", 0xAF)] * 5),
    ("su el volumen", [("tecla", 0xAF)] * 5),
    ("Bájale al volumen un poco", [("tecla", 0xAE)] * 5),
    ("Silencia el sonido", [("tecla", 0xAD)]),
    ("Pausa la música", [("tecla", 0xB3)]),
    ("Siguiente canción", [("tecla", 0xB0)]),
    ("Abre Spotify.", [("abrir", "spotify.lnk")]),
    ("Puedes abrir el navegador", [("abrir", "chrome.lnk")]),
    ("Abre YouTube", [("abrir", "https://www.youtube.com")]),
    ("Busca recetas de arroz", [("abrir", "https://www.google.com/search?q=recetas+de+arroz")]),
    ("Bloquea el computador", [("bloquear", None)]),
])
def test_hace_las_ordenes(frase, hecho):
    sistema = Falso()
    assert ordenes.atender(frase, sistema, AHORA)
    assert sistema.hecho == hecho


@pytest.mark.parametrize("frase", [
    "¿Por qué sube el volumen de ventas?", "Cuéntame un chiste", "Ayer abrieron el parque",
    "Me gusta la siguiente idea que tuve", "¿Qué opinas de la hora de dormir?"])
def test_una_charla_no_toca_nada(frase):
    sistema = Falso()
    assert ordenes.atender(frase, sistema, AHORA) is None
    assert sistema.hecho == []


def test_programa_que_no_esta():
    sistema = Falso()
    assert "No encuentro" in ordenes.atender("Abre Photoshop", sistema, AHORA)
    assert sistema.hecho == []


def test_si_no_es_orden_contesta_la_ia():
    mensajes = [{"role": "user", "content": "Cuéntame algo"}]
    assert list(contestar(mensajes, Falso(), lambda m: iter(["Hola."]))) == ["Hola."]


def test_sin_ollama_lo_dice():
    def caido(mensajes):
        raise CerebroNoDisponible("Ollama no está abierto")
        yield

    mensajes = [{"role": "user", "content": "Cuéntame algo"}]
    assert "Ollama" in "".join(contestar(mensajes, Falso(), caido))


@pytest.mark.parametrize("frase, hecho", [
    ("Abre espotifai", [("abrir", "spotify.lnk")]),
    ("Abre un blog de notas", [("abrir", "notepad.exe")]),
    ("Abre Premiere", [("abrir", "premiere")]),
    ("Abre el programa de WhatsApp", [("abrir", "whatsapp")]),
    ("Cierra Spotify", [("cerrar", 1)]),
    ("Cierra el navegador", [("cerrar", 2)]),
    ("Cierra Word", [("cerrar", 3)]),
    ("Cierra Steam", [("cerrar", 4)]),
    ("Cierra la ventana", [("cerrar", 1)]),  # la activa no está en la lista: la de encima
    ("Cierra Photoshop", []),
    ("Mi ciudad es Bogotá", [("ciudad", "Bogota")]),
])
def test_programas_y_ciudad(frase, hecho):
    sistema = Falso()
    assert ordenes.atender(frase, sistema, AHORA)
    assert sistema.hecho == hecho


@pytest.mark.parametrize("frase, respuesta", [
    ("¿Qué clima hace?", "Medellín:False"),
    ("¿Cómo está el clima en Cali?", "Cali:False"),
    ("¿Va a llover mañana?", "Medellín:True"),
    ("¿Qué tiempo hará mañana en Bogotá?", "Bogota:True"),
    ("Dime el clima", "Medellín:False"),
])
def test_clima(frase, respuesta):
    assert ordenes.atender(frase, Falso(), AHORA) == respuesta


@pytest.mark.parametrize("frase", ["¿Cuánto tiempo llevas aquí?", "El clima laboral es bueno",
                                   "¿Qué temperatura tiene el procesador?"])
def test_no_es_el_clima(frase):
    assert ordenes.atender(frase, Falso(), AHORA) is None


@pytest.mark.parametrize("oido, dirigida, sirve, final", [
    ("Darchenco, sube el volumen", False, True, "Darchenco, sube el volumen"),
    ("Darchenco, su pon algo", False, False, "Darchenco, afinado"),
    ("La tele habla sola", False, False, "La tele habla sola"),
    ("y ahora qué", True, False, "Darchenco, afinado"),
])
def test_afinar(oido, dirigida, sirve, final):
    assert afinar(oido, b"", lambda a: "Darchenco, afinado", dirigida, lambda f: sirve) == final


def test_se_entiende_sin_hacer_nada():
    sistema = Falso()
    assert ordenes.se_entiende("cierra Spotify", ordenes.Sondeo(sistema)) is not None
    assert not ordenes.se_entiende("cuéntame algo", sistema)
    assert sistema.hecho == []
