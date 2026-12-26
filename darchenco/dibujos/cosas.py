"""Los objetos del perrito: pelota, hueso, cuencos, montón de tierra, tierra que salta y cama.

Se dibujan con las mismas herramientas y la misma luz que los perros, pero cada uno tiene su
medida y sus colores. La cama va detrás del perrito; los demás, delante.
"""

from PIL import Image

from darchenco.dibujos.piezas import cadena
from darchenco.dibujos.trazo import contorno, mapa, poner, volumen


def pelota():
    dibujo = volumen([(5.5, 5.5, 5, 5)], {"base": "12345"}, suave=1)
    costuras = mapa(["......d...", "......d...", ".....d....", "...dd.....", "ddd.......",
                     ".......ddd", ".....dd...", "....d.....", "...d......", "...d......"], 1, 1)
    return contorno(dibujo | {p: letra for p, letra in costuras.items() if p in dibujo}, {})


def hueso():
    nudos = [(3.4, 3, 2.5, 2.4), (3.4, 6.2, 2.5, 2.4), (11.6, 3, 2.5, 2.4), (11.6, 6.2, 2.5, 2.4)]
    return contorno(volumen([(3, 4.6, 2, 12, 4.6, 2), *nudos], {"base": "12345"}, suave=1), {})


CUENCO = ["kbccccccccccccccccbk",
          "kabbbbbbbbbbbbbbbbak",
          ".kbbbcbbbbddbddbbak.",
          ".kbbcbbbbbdddddbbak.",
          ".kbbcbbbbbbdddbbbak.",
          ".kbbbbbbbbbbdbbbaak.",
          "kabbbbbbbbbbbbbbaaak",
          "kkkkkkkkkkkkkkkkkkkk"]


def cuenco_comida():
    return mapa(["......kkkkkkkk......",
                 "...kkk54345434kkk...",
                 ".kk4345434543454kkk.",
                 "kc5434543454345433ck", *CUENCO], 0, 0)


def cuenco_agua():
    return mapa(["...kkkkkkkkkkkkkk...",
                 ".kkcccccccccccccckk.",
                 "kcc55222222222222cck",
                 "kc4454444422444444ck", *CUENCO], 0, 0)


def monton():
    dibujo = volumen([(8.5, 7, 8.4, 3.6), (8, 5.4, 5, 5), (12, 6, 4, 3.4)], {"base": "12345"},
                     mechones=((6, 4), (10, 5)), suave=1)
    terrones = mapa(["dd", "11"], 4, 5) | mapa(["d", "1"], 12, 4)
    dibujo = {(x, y): letra for (x, y), letra in (dibujo | terrones).items() if y <= 6}
    return contorno(dibujo, {})


def cama():
    """Un nido con el borde relleno; el perrito, que va delante, tapa casi todo el cojín."""
    pelajes = {"base": "12345", "cojin": "abcde"}
    dibujo = volumen(cadena((7, 7, 6.8), (17, 5, 4), (38, 5, 4), (48, 7, 6.8)), pelajes)
    poner(dibujo, volumen([(27.5, 11, 20, 5)], pelajes,
                          manchas=[("cojin", (27.5, 11, 40, 40))]), "K")
    poner(dibujo, volumen(cadena((6.6, 12.4, 5.9), (15, 15.4, 3.3), (40, 15.4, 3.3),
                                 (48.4, 12.4, 5.9)), pelajes), "K")
    return contorno({p: letra for p, letra in dibujo.items() if 1 <= p[1] <= 18}, {})


FOTOGRAMAS_TIERRA = 4  # en fila, como las tiras del perrito
TIERRA = {"k": "#2b1a1a", "1": "#5a3626", "2": "#7c4c30", "3": "#9e683e", "4": "#bf8a56",
          "5": "#dcb07a", "d": "#c8b8a4"}
