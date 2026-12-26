import hashlib
import json
import math
import subprocess
import sys
from dataclasses import replace
from itertools import combinations
from pathlib import Path
import pytest
from PIL import Image, ImageChops
from darchenco.dibujos import generar, muestra
from darchenco.dibujos.generar import Perro, dibujar_colores, en_fila
from darchenco.dibujos.perros.shiba import PERRO as SHIBA
from darchenco.dibujos.piezas import PIEZAS, SUPLENTES, Cuerpo, cadena
from darchenco.estados import Estado
from darchenco.razas import RAZAS

D = Path("darchenco/dibujos")
PERROS = [(nombre, color) for nombre, piezas in PIEZAS.items() for color in piezas.colores]
EN_EL_SUELO = [e for e in Estado if e not in (Estado.SALTAR, Estado.CAER, Estado.COLGADO)]
SIN_MOVER_LAS_PATAS = [Estado.QUIETO, Estado.PARPADEO, Estado.MIRAR, Estado.ESCUCHAR,
                       Estado.PENSAR, Estado.HABLAR, Estado.CONFUNDIDO, Estado.GAFITAS]
MINIMOS = {Estado.CAMINAR: 8, Estado.QUIETO: 4, Estado.DORMIR: 4, Estado.FELIZ: 4,
           Estado.HABLAR: 4, Estado.COLGADO: 4, Estado.PARPADEO: 3}
NOVEDADES = {  # fotogramas, milisegundos y si se repite
    Estado.ATRAPAR: (4, 100, False), Estado.COMER: (4, 160, True), Estado.BEBER: (4, 140, True),
    Estado.RASCARSE: (4, 90, True), Estado.BOSTEZAR: (4, 300, False), Estado.PATA: (4, 200, False),
    Estado.RODAR: (8, 110, False), Estado.MUERTO: (4, 350, False),
    Estado.ESCARBAR: (4, 100, True), Estado.OLFATEAR: (4, 180, True)}
OBJETOS = {"pelota": (12, 12), "hueso": (16, 10), "cuenco_comida": (20, 12),
           "cuenco_agua": (20, 12), "monton": (18, 8), "cama": (56, 20)}
RECTA_MAXIMA = 13  # la de la cara del pug, la mayor de los dibujos de la 1A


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
    for ruta in archivos(tmp_path):
        if ruta.suffix == ".json":
            assert (D / ruta).read_text("utf-8") == (tmp_path / ruta).read_text("utf-8"), ruta
        else:
            guardado, nuevo = Image.open(D / ruta), Image.open(tmp_path / ruta)
            assert guardado.size == nuevo.size, ruta
            assert guardado.tobytes() == nuevo.tobytes(), ruta


@pytest.mark.parametrize("raza", list(PIEZAS))
def test_medidas_de_cada_raza(raza):
    medidas = json.loads((D / raza / "medidas.json").read_text("utf-8"))
    assert medidas.keys() == {"alcance", "boca"}
    assert medidas["alcance"] == PIEZAS[raza].alcance
    assert isinstance(medidas["alcance"], float)


def test_las_tiras_de_la_1a_no_cambian():
    huellas = json.loads(Path("tests/huellas_1a.json").read_text("utf-8"))
    assert len(huellas) == 15 * len(PERROS)
    for ruta, huella in huellas.items():
        assert hashlib.sha256((D / ruta).read_bytes()).hexdigest() == huella, ruta


@pytest.mark.parametrize("estado", list(NOVEDADES))
def test_tiempos_de_las_novedades(estado):
    fotogramas, ms, repite = NOVEDADES[estado]
    assert leer_tiempos()[estado.value] == {"fotogramas": fotogramas, "ms": ms, "repite": repite}


@pytest.mark.parametrize("raza, color", PERROS)
@pytest.mark.parametrize("estado", list(NOVEDADES))
def test_las_novedades_se_mueven_sin_tocar_el_borde(raza, color, estado):
    cuadros = cuadros_de(Image.open(D / raza / color / f"{estado.value}.png"))
    for cuadro in cuadros:
        izquierda, arriba, derecha, _ = cuadro.getchannel("A").getbbox()
        assert izquierda >= 1 and arriba >= 1 and derecha <= 47
    for uno, otro in zip(cuadros, cuadros[1:]):
        assert uno.tobytes() != otro.tobytes()


