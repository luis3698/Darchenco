import pytest
from darchenco.habla.nombre import contiene_nombre, quitar_nombre

@pytest.mark.parametrize("t", ["Darchenco, ¿qué hora es?", "oye darshenko", "Dar chenco abre Spotify",
                               "Darchenko.", "¿Estás ahí, Tarchenco?",
                               "Darshenco", "dar shenko"])
def test_reconoce(t): assert contiene_nombre(t)

@pytest.mark.parametrize("t", ["", "Marchena ganó", "me gusta el flamenco", "dar un paseo", "el derecho penal",
                               "Marchena con Luis", "marchen", "archena", "dar chance a eso", "chenco"])
def test_ignora(t): assert not contiene_nombre(t)

def test_quita():
    assert quitar_nombre("Darchenco, ¿qué hora es?") == "¿qué hora es?"
    assert quitar_nombre("Dar chenco abre Spotify") == "abre Spotify"
    assert quitar_nombre("Darchenco") == ""
