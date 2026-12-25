"""Shiba: hocico corto, mofletes llenos, orejas pequeñas de punta y cola en rosca."""

from darchenco.dibujos.piezas import Cabeza, Cuerpo, Pata, Piezas, Postura, cadena, espiral

PERRO = Piezas(
    colores={
        "naranja": {
            "k": "#2b1226",  # borde, ojos y nariz
            "K": "#6a2430",  # borde interior
            "1": "#9c3b2c",  # naranja, de sombra a luz
            "2": "#cc5a26",
            "3": "#ee8428",
            "4": "#fbb040",
            "5": "#ffe07a",
            "a": "#a8705e",  # crema, de sombra a luz
            "b": "#e0b088",
            "c": "#fbe2b8",
            "d": "#fffbea",
            "p": "#ee6a78",  # lengua, orejas por dentro y rubor
            "t": "#136a78",  # collar en sombra
            "T": "#2cc4b4",  # collar
            "Y": "#ffd23e",  # chapa
            "G": "#a8e4f0",  # cristal de las gafas
        },
        "negro_y_fuego": {
            "k": "#130f1e", "K": "#1f1b2e", "L": "#fbe2b8", "P": "#c0682e", "C": "#e8a45c",
            "1": "#1f1b2e", "2": "#2e2c44", "3": "#3f415c", "4": "#5a607e", "5": "#8a96b0",
            "6": "#7a3a2a", "7": "#7a3a2a", "8": "#c0682e", "9": "#e8a45c", "0": "#e8a45c",
            "a": "#c0682e", "b": "#e8a45c", "c": "#fbe2b8", "d": "#fffbea",
            "p": "#ee6a78", "t": "#136a78", "T": "#2cc4b4", "Y": "#ffd23e", "G": "#a8e4f0",
        },
        "crema": {
            "k": "#2b1a26", "K": "#7a4c44",
            "1": "#b08064", "2": "#d6a880", "3": "#efcfa2", "4": "#fae4bc", "5": "#fffbea",
            "a": "#c49c88", "b": "#ecd4bc", "c": "#fff4e0", "d": "#fffbea",
            "p": "#ee7a84", "t": "#136a78", "T": "#2cc4b4", "Y": "#ffd23e", "G": "#a8e4f0",
        },
    },
    pelajes={"base": "12345", "claro": "bcccd", "fuego": "67890"},
    pelajes_lejanos={"base": "11122", "claro": "aabbc", "fuego": "66677"},
    cabeza=Cabeza(
        ancho=26, alto=24,
        cuerpo=Cuerpo(
            formas=((12, 12.5, 10.8, 8.4), (11, 16.2, 11, 6.6), (18.7, 17.8, 5.6, 4.6)),
            manchas=(("fuego", ((-2, 15), (4, 14), (8, 16), (11, 16), (14, 14.5), (16, 13.5),
                                (17, 12), (26, 12), (26, 26), (-2, 26))),
                     ("claro", ((-2, 16), (4, 15), (8, 17), (11, 17), (14, 15.5), (16, 14.5),
                                (17, 13), (26, 13), (26, 26), (-2, 26))),)),
        orejas={
            "normal": (
                (("4", ((1, 11), (2.5, 2), (4.5, 0.5), (6, 1), (11.5, 7), (9, 11))),
                 ("3", ((4, 11), (5, 1), (6, 1), (11.5, 7), (9, 11))),
                 ("K", ((4, 11), (4.5, 3), (9.5, 8), (9, 11))),
                 ("p", ((4.8, 11), (5.2, 4), (8, 7), (8, 11)))),
                (("2", ((14, 8), (18, 1.5), (20, 1), (21.5, 2), (23, 11), (18, 11))),
                 ("K", ((17, 8), (19.5, 3.5), (21, 10))),)),
            "arriba": (
                (("4", ((1, 11), (3, 0), (4.5, -1.5), (6, -1), (11.5, 7), (9, 11))),
                 ("3", ((4, 11), (5, -1), (6, -1), (11.5, 7), (9, 11))),
                 ("K", ((4, 11), (5, 1.5), (9.5, 8), (9, 11))),
                 ("p", ((4.8, 11), (5.5, 2.5), (8, 7), (8, 11)))),
                (("2", ((14, 8), (18, -0.5), (20, -1), (21.5, 0), (23, 11), (18, 11))),
                 ("K", ((17, 8), (19.5, 1.5), (21, 10))),)),
            "baja": (
                (("4", ((3, 12), (-2.6, 3.6), (4, 3.6), (11, 6.5), (8, 11))),
                 ("3", ((3, 12), (-0.6, 6), (11, 6.5), (8, 11)))),
                (("2", ((12, 7), (13, 2.5), (14.5, 2), (19, 4), (22, 9))),)),
        },
        orejas_delante=False,
        ojos=((10, 10), (17, 10)), cejas=((11, 7), (17, 7)), nariz=(22, 15), boca=(20, 18),
        rubor=((6, 17),), eje=(11, 14), collar=(12, 21, 9, 5.6),
        rasgos={  # dormido, la cola le tapa el ojo lejano
            ("ojos", "dormidos"): ([".....", ".....", ".....", "L...L", ".LLL."], ["...."])}),
    # Rosca: sube por detrás, pasa por encima y la punta se mete hacia dentro.
    cola=Cuerpo(formas=((-1, -6.5, 7.2, 7),),
                manchas=(("claro", (0.2, -5.4, 5.2, 5.4)),),
                surcos=(((-1.5, 2),) + espiral(0, -5, 130, 430, 3.9, 1.2),)),
    delantera=Pata(radios=(3.6, 2.6, 2.0, 2.0), huesos=(5.4, 5.2), tobillo=(-0.4, -2), codo=1,
                   manchas=(("pie", "fuego", (-1, -4, 5, 5)), ("pie", "claro", (0, 0, 4, 4)))),
    trasera=Pata(radios=(5.4, 3.2, 1.9, 1.9), huesos=(5.2, 4.6), tobillo=(-2.2, -4.2), codo=-1,
                 manchas=(("pie", "fuego", (-1, -4, 5, 5)), ("pie", "claro", (0, 0, 4, 4)))),
    alcance=1.0,
    borde_claro="345890cd",
    posturas={
        "de_pie": Postura(
            tronco=Cuerpo(
                formas=((12, 30.5, 6.4, 27, 30, 6.8), (28, 28, 7, 30, 31.5, 7), (20, 29.7, 9, 6.6)),
                manchas=(("claro", ((27, 27), (29, 29), (28, 31), (30, 33), (29, 35), (31, 40),
                                    (40, 40), (40, 24), (30, 24))),
                         ("claro", ((14, 35), (17, 33.5), (19, 34.5), (22, 33.5), (25, 34.5),
                                    (30, 33), (30, 40), (14, 40)))),
                mechones=((21, 31), (15, 26))),
            cabeza=(20, 3), cola=(11, 26), vuelta=3,
            patas={"trasera": (11.5, 32, 9.5), "delantera": (27.5, 32, 26.5),
                   "trasera_lejana": (14.5, 33, 17), "delantera_lejana": (31, 33, 33.5)}),
        "aire": Postura(
            tronco=Cuerpo(
                formas=((13, 28, 6, 28, 27, 6.6), (28, 27, 7, 30, 28.5, 6.6)),
                manchas=(("claro", ((13, 33), (18, 31.5), (24, 31), (27, 26), (40, 24), (40, 40),
                                    (13, 40))),),
                mechones=((17, 25), (21, 28))),
            cabeza=(21, 5), cola=(13, 24),
            patas={"trasera": (13, 30), "delantera": (28, 30),
                   "trasera_lejana": (16, 31), "delantera_lejana": (31, 30)},
            eje=(20, 30)),
        "panza_arriba": Postura(
            tronco=Cuerpo(
                formas=((11, 34, 6.6, 26, 35, 7), (19, 34, 8, 7)),
                manchas=(("claro", ((3, 24), (36, 24), (36, 35), (27, 35), (22, 33.5), (17, 34.5),
                                    (12, 32.5), (6, 33))),),
                mechones=((13, 36), (20, 37))),
            cabeza=(22, 15), cola=(7, 37),
            patas={"trasera": (9, 33), "delantera": (21, 33),
                   "trasera_lejana": (13, 31), "delantera_lejana": (23, 31)},
            eje=(20, 30)),
        "ovillo": Postura(
            tronco=Cuerpo(formas=((24, 37, 19.5, 10), (14, 38, 11, 9)),
                          mechones=((14, 31), (20, 30), (10, 35), (17, 34))),
            cabeza=(18, 23), patas={}, nuca=(7, -6, -6),
            rabo=Cuerpo(formas=cadena((5, 40, 4), (8, 43, 3.7), (14, 43.4, 3.7), (19, 42.8, 4),
                                      (22.8, 42, 4.8), (29, 44, 2.4)),
                        manchas=(("claro", ((20, 36), (22, 40), (20, 42), (22, 44), (20, 48),
                                            (36, 48), (36, 36))),),
                        mechones=((11, 43), (16, 44)))),
        "en_vilo": Postura(
            tronco=Cuerpo(
                formas=((20, 19, 6, 19, 28, 6.2), (19, 28, 6.2, 19, 36, 5.2)),
                manchas=(("claro", ((23, 20), (24, 27), (22, 31), (23, 35), (20, 44), (34, 44),
                                    (34, 20))),),
                mechones=((13, 31),)),
            cabeza=(12, 2),
            patas={"trasera": (18.5, 36, 4, 8.8), "delantera": (22.5, 26, 2.5, 11),
                   "trasera_lejana": (21, 35, 7, 8), "delantera_lejana": (26, 26, 5, 9.5)},
            eje=(24, 4),
            rabo=Cuerpo(formas=cadena((15, 33, 2.4), (10.5, 35, 2.8), (8, 39, 2.8),
                                      (9.5, 42.5, 1.9)),
                        manchas=(("claro", ((3, 41), (16, 40), (16, 48), (3, 48))),))),
        "sentado": Postura(
            tronco=Cuerpo(
                formas=((16, 39, 8.2, 7.8), (17.5, 36, 7, 27, 28, 6.8), (27, 28, 6.8, 29, 33, 6)),
                manchas=(("claro", ((27, 25), (28, 28), (27, 31), (28, 34), (26, 37), (27, 41),
                                    (38, 41), (38, 24))),),
                mechones=((17, 29), (13, 33), (21, 32))),
            cabeza=(20, 3), cola=(12, 39),
            patas={"trasera": (15, 39, 20), "delantera": (27, 32, 28),
                   "delantera_lejana": (30, 33, 32)}),
    },
)
