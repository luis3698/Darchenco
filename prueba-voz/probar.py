"""Pruebas de voz de Darchenco: `uv run python -X utf8 probar.py <orden>`."""
import argparse
import json
import sys
import time
import wave
from dataclasses import asdict
from datetime import datetime
from functools import partial
from pathlib import Path

import httpx
import sounddevice as sd
from pysilero_vad import SileroVoiceActivityDetector

import pruebas
from audio import (FRECUENCIA, AltavozNoDisponible, Audio, MicrofonoNoDisponible,
                   _sin_microfono, _wasapi)
from cerebro import URL_OLLAMA, CerebroNoDisponible, responder
from nombre import contiene_nombre
from oido import Oido
from pruebas import Accion, Conversacion, Escucha, Oida
from voz import Voz

CARPETA = Path(__file__).parent
GRABACIONES = CARPETA / "grabaciones"
VOCES = CARPETA / "modelos" / "voces"
MODELOS_OIDO = ("base", "small")
ESPERA_FRASE = 10.0  # segundos antes de ofrecer repetir
COLA_ECO = 2.0       # segundos que se sigue escuchando tras cada frase

AYUDA = """\
Uso: uv run python -X utf8 probar.py ORDEN [opciones]

Órdenes:
  microfonos   lista los micrófonos y su número
  voces        lee una frase con cada voz
  nombre       comprueba si reconoce su nombre
  eco          comprueba si se oye a sí mismo
  latencia     mide cuánto tarda en contestar
  charla       conversación libre

Opciones:
  --entrada N          número del micrófono (por defecto, el de Windows)
  --modelo base|small  modelo de oído (por defecto, base)
  --voz NOMBRE         voz de Darchenco (por defecto, es_AR-daniela-high)
"""

FRASE_VOCES = "Buenas noches, Luis. Todo en orden, salvo mi plato, que sigue vacío."

FRASES_CON_NOMBRE = [
    "Darchenco, ¿qué hora es?",
    "Darchenco, pon algo de música.",
    "Darchenco, cuéntame un chiste.",
    "Darchenco, abre el navegador.",
    "Oye, Darchenco, ¿qué tal estás?",
    "Dime, Darchenco, qué día es hoy.",
    "Quiero que Darchenco baje el volumen.",
    "Buenos días, Darchenco.",
    "¿Estás ahí, Darchenco?",
    "Muchas gracias, Darchenco.",
]
FRASES_SIN_NOMBRE = [
    "Mañana voy a Marchena con mi hermano.",
    "Me gusta mucho el flamenco.",
    "Hay que dar chance a los nuevos.",
    "¿Qué hay de cenar esta noche?",
    "Tengo que comprar pan y leche.",
    "El perro del vecino no para de ladrar.",
    "Esta tarde hay un partido de fútbol.",
    "Se me ha olvidado cargar el teléfono.",
    "Voy a cerrar la ventana, que hace frío.",
    "La película de ayer fue un poco larga.",
]
FRASES_ECO = [
    "Hola, soy Darchenco y estoy a tu servicio.",
    "Darchenco está listo para ayudarte.",
    "Me llamo Darchenco, aunque también respondo a las galletas.",
    "Todo en orden, Luis. Palabra de Darchenco.",
    "Si necesitas algo, di Darchenco y acudiré.",
    "Darchenco ha terminado la tarea sin morder ningún cable.",
    "Un momento, que Darchenco lo está pensando.",
    "Nadie vigila el escritorio como Darchenco.",
    "Buenas noches, Luis. Darchenco se queda de guardia.",
    "Misión cumplida. Firmado, Darchenco.",
]
PREGUNTAS = [
    "¿Cuál es la capital de Japón?",
    "¿Por qué el cielo es azul?",
    "¿Qué puedo cenar esta noche?",
    "¿Cuántos días tiene un año bisiesto?",
    "Cuéntame un chiste corto.",
    "¿Qué animal es el más rápido?",
    "Recomiéndame una película de aventuras.",
    "¿Cómo se dice gracias en italiano?",
    "¿Quién pintó Las meninas?",
    "Dame un consejo para dormir mejor.",
]


