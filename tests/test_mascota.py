import random
import pytest
from darchenco.ajustes import Ajustes
from darchenco.estados import Estado
from darchenco.mascota import Mascota
from darchenco.razas import RAZAS, Raza
from darchenco.superficies import Rect, Superficie

AREA = Rect(0, 0, 1920, 1040)
SUELO = Superficie(0, 0, 1920, 1040)
VENTANA = Superficie(7, 100, 700, 400)

@pytest.fixture
def perro():
    return Mascota(Ajustes(tamano=3), AREA, random.Random(1))

def pasar(m, segundos, superficies=(SUELO,), area=AREA):
    for _ in range(round(segundos * 30)):
        m.avanzar(1 / 30, list(superficies), area)

def test_no_sale_de_la_pantalla():
    m = Mascota(Ajustes(tamano=3, paseo="mucho", velocidad=200), AREA, random.Random(2))
    xs = []
    for _ in range(30 * 300):
        m.avanzar(1 / 30, [SUELO], AREA)
        xs.append(m.x)
    assert min(xs) >= 72 and max(xs) <= 1920 - 72
    assert max(xs) - min(xs) > 300

def test_cae_al_cerrarse_la_ventana(perro):
    perro.agarrar(); perro.mover(300, 390); perro.soltar()
    pasar(perro, 1, (SUELO, VENTANA))
    assert perro.y == 400
    pasar(perro, 3)
    assert perro.y == 1040 and perro.estado != Estado.CAER

def test_la_ventana_lo_lleva(perro):
    perro.agarrar(); perro.mover(300, 390); perro.soltar()
    pasar(perro, 1, (SUELO, VENTANA))
    perro.avanzar(1 / 30, [SUELO, Superficie(7, 100, 700, 350)], AREA)
    assert perro.y == 350

def test_cambio_de_pantalla(perro):
    perro.agarrar(); perro.mover(1800, 1000); perro.soltar()
    pasar(perro, 3, (Superficie(0, 0, 1280, 680),), Rect(0, 0, 1280, 680))
    assert perro.x <= 1280 - 72 and perro.y == 680

def test_volver_de_suspension(perro):
    pasar(perro, 1)
    x = perro.x
    perro.avanzar(8 * 3600, [SUELO], AREA)
    assert abs(perro.x - x) <= 20 and perro.estado != Estado.DORMIR

def test_duerme_y_despierta_con_clic(perro):
    pasar(perro, 10 * 60 + 60)
    assert perro.estado == Estado.DORMIR
    perro.clic()
    assert perro.estado != Estado.DORMIR

def test_caricia_y_arrastre(perro):
    pasar(perro, 1)
    perro.acariciar()
    assert perro.estado == Estado.FELIZ
    perro.agarrar(); perro.mover(500, 300)
    assert (perro.estado, perro.x, perro.y) == (Estado.COLGADO, 500, 300)

def test_no_sube_si_esta_desactivado():
    m = Mascota(Ajustes(paseo="mucho", subir_ventanas=False), AREA, random.Random(3))
    pasar(m, 2)
    for _ in range(30 * 300):
        m.avanzar(1 / 30, [SUELO, VENTANA], AREA)
        assert m.y == 1040

def test_sube_a_ventanas():
    m = Mascota(Ajustes(paseo="mucho"), AREA, random.Random(4))
    estados, alturas = set(), set()
    for _ in range(30 * 300):
        m.avanzar(1 / 30, [SUELO, VENTANA], AREA)
        estados.add(m.estado)
        alturas.add(m.y)
    assert Estado.SALTAR in estados and 400 in alturas

@pytest.fixture
def poner_raza(monkeypatch):
    def poner(paseo=1.0, velocidad=1.0, sueno=1.0):
        raza = Raza("ficticia", "Ficticia", {"gris": "Gris"}, paseo, velocidad, sueno)
        monkeypatch.setitem(RAZAS, "ficticia", raza)
    return poner

def test_caracter(poner_raza):
    poner_raza(sueno=2.0)
    dormilona = Mascota(Ajustes(raza="ficticia"), AREA, random.Random(5))
    pasar(dormilona, 6 * 60 - 1)
    assert dormilona.estado == Estado.DORMIR
    neutra = Mascota(Ajustes(raza="ficticia", caracter=False), AREA, random.Random(5))
    pasar(neutra, 9 * 60)
    assert neutra.estado != Estado.DORMIR

