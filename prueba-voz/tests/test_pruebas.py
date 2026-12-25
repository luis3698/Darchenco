"""Pruebas de `pruebas.py` y `probar.py` con dobles: sin micrófono, altavoz ni modelos."""
import json
import threading
import time

import pytest

import probar
import pruebas
from audio import AltavozNoDisponible, MicrofonoNoDisponible
from cerebro import CerebroNoDisponible
from pruebas import Accion, Conversacion, Escucha, Oida, decidir

SEGUNDO = pruebas.BYTES_SEGUNDO


class Reloj:
    def __init__(self, ahora: float = 100.0):
        self.ahora = ahora

    def __call__(self) -> float:
        return self.ahora


class DetectorFalso:
    """Hay voz en los trozos que no son silencio digital."""

    def chunk_bytes(self) -> int:
        return 1024

    def __call__(self, trozo: bytes) -> float:
        return float(any(trozo))


class AltavozFalso:
    """Cada audio suena hasta que la prueba llama a `acabar` o alguien a `callar`."""

    def __init__(self):
        self.sonado: list[bytes] = []
        self.hablando = False
        self.callado = 0

    def reproducir(self, pcm: bytes) -> float:
        limite = time.monotonic() + 5
        while self.hablando and time.monotonic() < limite:  # como el de verdad: hace cola
            time.sleep(0.001)
        self.sonado.append(pcm)
        self.hablando = True
        return 0.0

    def acabar(self) -> None:
        self.hablando = False

    def callar(self) -> None:
        self.callado += 1
        self.hablando = False


class CerebroFalso:
    """Contesta con los trozos dados y apunta lo que se le pide y lo que se consume."""

    def __init__(self, *respuestas: list[str]):
        self.respuestas = list(respuestas)
        self.pedidos: list[list[dict]] = []
        self.entregados: list[str] = []
        self.cerrados = 0

    def __call__(self, mensajes: list[dict]):
        self.pedidos.append(mensajes)
        try:
            for trozo in self.respuestas.pop(0):
                self.entregados.append(trozo)
                yield trozo
        finally:
            self.cerrados += 1


def hasta(condicion) -> None:
    limite = time.monotonic() + 5
    while not condicion():
        assert time.monotonic() < limite, "no ha ocurrido a tiempo"
        time.sleep(0.002)


def nueva(cerebro):
    # Un segundo de audio por oración: `esperar_fin` no debe darlo por atascado.
    altavoz, reloj, dicho = AltavozFalso(), Reloj(), []
    charla = Conversacion(cerebro, lambda t: t.encode().ljust(SEGUNDO), altavoz,
                          dicho.append, reloj)
    return charla, altavoz, reloj, dicho


def turno_entero(charla, altavoz, texto: str, inicio: float) -> None:
    antes = len(altavoz.sonado)
    assert charla.oir(texto, inicio) is Accion.CONTESTAR
    hasta(lambda: len(altavoz.sonado) > antes)
    altavoz.acabar()
    hasta(lambda: not charla.ocupado)


# --- Metas ---

@pytest.mark.parametrize("aciertos, total, cumplida", [
    (10, 10, True), (9, 10, True), (8, 10, False), (0, 0, False)])
def test_meta_nueve_de_diez(aciertos, total, cumplida):
    assert pruebas.meta_nueve_de_diez(aciertos, total) is cumplida


def test_metas_eco_y_tiempo():
    assert pruebas.meta_eco(0) and not pruebas.meta_eco(1)
    assert pruebas.a_tiempo([2.9, 3.0, 3.01]) == 2


# --- Escucha ---

def pasar(escucha: Escucha, patron: list[tuple[int, float]], desde: float) -> list[Oida]:
    """Pasa bloques de 10 ms: (1 voz o 0 silencio, segundos), a partir de `desde`."""
    oidas, n = [], 0
    for voz, segundos in patron:
        for _ in range(round(segundos * 100)):
            n += 1
            oida = escucha.procesar(bytes([voz]) * 320, desde + n / 100)
            if oida:
                oidas.append(oida)
    return oidas


