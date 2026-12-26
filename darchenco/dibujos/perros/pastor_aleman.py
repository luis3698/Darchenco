"""Pastor alemán: orejas altas, hocico largo con antifaz, manto oscuro, grupa caída y cola baja."""

from darchenco.dibujos.piezas import COMUNES, Cabeza, Cuerpo, Pata, Piezas, Postura, cadena
from darchenco.dibujos.rasgos import RASGOS

PERRO = Piezas(
    colores={
        "negro_y_fuego": COMUNES | {
            "k": "#150f1c", "K": "#241d2e", "M": "#7a7f98", "C": "#fbd694",
            "1": "#8a4530", "2": "#b4643a", "3": "#d88c4c", "4": "#efb46c", "5": "#fbd694",
            "6": "#241d2e", "7": "#373349", "8": "#535469", "9": "#7a7f98", "0": "#7a7f98",
        },
        "negro": COMUNES | {
            "k": "#100d18", "K": "#161320", "L": "#b4bed0", "M": "#8c96b0", "P": "#8c96b0",
            "I": "#7a4630", "C": "#5e6580",
            "1": "#26253a", "2": "#33334b", "3": "#454962", "4": "#5e6580", "5": "#8c96b0",
            "6": "#1e1c2d", "7": "#26253a", "8": "#33334b", "9": "#454962", "0": "#5e6580",
        },
        "sable": COMUNES | {
            "k": "#1c121c", "K": "#38292e", "M": "#a08a70", "C": "#f4dcae",
            "1": "#6a4c3c", "2": "#96724e", "3": "#c49860", "4": "#deb880", "5": "#f4dcae",
            "6": "#38292e", "7": "#584640", "8": "#7c6654", "9": "#a08a70", "0": "#a08a70",
        },
    },
    pelajes={"base": "12345", "manto": "67890", "mascara": "66778"},
    pelajes_lejanos={"base": "11122", "manto": "66677", "mascara": "66677"},
    cabeza=Cabeza(
        ancho=27, alto=23,
        cuerpo=Cuerpo(
            formas=((11.4, 11.6, 9.2, 7.6), (10, 14.8, 8.8, 5.6),
                    (14, 15, 5, 22.6, 15.8, 3.2)),
            manchas=(("manto", ((3, 0), (22, 0), (18, 6), (14, 8), (12.6, 8), (8, 5.6), (4, 7))),
                     ("mascara", ((12, 6), (14, 6), (14.4, 13), (17, 14.6), (21, 13), (23, 10),
                                  (27, 10), (27, 24), (15, 24), (12.6, 18), (11.4, 13)))),
            mechones=((3, 13), (6, 16))),
        orejas={
            "normal": (
                (("8", ((1.6, 12), (1.6, 4), (2.6, -2), (4, -3.8), (5.4, -3), (10.8, 6), (9, 11))),
                 ("7", ((4, 11), (3.8, -1), (5.4, -3), (10.8, 6), (9, 11))),
                 ("p", ((4.4, 10), (4.6, 1.6), (8.6, 7), (8, 10)))),
                (("7", ((14, 7), (17.6, -2.6), (19, -3.8), (20.6, -2.4), (21.8, 4), (21, 11),
                        (17, 10))),
                 ("6", ((16.6, 7), (19, -0.4), (20.2, 5), (19.4, 10))),)),
            "arriba": (
                (("8", ((1.6, 12), (2, 3), (3.4, -3), (5, -4.8), (6.2, -4), (10.8, 6), (9, 11))),
                 ("7", ((4, 11), (4.6, -2), (6.2, -4), (10.8, 6), (9, 11))),
                 ("p", ((4.4, 10), (5.2, 0.8), (8.6, 7), (8, 10)))),
                (("7", ((14, 7), (17, -3.6), (18.4, -4.8), (20, -3.4), (21, 3), (20.4, 10),
                        (17, 10))),
                 ("6", ((16.6, 7), (18.4, -1.4), (20, 4), (19.4, 10))),)),
            "baja": (
                (("8", ((3, 12), (-2.6, 7), (-6, 3), (-5, 1.4), (2, 1.8), (10, 6), (8, 11))),
                 ("7", ((3, 12), (-2.6, 7), (-5.6, 3.2), (2, 5.4), (9, 8)))),
                (("7", ((13, 6), (9, 3), (3, 0.8), (3.6, -1.2), (12, -1), (20, 5))),)),
        },
        orejas_delante=False,
        ojos=((9, 9), (16, 9)), cejas=((9, 6), (16, 6)), nariz=(23, 13), boca=(20, 16), rubor=(),
        eje=(11, 13), collar=(11, 19.4, 8, 5.2),
        rasgos={
            # El lejano, más a la derecha, para que no caiga en el negro del hocico.
            ("ojos", "muertos"): (RASGOS["ojos", "muertos"][0],
                                  [".........", ".....L..L", "......LL.", "......LL.", ".....L..L"]),
            "nariz_dormida": ["kkkk", "kkkk", ".kk."],  # sin brillo, que parecería un ojo abierto
        }),
    # Poblada y caída, pegada a la grupa. No baja de las rodillas, que ahí nada se mueve parado.
    cola=Cuerpo(formas=cadena((1, 0, 2.4), (-2.2, 2.8, 3), (-3.9, 5.4, 2.7), (-4.4, 7.4, 1.4)),
                manchas=(("manto", ((-10, -4), (3, -4), (-1, 3), (-2.6, 5.6), (-1, 7), (4, 8),
                                    (4, 20), (-10, 20))),),
                mechones=((-4, 3), (-6, 6))),
    delantera=Pata(radios=(3.8, 2.8, 2.1, 2), huesos=(5.6, 5.4), tobillo=(-0.4, -2), codo=1,
                   manchas=()),
    trasera=Pata(radios=(5.4, 3.2, 1.9, 2), huesos=(5.2, 5), tobillo=(-2.6, -4.6), codo=-1,
                 manchas=()),
    alcance=1.0,
    borde_claro="345",
    borde_patas="K",
    posturas={
        "de_pie": Postura(
            tronco=Cuerpo(
                formas=((13.4, 31.2, 5.8, 27, 27.4, 7), (27.6, 26, 7, 29.6, 30.4, 7)),
                mechones=((20, 27), (15, 28), (24, 30))),
            capa=(("manto", ((4, 18), (40, 18), (33, 25), (30, 26), (28.6, 30), (26, 28), (24, 32),
                             (21, 30), (18, 33), (15, 30.4), (12, 32), (10, 28.6), (5, 30))),),
            cabeza=(19, 7), cola=(9, 27), vuelta=2, borde_panza="1",
            patas={"trasera": (13.4, 32.4, 11.5), "delantera": (27, 31.6, 27),
                   "trasera_lejana": (16.4, 33, 18.5), "delantera_lejana": (30.6, 32, 34)}),
        "aire": Postura(
            tronco=Cuerpo(
                formas=((13, 28.4, 5.8, 28, 27, 6.8), (28, 26, 7, 30, 28, 6.6)),
                mechones=((17, 26), (21, 28))),
            capa=(("manto", ((4, 16), (40, 16), (33, 23), (28.6, 29), (26, 27), (24, 30.6),
                             (21, 28.4), (18, 30.6), (15, 28), (12, 29.6), (5, 28))),),
            cabeza=(19, 8), cola=(8, 23),
            patas={"trasera": (13, 30), "delantera": (28, 30),
                   "trasera_lejana": (16, 31), "delantera_lejana": (31, 30)},
            eje=(20, 30)),
        "panza_arriba": Postura(
            tronco=Cuerpo(
                formas=((11, 36, 6.2, 26, 36.6, 6.8),),
                manchas=(("manto", ((2, 39), (12, 38), (16, 39.6), (20, 38), (24, 39.6), (36, 38),
                                    (36, 48), (2, 48))),),
                mechones=((13, 37), (20, 38))),
            cabeza=(20, 19), cola=(14, 39),
            patas={"trasera": (8.5, 34), "delantera": (17, 33.6),
                   "trasera_lejana": (12, 32), "delantera_lejana": (20.5, 32)},
            eje=(20, 34), alcance=0.95, grosor=0.85),
        # Hocico largo: duerme estirado, con la barbilla en el suelo y la cola por delante.
        "ovillo": Postura(
            tronco=Cuerpo(formas=((18, 38, 7, 37, 38, 8), (37, 39.4, 9, 7.6)),
                          manchas=(("manto", ((10, 24), (48, 24), (48, 37), (43, 38), (40, 36),
                                              (36, 39), (32, 37), (28, 40), (10, 40))),),
                          mechones=((31, 33), (25, 34), (38, 34))),
            cabeza=(10, 24), patas={}, nuca=(7, -8, -5),
            rabo=Cuerpo(formas=cadena((44, 40, 2.6), (41, 44, 2.7), (34, 45.4, 2.3),
                                      (27, 45.6, 1.5)),
                        manchas=(("manto", ((24, 38), (33, 38), (31, 48), (24, 48))),
                                 ("manto", ((38, 36), (48, 36), (48, 44), (41, 42)))),
                        mechones=((37, 43),))),
        "en_vilo": Postura(
            tronco=Cuerpo(
                formas=((20, 19, 5.6, 19, 28, 5.6), (19, 28, 5.6, 18.6, 36, 4.8)),
                manchas=(("manto", ((8, 12), (22, 12), (19, 22), (20, 26), (18, 29), (19, 32),
                                    (16, 34), (16, 37), (8, 38))),),
                mechones=((15, 29),)),
            cabeza=(11, 5),
            patas={"trasera": (17.4, 37, -0.4, 7.6), "delantera": (21.5, 30.4, 8, 4.6),
                   "trasera_lejana": (20.6, 36.4, 5.6, 6.8),
                   "delantera_lejana": (23, 28, 10.4, 1.6)},
            eje=(23, 6), grosor=0.65, patas_bordeadas=("delantera",),
            rabo=Cuerpo(formas=cadena((15, 33, 2.2), (11.4, 36, 2.7), (9.6, 40, 2.6),
                                      (10, 43, 1.3)),
                        manchas=(("manto", ((3, 28), (13, 28), (9.4, 37), (10, 40), (16, 41),
                                            (16, 48), (3, 48))),))),
        "sentado": Postura(
            tronco=Cuerpo(
                formas=((16, 39, 7.8, 7.4), (17.5, 36, 6.6, 26.6, 28.6, 6.8),
                        (26.6, 27, 6.8, 29, 33, 6.2)),
                mechones=((17, 31), (13, 35), (21, 32))),
            capa=(("manto", ((4, 16), (40, 16), (32, 25), (28.6, 30), (26, 29), (24, 33), (21, 32),
                             (19, 36), (16, 35), (13, 39), (10, 37), (4, 42))),),
            cabeza=(19, 7), cola=(11, 34),
            patas={"trasera": (15, 39.6, 20), "delantera": (27, 32, 27.5),
                   "delantera_lejana": (30, 33, 32)}),
    },
)