# --- Ayudas comunes ---

def seg(segundos: float) -> str:
    return f"{segundos:.2f} s".replace(".", ",")


def veredicto(cumplida: bool) -> str:
    return "Meta cumplida" if cumplida else "Meta no cumplida"


def nombre_microfono(entrada: int | None) -> str:
    if entrada is None:
        _, wasapi = _wasapi()
        entrada = wasapi["default_input_device"] if wasapi else sd.default.device[0]
    try:
        return sd.query_devices(entrada)["name"]
    except (sd.PortAudioError, ValueError) as error:
        raise MicrofonoNoDisponible(_sin_microfono(error)) from error


def cargar_voz(nombre: str) -> Voz:
    ruta = VOCES / f"{nombre}.onnx"
    if not ruta.is_file():
        lista = "\n".join(f"  {r.stem}" for r in sorted(VOCES.glob("*.onnx")))
        raise FileNotFoundError(f"No existe la voz {nombre}. Voces disponibles:\n{lista}")
    return Voz(ruta)


def cliente_ollama() -> httpx.Client:
    return httpx.Client(base_url=URL_OLLAMA, timeout=httpx.Timeout(60.0, connect=3.0))


def preparar(args, cliente: httpx.Client) -> tuple[Oido, Voz]:
    """Carga los modelos y los usa una vez, para que la primera respuesta no tarde de más."""
    print("Calentando Dolphin3, el oído y la voz. No hables todavía; tarda un poco...")
    for _ in responder([{"role": "user", "content": "Hola."}], cliente):
        pass
    oido, voz = Oido(args.modelo), cargar_voz(args.voz)
    oido.transcribir(voz.sintetizar("Hola, Luis. Ya estoy despierto."))
    return oido, voz


def escuchar(audio: Audio) -> Escucha:
    return Escucha(audio, SileroVoiceActivityDetector())


def pedir_frase(esperar, titulo: str, frase: str) -> Oida:
    """Enseña una frase y espera a que Luis la diga, las veces que haga falta.

    `esperar` es `Escucha.esperar_frase` o `Escucha.esperar_frase_entera`.
    """
    while True:
        print(f"\n{titulo}. Di: {frase}")
        oida = esperar(ESPERA_FRASE)
        if oida:
            return oida
        input("  No te he oído. Pulsa Intro para repetirla (o Ctrl+C para salir). ")


def grabar_frase(escucha: Escucha, titulo: str, frase: str) -> Oida:
    """Graba una frase entera. No vuelve hasta que Luis pulsa Intro para la siguiente."""
    while True:
        oida = pedir_frase(escucha.esperar_frase_entera, titulo, frase)
        orden = input("  Grabada. Pulsa Intro para seguir, o escribe r e Intro para repetirla: ")
        if not orden.strip().lower().startswith("r"):
            return oida


def guardar_wav(ruta: Path, audio: bytes) -> None:
    with wave.open(str(ruta), "wb") as archivo:
        archivo.setnchannels(1)
        archivo.setsampwidth(2)
        archivo.setframerate(FRECUENCIA)
        archivo.writeframes(audio)


def leer_wav(ruta: Path) -> bytes:
    with wave.open(str(ruta), "rb") as archivo:
        return archivo.readframes(archivo.getnframes())


def marca_de_tiempo() -> str:
    return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")


def guardar_cifras(orden: str, microfono: str, modelo: str, voz: str | None, cifras: dict) -> None:
    GRABACIONES.mkdir(exist_ok=True)
    ruta = GRABACIONES / f"{orden}-{modelo.replace(' y ', '-')}-{marca_de_tiempo()}.json"
    datos = {"fecha": datetime.now().isoformat(timespec="seconds"),
             "microfono": microfono, "modelo": modelo, "voz": voz, **cifras}
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Cifras guardadas en {ruta}")


