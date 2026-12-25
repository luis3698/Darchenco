import random

import pytest

from darchenco.objetos import Objeto, Pelota
from darchenco.superficies import Rect

AREA = Rect(0, 0, 1920, 1040)


def lanzada(vx, vy, x=960, tamano=2):
    p = Pelota("pelota", x, AREA.abajo, tamano=tamano)
    p.lanzar(vx, vy)
    return p


def dentro(o, area):
    ancho, alto = o.medidas
    return (area.x + ancho / 2 <= o.x <= area.derecha - ancho / 2
            and area.y + alto <= o.y <= area.abajo)


@pytest.mark.parametrize("dt", [1 / 60, 1 / 30, 0.1])
def test_la_pelota_no_sale_de_la_pantalla(dt):
    azar = random.Random(1)
    for _ in range(200):
        p = lanzada(azar.uniform(-4000, 4000), azar.uniform(-4000, 4000),
                    azar.uniform(20, 1900), azar.choice([1, 2, 3]))
        pasado = 0.0
        while not p.quieta:
            p.avanzar(dt, AREA)
            pasado += dt
            assert dentro(p, AREA)
            assert pasado < 10
        assert p.y == AREA.abajo


def test_la_velocidad_se_limita():
    normal, exagerada = lanzada(3000, -3000), lanzada(90000, -90000)
    for p in (normal, exagerada):
        p.avanzar(0.1, AREA)
    assert (normal.x, normal.y) == (exagerada.x, exagerada.y)


def test_el_resultado_no_depende_del_ritmo():
    finales = []
    for dt in (1 / 120, 1 / 30, 0.1):
        p = lanzada(1500, -1200)
        for _ in range(round(10 / dt)):
            p.avanzar(dt, AREA)
        finales.append(p.x)
    assert finales == pytest.approx([finales[0]] * 3, abs=1)


def test_rebota_a_seis_decimas():
    p = Pelota("pelota", 960, 540)
    p.lanzar(0, 0)
    ys = []
    for _ in range(300):
        p.avanzar(1 / 120, AREA)
        ys.append(p.y)
    toca = ys.index(AREA.abajo)
    assert 1040 - min(ys[toca:]) == pytest.approx(500 * 0.6 ** 2, rel=0.05)


def test_quieta_solo_cuando_descansa_en_el_suelo():
    p = Pelota("pelota", 960, AREA.abajo)
    assert p.quieta
    p.lanzar(300, -300)
    assert not p.quieta
    while not p.quieta:
        p.avanzar(1 / 30, AREA)
    # Si el suelo baja, cae hasta él y vuelve a descansar.
    baja = Rect(0, 0, 1920, 1080)
    p.avanzar(1 / 30, baja)
    assert not p.quieta
    for _ in range(150):
        p.avanzar(1 / 30, baja)
    assert p.quieta and p.y == 1080


def test_al_encoger_la_pantalla_entra():
    chica = Rect(100, 50, 1280, 680)
    p = lanzada(2000, -500, 1900)
    p.avanzar(1 / 30, AREA)
    p.avanzar(1 / 30, chica)
    assert dentro(p, chica)
    cama = Objeto("cama", 1900, 1040, tamano=3)
    cama.entrar(chica)
    assert (cama.x, cama.y) == (1380 - 84, 730)


def test_cada_objeto_es_unico():
    """Dos iguales en el mismo sitio no se confunden y sirven de clave."""
    a, b = Objeto("hueso", 1, 2), Objeto("hueso", 1, 2)
    assert a != b and len({a, b}) == 2
