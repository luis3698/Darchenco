"""Labrador: macizo y de pelo liso, cabeza cuadrada, orejas cortas y cola gruesa de nutria."""

from darchenco.dibujos.piezas import COMUNES, Cabeza, Cuerpo, Pata, Piezas, Postura, cadena

PERRO = Piezas(
    colores={
        "dorado": COMUNES | {
            "k": "#2a1622", "K": "#7c5034",
            "1": "#aa7a48", "2": "#d0a468", "3": "#eac88c", "4": "#f8e2b0", "5": "#fff4d4",
            # El morro, el pecho y los pies van un tono más claros.
            "6": "#d0a468", "7": "#eac88c", "8": "#f8e2b0", "9": "#fff4d4", "0": "#fffbea",
        },
        "chocolate": COMUNES | {
            "k": "#1c0d14", "K": "#3c1c1e", "L": "#f0c49c", "M": "#d0a084", "P": "#a46e54",
            "I": "#a87038", "R": "#a46e54",
            "1": "#4a2624", "2": "#683a30", "3": "#844e3e", "4": "#a46e54", "5": "#d0a084",
        },
        "negro": COMUNES | {
            "k": "#110e1a", "K": "#1c1928", "B": "#302f46",
            "L": "#b4c0d4", "M": "#8a96b0", "P": "#5a607e",
            "I": "#8a5236", "R": "#5a607e",
            "1": "#232133", "2": "#302f46", "3": "#41435e", "4": "#5a607e", "5": "#8a96b0",
        },
    },
    pelajes={"base": "12345", "claro": "67890"},
    pelajes_lejanos={"base": "11122", "claro": "11223"},
    cabeza=Cabeza(
        ancho=27, alto=23,
        cuerpo=Cuerpo(
            formas=((8.6, 9.4, 6.6, 15.6, 8.8, 6.8), (11.5, 14, 9.6, 6.8),
                    (15, 15.8, 5.4, 21.4, 15.8, 4.7)),
            manchas=(("claro", ((12, 23), (13, 17), (16, 13.5), (19, 11), (27, 10), (27, 23))),)),
        orejas={
            "normal": (
                (("2", ((0, 5), (2.5, 3.6), (6.5, 4), (7.5, 7), (6, 11.5), (3.5, 15), (1, 14.5),
                        (-1, 10), (-1, 6))),
                 ("1", ((6.4, 6), (7.5, 7), (6, 11.5), (3.5, 15), (1, 14.5), (3.5, 13), (5.5, 9))),
                 ("3", ((0.5, 5.4), (2.5, 4), (5, 4.6), (2, 7), (0.5, 10), (-0.5, 9)))),
                (("2", ((16.5, 4), (20, 3.6), (23, 5), (24, 10), (22, 12), (18, 8))),
                 ("1", ((21, 5), (23, 5), (24, 10), (22, 12))))),
            "arriba": (
                (("2", ((-0.5, 1.5), (3, 0), (6.5, 2.5), (7.5, 6), (5, 9.5), (1.5, 12), (-1.5, 11),
                        (-2.5, 6))),
                 ("1", ((6.4, 5), (7.5, 6), (5, 9.5), (1.5, 12), (-1, 11), (2.5, 9.5), (5, 7))),
                 ("3", ((0, 2.5), (3, 1), (5, 2.5), (1.5, 4.5), (-0.5, 8), (-1.5, 6)))),
                (("2", ((16.5, 2), (20.5, 0), (24, 2), (25, 6.5), (23, 9), (18, 6))),
                 ("1", ((22, 2.5), (24, 2), (25, 6.5), (23, 9))))),
            "baja": (
                (("2", ((7, 2.5), (7.5, 7), (4, 9.5), (-1, 10), (-4.5, 8), (-3.5, 5), (1, 3))),
                 ("1", ((7.5, 6), (7.5, 7), (4, 9.5), (-1, 10), (-4.5, 8), (0, 8))),
                 ("3", ((4, 3.5), (0, 4.5), (-3, 6), (1, 6.5)))),
                (("2", ((17, 2.5), (13, 0), (9, 0), (8.5, 2), (13, 4))),)),
        },
        orejas_delante=True, lejana_detras=True,
        ojos=((10, 8), (17, 8)), cejas=(), nariz=(23, 12), boca=(20, 16),
        rubor=((8, 15),), eje=(12, 12), collar=(11.5, 19, 9, 5.6),
        rasgos={  # sin brillo, que dormido parecería un ojo abierto
            "nariz_dormida": ["kkkk", "kkkk", ".kk."]}),
    # De nutria: muy gruesa al nacer y cada vez más fina, sin flecos.
    cola=Cuerpo(formas=cadena((1, 1, 3.4), (-2.6, -2.6, 3), (-5, -6.6, 2.3), (-6, -10.6, 1.3))),
    delantera=Pata(radios=(3.8, 2.8, 2.2, 2.2), huesos=(5.2, 5), tobillo=(-0.4, -2), codo=1,
                   manchas=(("pie", "claro", (0, 0, 4, 3)),)),
    trasera=Pata(radios=(5.8, 3.4, 2.1, 2.1), huesos=(5, 4.4), tobillo=(-2.2, -4), codo=-1,
                 manchas=(("pie", "claro", (0, 0, 4, 3)),)),
    alcance=1.0,
    borde_claro="345890",
    posturas={
        "de_pie": Postura(
            tronco=Cuerpo(
                formas=((12.5, 30, 6.6, 27, 29.5, 7.2), (28, 27, 7.2, 30.5, 31, 7.2)),
                manchas=(("claro", ((29, 24), (30, 30), (32, 35), (33, 40), (40, 40), (40, 24))),)),
            cabeza=(19, 5), cola=(10, 27), vuelta=2,
            patas={"trasera": (12, 32, 10), "delantera": (27.5, 32, 26.5),
                   "trasera_lejana": (15, 33, 17), "delantera_lejana": (31, 33, 33.5)}),
        "aire": Postura(
            tronco=Cuerpo(
                formas=((13, 28, 6.4, 28, 27, 7), (28, 27, 7.2, 30, 28.5, 6.8)),
                manchas=(("claro", ((31, 22), (31, 30), (34, 34), (40, 34), (40, 22))),)),
            cabeza=(20, 6), cola=(12, 25),
            patas={"trasera": (13, 30), "delantera": (28, 30),
                   "trasera_lejana": (16, 31), "delantera_lejana": (31, 30)},
            eje=(20, 30)),
        "panza_arriba": Postura(
            tronco=Cuerpo(
                formas=((11, 34, 6.6, 26, 35, 7), (19, 34, 8, 7)),
                manchas=(("claro", ((3, 24), (36, 24), (36, 33), (27, 33), (22, 31.5), (17, 32.5),
                                    (12, 30.5), (6, 31))),)),
            cabeza=(20, 16), cola=(11, 35),
            patas={"trasera": (8, 35), "delantera": (17, 34.5),
                   "trasera_lejana": (12, 31.5), "delantera_lejana": (20.5, 31)},
            eje=(20, 30), grosor=0.65),
        "ovillo": Postura(
            tronco=Cuerpo(formas=((24, 37, 19.5, 10), (14, 38, 11, 9.4))),
            cabeza=(16, 24), patas={}, nuca=(6, -6, -4),
            rabo=Cuerpo(formas=cadena((5, 40, 4), (8, 43, 3.6), (14, 44, 3), (20, 44.6, 2.2),
                                      (25, 45, 1.4)))),
        "en_vilo": Postura(
            tronco=Cuerpo(
                formas=((20, 19, 6.4, 19, 28, 6.6), (19, 28, 6.6, 19, 36, 5.6)),
                manchas=(("claro", ((24, 18), (25, 27), (23, 31), (24, 44), (34, 44), (34, 18))),)),
            cabeza=(12, 3),
            patas={"trasera": (17.5, 35, 2, 9.4), "delantera": (22.5, 27, 7, 8.5),
                   "trasera_lejana": (22, 36, 4.6, 8.4), "delantera_lejana": (26, 23, 9, 6)},
            eje=(24, 4), grosor=0.85, patas_bordeadas=("delantera",),
            rabo=Cuerpo(formas=cadena((15, 33, 3), (11, 36, 2.8), (9, 40, 2.1), (8.6, 43.4, 1.3)))),
        "sentado": Postura(
            tronco=Cuerpo(
                formas=((16, 39, 8.4, 7.8), (17.5, 36, 7.2, 27, 28, 7.2),
                        (27, 28, 7.2, 29.5, 33, 6.6)),
                manchas=(("claro", ((29, 24), (30, 30), (31, 35), (31, 41), (38, 41), (38, 24))),)),
            cabeza=(19, 5), cola=(11, 42),
            patas={"trasera": (15, 39, 20), "delantera": (27, 32, 28),
                   "delantera_lejana": (30, 33, 32)}),
    },
)
