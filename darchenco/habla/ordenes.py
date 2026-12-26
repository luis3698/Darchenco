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

from rapidfuzz import fuzz

from darchenco.habla import avisos, clima, programas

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
          "chrome": ("google chrome",), "edge": ("microsoft edge",)}
# Nombre del ejecutable cuando no se parece a como se le llama.
PROCESOS = {"navegador": ("chrome", "msedge", "firefox"), "google chrome": ("chrome",),
            "edge": ("msedge",), "microsoft edge": ("msedge",), "word": ("winword",),
            "powerpoint": ("powerpnt",), "bloc de notas": ("notepad",),
            "explorador": ("explorer",), "explorador de archivos": ("explorer",),
            "visual studio code": ("code",), "administrador de tareas": ("taskmgr",)}
AYUDA = ("Puedo ponerte temporizadores, alarmas y recordatorios, decirte la hora, el día o el clima, abrir y cerrar programas, subir o bajar el volumen, "
         "pausar la música, minimizar, maximizar y cambiar de ventana, buscar en internet, decirte cómo va el equipo o bloquearlo. "
         "Y si no es una orden, charlamos.")


class Sistema:
    """Lo único que toca Windows y la red fuera de la IA."""

    def __init__(self, ciudad=lambda: "", poner_ciudad=lambda c: None, agenda=None):
        self.agenda = agenda or avisos.Agenda()
        self.ciudad = ciudad
        self.poner_ciudad = poner_ciudad
        self._instalados: dict[str, str] = {}
        self.minimizadas: list[int] = []  # las que se minimizaron de golpe

    def tecla(self, codigo: int) -> None:
        for suelta in (0, 2):
            ctypes.windll.user32.keybd_event(codigo, 0, suelta, 0)

    def abrir(self, que: str) -> None:
        if que.startswith("http"):
            webbrowser.open(que)
        else:
            os.startfile(que)

    def programas(self, de_nuevo: bool = False) -> dict[str, str]:
        """Nombre llano e identificador de cada programa instalado."""
        if de_nuevo or not self._instalados:
            self._instalados = {llano(n): i for n, i in programas.instalados().items()}
        return self._instalados

    def lanzar(self, identificador: str) -> None:
        programas.lanzar(identificador)

    def ventanas(self):
        return programas.ventanas()

    def cerrar(self, hwnd: int) -> None:
        programas.cerrar(hwnd)

    def colocar(self, hwnd: int, como: str) -> None:
        programas.colocar(hwnd, como)

    def ventana_activa(self) -> int:
        return ctypes.windll.user32.GetForegroundWindow()

    def clima(self, ciudad: str, manana: bool) -> str:
        return clima.consultar(ciudad, manana)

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


class Sondeo(Sistema):
    """Para saber si una frase se entiende como orden, sin hacer nada."""

    def __init__(self, real: Sistema):
        super().__init__(real.ciudad)
        self.programas = real.programas
        self.ventanas = real.ventanas

    def tecla(self, codigo): pass
    def abrir(self, que): pass
    def lanzar(self, identificador): pass
    def cerrar(self, hwnd): pass
    def colocar(self, hwnd, como): pass
    def bloquear(self): pass
    def estado(self): return "sí"
    def clima(self, ciudad, manana): return "sí"


def se_entiende(texto: str, sistema: Sistema) -> bool:
    """Si es una orden que se puede cumplir tal como se ha oído."""
    respuesta = atender(texto, Sondeo(sistema))
    return bool(respuesta) and not respuesta.startswith(("No encuentro", "No veo", "¿Cuándo"))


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


def buscar(nombre: str, candidatos) -> str | None:
    """El programa que mejor responde a ese nombre, aunque se haya oído regular."""
    candidatos = [c for c in candidatos if "desinstalar" not in c and "uninstall" not in c]
    for buscado in (nombre, *APODOS.get(nombre, ())):
        if buscado in candidatos:
            return buscado
    enteros = [c for c in candidatos if re.search(rf"\b{re.escape(nombre)}\b", c)]
    if enteros:
        return min(enteros, key=len)
    if len(nombre) < 4:
        return None
    junto = nombre.replace(" ", "")
    parecido, mejor = max(((fuzz.ratio(junto, c.replace(" ", "")), c) for c in candidatos),
                          default=(0, None))
    return mejor if parecido >= 72 else None


