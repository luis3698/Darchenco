"""Piezas con las que se dibuja cada raza: formas, medidas, sitio de cada parte y colores.

`generar.py` pone lo común: las posturas, el orden del paso, los gestos y los tiempos. Para
añadir una raza se crean sus `Piezas` en `perros/<id>.py` y se apunta el id en `PIEZAS`. Un color
nuevo es otra paleta en `colores`. Las formas (elipses, cápsulas y polígonos) se explican en
`trazo.py`.
"""

import math
from dataclasses import dataclass, field
from importlib import import_module

from darchenco.dibujos.rasgos import RASGOS


# Letras que una paleta puede dejar sin definir, y la que hace sus veces.
SUPLENTES = {
    "L": "k",  # ojos cerrados
    "M": "K",  # línea de la boca
    "P": "K",  # párpados
    "I": "k",  # iris
    "C": "d",  # cejas
    "R": "p",  # rubor
    "B": "k",  # borde de la silueta
    # Segundo pelaje, de sombra a luz: el fuego de unos colores que en otros no se distingue.
    "6": "1", "7": "2", "8": "3", "9": "4", "0": "5",
}

# Colores que suelen ser iguales en todos los perros. Una paleta puede cambiar cualquiera.
COMUNES = {"d": "#fffbea", "p": "#ee6a78", "t": "#136a78", "T": "#2cc4b4", "Y": "#ffd23e",
           "G": "#a8e4f0"}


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
    vuelta: int = 0      # lo que se aparta la cabeza al mirar atrás, para no tocar la cola
    alcance: float = None  # lo que se estiran las patas en el aire, si no es el de la raza
    grosor: float = 1.0  # lo que se ensanchan los muslos
    patas_bordeadas: tuple = ()  # al colgar, las patas cercanas con borde ya desde la cadera
    borde_panza: str = "K"  # de pie, letra que separa el tronco de las patas lejanas


@dataclass(frozen=True)
class Pata:
    radios: tuple      # cadera, rodilla, tobillo y pie
    huesos: tuple      # de la cadera a la rodilla y de ahí al tobillo
    tobillo: tuple     # dónde queda respecto al pie cuando pisa
    codo: int          # hacia dónde se dobla: -1, la rodilla, hacia delante; 1, hacia atrás
    manchas: tuple     # (dónde, pelo, forma): la forma se mide desde "cadera", "rodilla" o "pie",
                       # con la pata recta hacia abajo; si no pisa, gira con ella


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
    lejana_detras: bool = False  # con las orejas por delante, la lejana asoma tras la cabeza
    rasgos: dict = field(default_factory=dict)  # los que cambian de los comunes, con las claves
                            # de `RASGOS`

    def __post_init__(self):
        sobran = set(self.rasgos) - set(RASGOS)
        if sobran:
            raise ValueError(f"rasgos desconocidos: {sorted(map(str, sobran))}")
        for x, y in (*self.ojos, *self.cejas, self.nariz, self.boca, *self.rubor, self.eje):
            if not (0 <= x < self.ancho and 0 <= y < self.alto):
                raise ValueError(f"la cabeza mide {self.ancho}x{self.alto} "
                                 f"y la cara usa el punto ({x}, {y})")


@dataclass(frozen=True)
class Piezas:
    colores: dict      # nombre -> paleta {letra: color}, de 16 colores distintos como máximo.
                       # Las partes comunes usan k K (bordes), d (brillos), p (lengua), t T Y
                       # (collar) y G (gafas). Las que pueden faltar están en `SUPLENTES`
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
    borde_patas: str = None  # letra que separa las patas cercanas; si falta, la sombra del pelo

    def __post_init__(self):
        sobran = set(self.borde_claro) - set("".join(self.pelajes.values()))
        if sobran:
            raise ValueError(f"borde_claro usa letras que no son del pelo: {sorted(sobran)}")
        if not 0.5 <= self.alcance <= 1.5:
            raise ValueError(f"alcance va de 0.5 a 1.5 y vale {self.alcance}")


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


# Una línea por raza, en este orden: el id, que es también el nombre de su archivo en `perros`. Las
# que faltan tienen su sitio guardado: cada una se activa quitando la almohadilla.
PIEZAS = {raza: import_module(f"darchenco.dibujos.perros.{raza}").PERRO for raza in (
    "shiba",
    # "chihuahua",
    "salchicha",
    "pug",
    # "corgi",
    # "golden",
    "husky",
    # "labrador",
    # "pastor_aleman",
    # "rottweiler",
    # "dalmata",
    # "ganadero",
)}
