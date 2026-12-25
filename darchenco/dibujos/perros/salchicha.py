"""Salchicha: cuerpo largo y bajo, patas muy cortas, hocico fino y orejas largas caídas."""

from darchenco.dibujos.piezas import COMUNES, Cabeza, Cuerpo, Pata, Piezas, Postura, cadena

PERRO = Piezas(
    colores={
        "rojizo": COMUNES | {
            "k": "#260f1c", "K": "#571c28",
            "1": "#74262a", "2": "#9c3a2a", "3": "#c25a30", "4": "#e08848", "5": "#f8bf80",
            "6": "#9c3a2a", "7": "#c25a30", "8": "#d2713c", "9": "#e08848", "0": "#f8bf80",
            "C": "#e08848",
            "m": "#c25a30", "n": "#e08848", "o": "#f0a864", "q": "#f8bf80", "r": "#f8bf80",
        },
        "negro_y_fuego": COMUNES | {
            "k": "#130f1e", "K": "#1f1b2e", "L": "#eea654", "C": "#eea654", "P": "#d27a36",
            "1": "#1f1b2e", "2": "#2e2c44", "3": "#3f415c", "4": "#5a607e", "5": "#8a96b0",
            "6": "#84402a", "7": "#ac582c", "8": "#d27a36", "9": "#eea654", "0": "#eea654",
            "m": "#84402a", "n": "#ac582c", "o": "#d27a36", "q": "#eea654", "r": "#eea654",
        },
        "chocolate": COMUNES | {
            "k": "#1e0f16", "K": "#38201f", "L": "#f2b464", "C": "#f2b464", "P": "#d8863e",
            "1": "#38201f", "2": "#54302a", "3": "#744638", "4": "#97634c", "5": "#c4947a",
            "6": "#9a4c2a", "7": "#ba662e", "8": "#d8863e", "9": "#f2b464", "0": "#f2b464",
            "m": "#9a4c2a", "n": "#ba662e", "o": "#d8863e", "q": "#f2b464", "r": "#f2b464",
        },
    },
    pelajes={"base": "12345", "fuego": "67890", "patas": "mnoqr"},
    pelajes_lejanos={"base": "11122", "fuego": "66778", "patas": "mmnno"},
    cabeza=Cabeza(
        ancho=25, alto=22,
        cuerpo=Cuerpo(
            formas=((9, 9, 8.4, 7.6), (11, 12.5, 5, 21.4, 14.4, 3)),
            manchas=(("fuego", ((3, 15.5), (9, 15), (13, 12.5), (17, 12), (26, 14.5), (26, 22),
                                (3, 22))),)),
        orejas={
            "normal": (
                (("3", ((0, 4.5), (2, 3), (5, 3), (6.5, 9), (6.5, 15), (4.5, 19), (1.5, 20),
                        (-1.5, 18), (-2.5, 13), (-1.5, 8))),
                 ("2", ((3, 7), (5.5, 5), (6.5, 9), (6.5, 15), (4.5, 19), (1.5, 20), (2.5, 14))),
                 ("4", ((-0.5, 7), (1.5, 5), (2, 7), (0.5, 12), (-1, 14)))),
                (("2", ((14, 3), (17, 3), (19.5, 6), (20, 11), (18, 13), (15, 10))),)),
            "arriba": (
                (("3", ((0, 5), (2, 1.5), (5, 2), (6.5, 6), (5, 12), (2, 16), (-1.5, 17),
                        (-4, 15), (-4, 10), (-2, 7))),
                 ("2", ((3, 6), (6, 4), (6.5, 6), (5, 12), (2, 16), (-1.5, 17), (1, 12))),),
                (("2", ((14, 3), (17, 1), (20.5, 3), (22.5, 7), (21, 9), (16, 9))),)),
            "baja": (
                (("3", ((5, 4), (4, 10), (-1, 12), (-7, 10.5), (-8, 7.5), (-5, 5), (0, 4))),
                 ("2", ((4, 8), (4, 10), (-1, 12), (-7, 10.5), (-2, 9))),),
                (("2", ((11, 2), (9, 0), (4, 0), (2, 3), (8, 5))),)),
        },
        orejas_delante=True, lejana_detras=True,
        ojos=((10, 7), (16, 7)), cejas=((10, 4), (16, 4)), nariz=(22, 12), boca=(19, 15), rubor=(),
        eje=(9, 11), collar=(9, 17, 7, 5)),
    cola=Cuerpo(formas=cadena((0, 0, 1.9), (-1.2, -5, 1.6), (-2.6, -10, 1.1))),
    delantera=Pata(radios=(3.4, 2.6, 2.2, 2), huesos=(3.6, 3.2), tobillo=(-0.3, -1.8), codo=1,
                   manchas=(("pie", "patas", (0, 0, 4, 4)),)),
    trasera=Pata(radios=(4.4, 3, 2.1, 2), huesos=(3.6, 3.4), tobillo=(-1.2, -2.2), codo=-1,
                 manchas=(("pie", "patas", (0, 0, 4, 4)),)),
    alcance=0.5,
    borde_claro="345890oqr",
    posturas={
        "de_pie": Postura(
            tronco=Cuerpo(
                formas=((8.5, 34.5, 5.6, 31, 34.5, 6), (30, 32, 5.8, 31, 27, 5.6)),
                manchas=(("fuego", ((32, 24), (31, 31), (33, 35), (40, 38), (40, 24))),),
                mechones=((13, 32), (20, 34))),
            cabeza=(22, 8), cola=(6, 31),
            patas={"trasera": (8.5, 37, 7.5), "delantera": (29, 37.5, 28.5),
                   "trasera_lejana": (12, 38, 14), "delantera_lejana": (32, 38, 34.5)}),
        "aire": Postura(
            tronco=Cuerpo(
                formas=((11, 30, 5.6, 30, 29, 6), (29, 28, 5.8, 31, 24, 5.6)),
                manchas=(("fuego", ((32, 22), (31, 28), (33, 32), (40, 34), (40, 22))),),
                mechones=((16, 28),)),
            cabeza=(22, 6), cola=(8, 27),
            patas={"trasera": (11, 31), "delantera": (29, 31),
                   "trasera_lejana": (14, 32), "delantera_lejana": (32, 31)},
            eje=(20, 30)),
        "panza_arriba": Postura(
            tronco=Cuerpo(formas=((9, 39, 5.6, 28, 40, 6),), mechones=((14, 41),)),
            cabeza=(22, 21), cola=(5, 41),
            patas={"trasera": (8, 35.5), "delantera": (16.5, 35),
                   "trasera_lejana": (12, 33.5), "delantera_lejana": (20, 33.5)},
            eje=(20, 36)),
        # No se enrosca: duerme estirado, con la barbilla en el suelo y la cola por delante.
        "ovillo": Postura(
            tronco=Cuerpo(formas=((18, 39.5, 6, 38, 39, 7.6), (38, 40, 8.5, 7)),
                          mechones=((30, 34), (24, 35))),
            cabeza=(9, 26), patas={}, nuca=(9, -6, -5),
            rabo=Cuerpo(formas=cadena((44, 42, 1.8), (40, 45, 1.8), (34, 45.4, 1.6),
                                      (28, 45, 1.1)))),
        "en_vilo": Postura(
            tronco=Cuerpo(formas=((20, 17, 5, 19, 27, 5.4), (19, 27, 5.4, 18, 36, 5.6)),
                          manchas=(("fuego", ((23, 16), (22, 24), (24, 27), (30, 27), (30, 16))),),
                          mechones=((16, 28),)),
            cabeza=(12, 2),
            patas={"trasera": (18.5, 37, 3, 6), "delantera": (21, 23, 4, 5),
                   "trasera_lejana": (21, 36, 5, 5.5), "delantera_lejana": (23, 23, 6, 4)},
            eje=(24, 4),
            rabo=Cuerpo(formas=cadena((14, 37, 1.9), (11, 39, 1.5), (9, 42.5, 1.1)))),
        "sentado": Postura(
            tronco=Cuerpo(formas=((14, 40, 7, 6.6), (15, 38, 6, 28, 31, 5.8),
                                  (28, 31, 5.8, 30, 26, 5.4)),
                          manchas=(("fuego", ((32, 24), (31, 31), (33, 36), (40, 38), (40, 24))),),
                          mechones=((19, 33),)),
            cabeza=(21, 5), cola=(9, 41),
            patas={"trasera": (13, 41, 19), "delantera": (28, 34, 28.5),
                   "delantera_lejana": (31, 35, 33)}),
    },
)
