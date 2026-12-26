import random

import pytest

from darchenco.juegos import Actividad
from darchenco.vida import Vida

FRASES = {
    Actividad.COMER: "Tengo hambre. ¿Me das algo?",
    Actividad.BEBER: "Tengo sed.",
    Actividad.PELOTA: "¿Jugamos a la pelota?",
}
PASOS = (0.25, 1.0)
HORA = 3600


@pytest.fixture
def vida():
    return Vida(random.Random(1))


def pasar(v, segundos, dt=1.0, despierto=True, visible=True):
    """Devuelve lo que ha ido diciendo, con el segundo en que lo dijo."""
    dicho = []
    for i in range(1, round(segundos / dt) + 1):
        frase = v.avanzar(dt, despierto, visible)
        if frase:
            dicho.append((i * dt, frase))
    return dicho


def hasta_pedir(v, dt=1.0):
    """Segundos a la vista hasta la siguiente petición."""
    for i in range(1, round(3 * HORA / dt)):
        if frase := v.avanzar(dt, True, True):
            assert frase == FRASES[v.peticion]
            return i * dt
    raise AssertionError("no pide nada")


def test_empieza_contento_y_sin_pedir(vida):
    assert vida.humor == 60 and vida.peticion is None


@pytest.mark.parametrize("dt", PASOS)
@pytest.mark.parametrize("semilla", range(5))
def test_entre_peticiones_pasan_de_60_a_120_min(semilla, dt):
    v = Vida(random.Random(semilla))
    for vuelta in range(4):
        assert 60 * 60 <= hasta_pedir(v, dt) <= 120 * 60 + dt
        # La cuenta siguiente empieza igual si la atienden que si se le pasa.
        if vuelta % 2:
            v.atender()
        else:
            pasar(v, 5 * 60, dt)
        assert v.peticion is None


def test_las_esperas_no_son_siempre_iguales(vida):
    esperas = set()
    for _ in range(5):
        esperas.add(hasta_pedir(vida))
        vida.atender()
    assert len(esperas) > 1


def test_el_paso_no_cambia_cuando_pide():
    fino, grueso = Vida(random.Random(3)), Vida(random.Random(3))
    assert abs(hasta_pedir(fino, 0.25) - hasta_pedir(grueso, 1.0)) <= 1


def test_dice_la_frase_una_vez_y_solo_pide_una_cosa(vida):
    hasta_pedir(vida)
    pedido = vida.peticion
    assert pasar(vida, 5 * 60 - 1) == []
    assert vida.peticion == pedido


def test_cada_cosa_con_su_frase_y_nunca_dos_veces_seguidas(vida):
    pedidos = []
    for vuelta in range(40):
        hasta_pedir(vida)
        pedidos.append(vida.peticion)
        # Tampoco repite la que se le pasó sin que le hicieran caso.
        if vuelta % 2:
            vida.atender()
        else:
            pasar(vida, 5 * 60)
    assert set(pedidos) == set(FRASES)
    assert all(a != b for a, b in zip(pedidos, pedidos[1:]))


@pytest.mark.parametrize("dt", PASOS)
def test_caduca_a_los_5_min_sin_bajar_el_humor(vida, dt):
    hasta_pedir(vida, dt)
    antes = vida.humor
    pasar(vida, 5 * 60 - dt, dt)
    assert vida.peticion is not None
    pasar(vida, dt, dt)
    assert vida.peticion is None
    # Solo lo que baja por pasar el tiempo.
    assert vida.humor == pytest.approx(antes - 6 * 5 / 60)


def test_escondido_la_peticion_sigue_caducando(vida):
    hasta_pedir(vida)
    pasar(vida, 5 * 60, visible=False)
    assert vida.peticion is None


def test_atender_sin_peticion_no_reinicia_la_cuenta():
    a, b = Vida(random.Random(4)), Vida(random.Random(4))
    pasar(a, 50 * 60)
    assert a.atender() is None
    assert 50 * 60 + hasta_pedir(a) == hasta_pedir(b)


@pytest.mark.parametrize("despierto, visible", [(False, True), (True, False)])
def test_dormido_o_escondido_no_pide_ni_se_apena(vida, despierto, visible):
    assert pasar(vida, 8 * HORA, despierto=despierto, visible=visible) == []
    assert vida.peticion is None and vida.humor == 60
    # Ni ha corrido la cuenta: al volver aún falta al menos una hora.
    assert hasta_pedir(vida) >= 60 * 60


def test_volver_de_suspension_cuenta_como_un_segundo():
    a, b = Vida(random.Random(5)), Vida(random.Random(5))
    assert a.avanzar(8 * HORA, True, True) is None
    b.avanzar(1.0, True, True)
    assert a.humor == b.humor
    assert hasta_pedir(a) == hasta_pedir(b)


def test_un_dt_negativo_no_cambia_nada():
    a, b = Vida(random.Random(6)), Vida(random.Random(6))
    assert a.avanzar(-8 * HORA, True, True) is None
    assert a.humor == b.humor
    assert hasta_pedir(a) == hasta_pedir(b)


@pytest.mark.parametrize("humor, quiere", [(30, False), (29.9, True)])
def test_umbral_de_tristeza(vida, humor, quiere):
    vida.humor = humor
    assert vida.quiere_mimos() is quiere


@pytest.mark.parametrize("dt", PASOS)
def test_ocho_horas_sin_atencion(vida, dt):
    pasar(vida, 8 * HORA, dt)
    assert vida.humor == pytest.approx(12)
    assert vida.quiere_mimos()
    assert not vida.quiere_mimos()
    pasar(vida, 30 * 60 - dt, dt)
    assert not vida.quiere_mimos()
    pasar(vida, dt, dt)
    assert vida.quiere_mimos()
    assert not vida.quiere_mimos()


def test_contento_no_quiere_mimos(vida):
    pasar(vida, 4 * HORA)
    assert vida.humor > 30 and not vida.quiere_mimos()


def test_el_humor_se_queda_entre_0_y_100(vida):
    vida.alegrar(15)
    assert vida.humor == 75
    vida.alegrar(500)
    assert vida.humor == 100
    pasar(vida, 20 * HORA)
    assert vida.humor == 0


def test_atender_no_sube_el_humor(vida):
    hasta_pedir(vida)
    antes, pedido = vida.humor, vida.peticion
    assert vida.atender() == pedido
    assert vida.humor == antes and vida.peticion is None


@pytest.mark.parametrize(
    "hora, esperado",
    [(6, (0.6, 2.0)), (7, (1.2, 1.0)), (21, (1.2, 1.0)), (22, (0.6, 2.0)), (23, (0.6, 2.0)), (0, (0.6, 2.0))],
)
def test_horario(vida, hora, esperado):
    assert vida.horario(hora, True) == esperado
    assert vida.horario(hora, False) == (1.0, 1.0)