# Cada trozo que salta: su dibujo, a qué distancia cae, lo alto que llega y cuándo sale (0 a 1).
# Las salidas están repartidas para que no se junten en ningún fotograma.
TERRONES = ((["34.", "2331", ".21"], 19, 7, 0.25), (["43", "221"], 19, 15, 0.2),
            ([".4", "32", "21"], 16, 6, 0.7), (["342", ".11"], 18, 14, 0.65),
            (["43", "2."], -4, 12, 0.9), (["32"], 19, 15, 0.95), (["3", "1"], 17, 7, 0.0))
MOTAS = ((16, 17, 0.1), (14, 10, 0.55), (11, 15, 0.8), (7, 9, 0.35), (-5, 5, 0.5),
         (15, 11, 0.4), (3, 16, 0.65))  # polvo de un píxel, sin borde
ORIGEN = 6, 18  # donde escarban las patas, dentro de la tira


def tierra(fase):
    """Tierra que salta de las patas, vuela en arco y cae. Con `fase` de 0 a 1 da la vuelta."""
    _, alto = COSAS["tierra"][0]

    def donde(lejos, sube, sale):
        t = 0.05 + 0.95 * ((fase + sale) % 1)
        return ORIGEN[0] + lejos * t, ORIGEN[1] - 4 * sube * t * (1 - t)

    dibujo = {}
    for lejos, sube, sale in MOTAS:
        x, y = donde(lejos, sube, sale)
        dibujo[round(x), round(y)] = "2"
    for filas, *vuelo in TERRONES:
        x, y = donde(*vuelo)
        x, y = round(x) - len(filas[0]) // 2, round(y) - len(filas) // 2
        dibujo |= contorno(mapa(filas, x, y), {})
    # Lo que ya toca el suelo se hunde en él.
    return {(x, y): letra for (x, y), letra in dibujo.items() if y < alto}


def tira_de_tierra():
    return {(x + i * 28, y): letra for i in range(FOTOGRAMAS_TIERRA)
            for (x, y), letra in tierra(i / FOTOGRAMAS_TIERRA).items()}


COSAS = {  # medida, dibujo y colores
    "pelota": ((12, 12), pelota, {
        "k": "#25331c", "1": "#6c9226", "2": "#93b92c", "3": "#bddc3c", "4": "#dcf062",
        "5": "#f6ffa8", "d": "#fffbea"}),
    "hueso": ((16, 10), hueso, {
        "k": "#3c2a34", "1": "#a88c84", "2": "#d4bca4", "3": "#efdfc4", "4": "#fbf2dc",
        "5": "#ffffff"}),
    "cuenco_comida": ((20, 12), cuenco_comida, {
        "k": "#2b1226", "a": "#8e2436", "b": "#cc3c44", "c": "#f0786c", "d": "#fffbea",
        "3": "#6e4028", "4": "#99603a", "5": "#c88c54"}),
    "cuenco_agua": ((20, 12), cuenco_agua, {
        "k": "#131b38", "a": "#254a94", "b": "#3a70cc", "c": "#7cacf0", "d": "#fffbea",
        "2": "#48b4e0", "4": "#80d8f2", "5": "#e4fbff"}),
    "monton": ((18, 8), monton, TIERRA),
    "tierra": ((28 * FOTOGRAMAS_TIERRA, 20), tira_de_tierra, TIERRA),
    "cama": ((56, 20), cama, {
        "k": "#241632", "K": "#3c2456", "1": "#4e3074", "2": "#6a4598", "3": "#8a62ba",
        "4": "#aa86d4", "5": "#cdb2ec", "a": "#b89c98", "b": "#d8c0b0", "c": "#eedcc6",
        "d": "#faf0de", "e": "#fffbf0"}),
}


def dibujar_cosas():
    """La imagen de cada objeto: {nombre: imagen}."""
    imagenes = {}
    for nombre, (medida, dibujar, paleta) in COSAS.items():
        imagen = imagenes[nombre] = Image.new("RGBA", medida)
        for punto, letra in dibujar().items():
            imagen.putpixel(punto, (*bytes.fromhex(paleta[letra][1:]), 255))
    return imagenes
