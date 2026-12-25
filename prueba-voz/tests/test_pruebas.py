"""Pruebas de `pruebas.py` y `probar.py` con dobles: sin micrófono, altavoz ni modelos."""
import json
import threading
import time
from contextlib import nullcontext
from types import SimpleNamespace

import pytest

import probar
import pruebas
from audio import AltavozNoDisponible, MicrofonoNoDisponible
from cerebro import CerebroNoDisponible
from nombre import contiene_nombre
from pruebas import Accion, Conversacion, Escucha, Medida, Oida, decidir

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


def test_una_pausa_no_parte_la_frase():
    class Microfono:
        """En tiempo real: dos mitades con 0,8 s de pausa y, después, silencio."""
        bloques = [1] * 50 + [0] * 80 + [2] * 50

        def leer(self):
            time.sleep(0.01)
            return bytes([self.bloques.pop(0) if self.bloques else 0]) * 320

    with Escucha(Microfono(), DetectorFalso()) as escucha:
        oida = escucha.esperar_frase_entera(3)
        assert 1 in oida.audio and 2 in oida.audio
        assert escucha.recoger() == []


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


def test_latencia_no_vuelve_hasta_acabar_de_hablar():
    class Altavoz(AltavozFalso):
        def reproducir(self, pcm):
            super().reproducir(pcm)
            threading.Timer(0.1, self.acabar).start()
            return 1.0

    altavoz = Altavoz()
    pruebas.contestar_midiendo(Oida(b"", 0, 0), lambda a: "Hola", CerebroFalso(["Uno."]),
                               lambda t: bytes(SEGUNDO), altavoz, lambda t: None)
    assert altavoz.sonado and not altavoz.hablando


def test_latencia_un_final_sin_sonido_no_acorta_la_espera(monkeypatch):
    monkeypatch.setattr(pruebas, "MARGEN_ALTAVOZ", 0.05)

    class Altavoz(AltavozFalso):
        def reproducir(self, pcm):
            super().reproducir(pcm)
            threading.Timer(0.3, self.acabar).start()
            return 1.0

    altavoz = Altavoz()
    _, medida = pruebas.contestar_midiendo(
        Oida(b"", 0, 0), lambda a: "Hola", CerebroFalso(["Una frase larga. ", "..."]),
        lambda t: b"" if t == "..." else bytes(SEGUNDO), altavoz, lambda t: None)
    assert medida and len(altavoz.sonado) == 1 and not altavoz.hablando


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


def test_la_ventana_cuenta_desde_que_acaba_de_hablar():
    charla, altavoz, reloj, _ = nueva(CerebroFalso(["Las tres."], ["De nada."]))
    charla.oir("Darchenco, ¿qué hora es?", 100)
    hasta(lambda: altavoz.hablando)
    reloj.ahora = 120  # la respuesta dura 20 s
    altavoz.acabar()
    hasta(lambda: not charla.ocupado)
    assert charla.oir("Tarde", 128.1) is Accion.IGNORAR
    turno_entero(charla, altavoz, "Gracias", 127.9)


def test_callar_durante_la_ultima_oracion():
    cerebro = CerebroFalso(["Las tres."])
    charla, altavoz, _, dicho = nueva(cerebro)
    charla.oir("Darchenco, ¿qué hora es?", 100)
    hasta(lambda: dicho and cerebro.cerrados)
    charla.esperar(0.1)  # ya no queda nada que pensar, pero sigue sonando
    assert charla.oir("Darchenco, para.", 101) is Accion.CALLAR
    assert not altavoz.hablando


def test_no_pide_otra_respuesta_hasta_soltar_la_anterior():
    seguir, pedidos = threading.Event(), []

    def cerebro(mensajes):
        pedidos.append(mensajes[-1]["content"])
        seguir.wait(5)
        yield "Vale."

    charla, altavoz, *_ = nueva(cerebro)
    charla.oir("Darchenco, uno", 100)
    hasta(lambda: pedidos == ["uno"])
    charla.oir("Darchenco, dos", 101)
    charla.esperar(0.1)
    assert pedidos == ["uno"]
    seguir.set()
    hasta(lambda: altavoz.hablando)
    altavoz.acabar()
    hasta(lambda: not charla.ocupado)
    assert pedidos == ["uno", "dos"] and len(altavoz.sonado) == 1


