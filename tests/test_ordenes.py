from datetime import datetime

import pytest

from darchenco.habla import ordenes
from darchenco.habla.asistente import contestar
from darchenco.habla.cerebro import CerebroNoDisponible

AHORA = datetime(2026, 12, 25, 15, 30)


class Falso:
    def __init__(self):
        self.hecho = []

    def tecla(self, codigo):
        self.hecho.append(("tecla", codigo))

    def abrir(self, que):
        self.hecho.append(("abrir", que))

    def programas(self):
        return {"google chrome": "chrome.lnk", "spotify": "spotify.lnk",
                "desinstalar spotify": "malo.lnk", "steam": "steam.lnk"}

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
