import random

import pytest

from darchenco.ajustes import Ajustes
from darchenco.estados import Estado
from darchenco.juegos import Actividad, Juegos
from darchenco.mascota import Mascota
from darchenco.superficies import Rect, Superficie, suelo

AREA = Rect(0, 0, 1920, 1040)
CHICA = Rect(0, 0, 1280, 680)
VENTANA = Superficie(7, 100, 700, 400)
LEJOS = (1900, 500)


class Escena:
    """El perrito y sus juegos, avanzando juntos como en el programa."""

    def __init__(self, semilla=1, dt=1 / 30, **ajustes):
        # Que no se duerma mientras se espera algo largo.
        ajustes = {"minutos_dormir": 120} | ajustes
        self.m = Mascota(Ajustes(**ajustes), AREA, random.Random(semilla))
        self.j = Juegos(self.m, random.Random(semilla))
        self.dt = dt
        self.area = AREA
        self.ventanas = []
        self.cursor = LEJOS
        self.terminadas = []

    def paso(self):
        self.m.avanzar(self.dt, [suelo(self.area), *self.ventanas], self.area)
        fin = self.j.avanzar(self.dt, self.area, self.cursor)
        if fin:
            self.terminadas.append(fin)

    def pasar(self, segundos):
        for _ in range(round(segundos / self.dt)):
            self.paso()

    def hasta(self, listo, limite=60.0):
        """Avanza hasta que se cumpla y devuelve los segundos que han pasado."""
        for n in range(round(limite / self.dt)):
            if listo():
                return n * self.dt
            self.paso()
        pytest.fail(f"no ocurrió en {limite} s")

    def hasta_estado(self, estado, limite=60.0):
        return self.hasta(lambda: self.m.estado == estado, limite)

    def hasta_acabar(self, limite=60.0):
        return self.hasta(lambda: self.j.actividad is None, limite)

    def nombres(self):
        return [o.nombre for o in self.j.objetos]

    def objeto(self, nombre):
        return next(o for o in self.j.objetos if o.nombre == nombre)

    def poner_en(self, x, y=1039):
        self.m.agarrar(); self.m.mover(x, y); self.m.soltar()
        self.pasar(2)

    def todo_dentro(self):
        for o in self.j.objetos:
            ancho, alto = o.medidas
            assert self.area.x + ancho / 2 <= o.x <= self.area.derecha - ancho / 2, o
            assert self.area.y + alto <= o.y <= self.area.abajo, o


@pytest.fixture(params=[1 / 30, 0.1], ids=["30 por segundo", "10 por segundo"])
def escena(request):
    return Escena(dt=request.param)


# Pelota

def test_trae_la_pelota_tres_veces(escena):
    sitio = escena.m.x
    assert escena.j.empezar(Actividad.PELOTA)
    escena.paso()
    pelota = escena.objeto("pelota")
    for vx, vy in ((1500, -900), (-2500, -200), (300, -1500)):
        assert escena.j.actividad == Actividad.PELOTA and not pelota.en_boca
        escena.j.lanzar_pelota(vx, vy)
        escena.hasta(lambda: pelota.en_boca)
        assert escena.m.estado == Estado.ATRAPAR
        escena.hasta(lambda: not pelota.en_boca)
        assert abs(escena.m.x - sitio) <= escena.m.lado
        assert abs(pelota.x - sitio) <= escena.m.lado
    escena.paso()
    assert escena.terminadas == [Actividad.PELOTA]
    assert escena.j.objetos == [] and escena.m.ocupado is False


def test_pelota_sin_lanzar_termina_a_los_20_s(escena):
    escena.j.empezar(Actividad.PELOTA)
    escena.paso()
    pelota = escena.objeto("pelota")
    assert escena.m.direccion == (1 if pelota.x > escena.m.x else -1)
    assert escena.hasta_acabar() == pytest.approx(20, abs=0.3)
    assert escena.terminadas == [Actividad.PELOTA] and escena.j.objetos == []


