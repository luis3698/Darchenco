"""Temporizadores, alarmas y recordatorios: entenderlos y guardarlos."""
import json
import re
import threading
from datetime import datetime, timedelta
from pathlib import Path

_SUELTOS = ("cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce "
            "quince dieciseis diecisiete dieciocho diecinueve veinte veintiuno veintidos "
            "veintitres veinticuatro veinticinco veintiseis veintisiete veintiocho veintinueve").split()
_DECENAS = {"treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "noventa": 90}
_UNIDADES = {"segundo": 1, "minuto": 60, "hora": 3600}


def con_cifras(frase: str) -> str:
    """"treinta y cinco minutos" -> "35 minutos". La frase llega en llano."""
    palabras, salida, i = frase.split(), [], 0
    while i < len(palabras):
        p = palabras[i]
        if p in _DECENAS:
            valor = _DECENAS[p]
            if palabras[i + 1:i + 2] == ["y"] and palabras[i + 2:i + 3] and palabras[i + 2] in _SUELTOS[1:10]:
                valor, i = valor + _SUELTOS.index(palabras[i + 2]), i + 2
            p = str(valor)
        elif p in _SUELTOS:
            p = str(_SUELTOS.index(p))
        elif p in ("un", "una"):
            p = "1"
        salida.append(p)
        i += 1
    return " ".join(salida)


# Cada trozo de una duración, ya con cifras.
DURACION = (r"(?:(?:\d+|medio) (?:segundos?|minutos?|horas?)(?: y (?:medio|media|cuarto|\d+(?: (?:segundos?|minutos?))?))?|"
            r"media hora|1 cuarto de hora)(?: y \d+ (?:segundos?|minutos?))?")


def segundos(duracion: str) -> int:
    if duracion.startswith("1 cuarto de hora"):
        return 900
    total, unidad = 0.0, 3600
    cantidad = None
    for p in duracion.split():
        if p.isdigit():
            cantidad = int(p)
        elif p.rstrip("s") in _UNIDADES:
            unidad = _UNIDADES[p.rstrip("s")]
            total += (0.5 if cantidad is None else cantidad) * unidad
            cantidad = None
        elif p in ("medio", "media"):
            cantidad = 0.5 if cantidad is None and not total else cantidad
            if total:
                total += unidad / 2
        elif p == "cuarto":
            total += unidad / 4
    if cantidad is not None and total:  # "1 hora y 20": lo que sigue es de la unidad menor
        total += cantidad * unidad / 60
    return int(total)


# Una hora del día, ya con cifras: "7", "7 y media", "15 30 de la tarde".
HORA = (r"(?:las|la) (?P<h>\d{1,2})(?: (?:y )?(?P<m>media|cuarto|\d{1,2}))?"
        r"(?: (?P<parte>de la manana|de la tarde|de la noche|del dia|a m|p m|am|pm))?")


def momento(m: re.Match, ahora: datetime, manana: bool) -> datetime | None:
    """La próxima vez que den esa hora."""
    h = int(m["h"])
    minutos = {"media": 30, "cuarto": 15, None: 0}.get(m["m"])
    minutos = int(m["m"]) if minutos is None else minutos
    if h > 23 or minutos > 59:
        return None
    parte = m["parte"]
    if parte in ("de la tarde", "de la noche", "p m", "pm"):
        horas = [h % 12 + 12]
    elif parte or h == 0 or h > 12:
        horas = [h % 12 if parte else h]
    else:
        horas = [h % 12, h % 12 + 12]  # sin decirlo, la que llegue antes
    base = ahora.replace(second=0, microsecond=0) + timedelta(days=1 if manana else 0)
    opciones = [base.replace(hour=x, minute=minutos) for x in horas]
    if manana:
        return opciones[0]
    opciones += [o + timedelta(days=1) for o in opciones]
    return min(o for o in opciones if o > ahora)


class Agenda:
    """Lo pendiente, guardado en un archivo para que sobreviva a un reinicio."""

    def __init__(self, archivo: Path | None = None):
        self.archivo = archivo
        self._candado = threading.Lock()  # la usan la voz y la pantalla
        self.pendientes: list[dict] = []
        if archivo:
            try:
                self.pendientes = [
                    {"cuando": datetime.fromisoformat(a["cuando"]), "tipo": str(a["tipo"]),
                     "texto": str(a["texto"])}
                    for a in json.loads(archivo.read_text(encoding="utf-8"))]
            except (OSError, ValueError, KeyError, TypeError):
                pass

    def poner(self, cuando: datetime, tipo: str, texto: str = "") -> None:
        with self._candado:
            self.pendientes.append({"cuando": cuando, "tipo": tipo, "texto": texto})
            self.pendientes.sort(key=lambda a: a["cuando"])
            self._guardar()

    def vencidos(self, ahora: datetime) -> list[dict]:
        with self._candado:
            listos = [a for a in self.pendientes if a["cuando"] <= ahora]
            if listos:
                self.pendientes = [a for a in self.pendientes if a["cuando"] > ahora]
                self._guardar()
            return listos

    def quitar(self, tipo: str | None = None) -> int:
        """Borra los de ese tipo, o todos. Dice cuántos."""
        with self._candado:
            quedan = [a for a in self.pendientes if tipo and a["tipo"] != tipo]
            quitados = len(self.pendientes) - len(quedan)
            self.pendientes = quedan
            self._guardar()
            return quitados

    def _guardar(self) -> None:
        if not self.archivo:
            return
        try:
            self.archivo.parent.mkdir(parents=True, exist_ok=True)
            self.archivo.write_text(json.dumps(
                [a | {"cuando": a["cuando"].isoformat()} for a in self.pendientes],
                ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass  # sigue en memoria


def _cuanto(delta: timedelta) -> str:
    s = max(int(delta.total_seconds()), 0)
    horas, minutos, seg = s // 3600, s % 3600 // 60, s % 60
    partes = [f"{n} {nombre if n == 1 else nombre + 's'}"
              for n, nombre in ((horas, "hora"), (minutos, "minuto"), (seg if not horas else 0, "segundo")) if n]
    return " y ".join(partes) or "nada"


def _cuando(cuando: datetime, ahora: datetime) -> str:
    dia = "mañana " if cuando.date() > ahora.date() else ""
    return f"{dia}a las {cuando:%H:%M}"


def aviso(a: dict, ahora: datetime) -> str:
    """Lo que se dice cuando llega."""
    if ahora - a["cuando"] > timedelta(minutes=2):
        inicio = f"Se te pasó, era a las {a['cuando']:%H:%M}. "
    else:
        inicio = ""
    if a["tipo"] == "recordatorio":
        return f"{inicio}Recordatorio: {a['texto']}."
    if a["tipo"] == "alarma":
        return f"{inicio}¡Alarma! Son las {a['cuando']:%H:%M}."
    return f"{inicio}¡Se acabó el temporizador{' de ' + a['texto'] if a['texto'] else ''}!"


def atender(frase: str, original: str, agenda: Agenda, ahora: datetime) -> str | None:
    """`frase` en llano; `original` conserva las tildes de lo que hay que recordar."""
    f = con_cifras(frase)
    # Lo que `base` suele torcer al oírlo.
    f = re.sub(r"\b\w*cuerdame\b", "recuerdame", f).replace("despierta me", "despiertame")
    # Con la palabra clave y su tiempo basta, aunque el verbo se haya oído mal.
    if not re.search(r"\b(?:cancel|quit|borr|apag|cuanto|que)", f):
        if m := re.search(rf"\b(?:temporizador|cronometro)\b.*?(?P<d>{DURACION})", f):
            f = f"temporizador de {m['d']}"
        elif m := re.search(r"\balarma\b", f):
            f = f"pon alarma{f[m.end():]}"
    tipos = r"(?P<tipo>temporizador(?:es)?|alarmas?|recordatorios?|avisos?)"

    if m := re.fullmatch(rf"(?:cancela|quita|borra|deten|apaga|para)r? (?:(?:el|la|los|las|mis|todos los|todas las) )?(?:{tipos}|todo lo pendiente)", f):
        tipo = m["tipo"] and next((t for t in ("temporizador", "alarma", "recordatorio")
                                   if m["tipo"].startswith(t)), None)
        n = agenda.quitar(tipo)
        return "No había nada pendiente." if not n else f"Cancelado{'s ' + str(n) if n > 1 else ''}."
    if re.fullmatch(rf"(?:(?:que|cuales) {tipos} (?:tengo|hay)(?: pendientes?)?|que tengo pendiente|"
                    rf"cuanto (?:(?:tiempo )?(?:le )?(?:falta|queda))(?: (?:al|del|para el|para la) (?:temporizador|alarma))?)", f):
        if not agenda.pendientes:
            return "No tienes nada pendiente."
        dichos = []
        for a in agenda.pendientes[:4]:
            if a["tipo"] == "temporizador":
                dichos.append(f"al temporizador le faltan {_cuanto(a['cuando'] - ahora)}")
            else:
                dichos.append(f"{a['texto'] or a['tipo']} {_cuando(a['cuando'], ahora)}")
        return "; ".join(dichos).capitalize() + "."

    if m := re.fullmatch(rf"(?:(?:pon|pun|ponme|programa|inicia|crea|activa)(?: 1)? )?(?:temporizador|cronometro|cuenta atras)(?: de| para| en)? (?P<d>{DURACION})", f):
        s = segundos(m["d"])
        if not s:
            return None
        agenda.poner(ahora + timedelta(seconds=s), "temporizador")
        return f"Temporizador de {_cuanto(timedelta(seconds=s))}."

    pide = re.match(r"(?:recuerdame|recordarme|recuerda me|avisame|avisarme|despiertame|despertarme|"
                    r"(?:(?:pon|ponme|programa|crea|activa)(?: 1)? )?(?:alarma|recordatorio)|(?:pon|ponme) 1 aviso)\b", f)
    if not pide:
        return None
    resto = f[pide.end():]
    alarma = re.search(r"alarma|despert|despiert", pide[0])
    dia_siguiente = bool(re.search(r"\bmanana\b(?!$)|\bmanana$", re.sub(r"de la manana", "", resto)))
    resto = re.sub(r"(?<!de la)(?<!por la) manana\b", "", resto)
    cuando = None
    if m := re.search(rf"(?: para| a)? (?:en|dentro de|de) (?P<d>{DURACION})\b", resto):
        cuando = ahora + timedelta(seconds=segundos(m["d"]))
    elif m := re.search(rf"(?: para)? (?:a )?{HORA}\b", resto):
        cuando = momento(m, ahora, dia_siguiente)
    if not cuando or cuando <= ahora:
        return "¿Cuándo? Dime, por ejemplo, en diez minutos o a las ocho de la noche."
    asunto = (resto[:m.start()] + " " + resto[m.end():]).strip()
    asunto = re.sub(r"^(?:(?:que|de|para) )+|(?: (?:que|de|para))+$", "", asunto).strip()
    if asunto:
        asunto = _con_tildes(asunto, original)
        agenda.poner(cuando, "recordatorio", asunto)
        return f"Te recuerdo {asunto} {_cuando(cuando, ahora)}."
    agenda.poner(cuando, "alarma" if alarma else "temporizador")
    return (f"Alarma puesta {_cuando(cuando, ahora)}." if alarma
            else f"Te aviso {_cuando(cuando, ahora)}.")


def _con_tildes(asunto: str, original: str) -> str:
    """Recupera las palabras tal como se oyeron, con tildes y eñes."""
    from darchenco.habla.ordenes import llano

    oidas = {llano(p): p.lower() for p in re.findall(r"\w+", original)}
    return " ".join(oidas.get(p, p) for p in asunto.split())