@pytest.mark.parametrize("raza, color", PERROS)
def test_boca_dentro_del_dibujo(raza, color):
    x, y = json.loads((D / raza / "medidas.json").read_text("utf-8"))["boca"]
    assert type(x) is int and type(y) is int and 0 <= x <= 47 and 0 <= y <= 47
    for cuadro in cuadros_de(Image.open(D / raza / color / "caminar.png")):
        assert any(cuadro.getpixel((a, b))[3] for a in range(48) for b in range(48)
                   if math.dist((a, b), (x, y)) <= 2)


@pytest.mark.parametrize("nombre", list(OBJETOS))
def test_objetos(nombre):
    objeto = Image.open(D / "objetos" / f"{nombre}.png")
    assert objeto.mode == "RGBA" and objeto.size == OBJETOS[nombre]
    assert objeto.getchannel("A").getbbox() == (0, 0, *objeto.size)  # aprovecha todo su sitio
    assert {valor for _, valor in objeto.getchannel("A").getcolors()} == {0, 255}
    assert len({color for _, color in objeto.getcolors() if color[3]}) <= 16


def test_la_tierra_salta():
    tira = Image.open(D / "objetos" / "tierra.png")
    assert tira.mode == "RGBA" and tira.size == (4 * 28, 20)
    assert {valor for _, valor in tira.getchannel("A").getcolors()} == {0, 255}
    monton = Image.open(D / "objetos" / "monton.png")
    assert {c for _, c in tira.getcolors()} <= {c for _, c in monton.getcolors()}  # la misma
    cuadros = [tira.crop((x, 0, x + 28, 20)) for x in range(0, tira.width, 28)]
    for cuadro in cuadros:
        pedazos = [t for t in trozos(cuadro) if len(t) > 1]
        assert len(pedazos) >= 5 and len({len(t) for t in pedazos}) >= 3  # sueltos y desiguales
        izquierda, arriba, derecha, _ = cuadro.getchannel("A").getbbox()
        assert izquierda >= 1 and arriba >= 1 and derecha <= 27  # no se corta ni pisa a otro
        for pedazo in pedazos:  # se ve también sobre un fondo casi negro
            assert any(sum(cuadro.getpixel(p)[:3]) >= 180 for p in pedazo)
    assert len({cuadro.tobytes() for cuadro in cuadros}) == 4


def test_el_catalogo_y_los_dibujos_van_a_la_par():
    assert {raza.id: list(raza.colores) for raza in RAZAS.values()} == {
        raza: list(piezas.colores) for raza, piezas in PIEZAS.items()}


@pytest.mark.parametrize("una, otra", list(combinations(PIEZAS, 2)))
def test_silueta_propia(una, otra):
    def silueta(raza):
        tira = Image.open(D / raza / next(iter(PIEZAS[raza].colores)) / "quieto.png")
        return cuadros_de(tira)[0].getchannel("A")

    distintos = ImageChops.difference(silueta(una), silueta(otra)).histogram()[255]
    assert distintos >= 60


def test_con_raza_solo_se_escribe_esa(tmp_path):
    generar.main(["--raza", "pug"], tmp_path)
    assert {r.relative_to(tmp_path).parts[0] for r in tmp_path.rglob("*")} == {"pug"}
    escritos = {r.relative_to(tmp_path) for r in tmp_path.rglob("*") if r.is_file()}
    assert escritos == {r.relative_to(D) for r in (D / "pug").rglob("*") if r.is_file()}


