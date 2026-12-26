import random
import pytest
from darchenco.ajustes import Ajustes
from darchenco.estados import Estado
from darchenco.mascota import SALTO_MAXIMO, Mascota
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
    assert vistos == {Estado.QUIETO, Estado.PARPADEO, Estado.MIRAR, Estado.SENTADO,
                      Estado.RASCARSE, Estado.BOSTEZAR}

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
    ancha = Superficie(7, 0, 1920, 400)  # siempre a su alcance
    paseos = saltos = 0
    anterior = m.estado
    for _ in range(30 * 600):
        m.avanzar(1 / 30, [SUELO, ancha], AREA)
        if m.estado != anterior:
            paseos += m.estado == Estado.CAMINAR
            saltos += m.estado == Estado.SALTAR
        anterior = m.estado
    assert saltos >= 3 and paseos // 3 == saltos

def test_el_salto_pendiente_se_da_al_primer_paseo_con_algo_cerca(monkeypatch):
    estrecha = Superficie(7, 0, 200, 400)  # a un lado: desde casi todo el suelo queda lejos
    andar = Mascota._andar
    llegadas = []

    def andar_y_anotar(m, dt, superficies):
        andar(m, dt, superficies)
        if m._destino is None:  # también los paseos de un solo fotograma
            llegadas.append(m)

    monkeypatch.setattr(Mascota, "_andar", andar_y_anotar)
    aplazados = 0
    for semilla in range(40):
        m = Mascota(Ajustes(paseo="mucho", minutos_dormir=120), AREA, random.Random(semilla))
        paseos = 0  # desde el último salto
        for _ in range(30 * 600):
            llegadas.clear()
            m.avanzar(1 / 30, [SUELO, estrecha], AREA)
            if llegadas:
                paseos += 1
                # Desde la ventana el suelo está debajo; desde el suelo, depende de dónde pare.
                cerca = m.y < 1040 or m.x - 152 <= SALTO_MAXIMO * m.lado
                assert (m.estado == Estado.SALTAR) == (paseos >= 3 and cerca), semilla
                if m.estado == Estado.SALTAR:
                    aplazados += paseos > 3
                    paseos = 0
    assert aplazados > 40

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


# Saltos cortos

def test_ningun_salto_cruza_la_pantalla():
    superficies = [SUELO, Superficie(7, 0, 400, 400), Superficie(8, 1520, 1920, 300)]
    saltos_dx = []
    for semilla in range(20):
        m = Mascota(Ajustes(paseo="mucho", minutos_dormir=120), AREA, random.Random(semilla))
        origen = None
        for _ in range(30 * 300):
            x = m.x
            m.avanzar(1 / 30, superficies, AREA)
            if m.estado == Estado.SALTAR and origen is None:
                origen = x
            elif m.estado != Estado.SALTAR and origen is not None:
                saltos_dx.append(abs(m.x - origen))
                origen = None
    assert len(saltos_dx) > 20
    assert max(saltos_dx) <= SALTO_MAXIMO * m.lado

def test_si_todo_queda_lejos_no_salta():
    # El suelo acaba en 600 y la única ventana está a más de 1000 píxeles.
    superficies = (Superficie(0, 0, 600, 1040), Superficie(7, 1700, 1920, 400))
    m = Mascota(Ajustes(paseo="mucho", minutos_dormir=120), AREA, random.Random(6))
    dejar_en(m, 300, 1000, superficies)
    estados = set()
    for _ in range(30 * 300):
        m.avanzar(1 / 30, list(superficies), AREA)
        estados.add(m.estado)
    assert Estado.CAMINAR in estados and Estado.SALTAR not in estados and m.y == 1040

def test_un_salto_llega_hasta_el_limite_y_no_mas():
    for distancia, salta in ((SALTO_MAXIMO * 96, True), (SALTO_MAXIMO * 96 + 1, False)):
        m = Mascota(Ajustes(tamano=2), AREA, random.Random(1))
        cerca = Superficie(7, m.x + distancia - 48, m.x + distancia + 200, 400)
        m._empezar_salto([SUELO, cerca])
        assert (m.estado == Estado.SALTAR) == salta

# Órdenes

def test_ocupado_no_pasea_ni_se_duerme(perro):
    assert perro.ocupado is False
    hasta(perro, Estado.CAMINAR)
    perro.ocupado = True
    pasar(perro, 1 / 30)
    x = perro.x
    for _ in range(30 * 60):
        pasar(perro, 1)
        assert (perro.estado, perro.x) == (Estado.QUIETO, x)

def test_la_cuenta_para_dormir_empieza_de_cero_tras_estar_ocupado(perro):
    pasar(perro, 9 * 60)
    perro.ocupado = True
    pasar(perro, 1 / 30)
    perro.ocupado = False
    pasar(perro, 10 * 60 - 1)
    assert perro.estado != Estado.DORMIR
    pasar(perro, 2)
    assert perro.estado == Estado.DORMIR

