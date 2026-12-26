"""Abrirse al encender Windows: una entrada del usuario actual, sin administrador."""
import sys
import winreg
from pathlib import Path

CLAVE = r"Software\Microsoft\Windows\CurrentVersion\Run"
NOMBRE = "Darchenco"


def orden() -> str:
    # pythonw no abre consola; arrancar.pyw permite encontrar el paquete desde cualquier sitio.
    python = Path(sys.executable).with_name("pythonw.exe")
    guion = Path(__file__).resolve().parents[1] / "arrancar.pyw"
    return f'"{python}" "{guion}"'


def activado(registro=winreg) -> bool:
    try:
        with registro.OpenKey(registro.HKEY_CURRENT_USER, CLAVE) as clave:
            registro.QueryValueEx(clave, NOMBRE)
        return True
    except OSError:
        return False


def poner(puesto: bool, registro=winreg) -> None:
    with registro.CreateKey(registro.HKEY_CURRENT_USER, CLAVE) as clave:
        if puesto:
            registro.SetValueEx(clave, NOMBRE, 0, registro.REG_SZ, orden())
        else:
            try:
                registro.DeleteValue(clave, NOMBRE)
            except FileNotFoundError:
                pass