def ojos_cerrados(cuadro):
    """Los píxeles de cada ojo cerrado que asoma, juntos los que se tocan."""
    faltan, ojos = {p for p, letra in cuadro.items() if letra == "L"}, []
    while faltan:
        ojo, nuevos = set(), {faltan.pop()}
        while nuevos:
            ojo |= nuevos
            nuevos = {p for p in faltan for x, y in nuevos
                      if abs(p[0] - x) <= 1 and abs(p[1] - y) <= 1}
            faltan -= nuevos
        ojos.append(ojo)
    return ojos


def brillo(color):
    r, g, b = bytes.fromhex(color[1:])
    return 0.3 * r + 0.59 * g + 0.11 * b


@pytest.mark.parametrize("raza", list(PIEZAS))
def test_dormido_se_ven_los_ojos_cerrados(raza):
    piezas = PIEZAS[raza]
    comunes = {clave: rasgo for clave, rasgo in piezas.cabeza.rasgos.items()
               if clave != ("ojos", "dormidos")}
    con_los_dos = replace(piezas, cabeza=replace(piezas.cabeza, rasgos=comunes))
    for cuadro, otro in zip(generar.dormir(Perro(piezas)), generar.dormir(Perro(con_los_dos))):
        ojos = ojos_cerrados(cuadro)
        # Solo puede faltar un ojo si la cola o el cuerpo lo taparían, al menos en parte.
        tapado = sum(map(len, ojos_cerrados(otro))) < 9
        assert len(ojos) == 2 or (len(ojos) == 1 and tapado)
        for color, parcial in piezas.colores.items():
            paleta = {letra: parcial[otra] for letra, otra in SUPLENTES.items()
                      if otra in parcial} | parcial
            for ojo in ojos:
                alrededor = [abs(brillo(paleta[cuadro[p]]) - brillo(paleta["L"]))
                             for x, y in ojo for p in ((x, y - 1), (x, y + 1)) if p not in ojo]
                assert sum(alrededor) / len(alrededor) >= 50, (color, sorted(ojo))


@pytest.mark.parametrize("raza, color", PERROS)
def test_los_dos_ojos_del_muerto_contrastan(raza, color):
    piezas = PIEZAS[raza]
    paleta = {letra: piezas.colores[color][otra] for letra, otra in SUPLENTES.items()
              if otra in piezas.colores[color]} | piezas.colores[color]
    perro = Perro(piezas)
    sitio = perro.sitio_cabeza(10, 10)
    rasgos = perro.rasgos["ojos", "muertos"]
    con_ojos = perro.cabeza(sitio, ojos="muertos", boca="lengua")
    for filas, (x, y) in zip(rasgos, piezas.cabeza.ojos):
        x, y = sitio.pixel(x, y)
        x -= len(filas[0]) // 2
        aspa = {(x + i, y + j) for j, fila in enumerate(filas) for i, letra in enumerate(fila)
                if letra in "LA"}
        assert len(aspa) >= 8
        vecinos = [(p, (p[0] + a, p[1] + b)) for p in aspa
                   for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (p[0] + a, p[1] + b) not in aspa]
        saltos = [abs(brillo(paleta[con_ojos[p]]) - brillo(paleta[con_ojos[q]]))
                  for p, q in vecinos]
        assert sum(saltos) / len(saltos) >= 50, (raza, color, saltos)


def color_de(piezas, color, letra):
    return (*bytes.fromhex(piezas.colores[color][letra][1:]), 255)


@pytest.mark.parametrize("raza, color", PERROS)
def test_al_beber_se_ve_la_lengua_sobre_el_cuenco(raza, color):
    rosa = color_de(PIEZAS[raza], color, "p")  # a la izquierda de la 32 está el rubor
    cuadros = cuadros_de(Image.open(D / raza / color / "beber.png"))
    for izquierda in range(34, 39):  # donde puede quedar el cuenco, que llega a la fila 36
        def lengua(cuadro):
            return sum(cuadro.getpixel((x, y)) == rosa for x in range(32, 48) for y in range(24, 48)
                       if y < 36 or x < izquierda)

        assert lengua(cuadros[0]) == 0
        assert lengua(cuadros[1]) == 8 and lengua(cuadros[2]) >= 6