# --- Órdenes ---

def microfonos(args) -> None:
    indice_wasapi, wasapi = _wasapi()
    predeterminado = wasapi["default_input_device"] if wasapi else sd.default.device[0]
    print("Micrófonos disponibles:")
    for i, dispositivo in enumerate(sd.query_devices()):
        if dispositivo["max_input_channels"] > 0 and (
                indice_wasapi is None or dispositivo["hostapi"] == indice_wasapi):
            marca = "  (el de Windows por defecto)" if i == predeterminado else ""
            print(f"  {i}: {dispositivo['name']}{marca}")
    print("Para usar otro, añade a la orden --entrada y su número.")


def voces(args) -> None:
    nombres = [ruta.stem for ruta in sorted(VOCES.glob("*.onnx"))]
    print("Preparando las voces...")
    audios = [(nombre, cargar_voz(nombre).sintetizar(FRASE_VOCES)) for nombre in nombres]
    with Audio(args.entrada, eco=False) as audio:
        for nombre, pcm in audios:
            print(f"Suena: {nombre}")
            audio.reproducir(pcm)
            pruebas.esperar_fin(audio, pcm)
            time.sleep(0.7)
    print("Para elegir una, añade --voz y su nombre. Ejemplo: --voz " + nombres[0])


def nombre(args) -> None:
    microfono = nombre_microfono(args.entrada)
    carpeta = GRABACIONES / f"nombre-{marca_de_tiempo()}"
    print(f"Micrófono: {microfono}")
    print("Vas a leer 20 frases, de una en una, con tu voz normal.")
    input("Pulsa Intro para empezar. ")
    todas = FRASES_CON_NOMBRE + FRASES_SIN_NOMBRE
    grabaciones = []
    carpeta.mkdir(parents=True)
    with Audio(args.entrada, eco=True) as audio, escuchar(audio) as escucha:
        for i, frase in enumerate(todas):
            oida = grabar_frase(escucha, f"{i + 1} de {len(todas)}", frase)
            con_nombre = i < len(FRASES_CON_NOMBRE)
            ruta = carpeta / f"{i + 1:02}-{'con' if con_nombre else 'sin'}.wav"
            guardar_wav(ruta, oida.audio)
            grabaciones.append((frase, con_nombre, ruta))
    print("\nYa está, no hace falta que hables más. Evaluando las grabaciones...")
    resultados = evaluar_nombre(grabaciones)
    guardar_cifras("nombre", microfono, " y ".join(MODELOS_OIDO), None,
                   {"grabaciones": carpeta.name, "resultados": resultados})


def evaluar_nombre(grabaciones: list[tuple[str, bool, Path]]) -> dict[str, dict]:
    """Pasa las mismas grabaciones (frase, si lleva el nombre, WAV) por cada modelo."""
    resultados = {}
    for modelo in MODELOS_OIDO:
        oido = Oido(modelo)
        oido.transcribir(leer_wav(grabaciones[0][2]))  # la primera vez es más lenta: no cuenta
        aciertos = falsas = 0
        segundos = 0.0
        fallos = []
        for frase, con_nombre, ruta in grabaciones:
            audio = leer_wav(ruta)
            antes = time.perf_counter()
            texto = oido.transcribir(audio)
            segundos += time.perf_counter() - antes
            reconocido = contiene_nombre(texto)
            aciertos += con_nombre and reconocido
            falsas += not con_nombre and reconocido
            if reconocido != con_nombre:
                fallos.append({"frase": frase, "oido": texto, "grabacion": ruta.name})
        del oido  # el siguiente modelo no debe cargarse con este en memoria

        con = sum(lleva for _, lleva, _ in grabaciones)
        cumplida = pruebas.meta_nueve_de_diez(aciertos, con)
        media = segundos / len(grabaciones)
        print(f"\nModelo {modelo}")
        print(f"  Nombre reconocido: {aciertos} de {con}")
        print(f"  Activaciones falsas: {falsas} de {len(grabaciones) - con}")
        print(f"  Tiempo por frase: {seg(media)}")
        for fallo in fallos:
            print(f"  Falló «{fallo['frase']}»: oyó «{fallo['oido']}»")
        print(f"  {veredicto(cumplida)} (al menos 9 de 10)")
        resultados[modelo] = {"aciertos": aciertos, "con_nombre": con, "falsas": falsas,
                              "sin_nombre": len(grabaciones) - con,
                              "segundos_por_frase": round(media, 3),
                              "fallos": fallos, "meta_cumplida": cumplida}
    return resultados


