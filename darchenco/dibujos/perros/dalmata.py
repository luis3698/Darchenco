"""Dálmata: alto y esbelto, blanco con motas repartidas, orejas caídas y cola larga y fina."""

from darchenco.dibujos.piezas import COMUNES, Cabeza, Cuerpo, Pata, Piezas, Postura, cadena


def motas(*elipses):
    """Manchas redondas, cada una (x, y, radio) o (x, y, radio en x, radio en y).

    Quedan bien redondas con el centro en medio píxel y radio 1.7; las pequeñas, con radio 1.
    """
    return tuple(("mota", (*e, e[2]) if len(e) == 3 else e) for e in elipses)


BLANCO = COMUNES | {
    "d": "#ffffff", "2": "#b2bcd0", "3": "#dbe2ee", "4": "#f3f6fb", "5": "#ffffff"}

PERRO = Piezas(
    colores={
        "manchas_negras": BLANCO | {
            "k": "#14121f", "K": "#767f9b", "1": "#767f9b", "B": "#3a3b50", "M": "#3a3b50",
            "6": "#1e1c2b", "7": "#1e1c2b", "8": "#2a293b", "9": "#3a3b50", "0": "#525872",
        },
        "manchas_marrones": BLANCO | {
            "k": "#24121a", "K": "#94808a", "1": "#94808a", "B": "#5a3028", "M": "#5a3028",
            "I": "#94583a", "2": "#c2bac6", "3": "#e4dfe6", "4": "#f8f5f7",
            "6": "#44221f", "7": "#44221f", "8": "#5a3028", "9": "#744030", "0": "#94583a",
        },
    },
    pelajes={"base": "12345", "mota": "67890"},
    pelajes_lejanos={"base": "11223", "mota": "66778"},
    cabeza=Cabeza(
        ancho=26, alto=22,
        cuerpo=Cuerpo(
            formas=((11.5, 9, 8.8, 7.6), (11, 13, 9, 6.2), (15, 14.6, 4.8, 21.4, 14.8, 3.9)),
            manchas=motas((12.5, 3.5, 2, 1.4), (17.5, 4.5, 1), (9.5, 17.5, 1))),
        orejas={
            "normal": (
                (("8", ((1.5, 4), (4, 2.8), (6.4, 4.6), (7, 8), (6, 13), (3.8, 16.6), (1, 16),
                        (-0.6, 12), (0, 7))),
                 ("6", ((6, 7), (7, 8), (6, 13), (3.8, 16.6), (1, 16), (3.4, 14.4), (5, 10.5))),
                 ("9", ((1.6, 5.4), (3.6, 4), (4.6, 4.8), (2.4, 7.6), (1.2, 11), (0.4, 10)))),
                (("8", ((16.5, 3.4), (19.6, 3), (22, 5), (22.8, 10), (21, 12), (18, 7.5))),
                 ("6", ((20.4, 5), (22, 5), (22.8, 10), (21, 12))))),
            "arriba": (
                (("8", ((0.5, 2.6), (4, 1), (6.4, 3.6), (6.6, 7), (4.6, 11), (1.4, 13.6),
                        (-1.4, 12.4), (-2, 7.6))),
                 ("6", ((6, 6), (6.6, 7), (4.6, 11), (1.4, 13.6), (-1, 12.6), (2, 11), (4.4, 8))),
                 ("9", ((0.6, 4), (3.4, 2.2), (4.6, 3.4), (1.6, 6), (0, 9.4), (-1, 8)))),
                (("8", ((16.5, 2.6), (20.4, 1), (23.4, 3), (24.4, 7.6), (22.4, 10), (18, 6))),
                 ("6", ((21.4, 3.4), (23.4, 3), (24.4, 7.6), (22.4, 10))))),
            "baja": (
                (("8", ((7, 3), (7, 7), (3.5, 9.6), (-2, 10), (-6, 8), (-5.6, 5), (-1, 3.4))),
                 ("6", ((7, 6), (7, 7), (3.5, 9.6), (-2, 10), (-6, 8), (-1, 8))),
                 ("9", ((3, 4), (-2, 5), (-4.4, 6.4), (0, 6.4)))),
                (("8", ((16, 3), (12, 0.6), (8, 0.8), (7.6, 2.8), (12, 4.4))),)),
        },
        orejas_delante=True, lejana_detras=True,
        ojos=((10, 7), (17, 7)), cejas=(), nariz=(22, 12), boca=(19, 15),
        rubor=((8, 14),), eje=(11, 11), collar=(11, 18, 7.6, 5),
        rasgos={"nariz_dormida": ["kkkk", "kkkk", ".kk."]}),  # sin brillo: parecería un ojo abierto
    # Larga y fina como un látigo, con la punta hacia arriba.
    cola=Cuerpo(formas=cadena((1, 0.6, 2), (-3, -0.6, 1.8), (-6, -4, 1.5), (-7, -8.6, 1.3),
                              (-6, -12, 1)),
                manchas=motas((-3, -1, 1.4, 2), (-7, -7, 2, 1.4))),
    # Sus motas van con la rodilla y el pie, para que no resbalen por la pata al andar.
    delantera=Pata(radios=(3.2, 2.3, 1.8, 2), huesos=(6.4, 6), tobillo=(-0.4, -2), codo=1,
                   manchas=(("rodilla", "mota", (0, -0.5, 1.6, 1.6)),
                            ("pie", "mota", (-0.5, -2, 1.1, 1.1)))),
    trasera=Pata(radios=(5, 2.9, 1.8, 2), huesos=(6, 5.6), tobillo=(-2.2, -4.6), codo=-1,
                 manchas=(("rodilla", "mota", (0, 0, 1.7, 1.7)),
                          ("pie", "mota", (-1.5, -3, 1.1, 1.1)))),
    alcance=1.0,
    borde_claro="345",
    posturas={
        "de_pie": Postura(
            tronco=Cuerpo(
                formas=((13, 27.5, 5.6, 27, 27, 6.2), (27, 25, 6, 29.5, 28, 6.2),
                        (28, 21, 5.4, 28, 26, 6)),
                manchas=motas((21.5, 31.5, 1.7), (33.5, 27.5, 1), (32.5, 31.5, 1))),
            cabeza=(20, 1), cola=(10.6, 25), vuelta=2,
            capa=motas((10.5, 25.5, 1.7), (16.5, 24.5, 1), (14.5, 29.5, 1.7), (20.5, 26.5, 1.7),
                       (25.5, 24.5, 1), (27.5, 29.5, 1.7)),
            patas={"trasera": (12, 29, 10), "delantera": (27, 30, 26.5),
                   "trasera_lejana": (15, 30, 17), "delantera_lejana": (30.5, 30, 33)}),
        "aire": Postura(
            tronco=Cuerpo(
                formas=((13, 28, 5.4, 28, 26.5, 6), (28, 24, 6, 30, 27.5, 6)),
                manchas=motas((33.5, 27.5, 1))),
            cabeza=(20, 4), cola=(12, 25),
            capa=motas((10.5, 26.5, 1.7), (16.5, 25.5, 1), (14.5, 30.5, 1.7), (20.5, 27.5, 1.7),
                       (25.5, 25.5, 1), (27.5, 29.5, 1.7)),
            patas={"trasera": (13, 29), "delantera": (28, 29),
                   "trasera_lejana": (16, 30), "delantera_lejana": (31, 29)},
            eje=(20, 30)),
        "panza_arriba": Postura(
            tronco=Cuerpo(
                formas=((11, 35, 5.8, 26, 36, 6.2),),
                manchas=motas((9.5, 37.5, 1.7), (15.5, 39.5, 1), (20.5, 38.5, 1.7),
                              (13.5, 34.5, 1))),
            cabeza=(21, 17), cola=(11, 36),
            patas={"trasera": (8, 34.5), "delantera": (17, 34),
                   "trasera_lejana": (12, 31.5), "delantera_lejana": (20.5, 31)},
            eje=(20, 30), grosor=0.8),
        "ovillo": Postura(
            tronco=Cuerpo(formas=((24, 38, 18.5, 9), (14, 39, 10.4, 8.4)),
                          manchas=motas((8.5, 35.5, 1.7), (14.5, 33.5, 1), (14.5, 38.5, 1.7))),
            cabeza=(17, 25), patas={}, nuca=(7, -5, -4),
            rabo=Cuerpo(formas=cadena((6, 41, 3), (9, 44, 2.4), (15, 45, 1.9), (21, 45.2, 1.5),
                                      (26, 45.2, 1)),
                        manchas=motas((10, 44, 1.6, 2.4)))),
        "en_vilo": Postura(
            tronco=Cuerpo(
                formas=((20, 17, 5.2, 19, 27, 5.6), (19, 27, 5.6, 19, 34, 4.8)),
                manchas=motas((16.5, 23.5, 1.7), (15.5, 29.5, 1.7))),
            cabeza=(12, 2),
            patas={"trasera": (18, 34, 2.6, 10), "delantera": (22, 23, 5, 9),
                   "trasera_lejana": (21, 33, 7, 9), "delantera_lejana": (25, 22, 8, 8)},
            eje=(24, 4), grosor=0.85, patas_bordeadas=("delantera",),
            rabo=Cuerpo(formas=cadena((15, 33, 1.9), (11.4, 36, 1.7), (9.4, 40, 1.4),
                                      (9, 44, 1)),
                        manchas=motas((11.6, 36, 1.7), (9.2, 41, 1.6, 1.2)))),
        "sentado": Postura(
            tronco=Cuerpo(
                formas=((16, 39.4, 7.4, 7.2), (17.5, 36, 6.4, 27, 27, 6),
                        (27, 24, 5.6, 28.6, 31, 6)),
                manchas=motas((20.5, 28.5, 1.7), (14.5, 33.5, 1), (32.5, 28.5, 1),
                              (18.5, 35.5, 1.7), (24.5, 33.5, 1), (11.5, 38.5, 1.7))),
            cabeza=(20, 2), cola=(11, 43),
            patas={"trasera": (15, 39.4, 20), "delantera": (27, 30, 28),
                   "delantera_lejana": (30, 31, 32)}),
    },
)
