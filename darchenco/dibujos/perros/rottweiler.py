"""Rottweiler: enorme de cabeza y pecho, orejas pequeñas dobladas y marcas de fuego muy nítidas."""

from darchenco.dibujos.piezas import COMUNES, Cabeza, Cuerpo, Pata, Piezas, Postura, cadena

PERRO = Piezas(
    colores={
        "negro_y_caoba": COMUNES | {
            "k": "#120c14", "K": "#221c28", "B": "#33293a", "L": "#e2a064", "P": "#b05a30",
            "I": "#84382a",
            "1": "#221c28", "2": "#33293a", "3": "#483e50", "4": "#665c70", "5": "#988ea2",
            "6": "#5c2826", "7": "#84382a", "8": "#b05a30", "9": "#e2a064", "0": "#e2a064",
        },
        "negro_y_fuego_claro": COMUNES | {
            "k": "#0f0d1a", "K": "#1f1b2e", "B": "#2c2c44", "L": "#f8cc84", "P": "#dc9c4c",
            "I": "#8a4c28",
            "1": "#1f1b2e", "2": "#2c2c44", "3": "#3f415c", "4": "#5a607e", "5": "#8a96b0",
            "6": "#8a4c28", "7": "#b87436", "8": "#dc9c4c", "9": "#f8cc84", "0": "#f8cc84",
        },
    },
    pelajes={"base": "12345", "fuego": "67890"},
    pelajes_lejanos={"base": "11122", "fuego": "66778"},
    cabeza=Cabeza(
        ancho=27, alto=24,
        cuerpo=Cuerpo(
            formas=((8.6, 9.6, 7.8, 16.6, 9.4, 7.6), (12, 14.6, 11.4, 7.6),
                    (16, 16.4, 6, 20.6, 16.4, 5.3)),
            manchas=(("fuego", ((6, 15), (9.5, 14), (13, 16), (17, 15.5), (20, 14), (27, 14),
                                (27, 24), (10, 24), (6, 20))),
                     ("fuego", (10, 6.4, 2.2, 1.6)), ("fuego", (17.6, 6.4, 1.9, 1.6)))),
        orejas={
            "normal": (
                (("3", ((-0.5, 6), (2.5, 2.4), (7, 3), (8, 5.5), (5.5, 8), (3.5, 12), (1, 11))),
                 ("1", ((7, 4), (8, 5.5), (5.5, 8), (3.5, 12), (1, 11), (3, 9), (4.6, 6.4))),
                 ("4", ((0.5, 5.5), (2.8, 3.4), (5, 3.8), (1.6, 7)))),
                (("2", ((17.5, 3), (22, 3), (24.6, 6), (24, 10.5), (22, 10), (19, 6))),
                 ("1", ((22.6, 4), (24.6, 6), (24, 10.5), (22, 10))))),
            "arriba": (
                (("3", ((-1, 3.5), (2, 0), (7, 1), (8, 4.5), (5, 6.5), (2, 9.5), (-0.5, 8.5))),
                 ("1", ((7, 2.5), (8, 4.5), (5, 6.5), (2, 9.5), (-0.5, 8.5), (2, 6.8), (4.4, 5))),
                 ("4", ((0, 3), (2.4, 1), (5, 1.8), (1, 4.8)))),
                (("2", ((17.5, 2), (22, 0.5), (25, 3), (25, 7.5), (22.6, 8), (19, 5))),
                 ("1", ((23, 1.6), (25, 3), (25, 7.5), (22.6, 8))))),
            "baja": (
                (("3", ((8, 3), (7.6, 7), (3, 8.6), (-2, 7.5), (-3, 5), (2, 3.4))),
                 ("1", ((7.8, 5.6), (7.6, 7), (3, 8.6), (-2, 7.5), (2, 6.6))),
                 ("4", ((5, 3.8), (0, 4.8), (3, 5)))),
                (("2", ((18, 3), (15, 0.8), (11, 0.8), (10.5, 2.6), (15, 4.4))),)),
        },
        orejas_delante=True, lejana_detras=True,
        ojos=((10, 9), (17, 9)), cejas=(), nariz=(22, 13), boca=(19, 17),
        rubor=(), eje=(12, 12), collar=(12, 20, 10, 5.8),
        rasgos={"nariz_dormida": ["kkkk", "kkkk", ".kk."]}),  # sin brillo: parecería un ojo abierto
    # Natural y mediana: cae y al final se levanta un poco.
    cola=Cuerpo(formas=cadena((1, 0, 2.8), (-3, 1.6, 2.5), (-5.2, 4.8, 2), (-6.8, 6.4, 1.3)),
                manchas=(("fuego", ((-6, 9), (-1, 1), (3, 5), (0, 12))),)),
    delantera=Pata(radios=(4.4, 3.2, 2.5, 2.5), huesos=(4.9, 4.7), tobillo=(-0.4, -2), codo=1,
                   manchas=(("pie", "fuego", ((-20, -5.4), (20, -7), (20, 20), (-20, 20))),)),
    trasera=Pata(radios=(6.2, 3.8, 2.4, 2.5), huesos=(4.8, 4.2), tobillo=(-2, -3.8), codo=-1,
                 manchas=(("pie", "fuego", ((-20, -4), (20, -6), (20, 20), (-20, 20))),)),
    alcance=1.0,
    borde_claro="345890",
    posturas={
        "de_pie": Postura(
            tronco=Cuerpo(
                formas=((13, 30, 7.2, 27, 29.5, 8), (28, 27.5, 8, 30, 31.5, 8)),
                manchas=(("fuego", (35, 31.5, 4.4, 3.6)),)),
            cabeza=(20, 4), cola=(10, 26), vuelta=1,
            patas={"trasera": (13, 32, 11), "delantera": (27, 32.5, 26),
                   "trasera_lejana": (16, 33, 18), "delantera_lejana": (32, 33, 34)}),
        "aire": Postura(
            tronco=Cuerpo(
                formas=((13, 28, 6.8, 28, 27.5, 7.6), (28, 27.5, 7.8, 30, 29, 7.4)),
                manchas=(("fuego", (36, 30, 4, 3.4)),)),
            cabeza=(20, 5), cola=(11, 25),
            patas={"trasera": (13, 30), "delantera": (28, 31),
                   "trasera_lejana": (16, 31), "delantera_lejana": (31, 30)},
            eje=(20, 30)),
        "panza_arriba": Postura(
            tronco=Cuerpo(
                formas=((11, 35, 7, 26, 36, 7.4), (19, 35, 8, 7)),),
            cabeza=(20, 16), cola=(14, 36),
            patas={"trasera": (8, 35), "delantera": (17, 34.5),
                   "trasera_lejana": (12, 31.5), "delantera_lejana": (20.5, 31)},
            eje=(20, 30), grosor=0.65),
        "ovillo": Postura(
            tronco=Cuerpo(formas=((24, 37, 19.5, 10), (14, 38, 11, 9.4))),
            cabeza=(16, 23), patas={}, nuca=(7, -6, -5),
            rabo=Cuerpo(formas=cadena((5, 40, 4), (8, 43, 3.6), (14, 44, 2.8), (20, 44.8, 2),
                                      (24, 45, 1.4)))),
        "en_vilo": Postura(
            tronco=Cuerpo(
                formas=((20, 19, 7, 19, 28, 7.2), (19, 28, 7.2, 19, 35, 6)),
                manchas=(("fuego", (25, 23, 2.6, 3.4)),)),
            cabeza=(11, 3),
            patas={"trasera": (17.5, 35, 2.5, 9), "delantera": (22.5, 25, 5, 9.5),
                   "trasera_lejana": (22, 35, 7, 8), "delantera_lejana": (26, 24, 8, 6.5)},
            eje=(24, 4), grosor=0.85, patas_bordeadas=("delantera",),
            rabo=Cuerpo(formas=cadena((14, 33, 2.6), (10, 36, 2.4), (8, 40, 1.9), (7, 43, 1.2)))),
        "sentado": Postura(
            tronco=Cuerpo(
                formas=((16, 38.6, 8.8, 8.2), (17.5, 36, 7.6, 27, 28, 8),
                        (27, 28, 8, 29, 33, 7.4)),
                manchas=(("fuego", (34.5, 32, 4, 3.6)),)),
            cabeza=(20, 4), cola=(10, 38),
            patas={"trasera": (15, 39, 20), "delantera": (27, 32, 28),
                   "delantera_lejana": (30.5, 33, 33)}),
    },
)