def eco(args) -> None:
    microfono = nombre_microfono(args.entrada)
    print(f"Micrófono: {microfono}\nPreparando el oído y la voz...")
    oido, voz = Oido(args.modelo), cargar_voz(args.voz)
    audios = [voz.sintetizar(frase) for frase in FRASES_ECO]
    print("Darchenco va a decir 10 frases, dos veces. Tú quédate callado hasta el final.")
    input("Pon el volumen de siempre y pulsa Intro para empezar. ")
    resultados = {}
    for clave, cancelar in (("con_cancelacion", True), ("sin_cancelacion", False)):
        print(f"\n{clave.replace('_cancelacion', ' cancelación de eco').capitalize()}")
        oidas = []
        with Audio(args.entrada, eco=cancelar) as audio, escuchar(audio) as escucha:
            for i, pcm in enumerate(audios, 1):
                print(f"  Frase {i} de {len(audios)}")
                audio.reproducir(pcm)
                pruebas.esperar_fin(audio, pcm)
                time.sleep(COLA_ECO)
                oidas += escucha.recoger()
        textos = [oido.transcribir(oida.audio) for oida in oidas]
        activaciones = sum(contiene_nombre(texto) for texto in textos)
        for texto in textos:
            print(f"  Oyó: {texto or '(nada)'}")
        print(f"  Frases oídas: {len(textos)}. Activaciones con el nombre: {activaciones}")
        resultados[clave] = {"frases_oidas": len(textos), "activaciones": activaciones,
                             "textos": textos}

    # Si sin cancelación no se activa, el micrófono no oía el altavoz: no demuestra nada.
    prueba_valida = resultados["sin_cancelacion"]["activaciones"] > 0
    cumplida = None
    if prueba_valida:
        cumplida = pruebas.meta_eco(resultados["con_cancelacion"]["activaciones"])
        print(f"\n{veredicto(cumplida)} (0 activaciones con cancelación)")
    else:
        print("\nPrueba no válida, repítela. Sin cancelación tampoco oyó su nombre:\n"
              "comprueba que las frases suenan por los altavoces y sube el volumen.")
    guardar_cifras("eco", microfono, args.modelo, args.voz,
                   {**resultados, "respuestas": len(audios), "meta_cumplida": cumplida,
                    "prueba_valida": prueba_valida})


def latencia(args) -> None:
    microfono = nombre_microfono(args.entrada)
    print(f"Micrófono: {microfono}")
    medidas = []
    with cliente_ollama() as cliente:
        oido, voz = preparar(args, cliente)
        print("Todo caliente: a partir de ahora se mide.")
        input("Harás 10 preguntas, esperando cada respuesta. Pulsa Intro para empezar. ")
        with Audio(args.entrada, eco=True) as audio, escuchar(audio) as escucha:
            for i, pregunta in enumerate(PREGUNTAS, 1):
                medida = None
                while medida is None:
                    oida = pedir_frase(escucha.esperar_frase, f"{i} de {len(PREGUNTAS)}",
                                       pregunta)
                    texto, medida = pruebas.contestar_midiendo(
                        oida, oido.transcribir, partial(responder, cliente=cliente),
                        voz.sintetizar, audio, print)
                    if medida is None:
                        print("  No hubo respuesta. Vamos a repetirla.")
                print(f"  Tardó {seg(medida.total)}: silencio {seg(medida.silencio)}, "
                      f"transcripción {seg(medida.transcripcion)}, IA {seg(medida.ia)}, "
                      f"voz {seg(medida.voz)}, salida {seg(medida.salida)}")
                medidas.append({"pregunta": pregunta, "oido": texto, **asdict(medida)})

    print("\nMedia de cada parte:")
    medias = {parte: sum(m[parte] for m in medidas) / len(medidas)
              for parte in ("silencio", "transcripcion", "ia", "voz", "salida", "total")}
    for parte, media in medias.items():
        etiqueta = {"transcripcion": "transcripción", "ia": "IA"}.get(parte, parte)
        print(f"  {etiqueta}: {seg(media)}")
    buenas = pruebas.a_tiempo(m["total"] for m in medidas)
    cumplida = pruebas.meta_nueve_de_diez(buenas, len(medidas))
    print(f"En 3 s o menos: {buenas} de {len(medidas)}")
    print(f"{veredicto(cumplida)} (al menos 9 de 10)")
    guardar_cifras("latencia", microfono, args.modelo, args.voz,
                   {"medidas": medidas, "medias": medias, "a_tiempo": buenas,
                    "meta_cumplida": cumplida})