def test_tras_traerla_espera_otros_20_s(escena):
    escena.j.empezar(Actividad.PELOTA)
    escena.pasar(15)
    escena.j.lanzar_pelota(800, -300)
    escena.hasta(lambda: escena.objeto("pelota").en_boca)
    escena.hasta(lambda: not escena.objeto("pelota").en_boca)
    assert escena.hasta_acabar() == pytest.approx(20, abs=0.3)


def test_la_mira_aunque_la_muevan_al_otro_lado(escena):
    escena.j.empezar(Actividad.PELOTA)
    escena.paso()
    pelota = escena.objeto("pelota")
    for x, direccion in ((200, -1), (1700, 1)):
        pelota.x = x
        escena.pasar(0.2)
        assert escena.m.direccion == direccion


def test_junto_al_borde_la_pelota_y_el_cuenco_van_al_otro_lado(escena):
    for actividad, nombre in ((Actividad.PELOTA, "pelota"), (Actividad.COMER, "cuenco_comida")):
        for x in (0, 1920):
            escena.j.parar()
            escena.poner_en(x)
            escena.m.direccion = 1 if x else -1  # mirando al borde
            escena.j.empezar(actividad)
            escena.paso()
            o = escena.objeto(nombre)
            assert abs(o.x - escena.m.x) == escena.m.lado / 2
            assert escena.m.direccion == (1 if o.x > escena.m.x else -1)


def test_lanzar_sin_jugar_a_la_pelota_no_hace_nada(escena):
    escena.j.lanzar_pelota(500, 0)
    escena.j.empezar(Actividad.COMER)
    escena.paso()
    escena.j.lanzar_pelota(500, 0)
    escena.pasar(1)
    assert escena.nombres() == ["cuenco_comida"]


def test_deja_que_la_pelota_se_aleje_antes_de_correr(escena):
    escena.j.empezar(Actividad.PELOTA)
    escena.paso()
    escena.j.lanzar_pelota(900 * escena.m.direccion, 0)
    escena.pasar(0.2)
    assert escena.m.estado == Estado.QUIETO
    escena.hasta_estado(Estado.CAMINAR, 1)


def test_no_se_le_quita_de_la_boca(escena):
    escena.j.empezar(Actividad.PELOTA)
    escena.paso()
    pelota = escena.objeto("pelota")
    escena.j.lanzar_pelota(1500, 0)
    escena.hasta(lambda: pelota.en_boca)
    escena.j.lanzar_pelota(-3000, 0)
    escena.pasar(0.5)
    assert pelota.en_boca and abs(pelota.x - escena.m.x) <= escena.m.lado / 2


# Cursor

def test_el_cursor_quieto_encima_no_lo_hace_temblar(escena):
    escena.cursor = (escena.m.x + 3, 500)
    escena.j.empezar(Actividad.CURSOR)
    direcciones = [escena.m.direccion]
    while escena.j.actividad:
        escena.paso()
        direcciones.append(escena.m.direccion)
    assert sum(a != b for a, b in zip(direcciones, direcciones[1:])) <= 2
    assert escena.terminadas == [Actividad.CURSOR]


def test_corre_tras_el_cursor_y_lo_atrapa(escena):
    escena.cursor = (1400, 100)
    escena.j.empezar(Actividad.CURSOR)
    escena.hasta_estado(Estado.ATRAPAR)
    assert abs(escena.m.x - 1400) <= escena.m.lado / 2
    assert escena.hasta_estado(Estado.FELIZ) == pytest.approx(0.4, abs=0.11)
    escena.hasta_acabar()
    assert escena.terminadas == [Actividad.CURSOR]


def test_si_no_alcanza_el_cursor_lo_deja_a_los_8_s(escena):
    escena.j.empezar(Actividad.CURSOR)
    pasado = 0
    while escena.j.actividad:
        escena.cursor = (escena.m.x + 500, 500)
        escena.paso()
        pasado += escena.dt
        assert escena.m.estado != Estado.ATRAPAR
    assert pasado == pytest.approx(8, abs=0.3)
    x = escena.m.x
    escena.pasar(1)
    assert abs(escena.m.x - x) <= 1  # no sigue corriendo