def test_escucha_reagrupa_y_fecha_la_frase():
    escucha = Escucha(None, DetectorFalso())
    oidas = pasar(escucha, [(0, 1), (1, 1), (0, 1)], desde=50)
    assert len(oidas) == 1
    assert oidas[0].inicio == pytest.approx(51, abs=0.05)
    assert oidas[0].fin_voz == pytest.approx(52, abs=0.05)


def test_escucha_lanza_el_fallo_del_microfono():
    class Roto:
        def leer(self):
            raise MicrofonoNoDisponible("sin audio")

    with Escucha(Roto(), DetectorFalso()) as escucha:
        with pytest.raises(MicrofonoNoDisponible):
            escucha.siguiente(2)


def test_esperar_frase_descarta_lo_anterior():
    escucha = Escucha(None, DetectorFalso(), Reloj(100))
    vieja, nueva_ = Oida(b"", 99, 99.5), Oida(b"", 101, 102)
    escucha._cola.put(vieja)
    escucha._cola.put(nueva_)
    assert escucha.esperar_frase(10) is nueva_


def test_esperar_frase_no_corta_a_quien_habla():
    reloj = Reloj(100)
    escucha = Escucha(None, DetectorFalso(), reloj)
    recibido = []
    hilo = threading.Thread(target=lambda: recibido.append(escucha.esperar_frase(10)))
    hilo.start()
    time.sleep(0.1)
    escucha.ultima_voz = 111.9
    reloj.ahora = 112
    time.sleep(0.2)
    assert hilo.is_alive()  # pasó el plazo, pero está hablando
    reloj.ahora = 113
    hilo.join(2)
    assert recibido == [None]


def test_esperar_fin_detecta_altavoz_atascado(monkeypatch):
    monkeypatch.setattr(pruebas, "MARGEN_ALTAVOZ", 0.05)
    altavoz = AltavozFalso()
    altavoz.hablando = True
    with pytest.raises(AltavozNoDisponible):
        pruebas.esperar_fin(altavoz, b"\0\0")


# --- Latencia ---

def medir(texto: str, trozos: list[str]):
    reloj = Reloj(10.6)

    def tarda(segundos, resultado):
        reloj.ahora += segundos
        return resultado

    def responder(mensajes):
        reloj.ahora += 0.4
        yield from trozos

    class Altavoz(AltavozFalso):
        def reproducir(self, pcm):
            self.sonado.append(pcm)
            return reloj.ahora + 0.05

    altavoz = Altavoz()
    oido, medida = pruebas.contestar_midiendo(
        Oida(b"", 9, 10.0), lambda a: tarda(1.5, texto), responder,
        lambda t: tarda(0.2, t.encode()), altavoz, lambda t: None, reloj)
    return oido, medida, altavoz


def test_latencia_desglose_suma_el_total():
    _, medida, altavoz = medir("¿Qué hora es?", ["Las tres. ", "Y pico."])
    partes = [medida.silencio, medida.transcripcion, medida.ia, medida.voz, medida.salida]
    assert partes == pytest.approx([0.6, 1.5, 0.4, 0.2, 0.05])
    assert sum(partes) == pytest.approx(medida.total)
    assert altavoz.sonado == ["Las tres.".encode(), "Y pico.".encode()]


@pytest.mark.parametrize("texto, trozos", [("", ["No."]), ("Darchenco.", ["No."]), ("Hola", [])])
def test_latencia_sin_respuesta_no_mide(texto, trozos):
    oido, medida, altavoz = medir(texto, trozos)
    assert (oido, medida, altavoz.sonado) == (texto, None, [])


# --- Decisiones de la charla ---

