"""Catálogo de perros: nombre, colores y carácter de cada raza."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Raza:
    id: str
    nombre: str
    colores: dict[str, str]  # id y nombre visible; el primero es el de fábrica
    # El carácter multiplica los ajustes elegidos.
    paseo: float  # cuánto pasea
    velocidad: float  # lo rápido que anda
    sueno: float  # cuánto tarda en dormirse


RAZAS: dict[str, Raza] = {
    raza.id: raza
    for raza in (
        Raza("shiba", "Shiba", {"naranja": "Naranja"}, paseo=1.0, velocidad=1.0, sueno=1.0),
    )
}


def raza_del_dia(dia: date) -> tuple[str, str]:
    """Raza y color que tocan ese día.

    Las razas se turnan en el orden del catálogo y cada una cambia de color en
    cada vuelta. Depende solo de la fecha, así que no hace falta guardar nada.
    """
    razas = list(RAZAS.values())
    vuelta, turno = divmod(dia.toordinal(), len(razas))
    raza = razas[turno]
    colores = list(raza.colores)
    return raza.id, colores[vuelta % len(colores)]
