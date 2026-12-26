import pytest

from darchenco.habla import ordenes
from test_ordenes import AHORA, Falso


@pytest.mark.parametrize("frase, hecho", [
    ("Minimiza Chrome.", [(2, "minimizar")]),
    ("Maximiza el navegador", [(2, "maximizar")]),
    ("minimisa la ventana de Spotify", [(1, "minimizar")]),
    ("Restaura Word", [(3, "restaurar")]),
    ("Cambia a Spotify", [(1, "frente")]),
    ("Puedes ir a la ventana de Word", [(3, "frente")]),
    ("Muéstrame Steam", [(4, "frente")]),
    ("cambia Spotify", [(1, "frente")]),
    ("Pon Chrome a la izquierda", [(2, "izquierda")]),
    ("Pon esta ventana a la derecha", [(1, "derecha")]),
    ("Maximiza la ventana", [(1, "maximizar")]),
    ("Minimiza esto", [(1, "minimizar")]),
])
def test_mueve_las_ventanas(frase, hecho):
    sistema = Falso()
    assert ordenes.atender(frase, sistema, AHORA)
    assert sistema.colocadas == hecho


def test_la_ventana_activa_manda_si_es_de_otro():
    sistema = Falso()
    sistema.ventana_activa = lambda: 3
    ordenes.atender("Minimiza la ventana", sistema, AHORA)
    assert sistema.colocadas == [(3, "minimizar")]


def test_minimiza_todo_y_lo_devuelve():
    sistema = Falso()
    assert ordenes.atender("Muestra el escritorio", sistema, AHORA)
    assert [h for h, _ in sistema.colocadas] == [1, 2, 3, 4]
    sistema.colocadas.clear()
    assert ordenes.atender("Restaura las ventanas", sistema, AHORA)
    assert sorted(sistema.colocadas) == [(h, "restaurar") for h in (1, 2, 3, 4)]


def test_dice_que_ventanas_hay():
    respuesta = ordenes.atender("¿Qué ventanas hay abiertas?", Falso(), AHORA)
    assert "Spotify" in respuesta and "Google Chrome" in respuesta


def test_lo_que_no_es_una_ventana():
    sistema = Falso()
    assert ordenes.atender("Minimiza Photoshop", sistema, AHORA) == "No veo ninguna ventana de photoshop."
    assert ordenes.atender("Muéstrame un chiste", sistema, AHORA) is None  # eso lo contesta la IA
    assert ordenes.atender("Ve a dormir", sistema, AHORA) is None
    assert ordenes.atender("Cambia de canción", sistema, AHORA) == "Siguiente."
    assert sistema.colocadas == []
    assert not ordenes.se_entiende("Cambia a Photoshop", sistema)