@pytest.mark.parametrize("texto, ocupado, en_ventana, accion", [
    ("Darchenco, ¿qué hora es?", False, False, Accion.CONTESTAR),
    ("¿Qué hora es?", False, True, Accion.CONTESTAR),
    ("¿Qué hora es?", False, False, Accion.IGNORAR),
    ("¿Qué hora es?", True, False, Accion.IGNORAR),
    ("Darchenco, ¿qué hora es?", True, False, Accion.CONTESTAR),
    ("¡Darchenco, para!", True, False, Accion.CALLAR),
    ("Para.", True, False, Accion.CALLAR),
    ("Para, para.", True, False, Accion.CALLAR),
    ("Darchenco, para.", False, True, Accion.IGNORAR),
    ("Darchenco, ¿para qué sirve un martillo?", True, False, Accion.CONTESTAR),
    ("Darchenco.", False, False, Accion.ATENDER),
    ("Adiós, Darchenco.", False, False, Accion.SALIR),
    ("Adiós, Darchenco.", True, False, Accion.SALIR),
    ("Adiós.", False, False, Accion.IGNORAR),
    ("", False, True, Accion.IGNORAR),
    ("...", False, True, Accion.IGNORAR),
])
def test_decidir(texto, ocupado, en_ventana, accion):
    assert decidir(texto, ocupado, en_ventana) is accion


# --- Conversación ---

def test_ventana_sin_nombre_y_su_caducidad():
    cerebro = CerebroFalso(["Las tres."], ["De nada."])
    charla, altavoz, reloj, dicho = nueva(cerebro)
    assert charla.oir("¿Qué hora es?", 100) is Accion.IGNORAR  # aún no ha dicho el nombre
    turno_entero(charla, altavoz, "Darchenco, ¿qué hora es?", 100)
    # Empezó a los 7,9 s, aunque se procese más tarde.
    reloj.ahora = 111
    turno_entero(charla, altavoz, "Gracias", 107.9)
    assert charla.oir("¿Y mañana?", 119.1) is Accion.IGNORAR
    assert dicho == ["Darchenco: Las tres.", "Darchenco: De nada."]
    assert cerebro.pedidos[1] == [
        {"role": "user", "content": "¿qué hora es?"},
        {"role": "assistant", "content": "Las tres."},
        {"role": "user", "content": "Gracias"}]


def test_no_atiende_sin_nombre_lo_que_empezo_mientras_hablaba():
    charla, altavoz, reloj, _ = nueva(CerebroFalso(["Las tres."]))
    turno_entero(charla, altavoz, "Darchenco, ¿qué hora es?", 100)
    assert charla.oir("Las tres", 99.5) is Accion.IGNORAR


def test_solo_el_nombre_abre_la_ventana_desde_que_se_dijo():
    charla, altavoz, reloj, _ = nueva(CerebroFalso(["Las tres."]))
    reloj.ahora = 103  # transcribir "Darchenco" terminó cuando ya seguía hablando
    assert charla.oir("Darchenco.", 100) is Accion.ATENDER
    turno_entero(charla, altavoz, "¿Qué hora es?", 101.5)


def test_callar_a_media_respuesta():
    cerebro = CerebroFalso(["Uno. ", "Dos. ", "Tres. ", "Cuatro. ", "Cinco."])
    charla, altavoz, reloj, dicho = nueva(cerebro)
    charla.oir("Darchenco, cuenta", 100)
    hasta(lambda: dicho == ["Darchenco: Uno."])
    assert charla.oir("Sigue así", 101) is Accion.IGNORAR
    assert altavoz.hablando
    assert charla.oir("Darchenco, para.", 101) is Accion.CALLAR
    charla.esperar(5)
    charla.comprobar()
    assert not altavoz.hablando and not charla.ocupado
    assert dicho == ["Darchenco: Uno."]
    assert "Cuatro. " not in cerebro.entregados and cerebro.cerrados == 1
    assert charla.historial[-1] == {"role": "assistant", "content": "Uno."}


def test_callar_mientras_piensa():
    seguir = threading.Event()

    def cerebro(mensajes):
        seguir.wait(5)
        yield "Tarde."

    charla, altavoz, *_ = nueva(cerebro)
    charla.oir("Darchenco, piensa", 100)
    assert charla.oir("Para", 101) is Accion.CALLAR
    seguir.set()
    charla.esperar(5)
    assert altavoz.sonado == [] and charla.historial == []