def test_al_callar_deja_de_leer_la_oracion_a_medias():
    seguir, leidos = threading.Event(), []

    def cerebro(mensajes):
        for trozo in ("Érase ", "una ", "vez."):
            leidos.append(trozo)
            yield trozo
            seguir.wait(5)

    charla, *_ = nueva(cerebro)
    charla.oir("Darchenco, un cuento", 100)
    hasta(lambda: leidos)
    charla.oir("Para", 101)
    seguir.set()
    charla.esperar(5)
    assert leidos == ["Érase ", "una "]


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

    llegadas = [None, oida]
    assert probar.pedir_frase(lambda plazo: llegadas.pop(0), "1 de 10", "Hola") is oida
    assert len(preguntas) == 1
    assert capsys.readouterr().out.count("Di: Hola") == 2


@pytest.fixture
def programa(monkeypatch, tmp_path):
    """`probar` sin hardware ni modelos: cada audio lleva escrito el texto que contiene."""
    class OidoFalso:
        def __init__(self, modelo):
            self.modelo = modelo

        def transcribir(self, audio):
            # "a|b" es lo que oyen base y small; sin barra, los dos oyen lo mismo.
            textos = audio.decode().strip().split("|")
            return textos[-1 if self.modelo == "small" else 0]

    monkeypatch.setattr(probar, "GRABACIONES", tmp_path / "grabaciones")
    monkeypatch.setattr(probar, "Oido", OidoFalso)
    monkeypatch.setattr(probar, "cargar_voz",
                        lambda nombre: SimpleNamespace(sintetizar=str.encode))
    monkeypatch.setattr(probar, "nombre_microfono", lambda entrada: "Micro")
    monkeypatch.setattr(probar, "COLA_ECO", 0)
    monkeypatch.setattr("builtins.input", lambda texto="": "")
    return tmp_path / "grabaciones"


def leer_cifras(carpeta, orden: str) -> dict:
    (ruta,) = carpeta.glob(f"{orden}-*.json")
    return json.loads(ruta.read_text(encoding="utf-8"))


def dicho_por_luis(texto: str) -> bytes:
    audio = texto.encode()
    return audio + b" " * (len(audio) % 2)  # muestras de 16 bits


def test_evaluar_nombre_cuenta_por_modelo(programa, tmp_path, capsys):
    con = ["Darchenco, hola"] * 8 + ["Hola|Darchenco, hola"] * 2
    sin = ["Marchena"] * 7 + ["Darchenco|Marchena"] * 3
    grabaciones = []
    for i, texto in enumerate(con + sin):
        ruta = tmp_path / f"{i}.wav"
        probar.guardar_wav(ruta, dicho_por_luis(texto))
        grabaciones.append((f"frase {i}", i < 10, ruta))

    resultados = probar.evaluar_nombre(grabaciones)
    cuenta = {modelo: (r["aciertos"], r["con_nombre"], r["falsas"], r["sin_nombre"],
                       r["meta_cumplida"]) for modelo, r in resultados.items()}
    assert cuenta == {"base": (8, 10, 3, 10, False), "small": (10, 10, 0, 10, True)}
    assert [f["frase"] for f in resultados["base"]["fallos"]] == [
        "frase 8", "frase 9", "frase 17", "frase 18", "frase 19"]
    salida = capsys.readouterr().out
    assert "Nombre reconocido: 8 de 10" in salida and "Activaciones falsas: 3 de 10" in salida
    assert "Meta de reconocimiento no cumplida" in salida
    assert "Meta de reconocimiento cumplida" in salida
    assert salida.count("Atención") == 1


def test_evaluar_nombre_avisa_de_las_falsas_aunque_acierte_todo(programa, tmp_path, capsys):
    grabaciones = []
    for i in range(20):
        ruta = tmp_path / f"{i}.wav"
        texto = "Darchenco, hola" if i < 16 else "Marchena"
        probar.guardar_wav(ruta, dicho_por_luis(texto))
        grabaciones.append((f"frase {i}", i < 10, ruta))
    resultados = probar.evaluar_nombre(grabaciones)
    assert all((r["aciertos"], r["falsas"]) == (10, 6) for r in resultados.values())
    salida = capsys.readouterr().out
    assert salida.count("Meta de reconocimiento cumplida") == 2
    assert salida.count("Atención: se activó 6 veces sin que lo llamaras") == 2