def charla(args) -> None:
    print(f"Micrófono: {nombre_microfono(args.entrada)}")
    with cliente_ollama() as cliente:
        oido, voz = preparar(args, cliente)
        with Audio(args.entrada, eco=True) as audio, escuchar(audio) as escucha:
            conversacion = Conversacion(partial(responder, cliente=cliente), voz.sintetizar,
                                        audio, print)
            print("\nYa puedes hablar. Empieza con «Darchenco, ...».\n"
                  "Tras cada respuesta tienes 8 segundos para seguir sin decir su nombre.\n"
                  "Para callarlo: «Darchenco, para». Para terminar: «Adiós, Darchenco».\n")
            try:
                conversar(escucha, oido.transcribir, conversacion)
            finally:
                conversacion.callar()
                conversacion.esperar(2)
    print("Hasta luego, Luis.")


def conversar(escucha, transcribir, conversacion: Conversacion) -> None:
    """Atiende frases hasta que Luis se despide."""
    avisos = {Accion.IGNORAR: "  (no contesto)",
              Accion.CALLAR: "  (me callo)",
              Accion.ATENDER: "  (dime, te escucho)"}
    while True:
        conversacion.comprobar()
        oida = escucha.siguiente(0.2)
        if oida is None:
            continue
        texto = transcribir(oida.audio)
        print(f"Oigo: {texto or '(nada)'}")
        accion = conversacion.oir(texto, oida.inicio)
        if accion is Accion.SALIR:
            return
        if accion in avisos:
            print(avisos[accion])


# --- Línea de órdenes ---

ORDENES = {f.__name__: f for f in (microfonos, voces, nombre, eco, latencia, charla)}


class _Analizador(argparse.ArgumentParser):
    """argparse, pero con la ayuda y los errores en español."""

    def format_help(self) -> str:
        return AYUDA

    def error(self, message: str) -> None:
        self.exit(2, f"No entiendo esa orden.\n\n{AYUDA}")


def main(argumentos: list[str] | None = None) -> int:
    analizador = _Analizador()
    analizador.add_argument("orden", choices=ORDENES)
    analizador.add_argument("--entrada", type=int)
    analizador.add_argument("--modelo", choices=MODELOS_OIDO, default="base")
    analizador.add_argument("--voz", default="es_AR-daniela-high")
    args = analizador.parse_args(argumentos)
    try:
        ORDENES[args.orden](args)
    except (KeyboardInterrupt, EOFError):  # EOFError: Ctrl+Z o teclado cerrado
        print("\nPrueba interrumpida.")
    except CerebroNoDisponible as error:
        print(f"\n{error}. Comprueba que Ollama está abierto y repite la orden.")
        return 1
    except (MicrofonoNoDisponible, AltavozNoDisponible, FileNotFoundError, RuntimeError,
            sd.PortAudioError) as error:
        print(f"\n{error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
