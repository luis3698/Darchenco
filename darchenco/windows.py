"""Lo que Darchenco le pregunta a Windows: qué ventanas hay y si algo llena la pantalla.

Es la única pieza que habla con Windows. De los títulos solo se mira si están
vacíos (se pide su longitud, nunca su texto).
"""

import ctypes
from ctypes import wintypes

from darchenco.superficies import Rect, Ventana

_CLASES_DEL_ESCRITORIO = {"Progman", "WorkerW"}
_CLASES_SIN_INTERES = _CLASES_DEL_ESCRITORIO | {"Shell_TrayWnd"}  # y la barra de tareas
_ANCHO_MINIMO, _ALTO_MINIMO = 200, 100

_DWMWA_EXTENDED_FRAME_BOUNDS = 9  # bordes que se ven, sin el margen invisible
_DWMWA_CLOAKED = 14  # oculta por DWM: otro escritorio virtual, app suspendida...
_MONITOR_DEFAULTTONEAREST = 2
_MDT_EFFECTIVE_DPI = 0
_PPP_AL_100 = 96


class _MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


_AL_VISITAR = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

_user32 = ctypes.WinDLL("user32")
_dwmapi = ctypes.WinDLL("dwmapi")
_shcore = ctypes.WinDLL("shcore")


def _declarar(funcion, resultado, *argumentos) -> None:
    funcion.restype = resultado
    funcion.argtypes = argumentos


