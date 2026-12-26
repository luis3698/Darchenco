"""Corgi: cuerpo largo y bajo, orejas grandes de punta, cara de zorro con lista blanca y rabo
mínimo."""

from darchenco.dibujos.piezas import COMUNES, Cabeza, Cuerpo, Pata, Piezas, Postura, cadena
from darchenco.dibujos.rasgos import RASGOS

PERRO = Piezas(
    colores={
        "rojizo_y_blanco": COMUNES | {
            "k": "#28121e", "K": "#6a2c28",
            "1": "#98482c", "2": "#c4642c", "3": "#e48838", "4": "#f8b058", "5": "#ffd88c",
            "a": "#b89890", "b": "#e6d4c8", "c": "#fbf3ea",
            "H": "#fbf3ea",  # como la lista: aquí los ojos cerrados ya son oscuros
        },
        "tricolor": COMUNES | {
            "k": "#130f1e", "K": "#1f1b2e", "L": "#f4f0ee", "P": "#dc8a42",
            "1": "#1f1b2e", "2": "#2a293e", "3": "#3b3d54", "4": "#565c76", "5": "#929bb2",
            "6": "#a4542c", "7": "#a4542c", "8": "#dc8a42", "9": "#dc8a42", "0": "#dc8a42",
            "a": "#929bb2", "b": "#d8d2d6", "c": "#f4f0ee",
            "H": "#130f1e",
        },
    },
    pelajes={"base": "12345", "claro": "bbccd", "fuego": "67890"},
    pelajes_lejanos={"base": "11122", "claro": "aaabb", "fuego": "66677"},
    cabeza=Cabeza(
        ancho=26, alto=24,
        cuerpo=Cuerpo(
            formas=((12, 12.4, 10, 8), (10.8, 15.6, 9.8, 6), (16, 16.6, 4.8, 21.6, 16.8, 3)),
            manchas=(("fuego", ((-1, 13), (5, 13), (8, 15), (12, 16), (17, 15.4), (21, 12.4),
                                (26, 12), (26, 26), (-1, 26))),
                     ("fuego", (9.5, 7.4, 2.2, 1.7)), ("fuego", (17.4, 7.4, 1.8, 1.7)),
                     ("claro", ((3, 18.5), (8, 17), (12, 15), (12.4, 9), (12.8, 3), (14.2, 3),
                                (14.8, 9), (16, 13.4), (19, 14), (26, 14), (26, 26), (3, 26)))),
            mechones=((3, 14),)),
        orejas={
            "normal": (
                (("4", ((1.4, 11), (0.6, 4), (0.8, -1), (2.4, -2.6), (4.6, -1.8), (10.6, 6),
                        (9, 12))),
                 ("2", ((3.4, 11), (3, 0), (4.6, -1.8), (10.6, 6), (9, 12))),
                 ("p", ((3.8, 11), (3.4, 3), (4.4, 1.4), (8.4, 7), (8, 11)))),
                (("2", ((14, 7), (18.6, -1.6), (20.8, -2.6), (22.6, -1), (23.4, 4), (22.4, 12),
                        (18, 11))),
                 ("K", ((17, 7), (20.4, 0.6), (21.6, 5), (20.6, 11))),)),
            "arriba": (
                (("4", ((1, 13), (0.6, 3), (1.4, -2.4), (3.2, -4), (5.4, -3), (10.6, 6), (9, 12))),
                 ("2", ((3.4, 11), (3.6, -1.6), (5.4, -3), (10.6, 6), (9, 12))),
                 ("p", ((3.8, 11), (4, 2), (5, 0.4), (8.4, 7), (8, 11)))),
                (("2", ((14, 7), (18, -3), (20.2, -4), (22, -2.4), (23.2, 3), (22.4, 12),
                        (18, 11))),
                 ("K", ((17, 7), (19.8, -0.8), (21.4, 4), (20.6, 11))),)),
            "baja": (
                (("4", ((3, 12), (-2.6, 6.6), (-5.4, 2.6), (-4.4, 1), (2, 2), (10, 6), (8, 11))),
                 ("2", ((3, 12), (-2.6, 6.6), (-5, 2.8), (2, 5.4), (9, 8)))),
                (("2", ((13, 6), (9, 3), (3.4, 0.6), (4, -1.6), (12, -1.6), (20, 5))),)),
        },
        orejas_delante=False,
        ojos=((9, 9), (17, 9)), cejas=(), nariz=(23, 14), boca=(19, 17), rubor=((4, 16),),
        eje=(11, 14), collar=(11, 20, 8.6, 5.2),
        rasgos={
            # Una fila más altos que los comunes, para que no caigan en el blanco del hocico. H
            # separa el ojo lejano de la lista blanca, que en el tricolor es del mismo tono.
            ("ojos", "cerrados"): ([".....", ".....", "L...L", ".LLL."],
                                   ["......", ".H....", "HL..L.", "HHLL.."]),
            ("ojos", "felices"): (RASGOS["ojos", "felices"][0],
                                  ["......", "HHLL..", "HLLLL.", "HL..L.", ".H...."]),
            ("ojos", "muertos"): (["L...L", "LL.LL", ".LLL.", "LL.LL", "L...L"],
                                  ["HL..L.", "HHLL..", "HHLL..", "HL..L."]),
            ("ojos", "dormidos"): ([".....", ".....", "L...L", ".LLL."],
                                   ["....", "....", "L..L", ".LL."]),
            "nariz_dormida": ["kkkk", "kkkk", ".kk."],  # sin brillo, que parecería un ojo abierto
        }),
    cola=Cuerpo(formas=cadena((1, 1, 3), (-1.4, -1.6, 2.4), (-2.4, -3.4, 1.4))),
    delantera=Pata(radios=(3.8, 2.8, 2.2, 2), huesos=(3.6, 3.2), tobillo=(-0.3, -1.8), codo=1,
                   manchas=(("pie", "fuego", (0, -5, 6, 5)), ("pie", "claro", (0, 0, 6, 3.6)))),
    trasera=Pata(radios=(5, 3.2, 2.2, 2), huesos=(3.6, 3.4), tobillo=(-1.2, -2.2), codo=-1,
                 manchas=(("pie", "fuego", (0, -5, 6, 5)), ("pie", "claro", (0, 0, 6, 3.6)))),
    alcance=0.5,
    borde_claro="345890cd",
    posturas={
        "de_pie": Postura(
            tronco=Cuerpo(
                formas=((10, 33.4, 6.4, 30, 33.4, 6.8), (29, 29, 6.8, 30, 33.4, 7)),
                manchas=(("fuego", ((3, 37), (14, 36), (24, 36), (40, 34), (40, 44), (3, 44))),
                         ("claro", ((28, 20), (26.4, 30), (28, 33), (30, 36), (25, 37.6), (12, 38),
                                    (12, 44), (40, 44), (40, 20)))),
                mechones=((14, 31), (20, 33), (7, 32))),
            cabeza=(21, 8), cola=(6, 30),
            patas={"trasera": (9.5, 36, 8.5), "delantera": (28, 37, 27.5),
                   "trasera_lejana": (13, 37, 15), "delantera_lejana": (31.5, 37, 34)}),
        "aire": Postura(
            tronco=Cuerpo(
                formas=((12, 29.4, 6.2, 30, 28.6, 6.6), (29, 26, 6.6, 30, 28.6, 6.8)),
                manchas=(("fuego", ((3, 33), (24, 32), (40, 30), (40, 44), (3, 44))),
                         ("claro", ((28, 18), (26.4, 26), (29, 31), (25, 33.4), (12, 34), (12, 44),
                                    (40, 44), (40, 18)))),
                mechones=((16, 27), (21, 29))),
            cabeza=(21, 6), cola=(8, 26),
            patas={"trasera": (12, 31), "delantera": (28, 31),
                   "trasera_lejana": (15, 32), "delantera_lejana": (31, 31)},
            eje=(20, 30), alcance=0.8),
        "panza_arriba": Postura(
            tronco=Cuerpo(
                formas=((10, 37.4, 6.2, 27, 38, 6.4),),
                manchas=(("claro", ((9, 28), (40, 28), (40, 38), (27, 37.6), (18, 36),
                                    (9, 36.6))),),
                mechones=((13, 40), (18, 42))),
            cabeza=(22, 19), cola=(5, 39),
            patas={"trasera": (8, 34.5), "delantera": (17, 34),
                   "trasera_lejana": (12, 32.5), "delantera_lejana": (20.5, 32.5)},
            eje=(20, 36), alcance=0.65, grosor=0.8),
        "ovillo": Postura(
            tronco=Cuerpo(formas=((23, 38.4, 18.5, 9), (13, 39, 10, 8)),
                          mechones=((14, 33), (19, 32), (9, 36), (17, 36))),
            cabeza=(18, 23), patas={}, nuca=(6, -4, -5),
            # Sin cola que enroscar, asoma la pata trasera recogida.
            rabo=Cuerpo(formas=((9, 42, 4.6, 15, 44, 2.8), (15, 44, 2.6, 20, 44.6, 2.2)),
                        manchas=(("fuego", ((13, 36), (13, 48), (30, 48), (30, 36))),
                                 ("claro", ((16.4, 36), (16.4, 48), (30, 48), (30, 36)))))),
        "en_vilo": Postura(
            tronco=Cuerpo(
                formas=((20, 19, 6, 19, 28, 6.2), (19, 28, 6.2, 18, 36, 6)),
                manchas=(("claro", ((22, 16), (22.6, 26), (20.6, 31), (21, 44), (34, 44),
                                    (34, 16))),),
                mechones=((15, 28), (14, 33))),
            cabeza=(11, 4),
            patas={"trasera": (16.5, 37.4, -0.5, 6.2), "delantera": (21, 27.5, 5, 6),
                   "trasera_lejana": (21, 37, 4.5, 5.6), "delantera_lejana": (23, 26, 9, 3)},
            eje=(23, 5), grosor=0.8, patas_bordeadas=("delantera",),
            rabo=Cuerpo(formas=cadena((13.6, 36, 2.8), (11.4, 37.4, 2.2), (10, 38.8, 1.4)))),
        "sentado": Postura(
            tronco=Cuerpo(
                formas=((14.5, 39.4, 7.4, 7), (16, 37, 6.4, 28, 31, 6.4),
                        (28, 29, 6.4, 29, 34, 6.2)),
                manchas=(("claro", ((27, 20), (26, 30), (28, 35), (27, 42), (40, 42), (40, 20))),),
                mechones=((17, 32), (12, 36), (20, 34))),
            cabeza=(21, 7), cola=(8, 40),
            patas={"trasera": (13, 40.5, 19.5), "delantera": (27, 34, 27.5),
                   "delantera_lejana": (30, 35, 32)}),
    },
)