@pytest.mark.parametrize("x", [0, 1919])
def test_atrapa_el_cursor_en_el_borde(escena, x):
    escena.poner_en(300 if x == 0 else 1600)
    escena.cursor = (x, 500)
    escena.j.empezar(Actividad.CURSOR)
    escena.hasta_estado(Estado.ATRAPAR, 8)


def test_con_el_cursor_en_otra_pantalla_espera_quieto_en_el_borde(escena):
    escena.poner_en(1700)
    escena.cursor = (2600, 500)
    escena.j.empezar(Actividad.CURSOR)
    escena.pasar(4)
    for _ in range(20):
        escena.paso()
        assert escena.m.estado == Estado.QUIETO


# Hueso

def enterrar(escena):
    escena.j.empezar(Actividad.HUESO)
    escena.hasta_acabar()
    return escena.objeto("monton")


def test_esconde_y_encuentra_el_hueso(escena):
    escena.j.empezar(Actividad.HUESO)
    escena.paso()
    assert escena.objeto("hueso").en_boca
    escena.hasta_estado(Estado.ESCARBAR)
    assert escena.hasta_acabar() == pytest.approx(3, abs=0.2)
    assert escena.nombres() == ["monton"] and escena.m.ocupado is False
    x = escena.objeto("monton").x
    assert 5 * 60 - 1 <= escena.hasta(lambda: escena.j.actividad, 16 * 60) <= 15 * 60 + 60
    escena.hasta_estado(Estado.OLFATEAR)
    assert abs(escena.m.x - x) <= escena.m.lado / 2 + 1
    assert escena.m.direccion == (1 if x > escena.m.x else -1)
    escena.hasta_estado(Estado.ESCARBAR)
    assert escena.objeto("monton").x == x
    escena.hasta_estado(Estado.FELIZ)
    assert escena.nombres() == ["hueso"]
    assert abs(escena.objeto("hueso").x - x) <= escena.m.lado / 2
    escena.hasta_acabar()
    assert escena.terminadas == [Actividad.HUESO] * 2 and escena.j.objetos == []


def test_pedir_hueso_con_uno_enterrado_lo_saca(escena):
    enterrar(escena)
    assert escena.j.empezar(Actividad.HUESO)
    escena.hasta_estado(Estado.OLFATEAR)
    escena.hasta_acabar()
    assert escena.j.objetos == []


@pytest.mark.parametrize("ocupar, liberar", [
    (lambda e: e.m.dormir(), lambda e: e.m.clic()),
    (lambda e: e.m.mostrar(Estado.PENSAR, 9999), lambda e: e.m.mostrar(Estado.FELIZ, 1)),
    (lambda e: e.m.agarrar(), lambda e: e.m.soltar()),
    (lambda e: setattr(e.m, "ocupado", True), lambda e: setattr(e.m, "ocupado", False)),
])
def test_si_no_esta_libre_el_hueso_espera(ocupar, liberar):
    e = Escena(dt=0.1)
    enterrar(e)
    ocupar(e)
    for _ in range(16 * 600):
        e.paso()
        assert e.j.actividad is None
    liberar(e)
    e.hasta(lambda: e.j.actividad == Actividad.HUESO, 10)


def test_otro_juego_o_agarrarlo_no_pierden_el_hueso(escena):
    monton = enterrar(escena)
    escena.j.empezar(Actividad.COMER)
    escena.hasta_acabar()
    escena.j.empezar(Actividad.HUESO)
    escena.hasta_estado(Estado.ESCARBAR)
    escena.m.agarrar()
    escena.paso()
    assert escena.j.objetos == [monton]
    escena.m.soltar()
    escena.hasta(lambda: escena.j.actividad == Actividad.HUESO, 16 * 60)


