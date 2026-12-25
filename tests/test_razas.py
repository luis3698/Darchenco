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


def test_de_fabrica_esta_el_shiba():
    assert RAZAS["shiba"] == Raza("shiba", "Shiba", {"naranja": "Naranja"}, 1.0, 1.0, 1.0)


def test_una_raza_no_se_puede_cambiar():
    with pytest.raises(AttributeError):
        RAZAS["shiba"].velocidad = 2.0


def test_el_mismo_dia_sale_el_mismo_perro(tres_razas):
    assert raza_del_dia(date(2026, 12, 25)) == raza_del_dia(date(2026, 12, 25))


def test_no_repite_raza_dos_dias_seguidos_y_salen_todas(tres_razas):
    salidas = [raza_del_dia(d)[0] for d in DIAS]
    assert all(hoy != manana for hoy, manana in zip(salidas, salidas[1:]))
    assert set(salidas) == set(tres_razas)


def test_cada_raza_sale_con_todos_sus_colores(tres_razas):
    salidas = {raza_del_dia(d) for d in DIAS}
    assert salidas == {(r.id, c) for r in tres_razas.values() for c in r.colores}


def test_con_una_sola_raza_sale_esa():
    assert {raza_del_dia(d) for d in DIAS} == {("shiba", "naranja")}