def _abrir(nombre: str, sistema) -> str:
    if destino := CONOCIDOS.get(nombre):
        sistema.abrir(destino)
        return f"Abriendo {nombre}."
    instalados = sistema.programas()
    hallado = buscar(nombre, instalados)
    if not hallado:  # puede que se acabe de instalar
        instalados = sistema.programas(de_nuevo=True)
        hallado = buscar(nombre, instalados)
    if not hallado:
        return f"No encuentro ningún programa que se llame {nombre}."
    sistema.lanzar(instalados[hallado])
    return f"Abriendo {hallado}."


def _halladas(nombre: str, sistema) -> list[int]:
    """Las ventanas de ese nombre: primero por el programa y, si no, por el título."""
    ventanas = sistema.ventanas()
    ejecutables = PROCESOS.get(nombre, (nombre.replace(" ", ""),))
    hallan = [h for h, _, programa in ventanas
              if any(fuzz.ratio(llano(programa).replace(" ", ""), e) >= 80 for e in ejecutables)]
    return hallan or [h for h, titulo, _ in ventanas
                      if re.search(rf"\b{re.escape(nombre)}\b", llano(titulo))]


def _activa(sistema) -> int | None:
    """La ventana en la que se está; si es la del propio perrito, la de encima."""
    abiertas = [h for h, _, _ in sistema.ventanas()]
    activa = sistema.ventana_activa()
    return activa if activa in abiertas else next(iter(abiertas), None)


def _cerrar(nombre: str, sistema) -> str:
    hallan = _halladas(nombre, sistema)
    if not hallan:
        return f"No veo ninguna ventana de {nombre}."
    for hwnd in hallan:
        sistema.cerrar(hwnd)
    return f"Cerrando {nombre}."


_ESTA = r"(?:esto|(?:(?:la|esta) )?ventana(?: actual)?|esta)"
_CUAL = rf"(?:{_ESTA}|(?:(?:el|la) )?(?:(?:ventana|programa) (?:de )?)?(?P<nombre>.+?))"
_HECHO = {"minimizar": "Minimizo", "maximizar": "Maximizo", "restaurar": "Restauro",
          "frente": "Aquí tienes", "izquierda": "A la izquierda:", "derecha": "A la derecha:"}


def _colocar(como: str, nombre: str | None, sistema) -> str:
    """Sin nombre, la ventana activa. Con nombre, la de encima de ese programa."""
    hwnd = next(iter(_halladas(nombre, sistema)), None) if nombre else _activa(sistema)
    if hwnd is None:
        return f"No veo ninguna ventana de {nombre}." if nombre else "No veo ninguna ventana."
    sistema.colocar(hwnd, como)
    return f"{_HECHO[como]} {nombre or 'la ventana'}."


def _ventanas(frase: str, sistema) -> str | None:
    def es(patron: str):
        return re.fullmatch(patron, frase)

    if es(r"(?:(?:muestra|muestrame|ver|ve al?|ir al) (?:el )?escritorio|"
          r"(?:minimiza|minimisa|minimizar) (?:todo|todas(?: las ventanas)?))"):
        sistema.minimizadas = [h for h, _, _ in sistema.ventanas()]
        for hwnd in sistema.minimizadas:
            sistema.colocar(hwnd, "minimizar")
        return "Escritorio a la vista."
    if es(r"(?:restaura|restaurar|devuelve|recupera) (?:todo|(?:todas )?las ventanas)"):
        for hwnd in reversed(sistema.minimizadas):
            sistema.colocar(hwnd, "restaurar")
        habia, sistema.minimizadas = sistema.minimizadas, []
        return "Ahí vuelven." if habia else "No he minimizado nada."
    if es(r"(?:que (?:ventanas|programas) (?:hay|tengo)(?: abiertas| abiertos)?|que (?:hay|tengo) abierto)"):
        # El nombre del programa suele ir al final del título: "Documento - Word".
        nombres = dict.fromkeys(re.split(r" [-–—] ", titulo)[-1] for _, titulo, _ in sistema.ventanas())
        return f"Tienes abierto: {', '.join(list(nombres)[:8])}." if nombres else "No veo ventanas abiertas."
    for como, verbo in (("minimizar", r"(?:minimiza|minimisa|minimizar)"),
                        ("maximizar", r"(?:maximiza|maximisa|maximizar|agranda)"),
                        ("restaurar", r"(?:restaura|restaurar)")):
        if m := es(rf"{verbo} {_CUAL}"):
            return _colocar(como, m["nombre"], sistema)
    if m := es(rf"(?:pon|mueve|coloca|manda) {_CUAL} (?:a|hacia) la (?P<lado>izquierda|derecha)"):
        return _colocar(m["lado"], m["nombre"], sistema)
    cambiar = r"(?P<seguro>cambia|cambiar|cambiate|pasa|pasate|ve|ir|vamos|vuelve)(?P<a> al?)? "
    mostrar = r"(?:muestra|muestrame|enfoca|trae|traeme) "
    if m := es(rf"(?:{cambiar}|{mostrar}){_CUAL}"):
        # "Muéstrame un chiste" o "ve a dormir" no son ventanas: eso lo contesta la IA.
        # A veces no se oye la "a" de "cambia a Spotify": sin ella, solo si esa ventana existe.
        seguro = m["a"] and m["seguro"] in ("cambia", "cambiar", "cambiate")
        if m["nombre"] and not seguro and not _halladas(m["nombre"], sistema):
            return None
        return _colocar("frente", m["nombre"], sistema)
    return None


