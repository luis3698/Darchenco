"""Modelos en línea gratuitos que hablan el formato de OpenAI, y sus claves."""
import json

import httpx

from darchenco.ajustes import carpeta_datos
from darchenco.habla.cerebro import CerebroNoDisponible, instruccion

# Clave del preajuste: nombre, dirección y modelo.
PROVEEDORES = {
    "groq": ("Groq", "https://api.groq.com/openai/v1", "openai/gpt-oss-120b"),
    "gemini": ("Google Gemini", "https://generativelanguage.googleapis.com/v1beta/openai",
               "gemini-flash-latest"),
    "openrouter": ("OpenRouter", "https://openrouter.ai/api/v1", "openrouter/free"),
}
ARCHIVO = "claves.json"


def claves() -> dict:
    try:
        datos = json.loads((carpeta_datos() / ARCHIVO).read_text(encoding="utf-8"))
        return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError):
        return {}


def guardar_clave(proveedor: str, clave: str) -> None:
    datos = claves() | {proveedor: clave.strip()}
    carpeta_datos().mkdir(parents=True, exist_ok=True)
    (carpeta_datos() / ARCHIVO).write_text(json.dumps(datos), encoding="utf-8")


def responder(mensajes, proveedor: str, clave: str, cliente: httpx.Client):
    _, url, modelo = PROVEEDORES[proveedor]
    peticion = {"model": modelo, "stream": True,
                "messages": [{"role": "system", "content": instruccion()}, *mensajes]}
    try:
        with cliente.stream("POST", f"{url}/chat/completions", json=peticion,
                            headers={"Authorization": f"Bearer {clave}"}) as respuesta:
            if respuesta.is_error:
                raise CerebroNoDisponible(f"El servicio respondió {respuesta.status_code}")
            for linea in respuesta.iter_lines():
                if not linea.startswith("data:") or linea.endswith("[DONE]"):
                    continue
                opciones = json.loads(linea[5:]).get("choices") or [{}]
                if fragmento := opciones[0].get("delta", {}).get("content"):
                    yield fragmento
    except (httpx.HTTPError, ValueError) as error:
        raise CerebroNoDisponible(f"Sin conexión: {error}") from error