_declarar(_user32.EnumWindows, wintypes.BOOL, _AL_VISITAR, wintypes.LPARAM)
_declarar(_user32.IsWindowVisible, wintypes.BOOL, wintypes.HWND)
_declarar(_user32.IsIconic, wintypes.BOOL, wintypes.HWND)
_declarar(_user32.GetWindowTextLengthW, ctypes.c_int, wintypes.HWND)
_declarar(_user32.GetClassNameW, ctypes.c_int, wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
_declarar(_user32.GetForegroundWindow, wintypes.HWND)
_declarar(_user32.MonitorFromWindow, wintypes.HMONITOR, wintypes.HWND, wintypes.DWORD)
_declarar(_user32.GetMonitorInfoW, wintypes.BOOL, wintypes.HMONITOR, ctypes.POINTER(_MONITORINFO))
_declarar(_dwmapi.DwmGetWindowAttribute, wintypes.LONG,
          wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD)
_declarar(_shcore.GetDpiForMonitor, wintypes.LONG, wintypes.HMONITOR, ctypes.c_int,
          ctypes.POINTER(wintypes.UINT), ctypes.POINTER(wintypes.UINT))


def es_util(visible: bool, minimizada: bool, oculta_dwm: bool, titulo: int, clase: str,
            rect: Rect) -> bool:
    """Si es una ventana que se ve y en la que merece la pena fijarse.

    Del título basta con saber si hay: llega su longitud.
    """
    return bool(
        visible and not minimizada and not oculta_dwm and titulo
        and clase not in _CLASES_SIN_INTERES
        and rect.ancho >= _ANCHO_MINIMO and rect.alto >= _ALTO_MINIMO
    )


def cubre(rect: Rect, monitor: Rect, clase: str) -> bool:
    """Si la ventana tapa el monitor entero, barra de tareas incluida."""
    return (
        clase not in _CLASES_DEL_ESCRITORIO
        and rect.x <= monitor.x and rect.y <= monitor.y
        and rect.derecha >= monitor.derecha and rect.abajo >= monitor.abajo
    )


def a_logico(rect: Rect, monitor: Rect, escala: float) -> Rect:
    """De píxeles de la pantalla a píxeles de Qt.

    Qt deja la esquina de cada monitor donde está y divide por su escala las
    distancias desde ella. Se convierten los bordes, no el ancho y el alto, para
    que dos ventanas pegadas sigan pegadas tras redondear.
    """
    x1 = monitor.x + round((rect.x - monitor.x) / escala)
    y1 = monitor.y + round((rect.y - monitor.y) / escala)
    x2 = monitor.x + round((rect.derecha - monitor.x) / escala)
    y2 = monitor.y + round((rect.abajo - monitor.y) / escala)
    return Rect(x1, y1, x2 - x1, y2 - y1)


def _a_rect(r: wintypes.RECT) -> Rect:
    return Rect(r.left, r.top, r.right - r.left, r.bottom - r.top)


# Las lecturas devuelven None si Windows no contesta: la ventana puede cerrarse
# en cualquier momento, y entonces simplemente no se cuenta con ella.

def _atributo_dwm(hwnd: int, atributo: int, valor) -> bool:
    return _dwmapi.DwmGetWindowAttribute(
        hwnd, atributo, ctypes.byref(valor), ctypes.sizeof(valor)) == 0


def _bordes(hwnd: int) -> Rect | None:
    r = wintypes.RECT()
    return _a_rect(r) if _atributo_dwm(hwnd, _DWMWA_EXTENDED_FRAME_BOUNDS, r) else None


def _clase(hwnd: int) -> str | None:
    texto = ctypes.create_unicode_buffer(257)  # un nombre de clase no pasa de 256
    return texto.value if _user32.GetClassNameW(hwnd, texto, len(texto)) else None


def _monitor(hwnd: int) -> tuple[Rect, float] | None:
    """El monitor de la ventana, en píxeles de la pantalla, y su escala."""
    monitor = _user32.MonitorFromWindow(hwnd, _MONITOR_DEFAULTTONEAREST)
    info = _MONITORINFO(cbSize=ctypes.sizeof(_MONITORINFO))
    ppp_x, ppp_y = wintypes.UINT(), wintypes.UINT()
    if not _user32.GetMonitorInfoW(monitor, ctypes.byref(info)) or _shcore.GetDpiForMonitor(
            monitor, _MDT_EFFECTIVE_DPI, ctypes.byref(ppp_x), ctypes.byref(ppp_y)) != 0:
        return None
    return _a_rect(info.rcMonitor), ppp_x.value / _PPP_AL_100


def _leer_ventana(hwnd: int) -> Ventana | None:
    """La ventana en píxeles de Qt, o None si no sirve o no se puede leer."""
    if not _user32.IsWindowVisible(hwnd):
        return None  # la mayoría: no hace falta preguntar más
    oculta = wintypes.DWORD()
    clase, bordes, monitor = _clase(hwnd), _bordes(hwnd), _monitor(hwnd)
    if (clase is None or bordes is None or monitor is None
            or not _atributo_dwm(hwnd, _DWMWA_CLOAKED, oculta)):
        return None
    rect = a_logico(bordes, *monitor)
    util = es_util(True, bool(_user32.IsIconic(hwnd)), bool(oculta.value),
                   _user32.GetWindowTextLengthW(hwnd), clase, rect)
    return Ventana(hwnd, rect) if util else None


def listar_ventanas(excluir: set[int]) -> list[Ventana]:
    """Las ventanas que se ven, de delante a atrás, en píxeles de Qt."""
    ventanas = []

    def visitar(hwnd, _):
        # Una excepción aquí cortaría el recorrido: se omite solo esa ventana.
        try:
            if hwnd not in excluir and (ventana := _leer_ventana(hwnd)):
                ventanas.append(ventana)
        except Exception:
            pass
        return True

    al_visitar = _AL_VISITAR(visitar)  # referenciada mientras Windows la llama
    _user32.EnumWindows(al_visitar, 0)
    return ventanas


def hay_pantalla_completa(excluir: set[int]) -> bool:
    """Si la ventana activa ocupa todo su monitor (un juego, un vídeo...)."""
    hwnd = _user32.GetForegroundWindow()
    if not hwnd or hwnd in excluir or not _user32.IsWindowVisible(hwnd):
        return False
    clase, bordes, monitor = _clase(hwnd), _bordes(hwnd), _monitor(hwnd)
    if clase is None or bordes is None or monitor is None:
        return False
    return cubre(bordes, monitor[0], clase)
