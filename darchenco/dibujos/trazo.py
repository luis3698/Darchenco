"""Herramientas de dibujo comunes a todas las razas: volumen, tramado, manchas y contorno.

Un dibujo es un diccionario {(x, y): letra de la paleta}. Las formas son tuplas de números:
una elipse es (cx, cy, rx, ry) y una cápsula, que une dos círculos, (x1, y1, r1, x2, y2, r2).
Una mancha puede ser también un polígono, dado como tupla de puntos.
"""

import math
from dataclasses import dataclass

VECINOS = ((1, 0), (-1, 0), (0, 1), (0, -1))
LUZ = (-0.424, -0.754, 0.518)  # de arriba a la izquierda y un poco de frente
TONOS = (-0.02, 0.27, 0.68, 0.945)  # luz a partir de la que empieza cada tono, del 2.º al 5.º


@dataclass(frozen=True)
class Sitio:
    """Coloca una pieza: la refleja y la gira alrededor de `eje` y luego la desplaza."""
    dx: int = 0
    dy: int = 0
    giro: float = 0.0  # radianes; positivo baja el lado derecho
    eje: tuple = (0, 0)
    espejo: bool = False

    def punto(self, x, y):
        x, y = x - self.eje[0], y - self.eje[1]
        if self.espejo:
            x = -x
        c, s = math.cos(self.giro), math.sin(self.giro)
        return x * c - y * s + self.eje[0] + self.dx, x * s + y * c + self.eje[1] + self.dy

    def pixel(self, x, y):
        return tuple(math.floor(v + 0.5) for v in self.punto(x, y))

    def original(self, x, y):
        """Lo contrario de `punto`."""
        x, y = x - self.dx - self.eje[0], y - self.dy - self.eje[1]
        c, s = math.cos(self.giro), math.sin(self.giro)
        x, y = x * c + y * s, y * c - x * s
        return (-x if self.espejo else x) + self.eje[0], y + self.eje[1]


def altura(forma, x, y):
    """Altura del volumen de una forma en ese punto; 0 si queda fuera."""
    if len(forma) == 4:
        cx, cy, rx, ry = forma
        lejos, radio = math.hypot((x - cx) / rx, (y - cy) / ry), min(rx, ry)
    else:
        x1, y1, r1, x2, y2, r2 = forma
        dx, dy = x2 - x1, y2 - y1
        t = ((x - x1) * dx + (y - y1) * dy) / ((dx * dx + dy * dy) or 1)
        t = max(0, min(1, t))
        radio = r1 + (r2 - r1) * t
        lejos = math.hypot(x - x1 - dx * t, y - y1 - dy * t) / radio
    return radio * math.sqrt(1 - lejos * lejos) + 0.01 if lejos < 1 else 0


