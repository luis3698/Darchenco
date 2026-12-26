"""Órdenes que se reconocen por reglas, sin IA: rápidas y exactas.

`atender` devuelve lo que hay que contestar, o None si la frase no es una orden.
Las reglas exigen la frase entera: una charla que mencione "volumen" no toca nada.
Todo lo que sale del programa pasa por `Sistema`, que las pruebas sustituyen.
"""
import ctypes
import os
import re
import shutil
import unicodedata
import webbrowser
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus

from rapidfuzz import fuzz, process

DIAS = "lunes martes miércoles jueves viernes sábado domingo".split()
MESES = ("enero febrero marzo abril mayo junio julio agosto septiembre octubre "
         "noviembre diciembre").split()
TECLAS = {"subir": 0xAF, "bajar": 0xAE, "silenciar": 0xAD,
          "pausa": 0xB3, "siguiente": 0xB0, "anterior": 0xB1}
PASOS_VOLUMEN = 5  # cada pulsación sube o baja 2 puntos
# Lo que se dice: lo que se abre. Lo demás se busca en el menú Inicio.
CONOCIDOS = {
    "youtube": "https://www.youtube.com", "google": "https://www.google.com",
    "gmail": "https://mail.google.com", "whatsapp web": "https://web.whatsapp.com",
    "calculadora": "calc.exe", "bloc de notas": "notepad.exe",
    "explorador": "explorer.exe", "explorador de archivos": "explorer.exe",
    "configuracion": "ms-settings:", "administrador de tareas": "taskmgr.exe",
}
APODOS = {"navegador": ("google chrome", "microsoft edge", "firefox"),
          "chrome": ("google chrome",), "word": ("word",), "excel": ("excel",)}
AYUDA = ("Puedo decirte la hora o el día, abrir programas, subir o bajar el volumen, "
         "pausar la música, buscar en internet, decirte cómo va el equipo o bloquearlo. "
         "Y si no es una orden, charlamos.")


class Sistema:
    """Lo único que toca Windows."""

    def tecla(self, codigo: int) -> None:
        for suelta in (0, 2):
            ctypes.windll.user32.keybd_event(codigo, 0, suelta, 0)

    def abrir(self, que: str) -> None:
        if que.startswith("http"):
            webbrowser.open(que)
        else:
            os.startfile(que)

    def programas(self) -> dict[str, str]:
        """Los accesos directos del menú Inicio: nombre llano y ruta."""
        encontrados = {}
        for base in ("APPDATA", "PROGRAMDATA"):
            if raiz := os.environ.get(base):
                carpeta = Path(raiz, "Microsoft", "Windows", "Start Menu", "Programs")
                for acceso in carpeta.rglob("*.lnk"):
                    encontrados[llano(acceso.stem)] = str(acceso)
        return encontrados

    def bloquear(self) -> None:
        ctypes.windll.user32.LockWorkStation()

    def estado(self) -> str:
        class Memoria(ctypes.Structure):
            _fields_ = [("largo", ctypes.c_ulong), ("carga", ctypes.c_ulong)] + [
                (n, ctypes.c_ulonglong) for n in
                ("total", "libre", "a", "b", "c", "d", "e")]

        memoria = Memoria(largo=ctypes.sizeof(Memoria))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memoria))
        disco = shutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\")
        return (f"La memoria va al {memoria.carga} por ciento y en el disco del sistema "
                f"quedan {disco.free // 1024 ** 3} gigas libres.")


def llano(texto: str) -> str:
    """Minúsculas, sin acentos, signos ni espacios de más."""
    plano = unicodedata.normalize("NFKD", texto.lower())
    plano = "".join(c for c in plano if not unicodedata.combining(c))
    return " ".join(re.findall(r"\w+", plano))


def hora(ahora: datetime) -> str:
    h = ahora.hour % 12 or 12
    minutos = {0: "en punto", 15: "y cuarto", 30: "y media"}.get(ahora.minute, f"y {ahora.minute}")
    parte = "de la mañana" if ahora.hour < 12 else "de la tarde" if ahora.hour < 20 else "de la noche"
    return f"{'Es la' if h == 1 else 'Son las'} {h} {minutos} {parte}."


def fecha(ahora: datetime) -> str:
    return (f"Hoy es {DIAS[ahora.weekday()]} {ahora.day} de {MESES[ahora.month - 1]} "
            f"de {ahora.year}.")


