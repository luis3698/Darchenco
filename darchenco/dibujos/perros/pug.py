"""Pug: cuadrado y macizo, cabeza redonda, cara plana y negra con arrugas y cola en caracol."""

from darchenco.dibujos.piezas import COMUNES, Cabeza, Cuerpo, Pata, Piezas, Postura, espiral

def caracol(x, y):
    """La cola, muy pegada al lomo, con el centro en ese punto."""
    return Cuerpo(formas=((x, y, 5, 4.7),),
                  surcos=(tuple((x + a, y + b) for a, b in espiral(0.3, 0.2, 120, 430, 2.9, 0.6)),))


PERRO = Piezas(
    colores={
        "arena": COMUNES | {
            "k": "#1e1420", "K": "#432c38", "M": "#8c7078", "I": "#432c38",
            "1": "#a0704c", "2": "#c89a68", "3": "#e6c08a", "4": "#f6d8a4", "5": "#fff0cc",
            "A": "#fff0cc", "6": "#2e202c", "7": "#432c38", "8": "#6e4438", "9": "#8c7078", "0": "#8c7078",
        },
        "negro": COMUNES | {
            "k": "#0f0c18", "K": "#14111f", "L": "#a4b0c4", "M": "#8893ac", "P": "#8893ac",
            "I": "#8a5236", "R": "#44485f",
            "1": "#242236", "2": "#32324a", "3": "#44485f", "4": "#5f6782", "5": "#8893ac",
            "A": "#a4b0c4", "6": "#1a1728", "7": "#242236", "8": "#32324a", "9": "#44485f", "0": "#5f6782",
        },
    },
    pelajes={"base": "12345", "mascara": "67890"},
    pelajes_lejanos={"base": "11122", "mascara": "66778"},
    cabeza=Cabeza(
        ancho=25, alto=24,
        cuerpo=Cuerpo(
            formas=((12, 11, 11.4, 9.4), (12.5, 15, 11, 7.2), (16, 16, 6.6, 5)),
            manchas=(("mascara", (15.5, 16.5, 7, 5.4)),),
            surcos=(((10.5, 5.2), (12, 4.2), (15, 4.2), (16.5, 5.2)),
                    ((12, 7.4), (13, 6.6), (14.5, 6.6), (15.5, 7.4)),
                    ((8.4, 15.5), (9.4, 13), (12, 11)), ((18, 11), (20.6, 12.4), (22.2, 15)))),
        orejas={
            "normal": (
                (("7", ((0.5, 6), (3, 2), (8, 1.5), (9, 4), (7, 7), (4.5, 10.5), (2, 10))),
                 ("8", ((1.5, 6), (3.5, 3), (7, 2.5), (3, 8)))),
                (("7", ((16, 1.5), (21, 2), (24, 6), (23.5, 9.5), (21, 9), (18.5, 5))),)),
            "arriba": (
                (("7", ((-0.5, 4), (2, -0.5), (7.5, 0), (9, 3.5), (6, 6), (2.5, 9), (0, 8))),
                 ("8", ((0.5, 4), (2.5, 1), (6, 1), (2, 6)))),
                (("7", ((16, 1), (21.5, 0), (25, 4), (24, 7.5), (21, 7), (18.5, 4))),)),
            "baja": (
                (("7", ((7, 2), (7, 6), (2, 8.5), (-3, 7), (-3, 4.5), (1, 2.5))),
                 ("8", ((5, 3), (1, 5.5), (-2, 5), (1, 3)))),
                (("7", ((18, 2), (15, 0), (11, 0.5), (10, 3), (15, 4))),)),
        },
        orejas_delante=True,
        ojos=((8, 9), (19, 9)), cejas=(), nariz=(15, 13), boca=(15, 17), rubor=((4, 16),),
        eje=(12, 13), collar=(12, 21, 9, 5.4),
        rasgos={
            ("ojos", "abiertos"): ([".kkkk.", "kddIIk", "kddkIk", "kIkkIk", "kIIIdk", ".kkkk."],
                                   [".kkk.", "kddIk", "kddkk", "kIkkk", "kIIdk", ".kkk."]),
            # Más altos que los comunes, para que no caigan en el antifaz.
            ("ojos", "dormidos"): ([".....", "L...L", ".LLL."], ["L..L", ".LL."]),
            # El lejano cae en el antifaz y va en claro.
            ("ojos", "bostezo"): ([".....", "L...L", ".LLL."], ["....", "....", "....", "A..A", ".AA."]),
            ("ojos", "risa"): ([".LLL.", "LLLLL", "L...L"], ["....", "....", ".AA.", "AAAA", "A..A"]),
            ("ojos", "muertos"): (["L...L", "LL.LL", ".LLL.", "LL.LL", "L...L"],
                                  ["....", "....", "A..A", ".AA.", ".AA.", "A..A"]),
            "nariz_dormida": ["kkkk", "kkkk", ".kk."],  # sin brillo, que parecería un ojo abierto
            ("boca", "cerrada"): ["...M...", ".MMMMM.", "M.....M"],
        }),
    cola=caracol(0, -4),
    delantera=Pata(radios=(3.8, 2.9, 2.3, 2.5), huesos=(4.6, 4.2), tobillo=(-0.3, -2), codo=1,
                   manchas=()),
    trasera=Pata(radios=(5.2, 3.3, 2.2, 2.5), huesos=(4.6, 4.2), tobillo=(-1.6, -3.2), codo=-1,
                 manchas=()),
    alcance=0.5,
    borde_claro="345890",
    borde_patas="K",
    posturas={
        "de_pie": Postura(
            tronco=Cuerpo(formas=((13, 30, 7.4, 27, 30, 7.8), (28, 27, 7, 29, 31.5, 7.4)),
                          mechones=((17, 28), (21, 33))),
            cabeza=(20, 5), cola=(10, 24), vuelta=1, borde_panza="1",
            patas={"trasera": (12.5, 34, 10), "delantera": (27, 35, 26),
                   "trasera_lejana": (17, 35, 19), "delantera_lejana": (32, 35, 35)}),
        "aire": Postura(
            tronco=Cuerpo(formas=((13, 29, 7.2, 27, 28, 7.6), (28, 27, 7, 29, 29, 7)),
                          mechones=((17, 26),)),
            cabeza=(20, 6), cola=(10, 23),
            patas={"trasera": (12.5, 33), "delantera": (27, 33),
                   "trasera_lejana": (16, 34), "delantera_lejana": (30, 32)},
            eje=(20, 30)),
        "panza_arriba": Postura(
            tronco=Cuerpo(formas=((11, 37, 7.2, 26, 38, 7.4),), mechones=((13, 39),)),
            cabeza=(21, 16), cola=(8, 38),
            patas={"trasera": (8, 32.5), "delantera": (17.5, 32),
                   "trasera_lejana": (12.5, 30.5), "delantera_lejana": (21, 30.5)},
            eje=(20, 34), alcance=0.8, grosor=0.65),
        "ovillo": Postura(
            tronco=Cuerpo(formas=((23, 38, 18, 9.4), (13, 39, 9.5, 8)),
                          mechones=((16, 32), (13, 38))),
            cabeza=(17, 23), patas={}, nuca=(5, -4, -5),
            rabo=caracol(8, 35)),
        "en_vilo": Postura(
            tronco=Cuerpo(formas=((19.5, 20, 6, 18.5, 27, 6.4), (18.5, 27, 6.4, 18.5, 32, 6)),
                          mechones=((14, 29),)),
            cabeza=(9, 2),
            patas={"trasera": (16.5, 33, -0.5, 9), "delantera": (21, 25, 8, 6),
                   "trasera_lejana": (21, 33, 5.5, 7.5), "delantera_lejana": (23, 23, 9, 2.5)},
            eje=(22, 4), grosor=0.65, patas_bordeadas=("delantera",),
            rabo=caracol(11, 33)),
        "sentado": Postura(
            tronco=Cuerpo(formas=((16, 38.5, 8.4, 7.8), (18, 36, 7.4, 27, 30, 7.4),
                                  (27, 30, 7.4, 28, 34, 6.8)),
                          mechones=((17, 32),)),
            cabeza=(20, 6), cola=(10, 38),
            patas={"trasera": (15, 40, 20), "delantera": (27, 34, 27.5),
                   "delantera_lejana": (30, 35, 32)}),
    },
)
