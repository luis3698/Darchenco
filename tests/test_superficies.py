from darchenco.superficies import Rect, Superficie, Ventana, calcular_superficies

AREA = Rect(0, 0, 1920, 1040)
SUELO = Superficie(0, 0, 1920, 1040)

def test_solo_suelo():
    assert calcular_superficies([], AREA, 144) == [SUELO]

def test_borde_de_ventana():
    v = Ventana(7, Rect(100, 400, 600, 300))
    assert Superficie(7, 100, 700, 400) in calcular_superficies([v], AREA, 144)

def test_ventana_de_delante_tapa_un_tramo():
    delante, detras = Ventana(1, Rect(300, 300, 200, 400)), Ventana(2, Rect(100, 400, 800, 300))
    s = [t for t in calcular_superficies([delante, detras], AREA, 144) if t.id == 2]
    assert s == [Superficie(2, 100, 300, 400), Superficie(2, 500, 900, 400)]

def test_maximizada_no_sirve_y_tapa_las_demas():
    lista = [Ventana(1, Rect(0, 0, 1920, 1040)), Ventana(2, Rect(100, 400, 600, 300))]
    assert calcular_superficies(lista, AREA, 144) == [SUELO]

def test_se_recorta_a_la_pantalla():
    v = Ventana(7, Rect(-200, 400, 600, 300))
    assert Superficie(7, 0, 400, 400) in calcular_superficies([v], AREA, 144)


def test_la_de_detras_no_tapa():
    delante, detras = Ventana(1, Rect(100, 400, 800, 300)), Ventana(2, Rect(300, 300, 200, 400))
    assert Superficie(1, 100, 900, 400) in calcular_superficies([delante, detras], AREA, 144)

def test_solo_tapa_si_cruza_el_borde():
    encima, debajo = Ventana(1, Rect(300, 200, 200, 200)), Ventana(3, Rect(300, 401, 200, 200))
    borde = Ventana(2, Rect(100, 400, 800, 300))
    assert Superficie(2, 100, 900, 400) in calcular_superficies([encima, debajo, borde], AREA, 144)

def test_descarta_tramos_estrechos():
    justa, estrecha = Ventana(1, Rect(100, 400, 144, 300)), Ventana(2, Rect(900, 400, 143, 300))
    assert calcular_superficies([justa, estrecha], AREA, 144) == [SUELO, Superficie(1, 100, 244, 400)]

def test_hace_falta_sitio_encima():
    # La segunda pantalla no tiene por qué empezar en 0.
    area = Rect(-1280, 200, 1280, 700)
    cabe, no_cabe = Ventana(1, Rect(-1200, 344, 300, 100)), Ventana(2, Rect(-800, 343, 300, 100))
    assert calcular_superficies([cabe, no_cabe], area, 144) == [
        Superficie(0, -1280, 0, 900), Superficie(1, -1200, -900, 344),
    ]

def test_ventanas_fuera_de_la_pantalla():
    lista = [Ventana(1, Rect(100, 1040, 600, 300)), Ventana(2, Rect(2000, 400, 600, 300))]
    assert calcular_superficies(lista, AREA, 144) == [SUELO]
