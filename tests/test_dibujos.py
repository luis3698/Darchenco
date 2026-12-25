import json
from dataclasses import replace
from pathlib import Path
import pytest
from PIL import Image, ImageChops
from darchenco.dibujos import generar, muestra
from darchenco.dibujos.generar import dibujar, en_fila
from darchenco.dibujos.piezas import PIEZAS, SHIBA, Cuerpo, cadena
from darchenco.estados import Estado

D = Path("darchenco/dibujos")
PERROS = [(nombre, color) for nombre, piezas in PIEZAS.items() for color in piezas.colores]
EN_EL_SUELO = [e for e in Estado if e not in (Estado.SALTAR, Estado.CAER, Estado.COLGADO)]
SIN_MOVER_LAS_PATAS = [Estado.QUIETO, Estado.PARPADEO, Estado.MIRAR, Estado.ESCUCHAR,
                       Estado.PENSAR, Estado.HABLAR, Estado.CONFUNDIDO, Estado.GAFITAS]
MINIMOS = {Estado.CAMINAR: 8, Estado.QUIETO: 4, Estado.DORMIR: 4, Estado.FELIZ: 4,
           Estado.HABLAR: 4, Estado.COLGADO: 4, Estado.PARPADEO: 3}


def leer_tiempos():
    return json.loads((D / "animaciones.json").read_text("utf-8"))


def cuadros_de(tira):
    return [tira.crop((x, 0, x + 48, 48)) for x in range(0, tira.width, 48)]


def comprobar_tira(tira, estado):
    assert tira.mode == "RGBA"
    assert tira.size == (48 * leer_tiempos()[estado.value]["fotogramas"], 48)
    assert {valor for _, valor in tira.getchannel("A").getcolors()} == {0, 255}


def comprobar_patas(tira):
    for cuadro in cuadros_de(tira):
        assert cuadro.getchannel("A").getbbox()[3] == 48


def comprobar_colores(tiras):
    """El límite es de todos los dibujos juntos, no de cada uno."""
    colores = {color for tira in tiras for _, color in tira.getcolors(maxcolors=99999)}
    assert len({color for color in colores if color[3]}) <= 16


def comprobar_partes_quietas(tiras):
    """De las rodillas para abajo no cambia nada mientras está de pie sin andar."""
    def patas(cuadro):
        return cuadro.crop((0, 38, 48, 48)).tobytes()

    referencia = patas(cuadros_de(tiras[Estado.QUIETO])[0])
    for estado in SIN_MOVER_LAS_PATAS:
        assert all(patas(c) == referencia for c in cuadros_de(tiras[estado])), estado


def tiras_guardadas(raza, color):
    return {e: Image.open(D / raza / color / f"{e.value}.png") for e in Estado}


@pytest.mark.parametrize("raza, color", PERROS)
@pytest.mark.parametrize("estado", list(Estado))
def test_tira_valida(raza, color, estado):
    comprobar_tira(Image.open(D / raza / color / f"{estado.value}.png"), estado)


@pytest.mark.parametrize("raza, color", PERROS)
@pytest.mark.parametrize("estado", EN_EL_SUELO)
def test_patas_en_el_suelo(raza, color, estado):
    comprobar_patas(Image.open(D / raza / color / f"{estado.value}.png"))


@pytest.mark.parametrize("raza, color", PERROS)
def test_dieciseis_colores_en_total(raza, color):
    comprobar_colores(tiras_guardadas(raza, color).values())


@pytest.mark.parametrize("raza, color", PERROS)
def test_lo_que_no_se_mueve_esta_quieto(raza, color):
    comprobar_partes_quietas(tiras_guardadas(raza, color))


@pytest.mark.parametrize("estado", list(Estado))
def test_fotogramas_minimos(estado):
    datos = leer_tiempos()[estado.value]
    assert datos["fotogramas"] >= MINIMOS.get(estado, 2)
    assert datos["ms"] > 0 and isinstance(datos["repite"], bool)


def test_lo_guardado_es_lo_que_sale_del_generador(tmp_path):
    generar.guardar(generar.dibujar_todo(), tmp_path)

    def archivos(carpeta):
        return {r.relative_to(carpeta) for tipo in ("*.png", "*.json") for r in carpeta.rglob(tipo)}

    assert archivos(D) == archivos(tmp_path)
    assert (D / "animaciones.json").read_text("utf-8") == (
        tmp_path / "animaciones.json").read_text("utf-8")
    for ruta in archivos(tmp_path):
        if ruta.suffix == ".png":
            guardado, nuevo = Image.open(D / ruta), Image.open(tmp_path / ruta)
            assert guardado.size == nuevo.size, ruta
            assert guardado.tobytes() == nuevo.tobytes(), ruta