def test_nombre_graba_cada_frase_y_deja_repetir(programa, monkeypatch, capsys):
    dichas = [f"{frase}" for frase in probar.FRASES_CON_NOMBRE + probar.FRASES_SIN_NOMBRE]
    dichas.insert(2, "me he equivocado")  # la tercera sale mal y se repite
    respuestas = ["", "", "", "r"]        # empezar, dos frases bien y repetir

    class EscuchaFalsa:
        def esperar_frase_entera(self, plazo):
            return Oida(dicho_por_luis(dichas.pop(0)), 0, 0)

    monkeypatch.setattr("builtins.input", lambda texto="": respuestas.pop(0) if respuestas else "")
    monkeypatch.setattr(probar, "Audio", lambda entrada, eco: nullcontext())
    monkeypatch.setattr(probar, "escuchar", lambda audio: nullcontext(EscuchaFalsa()))
    assert probar.main(["nombre"]) == 0
    cifras = leer_cifras(programa, "nombre-base-small")
    for resultado in cifras["resultados"].values():
        assert (resultado["aciertos"], resultado["falsas"]) == (10, 0)
    nombres = sorted(r.name for r in (programa / cifras["grabaciones"]).iterdir())
    assert len(nombres) == 20 and nombres[9:11] == ["10-con.wav", "11-sin.wav"]


NOMBRADO, TOS = "Soy Darchenco", "Ejem"


@pytest.mark.parametrize("con, sin, valida, debil, cumplida, mensaje", [
    ([], [NOMBRADO] * 10, True, False, True,
     "Meta cumplida (con cancelación: 0 de 10; sin cancelación: 10 de 10)"),
    ([], [NOMBRADO] * 5, True, False, True, "sin cancelación: 5 de 10"),
    ([TOS], [NOMBRADO] * 4, True, True, True, "sin cancelación: 4 de 10"),
    ([NOMBRADO, TOS], [NOMBRADO] * 10, True, False, False,
     "Meta no cumplida (con cancelación: 1 de 10; sin cancelación: 10 de 10)"),
    ([], [], False, False, None, "ni sin cancelación"),
    ([], [TOS], False, False, None, "ni sin cancelación"),
    ([NOMBRADO], [], False, False, None, "se activó 1 vez"),
])
def test_eco(programa, monkeypatch, capsys, con, sin, valida, debil, cumplida, mensaje):
    class AudioFalso(AltavozFalso):
        def __init__(self, entrada, eco):
            super().__init__()
            self.eco = eco

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def reproducir(self, pcm):
            self.sonado.append(pcm)

    class EscuchaFalsa:
        def __init__(self, audio):
            self.pendientes = [Oida(t.encode(), 0, 0) for t in (con if audio.eco else sin)]

        def recoger(self):
            llegadas, self.pendientes = self.pendientes, []
            return llegadas

    monkeypatch.setattr(probar, "Audio", AudioFalso)
    monkeypatch.setattr(probar, "escuchar", lambda audio: nullcontext(EscuchaFalsa(audio)))
    assert probar.main(["eco"]) == 0
    cifras = leer_cifras(programa, "eco-base")
    assert cifras["prueba_valida"] is valida and cifras["meta_cumplida"] is cumplida
    for clave, textos in (("con_cancelacion", con), ("sin_cancelacion", sin)):
        assert cifras[clave] == {"frases_oidas": len(textos), "textos": textos,
                                 "activaciones": textos.count(NOMBRADO)}
    salida = capsys.readouterr().out
    assert mensaje in salida
    assert valida or ("Meta" not in salida and "Prueba no válida" in salida)
    assert cifras["prueba_debil"] is debil and ("Prueba débil" in salida) is debil


