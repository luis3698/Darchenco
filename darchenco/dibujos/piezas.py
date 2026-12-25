"""Piezas con las que se dibuja cada raza: formas, medidas, sitio de cada parte y colores.

`generar.py` pone lo común: las posturas, el orden del paso, los gestos y los tiempos. Para
añadir una raza se crean sus `Piezas` y se apuntan en `PIEZAS`. Un color nuevo es otra paleta en
`colores`. Las formas (elipses, cápsulas y polígonos) se explican en `trazo.py`.
"""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Cuerpo:
    """Volumen con sus manchas (pelo, forma), los puntos donde asoma un mechón y los surcos,
    líneas oscuras que separan un pliegue o una vuelta de la cola."""
    formas: tuple
    manchas: tuple = ()
    mechones: tuple = ()
    surcos: tuple = ()


@dataclass(frozen=True)
class Postura:
    """Dónde va cada parte en el cuadro de 48x48."""
    tronco: Cuerpo
    cabeza: tuple        # esquina superior izquierda de la cabeza
    patas: dict          # cuál -> x e y de la cadera y, si pisa, x del pie; si cuelga, lo que
                         # se aparta el pie de la cadera, en x y en y
    cola: tuple = None   # nacimiento de la cola de la raza...
    rabo: Cuerpo = None  # ...o cola propia de la postura
    capa: tuple = ()     # manchas (pelo, forma) del tronco que siguen por la cadera y el hombro
                         # de las patas cercanas: una silla de montar, unas motas...
    eje: tuple = None    # centro sobre el que gira el cuerpo cuando no pisa
    nuca: tuple = None   # tumbado: lo que se aparta el collar (x, y) para asomar tras la cabeza y
                         # dónde queda la chapa respecto a su centro


@dataclass(frozen=True)
class Pata:
    radios: tuple      # cadera, rodilla, tobillo y pie
    huesos: tuple      # de la cadera a la rodilla y de ahí al tobillo
    tobillo: tuple     # dónde queda respecto al pie cuando pisa
    codo: int          # hacia dónde se dobla: -1, la rodilla, hacia delante; 1, hacia atrás
    manchas: tuple     # (dónde, pelo, forma): la forma se mide desde "cadera", "rodilla" o "pie"


@dataclass(frozen=True)
class Cabeza:
    """Cabeza que mira a la derecha y un poco de frente. Los rasgos se dan por el centro de su
    fila de arriba, primero el del lado cercano."""
    ancho: int
    alto: int
    cuerpo: Cuerpo          # cráneo, mofletes y hocico
    orejas: dict            # normal, arriba y baja -> (cercana, lejana): tuplas (letra, polígono)
    orejas_delante: bool    # caídas por delante de la cara, o de punta y por detrás
    ojos: tuple
    cejas: tuple            # vacío si la raza no las tiene
    nariz: tuple
    boca: tuple
    rubor: tuple            # vacío si no se le nota
    eje: tuple              # centro sobre el que se ladea y se refleja
    collar: tuple           # centro de la elipse que asoma bajo la cabeza, y sus radios

    def __post_init__(self):
        for x, y in (*self.ojos, *self.cejas, self.nariz, self.boca, *self.rubor, self.eje):
            if not (0 <= x < self.ancho and 0 <= y < self.alto):
                raise ValueError(f"la cabeza mide {self.ancho}x{self.alto} "
                                 f"y la cara usa el punto ({x}, {y})")


@dataclass(frozen=True)
class Piezas:
    colores: dict      # nombre -> paleta {letra: color}, de 16 colores distintos como máximo.
                       # Las partes comunes usan k K (bordes), d (brillos), p (lengua), t T Y
                       # (collar) y G (gafas). Pueden añadirse L (ojos cerrados y gafas), M (línea
                       # de la boca y párpados) e I (iris); si faltan son k, K y k
    pelajes: dict      # clase de pelo -> letras de sus cinco tonos, de sombra a luz; la general
                       # es "base"
    pelajes_lejanos: dict  # lo mismo para las patas del otro lado, más apagadas
    cabeza: Cabeza
    cola: Cuerpo       # con su nacimiento en (0, 0)
    delantera: Pata
    trasera: Pata
    alcance: float     # lo que se estiran las patas al andar o en el aire; 1 es lo del shiba
    borde_claro: str   # letras del pelo que, donde da la luz, llevan un borde suave y no oscuro
    posturas: dict     # de_pie, aire, panza_arriba, ovillo, en_vilo y sentado

    def __post_init__(self):
        sobran = set(self.borde_claro) - set("".join(self.pelajes.values()))
        if sobran:
            raise ValueError(f"borde_claro usa letras que no son del pelo: {sorted(sobran)}")


def espiral(cx, cy, desde, hasta, radio, radio_final):
    """Puntos de una espiral alrededor de (cx, cy). Grados: 0 a la derecha, 90 abajo."""
    puntos = []
    for i in range(17):
        t = i / 16
        angulo, r = math.radians(desde + (hasta - desde) * t), radio + (radio_final - radio) * t
        puntos.append((cx + r * math.cos(angulo), cy + r * math.sin(angulo)))
    return tuple(puntos)


def cadena(*puntos):
    """Cápsulas seguidas que pasan por esos puntos (x, y, radio)."""
    return tuple((*a, *b) for a, b in zip(puntos, puntos[1:]))


SHIBA = Piezas(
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
    },
    pelajes={"base": "12345", "claro": "bcccd"},
    pelajes_lejanos={"base": "11122", "claro": "aabbc"},
    cabeza=Cabeza(
        ancho=26, alto=24,
        cuerpo=Cuerpo(
            formas=((12, 12.5, 10.8, 8.4), (11, 16.2, 11, 6.6), (18.7, 17.8, 5.6, 4.6)),
            manchas=(("claro", ((-2, 16), (4, 15), (8, 17), (11, 17), (14, 15.5), (16, 14.5),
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
        rubor=((6, 17),), eje=(11, 14), collar=(12, 21, 9, 5.6)),
    # Rosca: sube por detrás, pasa por encima y la punta se mete hacia dentro.
    cola=Cuerpo(formas=((-1, -6.5, 7.2, 7),),
                manchas=(("claro", (0.2, -5.4, 5.2, 5.4)),),
                surcos=(((-1.5, 2),) + espiral(0, -5, 130, 430, 3.9, 1.2),)),
    delantera=Pata(radios=(3.6, 2.6, 2.0, 2.0), huesos=(5.4, 5.2), tobillo=(-0.4, -2), codo=1,
                   manchas=(("pie", "claro", (0, 0, 4, 4)),)),
    trasera=Pata(radios=(5.4, 3.2, 1.9, 1.9), huesos=(5.2, 4.6), tobillo=(-2.2, -4.2), codo=-1,
                 manchas=(("pie", "claro", (0, 0, 4, 4)),)),
    alcance=1.0,
    borde_claro="345cd",
    posturas={
        "de_pie": Postura(
            tronco=Cuerpo(
                formas=((12, 30.5, 6.4, 27, 30, 6.8), (28, 28, 7, 30, 31.5, 7), (20, 29.7, 9, 6.6)),
                manchas=(("claro", ((27, 27), (29, 29), (28, 31), (30, 33), (29, 35), (31, 40),
                                    (40, 40), (40, 24), (30, 24))),
                         ("claro", ((14, 35), (17, 33.5), (19, 34.5), (22, 33.5), (25, 34.5),
                                    (30, 33), (30, 40), (14, 40)))),
                mechones=((21, 31), (15, 26))),
            cabeza=(20, 3), cola=(11, 26),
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

PIEZAS = {"shiba": SHIBA}