def test_cuenta_las_veces_que_lo_agarran(perro):
    assert perro.agarres == 0
    perro.agarrar(); perro.soltar()
    perro.agarrar()
    perro.clic(); perro.acariciar()
    assert perro.agarres == 2

def test_mostrar_funciona_estando_ocupado(perro):
    perro.ocupado = True
    perro.mostrar(Estado.FELIZ, 2)
    pasar(perro, 1.9)
    assert perro.estado == Estado.FELIZ
    pasar(perro, 0.2)
    assert perro.estado == Estado.QUIETO

@pytest.mark.parametrize("ocupado", [False, True])
@pytest.mark.parametrize("x, llegada, direccion", [
    (1500, 1500, 1), (200, 200, -1), (-50, 72, -1), (5000, 1848, 1),
])
def test_ir_a_llega_y_mira_hacia_alli(perro, ocupado, x, llegada, direccion):
    perro.ocupado = ocupado
    assert perro.ir_a(x) == llegada
    pasar(perro, 1 / 30)
    assert (perro.estado, perro.direccion) == (Estado.CAMINAR, direccion)
    hasta(perro, Estado.QUIETO)
    assert (perro.x, perro.direccion) == (llegada, direccion)

@pytest.mark.parametrize("raza", ["shiba", "husky"])
def test_ir_a_con_prisa_tarda_menos(raza):
    tiempos = []
    for prisa in (1.0, 2.0):
        m = Mascota(Ajustes(raza=raza), AREA, random.Random(1))
        m.ir_a(m.x + 600, prisa)
        tiempos.append(hasta(m, Estado.QUIETO))
    assert tiempos[0] == pytest.approx(600 / (60 * RAZAS[raza].velocidad), rel=0.05)
    assert tiempos[1] == pytest.approx(tiempos[0] / 2, rel=0.1)

def test_la_prisa_no_se_queda_para_el_paseo_siguiente(perro):
    perro.ir_a(1100, 3.0)
    hasta(perro, Estado.QUIETO)
    hasta(perro, Estado.CAMINAR)
    antes = perro.andado
    pasar(perro, 1 / 30)
    assert perro.andado - antes == pytest.approx(2)

def test_una_orden_no_cuenta_como_paseo_para_saltar():
    m = Mascota(Ajustes(), AREA, random.Random(1))
    for x in (900, 1000) * 3:
        m.ir_a(x)
        while m.estado == Estado.CAMINAR:
            m.avanzar(1 / 30, [SUELO, VENTANA], AREA)
            assert m.estado != Estado.SALTAR
        assert m.x == x

def test_ir_a_no_se_duerme_por_el_camino(perro):
    pasar(perro, 10 * 60 - 1)
    x = perro.ir_a(1800 if perro.x < 960 else 100)
    pasar(perro, 2)
    assert perro.estado == Estado.CAMINAR
    hasta(perro, Estado.DORMIR)
    assert perro.x == x

def test_ir_a_lo_despierta_y_corta_lo_que_mostraba(perro):
    perro.dormir()
    perro.ir_a(1500)
    pasar(perro, 1 / 30)
    assert perro.estado == Estado.CAMINAR
    perro.mostrar(Estado.PENSAR, 60)
    perro.ir_a(200)
    pasar(perro, 1 / 30)
    assert perro.estado == Estado.CAMINAR
    hasta(perro, Estado.QUIETO)
    pasar(perro, 1)
    assert perro.estado != Estado.DORMIR

def test_ir_a_agarrado_o_en_el_aire_no_hace_nada(perro):
    perro.agarrar(); perro.mover(300, 100)
    assert perro.ir_a(1500) == 300
    perro.soltar()
    assert perro.ir_a(1500) == 300
    pasar(perro, 2)
    assert (perro.estado, perro.x) == (Estado.QUIETO, 300)

def test_ir_a_en_pleno_salto_no_hace_nada():
    m = Mascota(Ajustes(paseo="mucho"), AREA, random.Random(4))
    hasta(m, Estado.SALTAR, (SUELO, VENTANA))
    x = m.x
    assert m.ir_a(1500) == x
    pasar(m, 1, (SUELO, VENTANA))
    assert (m.estado, m.y) == (Estado.QUIETO, 400)

@pytest.mark.parametrize("cortar", [
    lambda m: (m.agarrar(), m.soltar()),
    lambda m: m.mostrar(Estado.PENSAR, 1),
    lambda m: m.clic(),
    lambda m: m.acariciar(),
    lambda m: m.dormir(),
])
def test_lo_que_corta_una_orden_no_se_reanuda(perro, cortar):
    perro.ir_a(1800)
    pasar(perro, 1)
    cortar(perro)
    x = perro.x
    pasar(perro, 5)
    assert perro.x == x and perro.estado != Estado.CAMINAR

