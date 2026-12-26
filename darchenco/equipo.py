"""Avisar cuando la memoria o el disco se están llenando."""
import ctypes
import os
import shutil

MEMORIA_LLENA, MEMORIA_BIEN = 92, 85  # por ciento
DISCO_LLENO, DISCO_BIEN = 10, 12      # gigas libres


def medir() -> tuple[int, int]:
    """Memoria usada (por ciento) y gigas libres en el disco del sistema."""
    class Memoria(ctypes.Structure):
        _fields_ = [("largo", ctypes.c_ulong), ("carga", ctypes.c_ulong)] + [
            (n, ctypes.c_ulonglong) for n in "abcdefg"]

    memoria = Memoria(largo=ctypes.sizeof(Memoria))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memoria))
    disco = shutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\")
    return memoria.carga, disco.free // 1024 ** 3


class Vigia:
    """Avisa una vez, y no repite hasta que se haya arreglado."""

    def __init__(self):
        self._memoria = self._disco = False

    def revisar(self, memoria: int, libres: int) -> list[str]:
        avisos = []
        if memoria >= MEMORIA_LLENA and not self._memoria:
            self._memoria = True
            avisos.append(f"La memoria va al {memoria} por ciento. Conviene cerrar algo.")
        elif memoria <= MEMORIA_BIEN:
            self._memoria = False
        if libres < DISCO_LLENO and not self._disco:
            self._disco = True
            avisos.append(f"Quedan solo {libres} gigas libres en el disco del sistema.")
        elif libres >= DISCO_BIEN:
            self._disco = False
        return avisos
