"""Ajustes del perrito: leerlos, validarlos y guardarlos."""

import json
import logging
import os
import shutil
from dataclasses import asdict, dataclass, field
from datetime import date
from itertools import count
from pathlib import Path

from darchenco.razas import RAZAS, raza_del_dia

ARCHIVO = "ajustes.json"
COPIA_DANADA = "ajustes.danado.json"

registro = logging.getLogger(__name__)


@dataclass
class Ajustes:
    tamano: int = 3
    velocidad: int = 60  # píxeles por segundo
    paseo: str = "normal"
    subir_ventanas: bool = True
    minutos_dormir: int = 10
    globo: bool = True
    esconder_pantalla_completa: bool = True
    raza: str = "shiba"
    color: str = "naranja"
    nombres: dict[str, str] = field(default_factory=dict)  # raza y nombre
    caracter: bool = True
    perro_sorpresa: bool = False


def _es_si_o_no(valor) -> bool:
    return isinstance(valor, bool)


def _es_entero(valor, minimo: int, maximo: int) -> bool:
    # type() y no isinstance(): true y false también son int en Python.
    return type(valor) is int and minimo <= valor <= maximo


# Qué admite cada campo. color y nombres se validan aparte.
_ADMITE = {
    "tamano": lambda v: _es_entero(v, 2, 3),
    "velocidad": lambda v: _es_entero(v, 20, 200),
    "paseo": lambda v: v in ("poco", "normal", "mucho"),
    "subir_ventanas": _es_si_o_no,
    "minutos_dormir": lambda v: _es_entero(v, 1, 120),
    "globo": _es_si_o_no,
    "esconder_pantalla_completa": _es_si_o_no,
    "raza": lambda v: isinstance(v, str) and v in RAZAS,
    "caracter": _es_si_o_no,
    "perro_sorpresa": _es_si_o_no,
}


def _nombres_validos(nombres) -> dict[str, str]:
    if not isinstance(nombres, dict):
        return {}
    limpios = {
        raza: nombre.strip()
        for raza, nombre in nombres.items()
        if raza in RAZAS and isinstance(nombre, str)
    }
    return {
        raza: nombre
        for raza, nombre in limpios.items()
        # isprintable() deja fuera saltos de línea y caracteres de control.
        if 1 <= len(nombre) <= 20 and nombre.isprintable()
    }


def _validar(datos: dict) -> Ajustes:
    """Cada valor que no valga se queda de fábrica, sin afectar a los demás."""
    ajustes = Ajustes(**{
        campo: datos[campo]
        for campo, admite in _ADMITE.items()
        if campo in datos and admite(datos[campo])
    })
    colores = list(RAZAS[ajustes.raza].colores)
    color = datos.get("color")
    ajustes.color = color if color in colores else colores[0]
    ajustes.nombres = _nombres_validos(datos.get("nombres"))
    return ajustes


def carpeta_datos() -> Path:
    """La de DARCHENCO_DATOS si está puesta; si no, %APPDATA%\\Darchenco."""
    elegida = os.environ.get("DARCHENCO_DATOS")
    return Path(elegida) if elegida else Path(os.environ["APPDATA"]) / "Darchenco"


def _copiar_danado(ruta: Path) -> None:
    """Aparta una copia sin pisar las de otras veces."""
    copia = ruta.with_name(COPIA_DANADA)
    for numero in count(2):
        if not copia.exists():
            break
        copia = ruta.with_name(f"ajustes.danado-{numero}.json")
    try:
        shutil.copyfile(ruta, copia)
    except OSError:
        # Sin copia, pero el perrito arranca igual.
        registro.warning("No se pudo copiar %s en %s", ruta, copia, exc_info=True)


def cargar() -> Ajustes:
    """Lee los ajustes. Si el archivo está dañado, guarda una copia y usa los de fábrica."""
    ruta = carpeta_datos() / ARCHIVO
    try:
        # utf-8-sig: admite la marca que ponen algunos editores al principio.
        datos = json.loads(ruta.read_text("utf-8-sig"))
    except FileNotFoundError:
        return Ajustes()
    except (OSError, ValueError, RecursionError):  # la última, por anidado sin fin
        datos = None
    if not isinstance(datos, dict):
        _copiar_danado(ruta)
        return Ajustes()
    return _validar(datos)


def guardar(a: Ajustes) -> None:
    carpeta = carpeta_datos()
    carpeta.mkdir(parents=True, exist_ok=True)
    # Se escribe aparte y se sustituye de golpe, para no dejar un archivo a medias.
    temporal = carpeta / (ARCHIVO + ".tmp")
    temporal.write_text(json.dumps(asdict(a), indent=2), "utf-8")
    os.replace(temporal, carpeta / ARCHIVO)


def perro_actual(a: Ajustes, dia: date) -> tuple[str, str]:
    """Raza y color que se ven ese día."""
    return raza_del_dia(dia) if a.perro_sorpresa else (a.raza, a.color)
