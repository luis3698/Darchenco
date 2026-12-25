from datetime import date, timedelta

import pytest

from darchenco import razas
from darchenco.razas import RAZAS, Raza, raza_del_dia

# Empieza en diciembre para que los 60 días crucen un cambio de año.
DIAS = [date(2026, 12, 1) + timedelta(days=n) for n in range(60)]


def ficticia(id, *colores):
    return Raza(id, id.title(), {c: c.title() for c in colores}, 1.0, 1.0, 1.0)


@pytest.fixture
def tres_razas(monkeypatch):
    perros = [
        ficticia("uno", "rojo", "azul"),
        ficticia("dos", "verde"),
        ficticia("tres", "gris", "negro", "blanco"),
    ]
    monkeypatch.setattr(razas, "RAZAS", {p.id: p for p in perros})
    return razas.RAZAS


# Paseo, velocidad y sueño de cada perro.
CARACTERES = {
    "shiba": (1.0, 1.0, 1.0), "chihuahua": (1.3, 1.2, 0.9), "salchicha": (0.9, 0.8, 1.2),
    "pug": (0.6, 0.7, 2.0), "corgi": (1.3, 1.1, 1.0), "golden": (1.1, 1.0, 1.0),
    "husky": (1.8, 1.4, 0.6), "labrador": (1.2, 1.0, 1.1), "pastor_aleman": (1.2, 1.2, 0.7),
    "rottweiler": (0.8, 0.9, 1.1), "dalmata": (1.6, 1.3, 0.7), "ganadero": (1.7, 1.4, 0.6),
}


def test_de_fabrica_esta_el_shiba_naranja():
    assert next(iter(RAZAS)) == "shiba"
    assert next(iter(RAZAS["shiba"].colores.items())) == ("naranja", "Naranja")


@pytest.mark.parametrize("raza", list(RAZAS.values()), ids=lambda raza: raza.id)
def test_caracter_de_cada_perro(raza):
    assert (raza.paseo, raza.velocidad, raza.sueno) == CARACTERES[raza.id]


@pytest.mark.parametrize("raza", list(RAZAS.values()), ids=lambda raza: raza.id)
def test_nombres_visibles_con_una_mayuscula_inicial(raza):
    for nombre in (raza.nombre, *raza.colores.values()):
        assert nombre == nombre.capitalize()


def test_una_raza_no_se_puede_cambiar():
    with pytest.raises(AttributeError):
        RAZAS["shiba"].velocidad = 2.0


def test_el_mismo_dia_sale_el_mismo_perro(tres_razas):
    assert raza_del_dia(date(2026, 12, 25)) == raza_del_dia(date(2026, 12, 25))


@pytest.fixture
def catalogo(monkeypatch):
    """Cambia el catálogo por n razas ficticias, de uno a tres colores."""

    def poner(n):
        perros = [ficticia(f"r{i}", *("abc"[: 1 + i % 3])) for i in range(n)]
        monkeypatch.setattr(razas, "RAZAS", {p.id: p for p in perros})
        return razas.RAZAS

    return poner


def bloques(n, cuantos):
    """Las razas de cada tanda de n días, para muchas tandas seguidas."""
    primero = date(2026, 12, 1).toordinal() // n * n
    return [
        [raza_del_dia(date.fromordinal(primero + b * n + i))[0] for i in range(n)]
        for b in range(cuantos)
    ]


@pytest.mark.parametrize("n", [2, 3, 12])
def test_no_repite_raza_dos_dias_seguidos(catalogo, n):
    catalogo(n)
    salidas = [raza for bloque in bloques(n, 500) for raza in bloque]
    assert all(hoy != manana for hoy, manana in zip(salidas, salidas[1:]))


@pytest.mark.parametrize("n", [2, 3, 12])
def test_cada_tanda_trae_todas_las_razas_una_vez(catalogo, n):
    perros = catalogo(n)
    assert all(sorted(bloque) == sorted(perros) for bloque in bloques(n, 100))


@pytest.mark.parametrize("n", [3, 12])
def test_el_orden_cambia_de_una_tanda_a_otra(catalogo, n):
    catalogo(n)
    ordenes = [tuple(bloque) for bloque in bloques(n, 100)]
    assert len(set(ordenes)) > 3


@pytest.mark.parametrize("n", [1, 2, 3, 12])
def test_todos_los_colores_salen_en_pocas_tandas(catalogo, n):
    perros = catalogo(n)
    todos = {(r.id, c) for r in perros.values() for c in r.colores}
    # Con tres colores como mucho, bastan cuatro tandas desde cualquier día.
    for inicio in range(0, 200, 7):
        dias = (date.fromordinal(DIAS[0].toordinal() + inicio + i) for i in range(4 * n))
        assert {raza_del_dia(d) for d in dias} == todos


# Valores fijos: si el sorteo cambiara de un arranque a otro, saltaría aquí.
@pytest.mark.parametrize("n, dia, perro", [
    (3, date(2026, 12, 25), ("r2", "b")),
    (3, date(2026, 12, 26), ("r0", "a")),
    (3, date(2027, 1, 1), ("r2", "a")),
    (3, date(2030, 6, 15), ("r2", "b")),
    (12, date(2026, 12, 25), ("r11", "c")),
    (12, date(2026, 12, 26), ("r5", "c")),
    (12, date(2027, 1, 1), ("r9", "a")),
    (12, date(2030, 6, 15), ("r9", "a")),
])
def test_cada_fecha_tiene_su_perro(catalogo, n, dia, perro):
    catalogo(n)
    assert raza_del_dia(dia) == perro


def test_con_una_sola_raza_sale_esa(catalogo):
    catalogo(1)
    assert {raza_del_dia(d) for d in DIAS} == {("r0", "a")}