def trozos(cuadro):
    """Los píxeles pintados, juntos los que se tocan aunque sea en diagonal; primero el mayor."""
    ancho, alto = cuadro.size
    faltan = {(x, y) for x in range(ancho) for y in range(alto) if cuadro.getpixel((x, y))[3]}
    juntos = []
    while faltan:
        trozo, nuevos = set(), {faltan.pop()}
        while nuevos:
            trozo |= nuevos
            nuevos = {(x + a, y + b) for x, y in nuevos for a in (-1, 0, 1) for b in (-1, 0, 1)}
            nuevos &= faltan
            faltan -= nuevos
        juntos.append(trozo)
    return sorted(juntos, key=len, reverse=True)


def recta_derecha(perro, desde=0):
    """Las filas seguidas en que el perro acaba, por la derecha, en la misma columna."""
    mayor = seguidas = 0
    anterior = None
    for y in range(desde, 48):
        borde = max((x for x, fila in perro if fila == y), default=None)
        seguidas = 0 if borde is None else seguidas + 1 if borde == anterior else 1
        mayor, anterior = max(mayor, seguidas), borde
    return mayor


@pytest.mark.parametrize("raza, color", PERROS)
@pytest.mark.parametrize("estado", list(NOVEDADES))
def test_las_novedades_no_acaban_en_un_corte_recto(raza, color, estado):
    for cuadro in cuadros_de(Image.open(D / raza / color / f"{estado.value}.png")):
        assert recta_derecha(trozos(cuadro)[0]) <= RECTA_MAXIMA


@pytest.mark.parametrize("raza, color", PERROS)
def test_al_escarbar_solo_esta_el_perro_y_mueve_las_patas(raza, color):
    cuadros = cuadros_de(Image.open(D / raza / color / "escarbar.png"))
    for cuadro in cuadros:
        perro, *sueltos = trozos(cuadro)
        assert not sueltos  # la tierra es un objeto aparte
        assert recta_derecha(perro, desde=30) <= 6  # las patas de delante no se aplastan
    patas = [cuadro.crop((24, 34, 48, 48)).tobytes() for cuadro in cuadros]
    assert len(set(patas)) == 4


def test_muestra_sin_extension_y_en_carpeta_nueva(tmp_path):
    cuadros = [Image.new("RGBA", (48, 48), color) for color in ("red", "blue")]
    dibujos = {("shiba", "naranja"): {Estado.QUIETO: cuadros, Estado.SALTAR: cuadros}}
    tiempos = {Estado.QUIETO: (300, True), Estado.SALTAR: (200, False)}
    muestra.guardar_muestra(tmp_path / "nueva" / "prueba", dibujos, tiempos)
    assert Image.open(tmp_path / "nueva" / "prueba.gif").n_frames > 1
    assert Image.open(tmp_path / "nueva" / "prueba.png").size > (48, 48)


# --- Una raza inventada, solo para probar que las medidas son de cada una ----

OSCURO, MOTA, LINEA, IRIS, PARPADO = (
    "#2a2430", "#c060d0", "#e0a050", "#58b8f0", "#90a8d0")
NEGRO = SHIBA.colores["naranja"] | {
    "1": "#1a1620", "2": OSCURO, "3": OSCURO, "4": OSCURO, "5": OSCURO,
    "m": MOTA, "L": LINEA, "I": IRIS, "P": PARPADO}
CADERA = (8, 36, 2, 2)  # mota del tronco justo donde nace la pata trasera


def rgba(color):
    return (*bytes.fromhex(color[1:]), 255)


