import json
import logging
import os
from datetime import date

import pytest

from darchenco.ajustes import Ajustes, carpeta_datos, cargar, guardar, perro_actual
from darchenco.razas import RAZAS, Raza, raza_del_dia


@pytest.fixture(autouse=True)
def datos(tmp_path, monkeypatch):
    monkeypatch.setenv("DARCHENCO_DATOS", str(tmp_path))
    return tmp_path


@pytest.fixture
def otra_raza(monkeypatch):
    colores = {"gris": "Gris", "negro": "Negro"}
    monkeypatch.setitem(RAZAS, "otra", Raza("otra", "Otra", colores, 1.0, 1.0, 1.0))


def escribir(datos, contenido):
    (datos / "ajustes.json").write_text(json.dumps(contenido), "utf-8")


def test_sin_archivo_usa_fabrica():
    assert cargar() == Ajustes()


def test_guardar_y_cargar():
    guardar(Ajustes(tamano=2, paseo="mucho"))
    assert cargar() == Ajustes(tamano=2, paseo="mucho")


def test_guardar_y_cargar_todos_los_campos(otra_raza):
    ajustes = Ajustes(
        tamano=2, velocidad=150, paseo="poco", subir_ventanas=False,
        minutos_dormir=45, globo=False, esconder_pantalla_completa=False,
        raza="otra", color="negro", nombres={"otra": "Ñoño"},
        caracter=False, perro_sorpresa=True,
    )
    guardar(ajustes)
    assert cargar() == ajustes


@pytest.mark.parametrize("texto", ["", "{roto", "[]", "null"])
def test_archivo_danado_guarda_copia(datos, texto):
    (datos / "ajustes.json").write_text(texto, "utf-8")
    assert cargar() == Ajustes()
    assert (datos / "ajustes.danado.json").read_text("utf-8") == texto


def test_archivo_que_no_es_utf8_guarda_copia(datos):
    crudo = b'{"nombres": {"shiba": "Pe\xf1a"}}'
    (datos / "ajustes.json").write_bytes(crudo)
    assert cargar() == Ajustes()
    assert (datos / "ajustes.danado.json").read_bytes() == crudo


def test_archivo_ilegible_usa_fabrica(datos):
    # Una carpeta con ese nombre: ni se puede leer ni se puede copiar.
    (datos / "ajustes.json").mkdir()
    assert cargar() == Ajustes()


def test_json_demasiado_anidado_cuenta_como_danado(datos):
    texto = "[" * 100_000
    (datos / "ajustes.json").write_text(texto, "utf-8")
    assert cargar() == Ajustes()
    assert (datos / "ajustes.danado.json").read_text("utf-8") == texto


def test_cada_archivo_danado_tiene_su_copia(datos):
    for texto in ("{uno", "{dos", "{tres"):
        (datos / "ajustes.json").write_text(texto, "utf-8")
        cargar()
    copias = ["ajustes.danado.json", "ajustes.danado-2.json", "ajustes.danado-3.json"]
    assert [(datos / c).read_text("utf-8") for c in copias] == ["{uno", "{dos", "{tres"]


def test_si_no_se_puede_copiar_queda_anotado(datos, caplog):
    (datos / "ajustes.json").mkdir()
    with caplog.at_level(logging.WARNING):
        assert cargar() == Ajustes()
    [aviso] = caplog.records
    assert aviso.levelno == logging.WARNING
    assert "ajustes.json" in aviso.getMessage()


def test_acepta_archivo_con_marca_bom(datos):
    (datos / "ajustes.json").write_text('{"tamano": 2}', "utf-8-sig")
    assert cargar() == Ajustes(tamano=2)


def test_valor_malo_solo_afecta_a_su_campo(datos):
    (datos / "ajustes.json").write_text('{"tamano": 9, "velocidad": "x", "minutos_dormir": 5, "futuro": 1}', "utf-8")
    assert cargar() == Ajustes(minutos_dormir=5)