def hasta(m, estado, superficies=(SUELO,), limite=300):
    """Avanza hasta ver ese estado y devuelve los segundos que han pasado."""
    for paso in range(limite * 30):
        if m.estado == estado:
            return paso / 30
        m.avanzar(1 / 30, list(superficies), AREA)
    pytest.fail(f"no llegó a {estado} en {limite} s")

def dejar_en(m, x, y, superficies):
    m.agarrar(); m.mover(x, y); m.soltar()
    pasar(m, 2, superficies)

@pytest.mark.parametrize("paseo, minimo, maximo", [("poco", 60, 120), ("normal", 15, 40), ("mucho", 3, 10)])
def test_reposo_entre_paseos(paseo, minimo, maximo):
    for semilla in range(10):
        m = Mascota(Ajustes(paseo=paseo), AREA, random.Random(semilla))
        assert minimo - 0.1 <= hasta(m, Estado.CAMINAR) <= maximo + 0.1

def test_en_reposo_alterna_gestos():
    m = Mascota(Ajustes(paseo="poco"), AREA, random.Random(1))
    vistos = set()
    while m.estado != Estado.CAMINAR:
        vistos.add(m.estado)
        pasar(m, 1 / 30)
    assert vistos == {Estado.QUIETO, Estado.PARPADEO, Estado.MIRAR, Estado.SENTADO}

def test_paseo_y_velocidad_de_la_raza(poner_raza):
    poner_raza(paseo=2.0, velocidad=3.0)
    m = Mascota(Ajustes(raza="ficticia"), AREA, random.Random(1))
    assert 7.4 <= hasta(m, Estado.CAMINAR) <= 20.1
    x = m.x
    m.avanzar(1 / 30, [SUELO], AREA)
    assert m.x - x == pytest.approx(m.direccion * 60 * 3 / 30)

def test_ajustes_y_raza_en_caliente(perro, poner_raza):
    perro.ajustes = Ajustes(paseo="poco")
    pasar(perro, 11)
    perro.ajustes = Ajustes(paseo="mucho", tamano=2)
    assert perro.lado == 96
    pasar(perro, 1 / 30)
    assert perro.estado == Estado.CAMINAR
    poner_raza(sueno=100.0)
    perro.raza = "ficticia"
    pasar(perro, 1 / 30)
    assert perro.estado == Estado.DORMIR

def test_raza_desconocida_es_neutra(perro):
    perro.raza = "gato"
    pasar(perro, 9 * 60)
    assert perro.estado != Estado.DORMIR
    pasar(perro, 70)
    assert perro.estado == Estado.DORMIR

def test_uno_de_cada_tres_paseos_acaba_en_salto():
    m = Mascota(Ajustes(paseo="mucho", minutos_dormir=120), AREA, random.Random(6))
    paseos = saltos = 0
    anterior = m.estado
    for _ in range(30 * 600):
        m.avanzar(1 / 30, [SUELO, VENTANA], AREA)
        if m.estado != anterior:
            paseos += m.estado == Estado.CAMINAR
            saltos += m.estado == Estado.SALTAR
        anterior = m.estado
    assert saltos >= 3 and paseos // 3 == saltos

def test_salto_en_arco():
    m = Mascota(Ajustes(paseo="mucho"), AREA, random.Random(4))
    hasta(m, Estado.SALTAR, (SUELO, VENTANA))
    alturas = []
    while m.estado == Estado.SALTAR:
        m.avanzar(1 / 30, [SUELO, VENTANA], AREA)
        alturas.append(m.y)
    assert len(alturas) / 30 == pytest.approx(0.9, abs=0.05)
    assert m.y == 400 and AREA.y + m.lado <= min(alturas) < 400
    assert 172 <= m.x <= 628

def test_el_salto_sigue_a_la_ventana():
    m = Mascota(Ajustes(paseo="mucho"), AREA, random.Random(4))
    hasta(m, Estado.SALTAR, (SUELO, VENTANA))
    pasar(m, 0.3, (SUELO, VENTANA))
    pasar(m, 1, (SUELO, Superficie(7, 900, 1500, 350)))
    assert m.y == 350 and 972 <= m.x <= 1428