def _abrir(nombre: str, sistema) -> str:
    if destino := CONOCIDOS.get(nombre):
        sistema.abrir(destino)
        return f"Abriendo {nombre}."
    programas = sistema.programas()
    for buscado in APODOS.get(nombre, (nombre,)):
        hallado = buscado if buscado in programas else None
        if not hallado:
            # La desinstalación de un programa suele llevar su mismo nombre.
            candidatos = [p for p in programas if "desinstalar" not in p and "uninstall" not in p]
            mejor = process.extractOne(buscado, candidatos, scorer=fuzz.WRatio, score_cutoff=88)
            hallado = mejor and mejor[0]
        if hallado:
            sistema.abrir(programas[hallado])
            return f"Abriendo {hallado}."
    return f"No encuentro ningún programa que se llame {nombre}."


_PEDIR = r"(?:(?:oye|por favor|puedes|podrias|me puedes|quiero que) )*"


def atender(texto: str, sistema, ahora: datetime | None = None) -> str | None:
    ahora = ahora or datetime.now()
    frase = re.sub(rf"^{_PEDIR}|(?: (?:por favor|ahora|gracias))+$", "", llano(texto)).strip()
    # Whisper a veces antepone el saludo de su pista de oído.
    frase = re.sub(r"^(?:hola )?como estas (?=.)", "", frase)

    def es(patron: str):
        return re.fullmatch(patron, frase)

    if es(r"(?:que hora es|que hora tienes|(?:dime|dame) la hora|la hora)"):
        return hora(ahora)
    if es(r"(?:que dia es(?: hoy)?|que fecha es(?: hoy)?|a que (?:dia )?estamos(?: hoy)?|"
          r"(?:dime|dame) la fecha)"):
        return fecha(ahora)
    if m := es(r"(sube|subir|subele|su|suve|baja|bajar|bajale)(?: (?:el|al))?(?: volumen| sonido)(?: un poco| mas)?"):
        sube = m[1].startswith("su")
        for _ in range(PASOS_VOLUMEN):
            sistema.tecla(TECLAS["subir" if sube else "bajar"])
        return "Subo el volumen." if sube else "Bajo el volumen."
    if es(r"(?:silencia(?:r)?|quita(?:r)? el silencio|activa el sonido)(?: (?:el )?(?:sonido|volumen|pc|equipo))?"):
        sistema.tecla(TECLAS["silenciar"])
        return "Hecho."
    if es(r"(?:(?:pausa|pausar|pon en pausa|continua|reanuda|quita la pausa)(?: (?:la )?(?:musica|cancion|video))?|"
          r"(?:deten|para) la (?:musica|cancion))"):
        sistema.tecla(TECLAS["pausa"])
        return "Hecho."
    if es(r"(?:(?:pon |pasa a )?(?:la )?siguiente(?: cancion)?|cambia (?:de|la) cancion|pasa (?:de|la) cancion)"):
        sistema.tecla(TECLAS["siguiente"])
        return "Siguiente."
    if es(r"(?:(?:pon |vuelve a )?(?:la )?(?:cancion )?anterior|(?:pon )?la cancion anterior)"):
        sistema.tecla(TECLAS["anterior"])
        return "La anterior."
    if m := es(r"(?:busca|buscar|buscame|investiga) (?:en (?:internet|google) )?(.+)"):
        sistema.abrir("https://www.google.com/search?q=" + quote_plus(m[1]))
        return f"Te busco {m[1]}."
    if m := es(r"(?:abre|abrir|abreme|inicia|ejecuta) (?:(?:el|la|los|las) )?(.+)"):
        return _abrir(m[1], sistema)
    if es(r"(?:bloquea|bloquear) (?:el |la )?(?:pc|equipo|computadora|computador|ordenador|pantalla)"):
        sistema.bloquear()
        return "Bloqueando."
    if es(r"(?:como (?:esta|va) (?:el |mi )?(?:pc|equipo|computador|computadora|ordenador)|"
          r"(?:cuanta|como va la) (?:memoria|ram)(?: estoy usando| hay| queda)?|"
          r"cuanto (?:espacio|disco)(?: me)?(?: queda| hay| tengo)?(?: libre)?)"):
        return sistema.estado()
    if es(r"(?:que puedes hacer|que sabes hacer|ayuda)"):
        return AYUDA
    return None
