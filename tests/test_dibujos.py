import json
from dataclasses import replace
from pathlib import Path
import pytest
from PIL import Image
from darchenco.dibujos.generar import dibujar, en_fila
from darchenco.dibujos.piezas import PIEZAS, SHIBA, Bulto
from darchenco.estados import Estado

D = Path("darchenco/dibujos")
PERROS = [(nombre, color) for nombre, piezas in PIEZAS.items() for color in piezas.colores]
EN_EL_SUELO = [e for e in Estado if e not in (Estado.SALTAR, Estado.CAER, Estado.COLGADO)]


def comprobar_tira(tira, estado):
    datos = json.loads((D / "animaciones.json").read_text("utf-8"))[estado.value]
    assert tira.mode == "RGBA"
    assert tira.size == (48 * datos["fotogramas"], 48)
    assert {valor for _, valor in tira.getchannel("A").getcolors()} == {0, 255}
    assert len(tira.getcolors(maxcolors=99999)) <= 17


def comprobar_patas(tira):
    for i in range(tira.width // 48):
        assert tira.crop((i * 48, 0, i * 48 + 48, 48)).getchannel("A").getbbox()[3] == 48


@pytest.mark.parametrize("raza, color", PERROS)
@pytest.mark.parametrize("estado", list(Estado))
def test_tira_valida(raza, color, estado):
    comprobar_tira(Image.open(D / raza / color / f"{estado.value}.png"), estado)


@pytest.mark.parametrize("raza, color", PERROS)
@pytest.mark.parametrize("estado", EN_EL_SUELO)
def test_patas_en_el_suelo(raza, color, estado):
    comprobar_patas(Image.open(D / raza / color / f"{estado.value}.png"))


# --- Una raza inventada, solo para probar que las medidas son de cada una ----

NARIZ = (14, 9)


def paticorto():
    """Patas 4 px más cortas y 1 más gruesas, cabeza más ancha y morro en otro sitio."""
    def bajar(punto):
        return punto[0], punto[1] + 4

    def bajar_bulto(bulto):
        return Bulto(*(tuple((x0, y0 + 4, x1, y1 + 4, letra) for x0, y0, x1, y1, letra in grupo)
                       for grupo in (bulto.relleno, bulto.manchas)))

    de_pie = SHIBA.posturas["de_pie"]
    de_pie = replace(de_pie, tronco=bajar_bulto(de_pie.tronco), cabeza=bajar(de_pie.cabeza),
                     cola=bajar(de_pie.cola),
                     patas={cual: bajar(punto) for cual, punto in de_pie.patas.items()})
    return replace(SHIBA, cabeza=[fila[:12] + fila[11] + fila[12:] for fila in SHIBA.cabeza],
                   cara=replace(SHIBA.cara, ojos=((8, 6), (18, 6)), cejas=(), nariz=NARIZ,
                                boca=(14, 12), orejas=((4, 1), (19, 1))),
                   posturas=SHIBA.posturas | {"de_pie": de_pie}, grosor_pata=5, alcance=0.5)


@pytest.fixture(scope="module")
def tiras_paticorto():
    piezas = paticorto()
    return {estado: en_fila(cuadros)
            for estado, cuadros in dibujar(piezas, piezas.colores["naranja"]).items()}


@pytest.mark.parametrize("estado", list(Estado))
def test_otra_raza_da_tiras_validas(tiras_paticorto, estado):
    comprobar_tira(tiras_paticorto[estado], estado)
    if estado in EN_EL_SUELO:
        comprobar_patas(tiras_paticorto[estado])


def test_otra_raza_usa_sus_medidas(tiras_paticorto):
    def panza(tira):  # última fila pintada entre las patas de delante y las de detrás
        return tira.crop((23, 0, 24, 48)).getchannel("A").getbbox()[3]

    def es_nariz(tira, cabeza, nariz):
        x, y = cabeza[0] + nariz[0], cabeza[1] + nariz[1]
        return all(tira.getpixel((x + i, y)) == (0x25, 0x1A, 0x24, 255) for i in (-1, 0, 1))

    shiba = Image.open(D / "shiba/naranja/quieto.png")
    otra = tiras_paticorto[Estado.QUIETO]
    assert panza(otra) == panza(shiba) + 4
    assert es_nariz(shiba, (21, 14), (13, 10))
    assert es_nariz(otra, (21, 18), NARIZ)


def test_cabeza_desigual_da_error_claro():
    with pytest.raises(ValueError, match="filas de la cabeza"):
        replace(SHIBA, cabeza=SHIBA.cabeza[:-1] + ["CCC"])


def test_cara_fuera_de_la_cabeza_da_error_claro():
    with pytest.raises(ValueError, match="17x17"):
        replace(SHIBA, cabeza=[fila[:17] for fila in SHIBA.cabeza])
