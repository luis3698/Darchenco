from datetime import datetime, timedelta

import pytest

from darchenco import equipo
from darchenco.habla import avisos, ordenes

AHORA = datetime(2026, 12, 25, 15, 30)


def pedir(frase, agenda):
    class Sistema:
        pass

    Sistema.agenda = agenda
    return ordenes.atender(frase, Sistema(), AHORA)


@pytest.mark.parametrize("frase, segundos, tipo, texto", [
    ("Pon un temporizador de 10 minutos", 600, "temporizador", ""),
    ("Temporizador de treinta segundos.", 30, "temporizador", ""),
    ("Pon un temporizador de una hora y media", 5400, "temporizador", ""),
    ("Temporizador de media hora", 1800, "temporizador", ""),
    ("Temporizador de dos minutos y medio", 150, "temporizador", ""),
    ("Pun un cronometro de 30 segundos.", 30, "temporizador", ""),
    ("os pone un temporizador de 10 minutos.", 600, "temporizador", ""),
    ("procuérdame en 20 minutos sacar la basura.", 1200, "recordatorio", "sacar la basura"),
    ("espome una alarma a las 7 de la mañana.", 55800, "alarma", ""),
    ("despierta me mañana a la 6 y media.", 54000, "alarma", ""),
    ("Avísame en cinco minutos", 300, "temporizador", ""),
    ("Recuérdame en 20 minutos que saque la basura", 1200, "recordatorio", "saque la basura"),
    ("Recuérdame llamar a mamá a las 8 de la noche", 16200, "recordatorio", "llamar a mamá"),
    ("Recuérdame a las 4 revisar el horno", 1800, "recordatorio", "revisar el horno"),
    ("Pon una alarma a las 7 de la mañana", 55800, "alarma", ""),
    ("Despiértame mañana a las 6 y media", 54000, "alarma", ""),
    ("Pon una alarma a las 15:45", 900, "alarma", ""),
])
def test_entiende_los_avisos(frase, segundos, tipo, texto):
    agenda = avisos.Agenda()
    assert pedir(frase, agenda)
    [a] = agenda.pendientes
    assert ((a["cuando"] - AHORA).total_seconds(), a["tipo"], a["texto"]) == (segundos, tipo, texto)


def test_sin_hora_pregunta_cuando():
    agenda = avisos.Agenda()
    assert pedir("Recuérdame comprar pan", agenda).startswith("¿Cuándo?")
    assert not agenda.pendientes


def test_listar_cancelar_y_vencer(tmp_path):
    agenda = avisos.Agenda(tmp_path / "a.json")
    pedir("Temporizador de 5 minutos", agenda)
    pedir("Recuérdame en una hora estirar", agenda)
    assert "5 minutos" in pedir("¿Cuánto falta?", agenda)
    assert len(avisos.Agenda(tmp_path / "a.json").pendientes) == 2
    assert pedir("Cancela el temporizador", agenda) == "Cancelado."
    assert agenda.vencidos(AHORA + timedelta(minutes=59)) == []
    [a] = agenda.vencidos(AHORA + timedelta(hours=1))
    assert avisos.aviso(a, AHORA + timedelta(hours=1)) == "Recordatorio: estirar."
    assert avisos.aviso(a, AHORA + timedelta(hours=3)).startswith("Se te pasó")


def test_avisa_del_equipo_una_vez():
    vigia = equipo.Vigia()
    assert len(vigia.revisar(95, 5)) == 2
    assert vigia.revisar(95, 5) == []
    assert vigia.revisar(50, 50) == []
    assert len(vigia.revisar(95, 50)) == 1
