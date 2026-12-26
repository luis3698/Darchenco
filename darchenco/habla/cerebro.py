"""Pedir la respuesta a Dolphin3 por Ollama y cortarla en oraciones."""
import json
import re
from collections.abc import Iterable, Iterator
from datetime import datetime

import httpx

URL_OLLAMA = "http://127.0.0.1:11434"  # base_url del cliente que recibe `responder`
MODELO = "dolphin3"
NUM_CTX = 4096
SIGUE_CARGADO = "5m"  # después libera la gráfica, para los juegos
INSTRUCCION = (
    "Eres un asistente de voz para el PC de Luis y te llamas Darchenco. Responde en español "
    "directo y exacto a lo que te preguntan, con amabilidad y un toque de humor. Tus respuestas "
    "se leen en voz alta: una o dos frases cortas, sin emojis, listas ni símbolos. Si no sabes "
    "algo, dilo."
)

def instruccion() -> str:
    return (f"{INSTRUCCION} No inventes datos del PC, del clima ni de internet, y no digas que "
            f"has hecho algo que no has hecho. Ahora es {datetime.now():%d/%m/%Y %H:%M}.")


# Solo con espacio detrás, para no partir "3.5".
FIN_DE_ORACION = re.compile(r"(?<=[.?!…])\s+")


class CerebroNoDisponible(Exception):
    """Ollama no puede contestar; el mensaje dice por qué, en español."""


def cortar_oraciones(trozos: Iterable[str]) -> Iterator[str]:
    """Junta los fragmentos y entrega cada oración en cuanto se sabe que acabó."""
    pendiente = ""
    for trozo in trozos:
        *acabadas, pendiente = FIN_DE_ORACION.split(pendiente + trozo)
        for oracion in acabadas:
            if oracion.strip():
                yield oracion.strip()
    if pendiente.strip():
        yield pendiente.strip()


def responder(mensajes: list[dict], cliente: httpx.Client,
              modelo: str = MODELO) -> Iterator[str]:
    """Fragmentos de la respuesta según los va generando Ollama.

    `mensajes` lleva solo los turnos de usuario y asistente.
    """
    peticion = {
        "model": modelo,
        "messages": [{"role": "system", "content": instruccion()}, *mensajes],
        "stream": True,
        "keep_alive": SIGUE_CARGADO,
        "options": {"num_ctx": NUM_CTX, "temperature": 0.6},
    }
    if not modelo.startswith("dolphin"):
        peticion["think"] = False  # pensar en voz baja tarda demasiado para conversar
    try:
        with cliente.stream("POST", "/api/chat", json=peticion) as respuesta:
            if respuesta.is_error:
                respuesta.read()
                raise CerebroNoDisponible(
                    f"Ollama respondió con un error {respuesta.status_code}: "
                    f"{_texto_del_error(respuesta)}")
            for linea in respuesta.iter_lines():
                if not linea:
                    continue
                datos = json.loads(linea)
                if "error" in datos:
                    raise CerebroNoDisponible(f"Ollama falló al contestar: {datos['error']}")
                fragmento = datos.get("message", {}).get("content")
                if fragmento:
                    yield fragmento
    except (httpx.NetworkError, httpx.TimeoutException, httpx.RemoteProtocolError) as error:
        raise CerebroNoDisponible("Ollama no está abierto") from error
    except httpx.HTTPError as error:
        raise CerebroNoDisponible(f"Error al hablar con Ollama: {error}") from error


def _texto_del_error(respuesta: httpx.Response) -> str:
    """Lo que dice Ollama del fallo: el campo "error" o, si no es JSON, el cuerpo."""
    try:
        return respuesta.json()["error"]
    except (ValueError, KeyError, TypeError):
        return respuesta.text