@pytest.mark.parametrize("x", [20, 60, 1860, 1900])
def test_saca_el_hueso_junto_al_borde(escena, x):
    monton = enterrar(escena)
    monton.x = x
    for desde in (0, x, 1920):
        escena.poner_en(desde)
        escena.j.empezar(Actividad.HUESO)
        escena.hasta_estado(Estado.OLFATEAR)
        assert abs(escena.m.x - x) == pytest.approx(escena.m.lado / 2, abs=1)
        assert escena.m.direccion == (1 if x > escena.m.x else -1)


# Comer, beber, cama y trucos

@pytest.mark.parametrize("actividad, estado, cuenco", [
    (Actividad.COMER, Estado.COMER, "cuenco_comida"),
    (Actividad.BEBER, Estado.BEBER, "cuenco_agua"),
])
def test_come_y_bebe_6_s(escena, actividad, estado, cuenco):
    escena.j.empezar(actividad)
    escena.paso()
    assert escena.m.estado == estado and escena.nombres() == [cuenco]
    assert (escena.objeto(cuenco).x - escena.m.x) * escena.m.direccion > 0
    assert escena.hasta_acabar() == pytest.approx(6, abs=0.2)
    assert escena.j.objetos == [] and escena.terminadas == [actividad]


def test_va_a_la_cama_y_se_duerme():
    e = Escena(cama=True)
    e.j.empezar(Actividad.CAMA)
    e.hasta_acabar()
    assert (e.m.estado, e.m.ocupado) == (Estado.DORMIR, False)
    assert e.m.x == pytest.approx(0.9 * 1920, abs=1) == e.objeto("cama").x
    e.pasar(5)
    assert e.m.estado == Estado.DORMIR and e.terminadas == [Actividad.CAMA]


def test_la_cama_sigue_a_los_ajustes(escena):
    escena.paso()
    assert escena.j.objetos == []
    escena.m.ajustes.cama = True
    escena.paso()
    cama = escena.objeto("cama")
    assert (cama.x, cama.y) == (0.9 * 1920, 1040)
    escena.m.ajustes.cama_x = 0.0
    escena.paso()
    assert escena.objeto("cama") is cama and cama.x == 56  # media cama, en Mediano
    escena.j.empezar(Actividad.COMER)
    escena.paso()
    assert escena.nombres() == ["cama", "cuenco_comida"]  # la cama, detrás
    escena.j.parar()
    assert escena.j.objetos == [cama]
    escena.m.ajustes.cama = False
    escena.paso()
    assert escena.j.objetos == []


@pytest.mark.parametrize("actividad, vistos, segundos", [
    (Actividad.PATA, [Estado.PATA], 0.8),
    (Actividad.RODAR, [Estado.RODAR], 0.88),
    (Actividad.MUERTO, [Estado.MUERTO, Estado.FELIZ], 4.5),
])
def test_trucos(escena, actividad, vistos, segundos):
    escena.j.empezar(actividad)
    estados = []
    pasado = 0
    while True:
        escena.paso()
        if escena.j.actividad is None:
            break
        pasado += escena.dt
        if escena.m.estado not in estados:
            estados.append(escena.m.estado)
    assert estados == vistos and escena.terminadas == [actividad]
    assert pasado == pytest.approx(segundos, abs=0.21)


# Todas las actividades

@pytest.mark.parametrize("actividad", Actividad)
def test_agarrarlo_cancela(actividad):
    for espera in (0.1, 0.5, 2):
        e = Escena(cama=True)
        e.j.empezar(actividad)
        e.pasar(espera)
        e.m.agarrar()
        e.paso()
        assert (e.j.actividad, e.m.ocupado, e.m.estado) == (None, False, Estado.COLGADO)
        assert e.nombres() == ["cama"]
        assert e.j.empezar(actividad) is False
        e.m.soltar()
        assert e.j.empezar(actividad) is False
        e.pasar(2)
        assert e.j.actividad is None and e.terminadas in ([], [actividad])