def test_otra_pregunta_con_el_nombre_interrumpe():
    cerebro = CerebroFalso(["Uno. ", "Dos."], ["Otra cosa."])
    charla, altavoz, _, dicho = nueva(cerebro)
    charla.oir("Darchenco, cuenta", 100)
    hasta(lambda: dicho == ["Darchenco: Uno."])
    assert charla.oir("Darchenco, otra cosa", 101) is Accion.CONTESTAR
    hasta(lambda: dicho[-1] == "Darchenco: Otra cosa.")
    altavoz.acabar()
    hasta(lambda: not charla.ocupado)
    assert dicho == ["Darchenco: Uno.", "Darchenco: Otra cosa."]


def test_historial_limitado():
    charla, altavoz, *_ = nueva(CerebroFalso(*[[f"R{i}."] for i in range(7)]))
    for i in range(7):
        turno_entero(charla, altavoz, f"Darchenco, pregunta {i}", 100)
    assert len(charla.historial) == 10
    assert charla.historial[0] == {"role": "user", "content": "pregunta 2"}


def test_fallo_del_modelo():
    def cerebro(mensajes):
        raise CerebroNoDisponible("Ollama no está abierto")
        yield

    charla, *_ = nueva(cerebro)
    charla.oir("Darchenco, hola", 100)
    charla.esperar(5)
    with pytest.raises(CerebroNoDisponible):
        charla.comprobar()


# --- Programa ---

def test_conversar_hasta_despedirse(capsys):
    textos = {b"1": "", b"2": "Adiós, Darchenco."}

    class EscuchaFalsa:
        oidas = [None, Oida(b"1", 100, 101), Oida(b"2", 102, 103)]

        def siguiente(self, espera):
            return self.oidas.pop(0)

    cerebro = CerebroFalso()
    probar.conversar(EscuchaFalsa(), lambda audio: textos[audio], nueva(cerebro)[0])
    assert capsys.readouterr().out.splitlines() == [
        "Oigo: (nada)", "  (no contesto)", "Oigo: Adiós, Darchenco."]
    assert cerebro.pedidos == []


def test_pedir_frase_ofrece_repetir(monkeypatch, capsys):
    oida = Oida(b"", 1, 2)
    preguntas = []
    monkeypatch.setattr("builtins.input", preguntas.append)

    class EscuchaFalsa:
        llegadas = [None, oida]

        def esperar_frase(self, plazo):
            return self.llegadas.pop(0)

    assert probar.pedir_frase(EscuchaFalsa(), "1 de 20", "Hola") is oida
    assert len(preguntas) == 1
    assert capsys.readouterr().out.count("Di: Hola") == 2


@pytest.mark.parametrize("error, codigo", [
    (MicrofonoNoDisponible("sin micro"), 1), (AltavozNoDisponible("sin altavoz"), 1),
    (CerebroNoDisponible("Ollama no está abierto"), 1), (RuntimeError("Falló"), 1),
    (KeyboardInterrupt(), 0)])
def test_errores_sin_traza(monkeypatch, capsys, error, codigo):
    def falla(args):
        raise error

    monkeypatch.setitem(probar.ORDENES, "charla", falla)
    assert probar.main(["charla"]) == codigo
    salida = capsys.readouterr()
    assert (str(error) or "interrumpida") in salida.out and "Traceback" not in salida.err


def test_guardar_cifras(monkeypatch, tmp_path):
    monkeypatch.setattr(probar, "GRABACIONES", tmp_path / "grabaciones")
    probar.guardar_cifras("eco", "Micro", "small", "voz", {"activaciones": 0})
    datos = json.loads((tmp_path / "grabaciones" / "eco.json").read_text(encoding="utf-8"))
    assert datos.pop("fecha")
    assert datos == {"microfono": "Micro", "modelo": "small", "voz": "voz", "activaciones": 0}


def test_frases_de_prueba():
    from nombre import contiene_nombre
    assert len(probar.FRASES_CON_NOMBRE) == len(probar.FRASES_SIN_NOMBRE) == 10
    assert all(map(contiene_nombre, probar.FRASES_CON_NOMBRE + probar.FRASES_ECO))
    assert not any(map(contiene_nombre, probar.FRASES_SIN_NOMBRE))
    assert len(set(probar.PREGUNTAS)) == len(probar.FRASES_ECO) == 10
