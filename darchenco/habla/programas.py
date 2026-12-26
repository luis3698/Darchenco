"""Los programas instalados y las ventanas abiertas de Windows."""
import ctypes
import json
import os
import subprocess
from ctypes import wintypes
from pathlib import Path

_WM_CLOSE = 0x0010
_ENSENAR = {"minimizar": 6, "maximizar": 3, "restaurar": 9}  # ShowWindow
_HERRAMIENTA = 0x00000080  # WS_EX_TOOLWINDOW: paneles que no salen en la barra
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
        if not user32.IsWindowVisible(hwnd) or user32.GetWindowLongW(hwnd, -20) & _HERRAMIENTA:
            return True
        oculta = wintypes.DWORD()  # las apps suspendidas dicen estar a la vista
        ctypes.windll.dwmapi.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(oculta),
                                                   ctypes.sizeof(oculta))
        if oculta.value:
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


class _Monitor(ctypes.Structure):
    _fields_ = [("largo", wintypes.DWORD), ("entero", wintypes.RECT),
                ("trabajo", wintypes.RECT), ("banderas", wintypes.DWORD)]


def colocar(hwnd: int, como: str) -> None:
    """Minimiza, maximiza, restaura, trae al frente o pone en media pantalla."""
    user32 = ctypes.windll.user32
    hwnd = wintypes.HWND(hwnd)
    if como in _ENSENAR:
        user32.ShowWindow(hwnd, _ENSENAR[como])
        return
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, _ENSENAR["restaurar"])
    if como != "frente":
        user32.ShowWindow(hwnd, _ENSENAR["restaurar"])  # maximizada no se deja mover
        user32.MonitorFromWindow.restype = wintypes.HANDLE
        monitor = _Monitor(largo=ctypes.sizeof(_Monitor))
        user32.GetMonitorInfoW(wintypes.HANDLE(user32.MonitorFromWindow(hwnd, 2)),
                               ctypes.byref(monitor))
        hueco = monitor.trabajo
        ancho = (hueco.right - hueco.left) // 2
        x = hueco.left + (ancho if como == "derecha" else 0)
        user32.SetWindowPos(hwnd, None, x, hueco.top, ancho, hueco.bottom - hueco.top, 0x0004)
    # Windows solo deja pasar al frente a quien acaba de "usar el teclado": un Alt suelto basta.
    for suelta in (0, 2):
        user32.keybd_event(0x12, 0, suelta, 0)
    user32.SetForegroundWindow(hwnd)
