"""Dónde están los modelos de voz (casi 900 MB, fuera de Git)."""
import os
from pathlib import Path


def _buscar() -> Path:
    if propia := os.environ.get("DARCHENCO_MODELOS"):
        return Path(propia)
    # Sube carpeta a carpeta: también vale desde una copia de trabajo de Git.
    for carpeta in Path(__file__).resolve().parents:
        if (carpeta / "prueba-voz" / "modelos").is_dir():
            return carpeta / "prueba-voz" / "modelos"
    return Path(__file__).resolve().parents[2] / "modelos"


MODELOS = _buscar()
VOZ = MODELOS / "voces" / "es_AR-daniela-high.onnx"