@pytest.mark.parametrize("actividad", Actividad)
def test_desde_una_ventana_baja_primero(actividad):
    e = Escena(cama=True)
    e.ventanas = [VENTANA]
    e.poner_en(300, 390)
    assert e.m.y == 400
    e.m.dormir()  # también lo despierta
    assert e.j.empezar(actividad)
    e.paso()
    assert e.m.estado == Estado.SALTAR and e.nombres() == ["cama"]
    e.hasta(lambda: e.m.y == 1040, 2)
    while e.j.actividad:
        assert e.m.y == 1040
        e.paso()
    assert e.terminadas == [actividad]


@pytest.mark.parametrize("actividad", Actividad)
def test_siempre_termina(actividad):
    for semilla in range(5):
        e = Escena(semilla, cama=True)
        e.poner_en(0)
        e.j.empezar(actividad)
        assert e.m.ocupado
        e.hasta(lambda: not e.m.ocupado, 60)
        assert e.terminadas == [actividad]


@pytest.mark.parametrize("actividad", [Actividad.CAMA, Actividad.HUESO])
def test_si_no_llega_se_rinde(actividad):
    ancha = Rect(0, 0, 7680, 1040)
    for semilla in range(6):
        e = Escena(semilla, dt=0.1, cama=True, velocidad=20)
        e.area = ancha
        e.poner_en(0)
        e.j.empezar(actividad)
        e.hasta(lambda: not e.m.ocupado, 60)
        if not e.terminadas:
            break
    else:
        pytest.fail("siempre llegó")
    assert e.nombres() == ["cama"]
    x = e.m.x
    e.pasar(1)
    assert abs(e.m.x - x) <= 1


def test_nunca_corre_mas_de_lo_que_dan_las_patas():
    for raza, velocidad, tamano in (("husky", 200, 1), ("husky", 200, 2), ("shiba", 60, 2)):
        e = Escena(raza=raza, velocidad=velocidad, tamano=tamano)
        e.poner_en(100)
        e.j.empezar(Actividad.PELOTA)
        e.paso()
        e.j.lanzar_pelota(3000, 0)
        esperada = min(velocidad * (1.4 if raza == "husky" else 1) * 2.5, 2.5 * e.m.lado)
        e.hasta_estado(Estado.CAMINAR)
        e.pasar(0.5)
        antes = e.m.andado
        e.pasar(1)
        assert e.m.andado - antes == pytest.approx(esperada, rel=0.02)


@pytest.mark.parametrize("tocar", ["clic", "acariciar"])
@pytest.mark.parametrize("actividad", Actividad)
def test_tocarlo_a_mitad_no_estropea_el_juego(actividad, tocar):
    e = Escena(cama=True)
    e.cursor = (1500, 500)
    e.j.empezar(actividad)
    e.pasar(0.5)
    getattr(e.m, tocar)()
    assert e.m.estado == Estado.FELIZ
    e.paso()
    assert e.j.actividad == actividad and e.m.estado == Estado.FELIZ
    e.hasta_acabar()
    assert e.terminadas == [actividad]


def test_empezar_otra_cancela_la_anterior(escena):
    for actividad in list(Actividad) * 2:
        assert escena.j.empezar(actividad)
        escena.pasar(0.3)
        assert escena.j.actividad in (actividad, None)
        assert len([n for n in escena.nombres() if n != "monton"]) <= 1


@pytest.mark.parametrize("actividad", Actividad)
def test_parar_lo_deja_libre_y_quieto(escena, actividad):
    escena.j.empezar(actividad)
    escena.pasar(0.5)
    escena.j.parar()
    assert (escena.j.actividad, escena.m.ocupado, escena.j.objetos) == (None, False, [])
    x = escena.m.x
    escena.pasar(0.5)
    assert escena.m.estado == Estado.QUIETO and escena.m.x == x and not escena.terminadas


