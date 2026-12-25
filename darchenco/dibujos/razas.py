"""Razas del perrito: las piezas propias de cada una y sus colores de pelo.

Las poses, el paso y los tiempos son comunes y están en `generar.py`. Para añadir una raza
basta con crear otra `Raza` y apuntarla en `RAZAS`; un color nuevo es otra paleta en `colores`.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Cuerpo:
    """Tronco visto en una postura, hecho con elipses (x0, y0, x1, y1, letra)."""
    relleno: tuple
    manchas: tuple  # se pintan en orden y nunca se salen del relleno


@dataclass(frozen=True)
class Raza:
    colores: dict   # nombre -> paleta {letra: color}, de 16 como máximo. Las piezas comunes
                    # usan K N W P M C G R Y y O (el pelo): toda paleta debe tenerlas
    cabeza: list    # 23x17, con la cara mirando un poco a la derecha
    orejas: dict    # izquierdas: normal, arriba y baja; la última fila se mete en la cabeza
    cola: list      # la última fila es la que toca el lomo
    cuerpos: dict   # de_pie, aire, dormido, colgado y sentado
    rabo_dormido: Cuerpo
    rabo_colgando: Cuerpo
    ceja: list
    patas: dict     # colores de pierna y pie: delantera, trasera y lejana


SHIBA = Raza(
    colores={
        "naranja": {
            "K": "#4a2a2e",  # borde
            "O": "#ee9440",  # naranja
            "o": "#cf7030",  # naranja en sombra
            "L": "#f9b765",  # naranja con luz
            "C": "#fff3dc",  # crema
            "c": "#ecd2ab",  # crema en sombra
            "N": "#251a24",  # ojos y nariz
            "W": "#ffffff",  # brillos
            "P": "#f08f8c",  # orejas por dentro y lengua
            "M": "#8c3440",  # interior de la boca
            "R": "#2f9c95",  # collar
            "Y": "#ffd45e",  # chapa del collar
            "G": "#bfe6f2",  # cristal de las gafas
        },
    },
    cabeza=[
        ".......OOOOOOOOOO......",
        ".....OOLLLLLLLOOOOO....",
        "...OOOLLLLLLLLLOOOOOO..",
        "..OOOOOLLLLLLOOOOOOOO..",
        ".OOOOOOOOOOOOOOOOOOOOO.",
        ".OOOOOOOOOOOOOOOOOOOOO.",
        "oOOOOOOOOOOOOOOOOOOOOOO",
        "oOOOOOOOOOOOOOOOOOOOOOO",
        "oOOOOOOOOOOOOOOOOOOOOOO",
        "oOOOOOOOOOOOOOOOOOOOOOO",
        "oOCCCOOOOOOCCCCOOOOOCCO",
        "oCCCCCOOOOCCCCCCOOOCCCC",
        ".CCCCCCCCCCCCCCCCCCCCC.",
        ".cCCCCCCCCCCCCCCCCCCCC.",
        "..cCCCCCCCCCCCCCCCCCC..",
        "...ccCCCCCCCCCCCCCCc...",
        ".....cccCCCCCCCccc.....",
    ],
    orejas={
        "normal": [
            "..O....",
            "..OO...",
            ".OPOO..",
            ".OPPOO.",
            ".OPPPOO",
            "OOPPPOO",
            "OOPPOOO",
            "OOOOOOO",
        ],
        "arriba": [
            "..O....",
            "..OO...",
            "..OO...",
            ".OPOO..",
            ".OPPO..",
            ".OPPOO.",
            ".OPPPOO",
            "OOPPPOO",
            "OOPPPOO",
            "OOPPOOO",
            "OOOOOOO",
        ],
        "baja": [
            "OO.....",
            "OPOO...",
            "OPPPOO.",
            ".OPPPOO",
            ".OOPOOO",
            "..OOOOO",
        ],
    },
    cola=[
        "....OOOOO....",
        "..OOLLLLOOO..",
        ".OLLLOOOOOOO.",
        ".OLOOOCCCCOOO",
        "OOOOOCCCCCCOO",
        "OOOOCCCKKCCOO",
        "OOOOCCKCCCCO.",
        "OOOOCCCKKKK..",
        "oOOOOCCC.....",
        ".oOOOOO......",
        "..oOOOO......",
    ],
    cuerpos={
        "de_pie": Cuerpo(
            relleno=((6, 26, 24, 40, "O"), (12, 27, 34, 40, "O"), (6, 30, 16, 42, "O")),
            manchas=((12, 37, 30, 44, "C"), (26, 26, 38, 41, "C"), (10, 27, 22, 30, "L"),
                     (8, 30, 18, 43, "o"), (6, 31, 17, 43, "O"))),
        "aire": Cuerpo(
            relleno=((5, 23, 36, 35, "O"),),
            manchas=((10, 32, 30, 38, "C"), (27, 24, 40, 37, "C"), (10, 24, 22, 26, "L"))),
        "dormido": Cuerpo(
            relleno=((3, 24, 33, 52, "O"),),
            manchas=((9, 26, 22, 29, "L"),)),
        "colgado": Cuerpo(
            relleno=((15, 20, 30, 41, "O"),),
            manchas=((18, 20, 27, 39, "C"),)),
        "sentado": Cuerpo(
            relleno=((9, 30, 28, 46, "O"), (16, 22, 34, 46, "O")),
            manchas=((25, 24, 38, 50, "C"), (13, 28, 20, 34, "L"),
                     (10, 32, 23, 48, "o"), (8, 33, 22, 48, "O"))),
    },
    rabo_dormido=Cuerpo(relleno=((1, 38, 26, 46, "O"),), manchas=((14, 40, 32, 49, "C"),)),
    rabo_colgando=Cuerpo(relleno=((9, 32, 15, 40, "O"), (13, 34, 20, 39, "O")),
                         manchas=((7, 29, 13, 35, "C"),)),
    ceja=["CC", "CC"],
    patas={"delantera": "CC", "trasera": "OC", "lejana": "oc"},
)

RAZAS = {"shiba": SHIBA}