def _clima(frase: str, sistema) -> str | None:
    cuando = r"(?: (?:para |el dia de )?(?P<cuando>hoy|manana))?"
    donde = r"(?: en (?P<donde>.+?))?"
    patron = (r"(?:(?:dime |dame |consulta |sabes )?(?:(?:como|que tal) (?:esta|va|estara) el (?:clima|tiempo)|"
              r"(?:que|como) (?:clima|tiempo) (?:hace|esta|hay|va a hacer|hara)|"
              r"(?:el )?(?:clima|pronostico)(?: del tiempo)?|va a llover|"
              r"(?:cuantos grados|que temperatura) (?:hace|hay)))")
    m = re.fullmatch(patron + cuando + donde + cuando.replace("cuando", "despues"), frase)
    if not m:
        return None
    ciudad = m["donde"] or sistema.ciudad()
    if not ciudad:
        return "Todavía no sé tu ciudad. Dime: mi ciudad es, y el nombre."
    return sistema.clima(ciudad.title(), "manana" in (m["cuando"], m["despues"]))


_PEDIR = r"(?:(?:oye|por favor|puedes|podrias|me puedes|quiero que) )*"


def atender(texto: str, sistema, ahora: datetime | None = None) -> str | None:
    ahora = ahora or datetime.now()
    frase = re.sub(rf"^{_PEDIR}|(?: (?:por favor|ahora|gracias))+$", "", llano(texto)).strip()
    # Whisper a veces antepone el saludo de su pista de oído.
    frase = re.sub(r"^(?:hola )?como estas (?=.)", "", frase).replace("blog de notas", "bloc de notas")

    def es(patron: str):
        return re.fullmatch(patron, frase)

    if respuesta := avisos.atender(frase, texto, sistema.agenda, ahora):
        return respuesta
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
    if m := es(r"mi ciudad es (.+)"):
        sistema.poner_ciudad(m[1].title())
        return f"Anotado: {m[1].title()}."
    if respuesta := _clima(frase, sistema):
        return respuesta
    if es(r"(?:cierra|cerrar|cierre|sierra) (?:la |esta )(?:ventana|pestana actual)"):
        if (hwnd := _activa(sistema)) is None:
            return "No veo ninguna ventana."
        sistema.cerrar(hwnd)
        return "Cerrada."
    if respuesta := _ventanas(frase, sistema):
        return respuesta
    articulo = r" (?:(?:el|la|los|las|un|una) )?(?:(?:programa|aplicacion|juego) (?:de )?)?(.+)"
    if m := es(r"(?:abre|abrir|abreme|abra|habre|abri|inicia|ejecuta|lanza)" + articulo):
        return _abrir(m[1], sistema)
    if m := es(r"(?:cierra|cierras|cerrar|cierrame|cierre|sierra|cerra)" + articulo):
        return _cerrar(m[1], sistema)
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