@pytest.mark.parametrize("campo, valor", [
    ("tamano", True), ("tamano", 2.0), ("tamano", 1), ("tamano", 4),
    ("velocidad", True), ("velocidad", 19), ("velocidad", 201),
    ("minutos_dormir", True), ("minutos_dormir", 0), ("minutos_dormir", 121),
    ("paseo", "nada"), ("paseo", ["poco"]),
    ("subir_ventanas", 0), ("globo", "no"), ("esconder_pantalla_completa", None),
    ("caracter", 0), ("perro_sorpresa", 1),
    ("raza", ["shiba"]), ("color", {}), ("nombres", ["Canela"]),
])
def test_valor_no_admitido_queda_de_fabrica(datos, campo, valor):
    escribir(datos, {campo: valor})
    assert cargar() == Ajustes()


@pytest.mark.parametrize("campo, valor", [
    ("velocidad", 20), ("velocidad", 200), ("minutos_dormir", 1), ("minutos_dormir", 120),
])
def test_los_extremos_valen(datos, campo, valor):
    escribir(datos, {campo: valor})
    assert getattr(cargar(), campo) == valor


def test_raza_y_nombres_invalidos(datos):
    (datos / "ajustes.json").write_text('{"raza": "gato", "color": "verde", "nombres": {"shiba": " Canela ", "gato": "Miau"}}', "utf-8")
    assert cargar() == Ajustes(nombres={"shiba": "Canela"})


@pytest.mark.parametrize("color", [None, "naranja", "verde"])
def test_color_que_no_es_de_la_raza_pasa_al_primero(datos, otra_raza, color):
    escribir(datos, {"raza": "otra"} | ({"color": color} if color else {}))
    assert cargar() == Ajustes(raza="otra", color="gris")


@pytest.mark.parametrize("nombre", ["", "   ", "x" * 21, 7, None])
def test_nombre_malo_se_descarta_sin_perder_los_demas(datos, otra_raza, nombre):
    escribir(datos, {"nombres": {"shiba": nombre, "otra": "x" * 20}})
    assert cargar().nombres == {"otra": "x" * 20}


@pytest.mark.parametrize("nombre", ["Ca\nnela", "Ca\tnela", "Rex\x00", "Rex\x1b", "Re\u200bx"])
def test_nombre_con_caracteres_no_imprimibles_se_descarta(datos, nombre):
    escribir(datos, {"nombres": {"shiba": nombre}})
    assert cargar().nombres == {}


@pytest.mark.parametrize("nombre", ["Don Perro", "Ñandú 2"])
def test_nombre_con_espacios_cifras_y_acentos_vale(datos, nombre):
    escribir(datos, {"nombres": {"shiba": nombre}})
    assert cargar().nombres == {"shiba": nombre}


def test_guardar_crea_la_carpeta(datos, monkeypatch):
    nueva = datos / "no" / "existe"
    monkeypatch.setenv("DARCHENCO_DATOS", str(nueva))
    guardar(Ajustes(tamano=2))
    assert cargar() == Ajustes(tamano=2)
    assert [p.name for p in nueva.iterdir()] == ["ajustes.json"]


def test_si_guardar_falla_queda_el_archivo_anterior(monkeypatch):
    guardar(Ajustes(tamano=2))

    def fallar(origen, destino):
        raise OSError("disco lleno")

    monkeypatch.setattr(os, "replace", fallar)
    with pytest.raises(OSError):
        guardar(Ajustes(paseo="mucho"))
    assert cargar() == Ajustes(tamano=2)


def test_carpeta_de_la_variable(datos):
    assert carpeta_datos() == datos


def test_sin_variable_usa_appdata(tmp_path, monkeypatch):
    monkeypatch.delenv("DARCHENCO_DATOS")
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert carpeta_datos() == tmp_path / "Darchenco"


def test_perro_actual_es_el_elegido(otra_raza):
    assert perro_actual(Ajustes(raza="otra", color="negro"), date(2026, 12, 25)) == ("otra", "negro")


def test_perro_actual_con_sorpresa_es_el_del_dia(otra_raza):
    ajustes = Ajustes(raza="otra", color="negro", perro_sorpresa=True)
    for dia in (date(2026, 12, 25), date(2026, 12, 26)):
        assert perro_actual(ajustes, dia) == raza_del_dia(dia)