def test_si_desaparece_el_destino_del_salto_cae():
    m = Mascota(Ajustes(paseo="mucho"), AREA, random.Random(4))
    hasta(m, Estado.SALTAR, (SUELO, VENTANA))
    pasar(m, 0.5, (SUELO, VENTANA))
    pasar(m, 1 / 30)
    assert m.estado == Estado.CAER
    pasar(m, 2)
    assert m.y == 1040 and m.estado != Estado.CAER

def test_la_ventana_lo_lleva_de_lado(perro):
    dejar_en(perro, 300, 390, (SUELO, VENTANA))
    pasar(perro, 1 / 30, (SUELO, Superficie(7, 500, 1100, 380)))
    assert (perro.x, perro.y) == (700, 380)

def test_si_otra_ventana_tapa_el_borde_no_se_mueve(perro):
    dejar_en(perro, 300, 390, (SUELO, VENTANA))
    partes = (SUELO, Superficie(7, 100, 450, 400), Superficie(7, 600, 700, 400))
    pasar(perro, 1 / 30, partes)
    assert (perro.x, perro.y) == (300, 400)

def test_si_tapan_donde_pisa_cae(perro):
    dejar_en(perro, 300, 390, (SUELO, VENTANA))
    pasar(perro, 1 / 30, (SUELO, Superficie(7, 450, 700, 400)))
    assert perro.estado == Estado.CAER

def test_cae_en_la_primera_superficie(perro):
    otra = Superficie(8, 100, 700, 600)
    dejar_en(perro, 300, 100, (SUELO, otra, VENTANA))
    assert perro.y == 400
    dejar_en(perro, 300, 401, (SUELO, otra, VENTANA))
    assert perro.y == 600

def test_soltarlo_sobre_una_superficie(perro):
    perro.agarrar(); perro.mover(300, 400); perro.soltar()
    pasar(perro, 1 / 30, (SUELO, VENTANA))
    assert perro.y == 400 and perro.estado == Estado.QUIETO

def test_no_cuelga_del_borde(perro):
    dejar_en(perro, 110, 390, (SUELO, VENTANA))
    assert (perro.x, perro.y) == (172, 400)

def test_si_no_cabe_se_queda_en_medio(perro):
    dejar_en(perro, 110, 390, (SUELO, Superficie(7, 100, 200, 400)))
    assert (perro.x, perro.y) == (150, 400)

def test_cambiar_de_tamano_junto_al_borde(perro):
    perro.ajustes = Ajustes(tamano=2)
    dejar_en(perro, 1919, 1000, (SUELO,))
    assert perro.x == 1920 - 48
    perro.ajustes = Ajustes(tamano=3)
    pasar(perro, 1 / 30)
    assert perro.x == 1920 - 72

def test_mostrar_no_lo_mueve_y_vuelve_al_reposo(perro):
    hasta(perro, Estado.CAMINAR)
    x = perro.x
    perro.mostrar(Estado.PENSAR, 2)
    pasar(perro, 1.9)
    assert (perro.estado, perro.x) == (Estado.PENSAR, x)
    pasar(perro, 0.2)
    assert (perro.estado, perro.x) == (Estado.QUIETO, x)

def test_mostrar_no_tapa_colgado_ni_caer(perro):
    perro.agarrar(); perro.mover(300, 100)
    perro.mostrar(Estado.HABLAR, 10)
    pasar(perro, 0.1)
    assert perro.estado == Estado.COLGADO
    perro.soltar()
    pasar(perro, 0.1)
    assert perro.estado == Estado.CAER
    pasar(perro, 2)
    assert perro.estado == Estado.HABLAR

def test_mostrar_lo_despierta(perro):
    pasar(perro, 11 * 60)
    perro.mostrar(Estado.GAFITAS)
    assert perro.estado == Estado.GAFITAS
    pasar(perro, 3.1)
    assert perro.estado == Estado.QUIETO

@pytest.mark.parametrize("gesto, segundos", [("clic", 1.5), ("acariciar", 3)])
def test_cuanto_dura_feliz(perro, gesto, segundos):
    getattr(perro, gesto)()
    pasar(perro, segundos - 0.1)
    assert perro.estado == Estado.FELIZ
    pasar(perro, 0.2)
    assert perro.estado == Estado.QUIETO

def test_dormir_no_pasea_y_la_ventana_lo_lleva(perro):
    dejar_en(perro, 300, 390, (SUELO, VENTANA))
    perro.dormir()
    pasar(perro, 120, (SUELO, VENTANA))
    pasar(perro, 1, (SUELO, Superficie(7, 100, 700, 350)))
    assert (perro.estado, perro.x, perro.y) == (Estado.DORMIR, 300, 350)

