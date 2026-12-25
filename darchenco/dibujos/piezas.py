"""Piezas con las que se dibuja cada raza: formas, medidas, sitio de cada parte y colores.

`generar.py` pone lo común: el orden del paso, los gestos, los rasgos (ojos, nariz, boca, gafas)
y los tiempos. Para añadir una raza se crean sus `Piezas`, con todas las posturas, y se apuntan
en `PIEZAS`. Un color nuevo es otra paleta en `colores`.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Bulto:
    """Forma hecha con elipses (x0, y0, x1, y1, letra)."""
    relleno: tuple
    manchas: tuple = ()  # se pintan en orden y nunca se salen del relleno


@dataclass(frozen=True)
class Postura:
    """Dónde va cada parte en el cuadro de 48x48. Los puntos son esquinas superiores izquierdas."""
    tronco: Bulto
    cabeza: tuple
    patas: dict          # nacimiento de cada pata; las que pisan llegan solas hasta el suelo
    cola: tuple = None   # sitio de la cola dibujada...
    rabo: Bulto = None   # ...o cola propia de la postura


@dataclass(frozen=True)
class Cara:
    """Sitio de los rasgos dentro de la cabeza: el centro de su fila de arriba."""
    ojos: tuple    # izquierdo y derecho; las gafas los siguen
    cejas: tuple   # vacío si la raza no las tiene
    nariz: tuple
    boca: tuple
    orejas: tuple  # centro de la última fila de cada oreja
    eje: tuple     # centro sobre el que se ladea y se refleja la cabeza
    collar: tuple  # (x, y, ancho, alto)


@dataclass(frozen=True)
class Piezas:
    colores: dict     # nombre -> paleta {letra: color}, de 16 como máximo. Las piezas comunes
                      # usan K N W P M C G R Y y O (el pelo): toda paleta debe tenerlas
    cabeza: list      # con la cara mirando un poco a la derecha
    cara: Cara
    orejas: dict      # izquierdas: normal, arriba y baja; la última fila se mete en la cabeza
    cola: list        # la última fila es la que toca el lomo
    ceja: list
    posturas: dict    # de_pie, aire, tumbado, en_vilo y sentado
    pelo_patas: dict  # letras de pierna y pie: delantera, trasera y lejana
    grosor_pata: int
    alcance: float    # lo que se estiran las patas al andar o en el aire; 1 es lo del shiba

    def __post_init__(self):
        anchos = {len(fila) for fila in self.cabeza}
        if len(anchos) != 1:
            raise ValueError("las filas de la cabeza deben medir lo mismo y miden "
                             f"{sorted(anchos)}")
        ancho, alto = anchos.pop(), len(self.cabeza)
        cara = self.cara
        for x, y in (*cara.ojos, *cara.cejas, cara.nariz, cara.boca, *cara.orejas, cara.eje):
            if not (0 <= x < ancho and 0 <= y < alto):
                raise ValueError(f"la cabeza mide {ancho}x{alto} y la cara usa el punto ({x}, {y})")


SHIBA = Piezas(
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
    cara=Cara(ojos=((9, 7), (17, 7)), cejas=((9, 4), (17, 4)), nariz=(13, 10), boca=(13, 13),
              orejas=((4, 1), (18, 1)), eje=(11, 9), collar=(3, 12, 14, 8)),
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
    ceja=["CC", "CC"],
    posturas={
        "de_pie": Postura(
            tronco=Bulto(
                relleno=((6, 26, 24, 40, "O"), (12, 27, 34, 40, "O"), (6, 30, 16, 42, "O")),
                manchas=((12, 37, 30, 44, "C"), (26, 26, 38, 41, "C"), (10, 27, 22, 30, "L"),
                         (8, 30, 18, 43, "o"), (6, 31, 17, 43, "O"))),
            cabeza=(21, 14), cola=(4, 17),
            patas={"trasera": (8, 38), "delantera": (25, 37),
                   "trasera_lejana": (15, 36), "delantera_lejana": (31, 36)}),
        "aire": Postura(
            tronco=Bulto(
                relleno=((5, 23, 36, 35, "O"), (5, 25, 18, 36, "O")),
                manchas=((15, 32, 30, 38, "C"), (27, 24, 40, 37, "C"), (10, 24, 22, 26, "L"))),
            cabeza=(22, 11), cola=(2, 14),
            patas={"trasera": (7, 30), "delantera": (28, 31),
                   "trasera_lejana": (13, 32), "delantera_lejana": (31, 29)}),
        "tumbado": Postura(
            tronco=Bulto(relleno=((3, 24, 33, 52, "O"),), manchas=((9, 26, 22, 29, "L"),)),
            cabeza=(23, 30), patas={},
            rabo=Bulto(relleno=((1, 38, 30, 48, "O"),), manchas=((14, 40, 32, 49, "C"),))),
        "en_vilo": Postura(
            tronco=Bulto(relleno=((15, 20, 30, 41, "O"),), manchas=((18, 20, 27, 39, "C"),)),
            cabeza=(12, 8),
            patas={"trasera": (16, 36), "delantera": (16, 26),
                   "trasera_lejana": (26, 36), "delantera_lejana": (27, 26)},
            rabo=Bulto(relleno=((9, 32, 15, 40, "O"), (13, 34, 20, 39, "O")),
                       manchas=((7, 29, 13, 35, "C"),))),
        "sentado": Postura(
            tronco=Bulto(
                relleno=((9, 30, 28, 46, "O"), (16, 22, 34, 46, "O")),
                manchas=((25, 24, 38, 50, "C"), (13, 28, 20, 34, "L"),
                         (10, 32, 23, 48, "o"), (8, 33, 22, 48, "O"))),
            cabeza=(20, 11), cola=(2, 26),
            patas={"trasera": (16, 44), "delantera": (27, 36), "delantera_lejana": (31, 36)}),
    },
    pelo_patas={"delantera": "CC", "trasera": "OC", "lejana": "oc"},
    grosor_pata=4,
    alcance=1.0,
)

PIEZAS = {"shiba": SHIBA}