def test_muestra_sin_extension_y_en_carpeta_nueva(tmp_path):
    cuadros = [Image.new("RGBA", (48, 48), color) for color in ("red", "blue")]
    dibujos = {("shiba", "naranja"): {Estado.QUIETO: cuadros, Estado.SALTAR: cuadros}}
    tiempos = {Estado.QUIETO: (300, True), Estado.SALTAR: (200, False)}
    muestra.guardar_muestra(tmp_path / "nueva" / "prueba", dibujos, tiempos)
    assert Image.open(tmp_path / "nueva" / "prueba.gif").n_frames > 1
    assert Image.open(tmp_path / "nueva" / "prueba.png").size > (48, 48)


# --- Una raza inventada, solo para probar que las medidas son de cada una ----

def paticorto():
    """Patas más cortas, cuerpo más largo, hocico en otro sitio y orejas caídas."""
    def acortar(pata):
        return replace(pata, huesos=tuple(h * 0.6 for h in pata.huesos),
                       tobillo=(pata.tobillo[0], pata.tobillo[1] * 0.6))

    de_pie = replace(
        SHIBA.posturas["de_pie"],
        tronco=Cuerpo(formas=((8, 35, 6, 31, 34, 6.5),),
                      manchas=(("claro", (20, 41, 14, 4)),)),
        cabeza=(20, 7), cola=(5, 31),
        patas={"trasera": (8, 37, 7), "delantera": (29, 37, 28),
               "trasera_lejana": (11, 37, 13), "delantera_lejana": (32, 37, 34)})
    caida = ((("3", ((0, 7), (5, 5), (6, 15), (3, 19), (-1, 16))),),
             (("2", ((18, 6), (22, 8), (23, 14), (20, 12))),))
    cabeza = replace(SHIBA.cabeza, nariz=(21, 13), boca=(19, 16), cejas=(), rubor=(),
                     orejas=dict.fromkeys(("normal", "arriba", "baja"), caida),
                     orejas_delante=True)
    return replace(SHIBA, cabeza=cabeza, delantera=acortar(SHIBA.delantera),
                   trasera=acortar(SHIBA.trasera), alcance=0.6,
                   cola=Cuerpo(formas=cadena((0, 0, 2), (-1, -6, 1.8), (0, -11, 1.2))),
                   posturas=SHIBA.posturas | {"de_pie": de_pie})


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


def test_otra_raza_cumple_en_conjunto(tiras_paticorto):
    comprobar_colores(tiras_paticorto.values())
    comprobar_partes_quietas(tiras_paticorto)


def test_otra_raza_usa_sus_medidas(tiras_paticorto):
    def panza(tira):  # última fila pintada entre las patas de delante y las de detrás
        return tira.crop((22, 0, 23, 48)).getchannel("A").getbbox()[3]

    def es_nariz(tira, cabeza, nariz):
        x, y = cabeza[0] + nariz[0], cabeza[1] + nariz[1]
        return all(tira.getpixel((x + i, y)) == (0x2B, 0x12, 0x26, 255) for i in (-1, 0, 1))

    shiba = Image.open(D / "shiba/naranja/quieto.png")
    otra = tiras_paticorto[Estado.QUIETO]
    assert panza(otra) > panza(shiba) + 3
    assert es_nariz(shiba, (20, 3), (22, 15))
    assert es_nariz(otra, (20, 7), (21, 13))


def test_las_orejas_caidas_tapan_la_cara():
    piezas = paticorto()
    por_detras = replace(piezas, cabeza=replace(piezas.cabeza, orejas_delante=False))
    paleta = piezas.colores["naranja"]
    delante, detras = (dibujar(p, paleta)[Estado.QUIETO][0] for p in (piezas, por_detras))
    x0, y0, x1, y1 = ImageChops.difference(delante, detras).getbbox(alpha_only=False)
    assert y1 - y0 > 8


def test_cara_fuera_de_la_cabeza_da_error_claro():
    with pytest.raises(ValueError, match="17x24"):
        replace(SHIBA.cabeza, ancho=17)