@pytest.mark.parametrize("atender", [
    lambda m: m.clic(),
    lambda m: m.acariciar(),
    lambda m: (m.agarrar(), m.mover(500, 1000), m.soltar()),
])
def test_atenderlo_reinicia_la_cuenta_para_dormir(perro, atender):
    pasar(perro, 9 * 60)
    atender(perro)
    pasar(perro, 9 * 60)
    assert perro.estado != Estado.DORMIR
    pasar(perro, 70)
    assert perro.estado == Estado.DORMIR

@pytest.mark.parametrize("x, y, x_dentro, y_dentro", [
    (-20, 300, 72, 300), (1930, 300, 1848, 300), (500, -5, 500, 0), (-900, -900, 72, 0),
])
def test_soltarlo_medio_fuera_de_la_pantalla_cae(perro, x, y, x_dentro, y_dentro):
    perro.agarrar(); perro.mover(x, y)
    pasar(perro, 0.1, (SUELO, VENTANA))
    assert (perro.x, perro.y) == (x, y)
    perro.soltar()
    pasar(perro, 1 / 30, (SUELO, VENTANA))
    assert perro.estado == Estado.CAER
    assert perro.x == x_dentro and y_dentro < perro.y < y_dentro + 5
    pasar(perro, 2, (SUELO, VENTANA))
    assert perro.y == (400 if x_dentro == 500 else 1040)

def test_soltarlo_bajo_el_suelo_lo_deja_en_el_suelo(perro):
    perro.agarrar(); perro.mover(500, 1100); perro.soltar()
    pasar(perro, 1 / 30)
    assert (perro.estado, perro.x, perro.y) == (Estado.QUIETO, 500, 1040)

def test_sin_subir_a_ventanas_solo_usa_el_suelo(perro):
    dejar_en(perro, 300, 390, (SUELO, VENTANA))
    assert perro.y == 400
    perro.ajustes = Ajustes(subir_ventanas=False)
    pasar(perro, 1 / 30, (SUELO, VENTANA))
    assert perro.estado == Estado.CAER
    pasar(perro, 2, (SUELO, VENTANA))
    assert perro.y == 1040
    dejar_en(perro, 300, 390, (SUELO, VENTANA))
    assert perro.y == 1040

def test_una_ventana_que_sube_lo_recoge_al_caer(perro):
    perro.agarrar(); perro.mover(300, 390)
    pasar(perro, 1 / 30, (SUELO, VENTANA))
    perro.soltar()
    pasar(perro, 1 / 30, (SUELO, Superficie(7, 100, 700, 350)))
    assert perro.y == 350 and perro.estado == Estado.QUIETO

def test_una_ventana_que_llega_de_lado_no_lo_recoge(perro):
    perro.agarrar(); perro.mover(300, 390)
    pasar(perro, 1 / 30, (SUELO, Superficie(7, 900, 1500, 400)))
    perro.soltar()
    pasar(perro, 1 / 30, (SUELO, Superficie(7, 100, 700, 350)))
    assert perro.estado == Estado.CAER

def test_dormido_sobre_una_ventana_que_se_cierra(perro):
    dejar_en(perro, 300, 390, (SUELO, VENTANA))
    perro.dormir()
    pasar(perro, 1 / 30)
    assert perro.estado == Estado.CAER
    pasar(perro, 2)
    assert (perro.estado, perro.y) == (Estado.DORMIR, 1040)

def test_area_mas_estrecha_que_el_perrito(perro):
    area = Rect(0, 0, 100, 1040)
    pasar(perro, 60, (Superficie(0, 0, 100, 1040),), area)
    assert (perro.x, perro.y) == (50, 1040)


def test_lo_andado_no_cuenta_lo_que_lo_lleva_la_ventana(perro):
    dejar_en(perro, 300, 390, (SUELO, VENTANA))
    antes = perro.andado
    perro._destino = 600.0
    perro.avanzar(0.1, [SUELO, VENTANA], AREA)
    paso = perro.andado - antes
    assert paso == pytest.approx(6)
    x = perro.x
    perro.avanzar(0.1, [SUELO, Superficie(7, 150, 750, 400)], AREA)
    assert perro.x == pytest.approx(x + 50 + 6)
    assert perro.andado - antes == pytest.approx(12)