def en_poligono(puntos, x, y):
    x, y = x + 0.01, y + 0.01  # evita dudas justo en los vértices
    dentro = False
    for (x1, y1), (x2, y2) in zip(puntos, puntos[-1:] + puntos[:-1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            dentro = not dentro
    return dentro


def contiene(forma, x, y):
    return en_poligono(forma, x, y) if isinstance(forma[0], tuple) else altura(forma, x, y) > 0


def _pixeles(formas, sitio):
    """Píxeles de la caja que encierra las formas ya colocadas."""
    esquinas = []
    for forma in formas:
        if isinstance(forma[0], tuple):
            esquinas += [(x, y, 0) for x, y in forma]
        elif len(forma) == 4:
            esquinas.append((forma[0], forma[1], max(forma[2:])))
        else:
            esquinas += [forma[:3], forma[3:]]
    cajas = [(*sitio.punto(x, y), r) for x, y, r in esquinas]
    for x in range(math.floor(min(x - r for x, _, r in cajas)),
                   math.ceil(max(x + r for x, _, r in cajas)) + 1):
        for y in range(math.floor(min(y - r for _, y, r in cajas)),
                       math.ceil(max(y + r for _, y, r in cajas)) + 1):
            yield x, y


def plano(letra, puntos, sitio):
    """Polígono de un solo color."""
    return {p: letra for p in _pixeles([puntos], sitio) if en_poligono(puntos, *sitio.original(*p))}


def mover(forma, dx, dy):
    """La misma forma en otro sitio."""
    if isinstance(forma[0], tuple):
        return tuple((x + dx, y + dy) for x, y in forma)
    if len(forma) == 4:
        return forma[0] + dx, forma[1] + dy, *forma[2:]
    x1, y1, r1, x2, y2, r2 = forma
    return x1 + dx, y1 + dy, r1, x2 + dx, y2 + dy, r2


def volumen(formas, pelajes, sitio=Sitio(), manchas=(), mechones=(), surcos=(), suave=3,
            capa=(), sitio_capa=Sitio()):
    """Une las formas en un solo cuerpo y lo pinta con luz.

    `pelajes` da los cinco tonos, de sombra a luz, de cada clase de pelo; todo es "base" salvo lo
    que tapen las `manchas` (pelo, forma). Los `mechones` son puntos donde el pelo hace sombra y
    brillo, y los `surcos`, líneas de puntos con el borde interior. `suave` funde las formas
    entre sí; las grandes llevan además un tramado que redondea el paso de un tono a otro. `capa`
    son manchas de otra pieza, colocada en `sitio_capa`, que siguen por encima de esta.
    """
    alturas = {}
    for p in _pixeles(formas, sitio):
        x, y = sitio.original(*p)
        alto = max(altura(forma, x, y) for forma in formas)
        if alto:
            alturas[p] = alto
    for _ in range(suave):
        alturas = {(x, y): (2 * alto + sum(alturas.get((x + a, y + b), 0) for a, b in VECINOS)) / 6
                   for (x, y), alto in alturas.items()}

    tonos = {}
    relieve = 1.0 if suave > 1 else 0.8
    for x, y in alturas:
        nx = (alturas.get((x - 1, y), 0) - alturas.get((x + 1, y), 0)) / 2
        ny = (alturas.get((x, y - 1), 0) - alturas.get((x, y + 1), 0)) / 2
        luz = ((nx * LUZ[0] + ny * LUZ[1] + relieve * LUZ[2])
               / math.sqrt(nx * nx + ny * ny + relieve * relieve))
        tonos[x, y] = sum(luz > limite for limite in TONOS)
    if suave > 1:
        tonos = _tramar(tonos, sitio)
    for punto in mechones:
        x, y = sitio.pixel(*punto)
        for a, b, cambio in ((0, 0, -1), (1, 1, -1), (2, 1, -1), (1, 0, 1), (2, 0, 1)):
            if (x + a, y + b) in tonos:
                tonos[x + a, y + b] = max(0, min(4, tonos[x + a, y + b] + cambio))

    dibujo = {}
    for p, tono in tonos.items():
        pelo = "base"
        for grupo, lugar in ((manchas, sitio), (capa, sitio_capa)):
            for clase, forma in grupo:
                if contiene(forma, *lugar.original(*p)):
                    pelo = clase
        dibujo[p] = pelajes[pelo][tono]
    for surco in surcos:
        for (x1, y1), (x2, y2) in zip(surco, surco[1:]):
            pasos = math.ceil(2 * math.hypot(x2 - x1, y2 - y1))
            for i in range(pasos + 1):
                p = sitio.pixel(x1 + (x2 - x1) * i / pasos, y1 + (y2 - y1) * i / pasos)
                if p in dibujo:
                    dibujo[p] = "K"
    return dibujo


def _tramar(tonos, sitio):
    """Alterna el tono medio y el claro en su frontera, para redondear sin llenar todo de puntos.

    Va fijo a la pieza: no baila al moverla.
    """
    tramados = dict(tonos)
    for (x, y), tono in tonos.items():
        propio, otro = (3, 2) if (x + y + sitio.dx + sitio.dy) % 2 else (2, 3)
        if tono == propio and any(tonos.get((x + a, y + b)) == otro for a, b in VECINOS):
            tramados[x, y] = otro
    return tramados


def mapa(filas, x, y):
    """Dibujo hecho a mano, letra a letra; el punto es transparente."""
    return {(x + i, y + j): letra
            for j, fila in enumerate(filas) for i, letra in enumerate(fila) if letra != "."}


def recortar(dibujo, suelo):
    """Quita lo que quede por debajo del suelo."""
    return {p: letra for p, letra in dibujo.items() if p[1] <= suelo}


def poner(cuadro, pieza, borde, desde=-99):
    """Pone la pieza delante, separada de lo que tapa por un borde interior.

    Por encima de la fila `desde` no hay borde: ahí la pieza nace del cuerpo.
    """
    for x, y in pieza:
        for a, b in VECINOS:
            p = (x + a, y + b)
            if p in cuadro and p not in pieza and p[1] >= desde:
                cuadro[p] = borde
    cuadro.update(pieza)


def contorno(cuadro, claros):
    """Borde de la silueta: casi negro, y del tono que diga `claros` donde le da la luz."""
    cuadro, vecinas = dict(cuadro), {}
    for (x, y), letra in cuadro.items():
        for a, b in VECINOS:
            p = (x + a, y + b)
            if p not in cuadro:
                vecinas.setdefault(p, []).append((a, b, letra))
    for p, lados in vecinas.items():
        luz = all(a <= 0 and b <= 0 for a, b, _ in lados)
        tonos = {claros.get(letra, "k") for *_, letra in lados}
        cuadro[p] = tonos.pop() if luz and len(tonos) == 1 else "k"
    return cuadro