def test_mandarlo_a_dormir_a_mitad_deja_el_juego(escena):
    escena.j.empezar(Actividad.COMER)
    escena.pasar(1)
    escena.m.dormir()
    escena.pasar(1)
    assert escena.j.actividad is None and escena.m.estado == Estado.DORMIR


def test_al_encoger_la_pantalla_los_objetos_entran():
    for actividad in Actividad:
        e = Escena(cama=True)
        e.poner_en(1900)
        e.j.empezar(Actividad.HUESO)
        e.hasta_acabar()
        e.objeto("monton").x = 1900
        e.j.empezar(actividad)
        e.pasar(0.5)
        e.j.lanzar_pelota(2000, -2000)
        e.pasar(0.2)
        e.area = CHICA
        e.paso()
        assert "cama" in e.nombres()
        e.todo_dentro()
        e.hasta_acabar()
        e.todo_dentro()
        assert e.m.y == 680 and e.terminadas[-1] == actividad


# Todo revuelto

@pytest.mark.parametrize("semilla", range(5))
def test_horas_de_todo_revuelto(semilla):
    azar = random.Random(semilla)
    e = Escena(semilla, dt=0.1, paseo="mucho", raza=azar.choice(["shiba", "pug", "husky"]))
    areas = [AREA, CHICA, Rect(-1280, 40, 1280, 984), Rect(0, 0, 3440, 1400)]
    seguido, anterior, agarrado = 0.0, None, 0
    for _ in range(3 * 36000):
        e.dt = azar.choice([1 / 60, 1 / 30, 0.1, 0.1])
        suerte = azar.random()
        if suerte < 0.0015:
            e.j.empezar(azar.choice(list(Actividad)))
        elif suerte < 0.007:
            e.j.lanzar_pelota(azar.uniform(-4000, 4000), azar.uniform(-4000, 4000))
        elif suerte < 0.0075:
            e.m.agarrar()
            agarrado = azar.randint(1, 30)
        elif suerte < 0.008:
            azar.choice([e.m.clic, e.m.acariciar, e.m.dormir])()
        elif suerte < 0.0083:
            e.m.mostrar(Estado.PENSAR, azar.uniform(1, 90))
        elif suerte < 0.010:
            x = azar.randint(e.area.x, e.area.derecha - 400)
            e.ventanas = [Superficie(7, x, x + 400, e.area.y + azar.randint(300, 600))]
        elif suerte < 0.011:
            e.ventanas = []
        elif suerte < 0.0113:
            e.area, e.ventanas = azar.choice(areas), []
        elif suerte < 0.0118:
            e.m.ajustes.cama = azar.random() < 0.7
            e.m.ajustes.cama_x = azar.random()
            e.m.ajustes.tamano = azar.choice([1, 2, 3])
            e.m.ajustes.velocidad = azar.randint(20, 200)
        elif suerte < 0.012:
            e.j.parar()
        elif suerte < 0.05:
            e.cursor = (azar.uniform(-2000, 4000), azar.uniform(0, 1400))
        if agarrado:
            agarrado -= 1
            e.m.mover(azar.uniform(e.area.x, e.area.derecha), azar.uniform(e.area.y, e.area.abajo))
            if not agarrado:
                e.m.soltar()
        e.paso()

        assert e.m.ocupado == (e.j.actividad is not None)
        seguido = seguido + e.dt if e.j.actividad and e.j.actividad == anterior else 0.0
        anterior = e.j.actividad
        assert seguido < 400, anterior
        nombres = e.nombres()
        assert len(nombres) == len(set(nombres)) <= 3
        assert ("cama" in nombres) == e.m.ajustes.cama
        if e.j.actividad is None:
            assert set(nombres) <= {"cama", "monton"}
        e.todo_dentro()
        if not e.m.estado == Estado.COLGADO:
            assert e.area.x <= e.m.x <= e.area.derecha and e.area.y <= e.m.y <= e.area.abajo
    # Con tanto trajín, a la pelota no siempre le da tiempo a acabar.
    assert set(e.terminadas) >= set(Actividad) - {Actividad.PELOTA}