@pytest.mark.parametrize("buenas, cumplida", [(9, True), (8, False)])
def test_latencia_cuenta_las_que_llegan_a_tiempo(programa, monkeypatch, capsys, buenas, cumplida):
    totales = [2.0] * buenas + [4.0] * (10 - buenas)
    llegadas = [None]  # la primera vez no se oye nada; la segunda no se entiende
    medidas = [None, *(Medida(0.6, 0.6, 0.6, 0.1, total - 1.9, total) for total in totales)]
    monkeypatch.setattr(probar, "cliente_ollama", nullcontext)
    monkeypatch.setattr(probar, "preparar", lambda args, cliente: (
        probar.Oido(args.modelo), probar.cargar_voz(args.voz)))
    monkeypatch.setattr(probar, "Audio", lambda entrada, eco: nullcontext())
    monkeypatch.setattr(probar, "escuchar", lambda audio: nullcontext(
        SimpleNamespace(esperar_frase=lambda plazo: llegadas.pop(0) if llegadas
                        else Oida(b"", 0, 0))))
    monkeypatch.setattr(pruebas, "contestar_midiendo",
                        lambda *_: ("Hola", medidas.pop(0)))
    assert probar.main(["latencia"]) == 0
    cifras = leer_cifras(programa, "latencia-base")
    assert (cifras["a_tiempo"], cifras["meta_cumplida"]) == (buenas, cumplida)
    assert cifras["completa"] is True and cifras["repetidas"] == 2
    assert [m["total"] for m in cifras["medidas"]] == totales
    assert cifras["medias"]["total"] == pytest.approx(sum(totales) / 10)
    salida = capsys.readouterr().out
    assert f"En 3 s o menos: {buenas} de 10" in salida
    assert "Preguntas repetidas: 2" in salida
    assert ("Meta cumplida" if cumplida else "Meta no cumplida") in salida


@pytest.mark.parametrize("error, codigo", [
    (MicrofonoNoDisponible("sin micro"), 1), (AltavozNoDisponible("sin altavoz"), 1),
    (CerebroNoDisponible("Ollama no está abierto"), 1), (RuntimeError("Falló"), 1),
    (KeyboardInterrupt(), 0), (EOFError(), 0)])
def test_errores_sin_traza(monkeypatch, capsys, error, codigo):
    def falla(args):
        raise error

    monkeypatch.setitem(probar.ORDENES, "charla", falla)
    assert probar.main(["charla"]) == codigo
    salida = capsys.readouterr()
    assert (str(error) or "interrumpida") in salida.out and "Traceback" not in salida.err


def test_latencia_interrumpida_guarda_lo_medido(programa, monkeypatch, capsys):
    medidas = [Medida(0.6, 0.6, 0.6, 0.1, 0.1, 2.0)] * 3

    def contestar(*_):
        if not medidas:
            raise KeyboardInterrupt
        return "Hola", medidas.pop()

    monkeypatch.setattr(probar, "cliente_ollama", nullcontext)
    monkeypatch.setattr(probar, "preparar", lambda args, cliente: (
        probar.Oido(args.modelo), probar.cargar_voz(args.voz)))
    monkeypatch.setattr(probar, "Audio", lambda entrada, eco: nullcontext())
    monkeypatch.setattr(probar, "escuchar", lambda audio: nullcontext(
        SimpleNamespace(esperar_frase=lambda plazo: Oida(b"", 0, 0))))
    monkeypatch.setattr(pruebas, "contestar_midiendo", contestar)
    assert probar.main(["latencia"]) == 0
    cifras = leer_cifras(programa, "latencia-base")
    assert len(cifras["medidas"]) == 3
    assert cifras["completa"] is False and cifras["meta_cumplida"] is None
    assert "Meta" not in capsys.readouterr().out


def test_guardar_cifras_sin_pisar_las_anteriores(programa, monkeypatch):
    marcas = ["2026-01-01_10-00-00", "2026-01-01_10-00-01"]
    monkeypatch.setattr(probar, "marca_de_tiempo", lambda: marcas.pop(0))
    for activaciones in (0, 1):
        probar.guardar_cifras("eco", "Micro", "small", "voz", {"activaciones": activaciones})
    assert len(list(programa.iterdir())) == 2
    ruta = programa / "eco-small-2026-01-01_10-00-00.json"
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    assert datos.pop("fecha")
    assert datos == {"microfono": "Micro", "modelo": "small", "voz": "voz", "activaciones": 0}


def test_frases_de_prueba():
    assert len(probar.FRASES_CON_NOMBRE) == len(probar.FRASES_SIN_NOMBRE) == 10
    assert all(map(contiene_nombre, probar.FRASES_CON_NOMBRE + probar.FRASES_ECO))
    assert not any(map(contiene_nombre, probar.FRASES_SIN_NOMBRE))
    assert len(set(probar.PREGUNTAS)) == len(probar.FRASES_ECO) == 10
