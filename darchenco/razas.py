"""Catálogo de perros: nombre, colores y carácter de cada raza."""

import random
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
    sueno: float  # lo dormilón que es: con un valor más alto se duerme antes


# Los comentarios guardan el sitio de las razas que faltan.
RAZAS: dict[str, Raza] = {
    raza.id: raza
    for raza in (
        Raza("shiba", "Shiba",
             {"naranja": "Naranja", "negro_y_fuego": "Negro y fuego", "crema": "Crema"},
             paseo=1.0, velocidad=1.0, sueno=1.0),
        Raza("chihuahua", "Chihuahua",
             {"canela": "Canela", "negro_y_fuego": "Negro y fuego", "crema": "Crema"},
             paseo=1.3, velocidad=1.2, sueno=0.9),
        Raza("salchicha", "Salchicha",
             {"rojizo": "Rojizo", "negro_y_fuego": "Negro y fuego", "chocolate": "Chocolate"},
             paseo=0.9, velocidad=0.8, sueno=1.2),
        Raza("pug", "Pug", {"arena": "Arena", "negro": "Negro"},
             paseo=0.6, velocidad=0.7, sueno=2.0),
        Raza("corgi", "Corgi", {"rojizo_y_blanco": "Rojizo y blanco", "tricolor": "Tricolor"},
             paseo=1.3, velocidad=1.1, sueno=1.0),
        Raza("golden", "Golden retriever",
             {"dorado": "Dorado", "crema": "Crema", "dorado_oscuro": "Dorado oscuro"},
             paseo=1.1, velocidad=1.0, sueno=1.0),
        Raza("husky", "Husky siberiano", {"gris": "Gris", "negro": "Negro", "rojizo": "Rojizo"},
             paseo=1.8, velocidad=1.4, sueno=0.6),
        Raza("labrador", "Labrador",
             {"dorado": "Dorado", "chocolate": "Chocolate", "negro": "Negro"},
             paseo=1.2, velocidad=1.0, sueno=1.1),
        Raza("pastor_aleman", "Pastor alemán",
             {"negro_y_fuego": "Negro y fuego", "negro": "Negro", "sable": "Sable"},
             paseo=1.2, velocidad=1.2, sueno=0.7),
        Raza("rottweiler", "Rottweiler",
             {"negro_y_caoba": "Negro y caoba", "negro_y_fuego_claro": "Negro y fuego claro"},
             paseo=0.8, velocidad=0.9, sueno=1.1),
        Raza("dalmata", "Dálmata",
             {"manchas_negras": "Manchas negras", "manchas_marrones": "Manchas marrones"},
             paseo=1.6, velocidad=1.3, sueno=0.7),
        Raza("ganadero", "Pastor ganadero australiano",
             {"azul_moteado": "Azul moteado", "rojo_moteado": "Rojo moteado"},
             paseo=1.7, velocidad=1.4, sueno=0.6),
    )
}


def _orden_de_tanda(tanda: int, ids: list[str]) -> list[str]:
    """Las razas barajadas. El mismo número de tanda da siempre el mismo orden."""
    orden = list(ids)
    random.Random(tanda).shuffle(orden)
    return orden


def raza_del_dia(dia: date) -> tuple[str, str]:
    """Raza y color que tocan ese día.

    Los días se reparten en tandas de tantos días como razas hay. En cada tanda
    salen todas, barajadas, y cada raza cambia de color de una tanda a otra.
    Depende solo de la fecha y del catálogo, así que no hace falta guardar nada.
    """
    ids = list(RAZAS)
    tanda, turno = divmod(dia.toordinal(), len(ids))
    # Con una o dos razas no hay nada que barajar: se alternan.
    if len(ids) > 2:
        orden = _orden_de_tanda(tanda, ids)
        # Que la tanda no empiece con la raza con la que acabó la anterior. Se
        # cambian las dos primeras, así la última queda como salió al barajar.
        if orden[0] == _orden_de_tanda(tanda - 1, ids)[-1]:
            orden[0], orden[1] = orden[1], orden[0]
        ids = orden
    raza = RAZAS[ids[turno]]
    colores = list(raza.colores)
    return raza.id, colores[tanda % len(colores)]
