"""Chihuahua: cuerpo menudo, cabeza de manzana, orejas enormes muy abiertas y ojos muy grandes."""

from darchenco.dibujos.piezas import COMUNES, Cabeza, Cuerpo, Pata, Piezas, Postura, cadena

PERRO = Piezas(
    colores={
        "canela": COMUNES | {
            "k": "#26121e", "K": "#6c3230", "C": "#fcdaa4",
            "1": "#985038", "2": "#c27646", "3": "#e29c60", "4": "#f4bc80", "5": "#fcdaa4",
            "a": "#c49478", "b": "#ecccaa", "c": "#fdf0d8",
        },
        "negro_y_fuego": COMUNES | {
            "k": "#130f1e", "K": "#1f1b2e", "L": "#fbe2b8", "P": "#c0682e", "C": "#e8a45c",
            "1": "#1f1b2e", "2": "#2e2c44", "3": "#3f415c", "4": "#5a607e", "5": "#8a96b0",
            "6": "#7a3a2a", "7": "#7a3a2a", "8": "#c0682e", "9": "#e8a45c", "0": "#e8a45c",
            "a": "#c0682e", "b": "#e8a45c", "c": "#fbe2b8",
        },
        "crema": COMUNES | {
            "k": "#2b1a26", "K": "#7c5048", "p": "#ee8a8e",
            "1": "#b48c70", "2": "#d8b48c", "3": "#f0d6ac", "4": "#fae8c8", "5": "#fffbea",
            "a": "#c8a894", "b": "#ecdac6", "c": "#fff6e6",
        },
    },
    pelajes={"base": "12345", "claro": "bcccd", "fuego": "67890"},
    pelajes_lejanos={"base": "11122", "claro": "aabbc", "fuego": "66677"},
    cabeza=Cabeza(
        ancho=26, alto=24,
        cuerpo=Cuerpo(
            formas=((12.2, 11.6, 9.6, 8.6), (12, 15, 8.6, 6), (17.6, 16.8, 4.6, 3.6)),
            manchas=(("fuego", ((0, 16), (5, 15.5), (9, 17), (12, 16), (14.5, 14.5), (26, 13),
                                (26, 26), (0, 26))),
                     ("claro", ((4, 18), (9, 18), (12, 17), (15, 15.5), (18, 14.6), (26, 14),
                                (26, 26), (4, 26)))),),
        orejas={
            "normal": (
                (("4", ((3.5, 13), (-1, 7), (-3.5, 0), (-2.6, -2.5), (0, -2.5), (6, 1.5),
                        (10.5, 7))),
                 ("K", ((3, 11), (0, 6), (-2, 0.4), (-1, -0.6), (4.5, 2.5), (9, 8))),
                 ("p", ((3.6, 11), (1, 5.6), (-0.8, 1), (3.8, 3.4), (7.4, 8)))),
                (("2", ((14, 7), (17.5, 1.5), (21.4, -2), (23.2, -2.5), (24.4, -1), (23.6, 6),
                        (20.5, 12))),
                 ("K", ((16.5, 7), (19, 2.6), (22.8, -0.6), (22.2, 5.4), (20, 10))),)),
            "arriba": (
                (("4", ((3, 13), (0, 6), (-0.6, -1), (0.6, -3), (3, -2.4), (7.4, 1.6),
                        (10.5, 7))),
                 ("K", ((3, 11), (1, 5), (0.8, -0.6), (2.2, -1), (6, 2.6), (9, 8))),
                 ("p", ((3.6, 11), (2, 4.6), (1.8, 0), (5, 3.4), (7.4, 8)))),
                (("2", ((14, 7), (16.6, 1), (19.6, -2.6), (21.6, -3), (23, -1.6), (23.6, 5),
                        (20.5, 12))),
                 ("K", ((16.5, 7), (18.2, 2), (21.2, -1), (22, 4.6), (20, 10))),)),
            "baja": (
                (("4", ((4, 12), (-2, 8.4), (-6, 4), (-5.4, 2), (1, 2), (10, 6))),
                 ("3", ((4, 12), (-2, 8.4), (-6, 4), (2, 6), (9, 8)))),
                (("2", ((13, 6), (10, 2.6), (4, 0.4), (4.6, -1.4), (12, -1.4), (20, 5))),)),
        },
        orejas_delante=False,
        ojos=((9, 8), (16, 8)), cejas=((9, 5), (16, 5)), nariz=(21, 14), boca=(19, 17),
        rubor=((5, 16),), eje=(12, 13), collar=(12, 19, 7, 4.6),
        rasgos={
            "nariz_dormida": ["kkkk", "kkkk", ".kk."],  # sin brillo, que parecerÃ­a un ojo abierto
            ("ojos", "abiertos"): (
                [".kkkk.", "kddIIk", "kddkIk", "kIkkIk", "kIkkIk", "kIIddk", ".kkkk."],
                [".kkk.", "kddIk", "kddkk", "kIkkk", "kIkkk", "kIIdk", ".kkk."]),
            ("ojos", "medio"): (
                ["......", "......", ".kkkk.", "kddkIk", "kIkkIk", "kIIddk", ".kkkk."],
                [".....", ".....", ".kkk.", "kddkk", "kIkkk", "kIIdk", ".kkk."]),
            ("ojos", "arriba"): (
                [".kkkk.", "kIddkk", "kIddkk", "kIkkIk", "kIIIIk", "dkkkkd", ".dddd."],
                [".kkk.", "kIddk", "kIkkk", "kIkkk", "kIIIk", "dkkkd", ".ddd."]),
        }),
    cola=Cuerpo(formas=cadena((1, 1, 1.9), (-3, -2, 1.7), (-5, -6, 1.6), (-4.4, -10, 1.5),
                              (-1.6, -12.6, 1.2))),
    delantera=Pata(radios=(3, 2.1, 1.6, 1.7), huesos=(5.2, 5), tobillo=(-0.4, -2), codo=1,
                   manchas=(("pie", "fuego", (-1, -3, 4, 5)), ("pie", "claro", (0, 0.6, 4, 2.6)))),
    trasera=Pata(radios=(4.4, 2.6, 1.6, 1.7), huesos=(5, 4.6), tobillo=(-2, -4), codo=-1,
                 manchas=(("pie", "fuego", (-1, -3, 4, 5)), ("pie", "claro", (0, 0.6, 4, 2.6)))),
    alcance=1.0,
    borde_claro="345890cd",
    posturas={
        "de_pie": Postura(
            tronco=Cuerpo(
                formas=((14, 30.6, 4.7, 27, 30.4, 5), (27, 28, 5, 28.6, 31, 5.3)),
                manchas=(("claro", ((27, 27), (28, 31), (29, 34), (30, 40), (40, 40), (40, 24),
                                    (30, 24))),),
                mechones=((20, 30),)),
            cabeza=(20, 6), cola=(11, 28), vuelta=-1,
            patas={"trasera": (13.5, 32, 11.5), "delantera": (26.5, 33, 26),
                   "trasera_lejana": (16, 33, 18.5), "delantera_lejana": (29.5, 33, 32.5)}),
        "aire": Postura(
            tronco=Cuerpo(
                formas=((14.5, 28, 4.8, 28, 27, 5.4), (27, 26, 5, 29, 28, 5.4)),
                manchas=(("claro", ((27, 24), (28, 29), (30, 40), (40, 40), (40, 24))),),
                mechones=((19, 26),)),
            cabeza=(20, 7), cola=(12, 25),
            patas={"trasera": (14, 30), "delantera": (27, 29),
                   "trasera_lejana": (16.5, 30), "delantera_lejana": (30, 29)},
            eje=(20, 30)),
        "panza_arriba": Postura(
            tronco=Cuerpo(
                formas=((12, 38, 5, 26, 38.6, 5.4),),
                manchas=(("claro", ((14, 30), (36, 30), (36, 37), (26, 37.4), (20, 36.4),
                                    (14, 37))),),
                mechones=((14, 40),)),
            cabeza=(22, 19), cola=(8, 40),
            patas={"trasera": (8, 36), "delantera": (16, 36),
                   "trasera_lejana": (10.5, 34.5), "delantera_lejana": (18.5, 34.5)},
            eje=(20, 34), alcance=0.9),
        "ovillo": Postura(
            tronco=Cuerpo(formas=((24, 39, 16, 8), (14, 39.6, 9, 7)),
                          mechones=((14, 34), (18, 36), (11, 38))),
            cabeza=(17, 22), patas={}, nuca=(5, -2, -4),
            rabo=Cuerpo(formas=cadena((7, 42, 1.8), (11, 44.6, 1.8), (18, 45, 1.7),
                                      (25, 44.6, 1.2)))),
        "en_vilo": Postura(
            tronco=Cuerpo(
                formas=((20, 20, 4.8, 19.5, 28, 5.2), (19.5, 28, 5.2, 19, 34, 4.8)),
                manchas=(("claro", ((22.6, 20), (23, 27), (21.5, 31), (22, 40), (34, 40),
                                    (34, 20))),),
                mechones=((16, 29),)),
            cabeza=(10, 6),
            patas={"trasera": (17.5, 35, 0.5, 9), "delantera": (22, 25, 6, 7.5),
                   "trasera_lejana": (21, 34, 5, 8), "delantera_lejana": (23, 24, 8.5, 4)},
            eje=(22, 6), patas_bordeadas=("delantera",),
            rabo=Cuerpo(formas=cadena((15, 34, 1.7), (11.5, 36, 1.6), (9.4, 39.4, 1.5),
                                      (10.6, 42.6, 1.1)))),
        "sentado": Postura(
            tronco=Cuerpo(
                formas=((17, 40, 6.6, 6.2), (18, 37, 5.6, 26.6, 30, 5.2),
                        (26.6, 29, 5.2, 28, 34, 5)),
                manchas=(("claro", ((27, 26), (27, 31), (28, 36), (28, 41), (38, 41),
                                    (38, 24))),),
                mechones=((18, 34),)),
            cabeza=(20, 6), cola=(12, 41),
            patas={"trasera": (16, 40.5, 20.5), "delantera": (26, 33, 27),
                   "delantera_lejana": (28.6, 34, 31)}),
    },
)
