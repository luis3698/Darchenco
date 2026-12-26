"""Las cosas del perrito: dónde están y cómo se mueven.

Igual que la mascota, no sabe nada de Qt ni de Windows. x es el centro e y la
base, en píxeles de pantalla.
"""

from dataclasses import dataclass, field

from darchenco.mascota import GRAVEDAD, centrar
from darchenco.superficies import Rect

# Ancho y alto de cada dibujo, sin ampliar. El de la tierra, de cada fotograma.
MEDIDAS = {
    "pelota": (12, 12),
    "hueso": (16, 10),
    "cuenco_comida": (20, 12),
    "cuenco_agua": (20, 12),
    "monton": (18, 8),
    "tierra": (28, 20),
    "cama": (56, 20),
}

VELOCIDAD_MAXIMA = 3000
REBOTE = 0.6
ROCE = 900  # lo que frena al rodar, en px/s cada segundo
AGARRE = 0.8  # parte de la velocidad que conserva hacia los lados en cada bote
BOTE_MINIMO = 60  # px/s; por debajo ya no se levanta del suelo
# La física va siempre a este paso, sea cual sea el ritmo con el que se dibuja.
PASO = 1 / 120


@dataclass(eq=False)  # dos iguales en el mismo sitio siguen siendo dos
class Objeto:
    nombre: str  # el de su dibujo
    x: float
    y: float
    en_boca: bool = False
    tamano: int = 1  # veces el dibujo, como en los ajustes

    @property
    def medidas(self) -> tuple[int, int]:
        ancho, alto = MEDIDAS[self.nombre]
        return ancho * self.tamano, alto * self.tamano

    def entrar(self, area: Rect) -> None:
        """Lo mete entero en la pantalla si asomaba fuera."""
        ancho, alto = self.medidas
        self.x = centrar(self.x, area.x, area.derecha, ancho)
        self.y = min(max(self.y, area.y + alto), area.abajo)


@dataclass(eq=False)
class Pelota(Objeto):
    agarrada: bool = False  # en la mano: no se mueve sola y se puede poner donde sea
    # Por dónde ha pasado en el último avanzar(), paso a paso.
    recorrido: list[tuple[float, float]] = field(default_factory=list, repr=False)
    _vx: float = 0.0
    _vy: float = 0.0
    _en_el_aire: bool = False
    _pendiente: float = 0.0  # tiempo que aún no llega a un paso

    @property
    def quieta(self) -> bool:
        return not (self.agarrada or self._en_el_aire or self._vx or self._vy)

    def agarrar(self) -> None:
        """La para ya: si la suelta antes del siguiente fotograma, solo cae."""
        self.parar()
        self.agarrada = True

    def lanzar(self, vx: float, vy: float) -> None:
        self._vx, self._vy = (
            min(max(v, -VELOCIDAD_MAXIMA), VELOCIDAD_MAXIMA) for v in (vx, vy)
        )
        self._en_el_aire = True
        self.en_boca = self.agarrada = False

    def parar(self) -> None:
        self._vx = self._vy = 0.0
        self._en_el_aire = False

    def avanzar(self, dt: float, area: Rect) -> None:
        if self.agarrada:  # solo la mueve la mano, también fuera de la zona
            self.parar()
            self.recorrido = [(self.x, self.y)]
            return
        # Antes de moverla: si la pantalla ha encogido, no es que choque con el borde.
        self.entrar(area)
        self.recorrido = [(self.x, self.y)]
        self._pendiente += dt
        while self._pendiente >= PASO:
            self._pendiente -= PASO
            self._dar_paso(area)
            self.recorrido.append((self.x, self.y))

    def _dar_paso(self, area: Rect) -> None:
        if self.y < area.abajo:
            self._en_el_aire = True  # la han lanzado o el suelo ha bajado
        if self._en_el_aire:
            self._vy += GRAVEDAD * PASO
        else:
            frenada = min(abs(self._vx), ROCE * PASO)
            self._vx -= frenada if self._vx > 0 else -frenada
        x = self.x + self._vx * PASO
        y = self.y + self._vy * PASO
        self.x, self.y = x, y
        self.entrar(area)
        if self.x != x:
            self._vx *= -REBOTE
        if self.y > y:  # el techo
            self._vy *= -REBOTE
        elif self._en_el_aire and self.y == area.abajo and self._vy >= 0:
            self._vx *= AGARRE
            self._vy *= -REBOTE
            if -self._vy < BOTE_MINIMO:
                self._vy = 0.0
                self._en_el_aire = False
