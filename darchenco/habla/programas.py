"""Los programas instalados y las ventanas abiertas de Windows."""
import ctypes
import json
import os
import subprocess
from ctypes import wintypes
from pathlib import Path

_WM_CLOSE = 0x0010
_SIN_VENTANA = 0x08000000  # CREATE_NO_WINDOW: que no parpadee una consola
# El escritorio y la barra de tareas no se cierran nunca.
_INTOCABLES = {"progman", "workerw", "shell_traywnd", "shell_secondarytraywnd"}


def instalados() -> dict[str, str]:
    """Nombre e identificador de todo lo que sale en el menú Inicio, Tienda incluida."""
    orden = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; "
             "Get-StartApps | ConvertTo-Json -Compress")
    salida = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", orden],
                            capture_output=True, encoding="utf-8", timeout=30,
                            creationflags=_SIN_VENTANA).stdout
    datos = json.loads(salida or "[]")
    return {d["Name"]: d["AppID"] for d in ([datos] if isinstance(datos, dict) else datos)}


def lanzar(identificador: str) -> None:
    os.startfile(f"shell:AppsFolder\\{identificador}")


def ventanas() -> list[tuple[int, str, str]]:
    """Las ventanas a la vista con título: identificador, título y programa."""
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    halladas: list[tuple[int, str, str]] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def mirar(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        titulo = ctypes.create_unicode_buffer(512)
        clase = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(hwnd, titulo, 512)
        user32.GetClassNameW(hwnd, clase, 256)
        if not titulo.value or clase.value.lower() in _INTOCABLES:
            return True
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == os.getpid():
            return True
        programa = ""
        proceso = kernel32.OpenProcess(0x1000, False, pid.value)
        if proceso:
            ruta = ctypes.create_unicode_buffer(1024)
            largo = wintypes.DWORD(1024)
            if kernel32.QueryFullProcessImageNameW(proceso, 0, ruta, ctypes.byref(largo)):
                programa = Path(ruta.value).stem
            kernel32.CloseHandle(proceso)
        halladas.append((hwnd, titulo.value, programa))
        return True

    user32.EnumWindows(mirar, 0)
    return halladas


def cerrar(hwnd: int) -> None:
    """Como pulsar la X: el programa puede preguntar si se guarda. Nunca se mata."""
    ctypes.windll.user32.PostMessageW(hwnd, _WM_CLOSE, 0, 0)
