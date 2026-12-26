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


@pytest.mark.parametrize("x, vx, sentido", [(1900, -1500, -1), (1900, 1500, -1), (20, 1500, 1)])
def test_al_encoger_no_se_da_la_vuelta_si_ya_volvia(x, vx, sentido):
    chica = Rect(100, 0, 1280, 1040)
    p = lanzada(vx, -300, x)
    p.avanzar(1 / 30, chica)
    antes = p.x
    p.avanzar(1 / 30, chica)
    assert (p.x - antes) * sentido > 20


def test_al_subir_el_suelo_no_corta_el_vuelo():
    p = lanzada(0, -1500)
    p.avanzar(1 / 30, Rect(0, 0, 1920, 700))
    p.avanzar(1 / 30, Rect(0, 0, 1920, 700))
    assert p.y < 700 - 60


def test_agarrada_no_se_mueve_y_al_lanzarla_se_suelta():
    p = lanzada(1500, -900)
    p.avanzar(0.1, AREA)
    p.agarrada = True
    p.x, p.y = 700, 400
    for _ in range(20):
        p.avanzar(0.1, AREA)
        assert (p.x, p.y, p.quieta) == (700, 400, False)
    p.agarrada = False  # sin lanzarla no conserva la velocidad que llevaba
    p.x, p.y = 700, 400
    p.avanzar(0.1, AREA)
    assert p.x == 700 and p.y > 400
    p.agarrada = True
    p.lanzar(600, 0)
    assert not p.agarrada
    p.avanzar(0.1, AREA)
    assert p.x > 740


def test_cada_objeto_es_unico():
    """Dos iguales en el mismo sitio no se confunden y sirven de clave."""
    a, b = Objeto("hueso", 1, 2), Objeto("hueso", 1, 2)
    assert a != b and len({a, b}) == 2


def test_agarrarla_un_instante_le_quita_la_velocidad():
    p = lanzada(1500, -900)
    p.avanzar(0.1, AREA)
    x = p.x
    p.agarrar()
    assert p.agarrada
    p.agarrada = False  # antes del siguiente fotograma
    p.avanzar(0.1, AREA)
    assert p.x == x and not p.quieta  # solo cae


@pytest.mark.parametrize("sitio", [(-500, 300), (3000, 300), (700, 1500), (700, -200)])
def test_en_la_mano_puede_estar_fuera_y_al_soltarla_entra(sitio):
    p = lanzada(0, 0)
    p.agarrar()
    p.x, p.y = sitio
    p.avanzar(0.1, AREA)
    assert (p.x, p.y) == sitio
    p.agarrada = False
    p.avanzar(0.05, AREA)
    ancho, alto = p.medidas
    assert AREA.x + ancho / 2 <= p.x <= AREA.derecha - ancho / 2
    assert AREA.y + alto <= p.y <= AREA.abajo
