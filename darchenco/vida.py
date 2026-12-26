"""Humor, horario y peticiones del perrito.

No sabe nada de Qt ni de Windows ni mira el reloj: el tiempo es el que le dan en
avanzar(), así que cambiar la hora del PC no adelanta nada.
"""

import random

from darchenco.juegos import Actividad

HUMOR_INICIAL = 60.0  # no se guarda: cada arranque vuelve aquí
HUMOR_POR_SEGUNDO = 6 / 3600
HUMOR_TRISTE = 30
DT_MAXIMO = 1.0  # tras una suspensión no llegan peticiones juntas ni se hunde el humor
ENTRE_PETICIONES = (60 * 60, 120 * 60)
ESPERA_PETICION = 5 * 60
ENTRE_MIMOS = 30 * 60
DIA = range(7, 22)
FRASES = {
    Actividad.COMER: "Tengo hambre. ¿Me das algo?",
    Actividad.BEBER: "Tengo sed.",
    Actividad.PELOTA: "¿Jugamos a la pelota?",
}


class Vida:
    def __init__(self, azar: random.Random):
        self.humor = HUMOR_INICIAL  # de 0 a 100
        self.peticion: Actividad | None = None
        self._azar = azar
        self._anterior: Actividad | None = None
        self._resta = 0.0  # para pedir algo o, si ya lo ha pedido, para que se le pase
        self._resta_mimos = 0.0
        self._olvidar_peticion()

    def avanzar(self, dt: float, hora: int, despierto: bool, visible: bool) -> str | None:
        """Lo que quiere decir ahora, o None."""
        dt = min(max(dt, 0.0), DT_MAXIMO)
        a_la_vista = despierto and visible
        self._resta_mimos -= dt
        if a_la_vista:
            self.alegrar(-HUMOR_POR_SEGUNDO * dt)
        # Una petición caduca aunque esté escondido, para que no vuelva una vieja.
        if self.peticion or a_la_vista:
            self._resta -= dt
        if self._resta > 0:
            return None
        if self.peticion:
            self._olvidar_peticion()
            return None
        self.peticion = self._azar.choice([a for a in FRASES if a != self._anterior])
        self._anterior = self.peticion
        self._resta = ESPERA_PETICION
        return FRASES[self.peticion]

    def alegrar(self, puntos: float) -> None:
        self.humor = min(max(self.humor + puntos, 0.0), 100.0)

    def atender(self) -> Actividad | None:
        """Resuelve la petición pendiente y la devuelve. Los puntos se suman al acabar."""
        atendida = self.peticion
        if atendida:
            self._olvidar_peticion()
        return atendida

    def horario(self, hora: int, activo: bool) -> tuple[float, float]:
        """energia y sopor para la mascota."""
        if not activo:
            return 1.0, 1.0
        return (1.2, 1.0) if hora in DIA else (0.6, 2.0)

    def quiere_mimos(self) -> bool:
        """Si está triste y toca. Preguntar gasta la vez."""
        if self.humor >= HUMOR_TRISTE or self._resta_mimos > 0:
            return False
        self._resta_mimos = ENTRE_MIMOS
        return True

    def _olvidar_peticion(self) -> None:
        self.peticion = None
        self._resta = self._azar.uniform(*ENTRE_PETICIONES)