def paticorto():
    """Oscuro y con motas, de patas más cortas, cuerpo más largo, hocico en otro sitio, orejas
    caídas y ojos azules."""
    def acortar(pata):
        return replace(pata, huesos=tuple(h * 0.6 for h in pata.huesos),
                       tobillo=(pata.tobillo[0], pata.tobillo[1] * 0.6),
                       manchas=(("pie", "mota", (0, 0, 2, 2)),))

    de_pie = replace(
        SHIBA.posturas["de_pie"],
        tronco=Cuerpo(formas=((8, 35, 6, 31, 34, 6.5),),
                      manchas=(("claro", (20, 41, 14, 4)),)),
        cabeza=(20, 7), cola=(5, 31),
        patas={"trasera": (8, 37, 7), "delantera": (29, 37, 28),
               "trasera_lejana": (11, 37, 13), "delantera_lejana": (32, 37, 34)},
        capa=(("mota", CADERA),))
    caida = ((("3", ((0, 7), (5, 5), (6, 15), (3, 19), (-1, 16))),),
             (("2", ((18, 6), (22, 8), (23, 14), (20, 12))),))
    cabeza = replace(SHIBA.cabeza, nariz=(21, 13), boca=(19, 16), cejas=(), rubor=(),
                     orejas=dict.fromkeys(("normal", "arriba", "baja"), caida),
                     orejas_delante=True)
    return replace(SHIBA, colores={"negro": NEGRO}, cabeza=cabeza,
                   pelajes=SHIBA.pelajes | {"mota": "mmmmm"},
                   pelajes_lejanos=SHIBA.pelajes_lejanos | {"mota": "mmmmm"},
                   delantera=acortar(SHIBA.delantera), trasera=acortar(SHIBA.trasera), alcance=0.6,
                   cola=Cuerpo(formas=cadena((0, 0, 2), (-1, -6, 1.8), (0, -11, 1.2))),
                   posturas=SHIBA.posturas | {"de_pie": de_pie})


@pytest.fixture(scope="module")
def tiras_paticorto():
    return {estado: en_fila(cuadros)
            for estado, cuadros in dibujar_colores(paticorto())["negro"].items()}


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


def recorte(cuadro, x0, y0, x1, y1):
    return set(cuadro.crop((x0, y0, x1, y1)).get_flattened_data())


def test_las_patas_llevan_sus_manchas(tiras_paticorto):
    for estado in (Estado.QUIETO, Estado.CAMINAR):
        for cuadro in cuadros_de(tiras_paticorto[estado]):
            for lado in ((0, 38, 20, 48), (22, 38, 44, 48)):
                assert rgba(MOTA) in recorte(cuadro, *lado), (estado, lado)


def test_las_manchas_del_tronco_siguen_por_la_pata(tiras_paticorto):
    x, y = CADERA[:2]
    for estado in (Estado.QUIETO, Estado.PENSAR):
        cuadro = cuadros_de(tiras_paticorto[estado])[0]
        assert recorte(cuadro, x - 1, y - 1, x + 2, y + 2) == {rgba(MOTA)}


def test_los_ojos_cerrados_se_ven_sobre_pelo_oscuro(tiras_paticorto):
    piezas = paticorto()
    (cx, cy), (ox, oy) = piezas.posturas["de_pie"].cabeza, piezas.cabeza.ojos[0]
    x, y = cx + ox, cy + oy
    cerrado = cuadros_de(tiras_paticorto[Estado.PARPADEO])[1]
    assert recorte(cerrado, x - 1, y + 4, x + 2, y + 5) == {rgba(LINEA)}
    assert max(sum(color[:3]) for color in recorte(cerrado, x - 1, y, x + 2, y + 4)) < 200
    assert sum(rgba(LINEA)[:3]) > 400
    feliz = cuadros_de(tiras_paticorto[Estado.FELIZ])[0]
    assert rgba(LINEA) in recorte(feliz, x - 2, y, x + 3, y + 5)


def test_el_iris_es_de_cada_paleta(tiras_paticorto):
    assert rgba(IRIS) in recorte(tiras_paticorto[Estado.QUIETO], 0, 0, 48, 48)
    sin_iris = {letra: color for letra, color in NEGRO.items() if letra != "I"}
    otro = replace(paticorto(), colores={"liso": sin_iris})
    quieto = dibujar_colores(otro)["liso"][Estado.QUIETO][0]
    assert rgba(IRIS) not in recorte(quieto, 0, 0, 48, 48)


def test_borde_claro_ajeno_al_pelo_da_error_claro():
    with pytest.raises(ValueError, match="borde_claro.*'z'"):
        replace(SHIBA, borde_claro="3z")


