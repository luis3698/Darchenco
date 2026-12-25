"""Por dónde puede andar el perrito: el suelo y los bordes de las ventanas."""

from dataclasses import dataclass

ID_SUELO = 0


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    ancho: int
    alto: int

    @property
    def derecha(self) -> int:
        return self.x + self.ancho

    @property
    def abajo(self) -> int:
        return self.y + self.alto


@dataclass(frozen=True)
class Ventana:
    id: int
    rect: Rect


@dataclass(frozen=True)
class Superficie:
    id: int
    x1: int
    x2: int
    y: int


def suelo(area: Rect) -> Superficie:
    return Superficie(ID_SUELO, area.x, area.derecha, area.abajo)


def _quitar(tramos: list[tuple[int, int]], x1: int, x2: int) -> list[tuple[int, int]]:
    """Lo que queda de los tramos al quitarles lo que hay entre x1 y x2."""
    restos = []
    for a, b in tramos:
        restos += [(a, min(b, x1)), (max(a, x2), b)]
    return [(a, b) for a, b in restos if a < b]


def calcular_superficies(ventanas: list[Ventana], area: Rect, lado: int) -> list[Superficie]:
    """El suelo y los tramos visibles donde cabe el perrito.

    Las ventanas van de delante a atrás: a cada una la tapan las anteriores.
    """
    superficies = [suelo(area)]
    for i, ventana in enumerate(ventanas):
        rect = ventana.rect
        if not area.y + lado <= rect.y < area.abajo:
            continue  # sin sitio encima, o por debajo del suelo
        tramos = [(max(rect.x, area.x), min(rect.derecha, area.derecha))]
        for delante in (v.rect for v in ventanas[:i]):
            if delante.y <= rect.y < delante.abajo:
                tramos = _quitar(tramos, delante.x, delante.derecha)
        superficies += [
            Superficie(ventana.id, x1, x2, rect.y) for x1, x2 in tramos if x2 - x1 >= lado
        ]
    return superficies