def test_si_la_ventana_se_cierra_la_orden_se_pierde(perro):
    dejar_en(perro, 300, 390, (SUELO, VENTANA))
    perro.ocupado = True
    perro.ir_a(600)
    pasar(perro, 1, (SUELO, VENTANA))
    pasar(perro, 1 / 30)
    x = perro.x
    assert perro.estado == Estado.CAER
    pasar(perro, 3)
    assert (perro.estado, perro.x, perro.y) == (Estado.QUIETO, x, 1040)

def test_si_la_ventana_se_mueve_la_orden_va_con_ella(perro):
    dejar_en(perro, 300, 390, (SUELO, VENTANA))
    perro.ocupado = True
    assert perro.ir_a(600) == 600
    movida = (SUELO, Superficie(7, 500, 1100, 350))
    pasar(perro, 1, movida)
    assert perro.estado == Estado.CAMINAR
    pasar(perro, 10, movida)
    assert (perro.estado, perro.x, perro.y) == (Estado.QUIETO, 1000, 350)

def test_si_la_ventana_encoge_la_orden_acaba_en_el_borde(perro):
    dejar_en(perro, 300, 390, (SUELO, VENTANA))
    perro.ocupado = True
    perro.ir_a(600)
    pasar(perro, 10, (SUELO, Superficie(7, 100, 500, 400)))
    assert (perro.estado, perro.x) == (Estado.QUIETO, 428)

# Bajar al suelo

def test_bajar_al_suelo_estando_en_el_suelo(perro):
    assert perro.bajar_al_suelo() is True
    assert perro.estado == Estado.QUIETO

@pytest.mark.parametrize("antes", [
    lambda m: None,
    lambda m: m.dormir(),
    lambda m: m.mostrar(Estado.PENSAR, 60),
    lambda m: m.ir_a(600),
    lambda m: setattr(m, "ocupado", True),
])
def test_bajar_al_suelo_desde_una_ventana(perro, antes):
    dejar_en(perro, 300, 390, (SUELO, VENTANA))
    antes(perro)
    x = perro.x
    assert perro.bajar_al_suelo() is False
    assert perro.estado == Estado.SALTAR
    for _ in range(30 * 2):
        perro.avanzar(1 / 30, [SUELO, VENTANA], AREA)
        assert perro.x == x
    assert (perro.estado, perro.y) == (Estado.QUIETO, 1040)
    assert perro.bajar_al_suelo() is True

def test_bajar_al_suelo_agarrado_no_hace_nada(perro):
    perro.agarrar(); perro.mover(300, 100)
    assert perro.bajar_al_suelo() is False
    assert perro.estado == Estado.COLGADO

# Energía y sopor

def test_de_noche_se_duerme_antes(perro):
    perro.sopor = 2.0
    pasar(perro, 5 * 60 - 1)
    assert perro.estado != Estado.DORMIR
    pasar(perro, 2)
    assert perro.estado == Estado.DORMIR

def test_con_menos_energia_pasea_menos():
    for semilla in range(5):
        normal, cansado = (Mascota(Ajustes(), AREA, random.Random(semilla)) for _ in range(2))
        cansado.energia = 0.5
        assert hasta(cansado, Estado.CAMINAR) == pytest.approx(
            2 * hasta(normal, Estado.CAMINAR), abs=0.1)


def test_se_rasca_y_bosteza_de_vez_en_cuando():
    m = Mascota(Ajustes(paseo="poco", minutos_dormir=120), AREA, random.Random(1))
    duran, previo = {}, None
    for _ in range(30 * 60 * 20):
        m.avanzar(1 / 30, [SUELO], AREA)
        if m.estado in (Estado.RASCARSE, Estado.BOSTEZAR):
            if m.estado != previo:
                duran.setdefault(m.estado, []).append(0)
            duran[m.estado][-1] += 1 / 30
        previo = m.estado
    assert duran[Estado.RASCARSE] == pytest.approx([3.0] * len(duran[Estado.RASCARSE]), abs=0.07)
    assert duran[Estado.BOSTEZAR] == pytest.approx([1.2] * len(duran[Estado.BOSTEZAR]), abs=0.07)

def test_se_puede_cambiar_un_paseo_por_otra_cosa():
    m = Mascota(Ajustes(paseo="mucho"), AREA, random.Random(1))
    veces = []
    m.al_pasear = lambda: veces.append(1) or True
    pasar(m, 60)
    assert 5 <= len(veces) <= 21  # tras cada una vuelve a reposar de 3 a 10 s
    assert m.x == 960 and m.andado == 0
    m.al_pasear = lambda: False
    pasar(m, 60)
    assert m.andado > 0

def test_una_orden_no_es_un_paseo(perro):
    perro.al_pasear = lambda: pytest.fail("no iba a pasear")
    perro.ir_a(1200)
    pasar(perro, 5)
    assert perro.x == 1200