def test_las_orejas_caidas_tapan_la_cara():
    piezas = paticorto()
    por_detras = replace(piezas, cabeza=replace(piezas.cabeza, orejas_delante=False))
    delante, detras = (dibujar_colores(p)["negro"][Estado.QUIETO][0] for p in (piezas, por_detras))
    x0, y0, x1, y1 = ImageChops.difference(delante, detras).getbbox(alpha_only=False)
    assert y1 - y0 > 8


def test_los_parpados_y_las_gafas_tienen_su_color(tiras_paticorto):
    assert rgba(PARPADO) in recorte(tiras_paticorto[Estado.COLGADO], 0, 0, 48, 48)
    piezas = paticorto()
    (cx, cy), (ox, oy) = piezas.posturas["de_pie"].cabeza, piezas.cabeza.ojos[0]
    x, y = cx + ox, cy + oy
    # Todo el lado de arriba de la montura es oscuro aunque los ojos cerrados sean claros.
    assert recorte(tiras_paticorto[Estado.GAFITAS], x - 4, y, x + 3, y + 1) == {
        rgba(NEGRO["k"])}


def test_las_manchas_giran_con_la_pata_que_no_pisa():
    delantera = replace(SHIBA.delantera, manchas=(("pie", "mota", (-2, -9, 4, 6)),))
    perro = Perro(replace(paticorto(), delantera=delantera))

    def centro(pie, pisa):
        mota = [p for p, letra in perro.pata("delantera", (0, 0), pie, pisa).items()
                if letra == "m"]
        return sum(x for x, _ in mota) / len(mota), sum(y for _, y in mota) / len(mota)

    (_, abajo), (_, arriba) = centro((0, 9), False), centro((0, -9), False)
    derecha, _ = centro((9, 0), False)
    assert 0 < abajo < 9 and -9 < arriba < 0 and 0 < derecha < 9


def test_la_cabeza_se_aparta_al_mirar_atras_lo_que_diga_la_postura():
    def izquierda(vuelta):
        de_pie = replace(SHIBA.posturas["de_pie"], vuelta=vuelta)
        perro = Perro(replace(SHIBA, posturas=SHIBA.posturas | {"de_pie": de_pie}))
        return min(x for (x, _), letra in perro.de_pie(espejo=True).items() if letra == "T")

    assert izquierda(5) == izquierda(1) + 4


@pytest.mark.parametrize("alcance", [0.0, 0.49, 1.51, float("nan")])
def test_alcance_fuera_de_medida_da_error_claro(alcance):
    with pytest.raises(ValueError, match="alcance"):
        replace(SHIBA, alcance=alcance)


@pytest.mark.parametrize("primero", ["piezas", "perros.shiba"])
def test_se_puede_cargar_primero_cualquiera(primero):
    subprocess.run([sys.executable, "-c", f"import darchenco.dibujos.{primero}"], check=True)


def test_rasgo_desconocido_da_error_claro():
    with pytest.raises(ValueError, match="rasgos desconocidos.*dormido"):
        replace(SHIBA.cabeza, rasgos={("ojos", "dormido"): (["L"], ["L"])})


def test_cara_fuera_de_la_cabeza_da_error_claro():
    with pytest.raises(ValueError, match="17x24"):
        replace(SHIBA.cabeza, ancho=17)


@pytest.mark.parametrize("gesto", [{"ojos": "felices", "boca": "lengua"}, {"ojos": "cerrados"}])
def test_los_ojos_cerrados_del_corgi_no_tocan_su_lista_blanca(gesto):
    piezas = PIEZAS["corgi"]
    paleta = piezas.colores["tricolor"]
    cuadro = Perro(piezas).de_pie(**gesto)
    linea = [p for p, letra in cuadro.items() if letra == "L"]
    assert linea
    for x, y in linea:
        for vecino in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            letra = cuadro[vecino]
            assert letra == "L" or brillo(paleta["L"]) - brillo(paleta[letra]) > 60, vecino
