import json

import httpx
import pytest

from cerebro import (INSTRUCCION, URL_OLLAMA, CerebroNoDisponible, cortar_oraciones,
                     responder)

MENSAJES = [{"role": "user", "content": "Hola"}]


def cliente(manejador) -> httpx.Client:
    """Cliente cuyas peticiones atiende `manejador`, sin red."""
    return httpx.Client(base_url=URL_OLLAMA, transport=httpx.MockTransport(manejador))


def flujo(*objetos: dict) -> httpx.Response:
    """Respuesta por partes como la de Ollama: un JSON por línea."""
    return httpx.Response(200, text="".join(json.dumps(o) + "\n" for o in objetos))


def parte(texto: str, fin: bool = False) -> dict:
    return {"message": {"role": "assistant", "content": texto}, "done": fin}


def test_corta():
    assert list(cortar_oraciones(["Hola, Lu", "is. ¿Todo", " bien? Aquí", " estoy"])) == \
        ["Hola, Luis.", "¿Todo bien?", "Aquí estoy"]


def test_no_corta_decimales():
    assert list(cortar_oraciones(["Son 3.5 gigas. Listo."])) == ["Son 3.5 gigas.", "Listo."]
    assert list(cortar_oraciones(["Son 3.", "5 gigas."])) == ["Son 3.5 gigas."]


def test_entrega_cada_oracion_sin_esperar_al_final():
    pedidos = []

    def trozos():
        for trozo in ["¡Guau!", " Claro…", "\n", "Voy"]:
            pedidos.append(trozo)
            yield trozo

    oraciones = cortar_oraciones(trozos())
    assert next(oraciones) == "¡Guau!"
    assert pedidos == ["¡Guau!", " Claro…"]
    assert next(oraciones) == "Claro…"
    assert pedidos == ["¡Guau!", " Claro…", "\n"]
    assert list(oraciones) == ["Voy"]


def test_sin_oraciones_vacias():
    assert list(cortar_oraciones([])) == []
    assert list(cortar_oraciones(["", "  ", "\n"])) == []
    assert list(cortar_oraciones(["Ya.  ", "  \n\n", "Fin.\n"])) == ["Ya.", "Fin."]


def test_devuelve_los_fragmentos_tal_como_llegan():
    def ollama(peticion):
        return flujo(parte("Ho"), parte("la, Lu"), parte("is. "), parte("", fin=True))

    assert list(responder(MENSAJES, cliente(ollama))) == ["Ho", "la, Lu", "is. "]


def test_sin_tools():
    enviadas = []

    def ollama(peticion):
        enviadas.append(peticion)
        return flujo(parte("Hola.", fin=True))

    list(responder(MENSAJES, cliente(ollama)))

    assert str(enviadas[0].url) == "http://127.0.0.1:11434/api/chat"
    cuerpo = json.loads(enviadas[0].content)
    assert cuerpo["model"] == "dolphin3"
    assert cuerpo["stream"] is True
    assert cuerpo["options"]["num_ctx"] == 4096
    assert cuerpo["keep_alive"] == "30m"
    assert "tools" not in cuerpo
    assert cuerpo["messages"] == [{"role": "system", "content": INSTRUCCION}, *MENSAJES]
    assert MENSAJES == [{"role": "user", "content": "Hola"}]


@pytest.mark.parametrize("fallo", [httpx.ConnectError, httpx.ConnectTimeout,
                                   httpx.ReadTimeout, httpx.RemoteProtocolError])
def test_ollama_cerrado(fallo):
    def ollama(peticion):
        raise fallo("sin conexión", request=peticion)

    with pytest.raises(CerebroNoDisponible, match="^Ollama no está abierto$"):
        list(responder(MENSAJES, cliente(ollama)))


def test_error_http_con_el_texto_de_ollama():
    def ollama(peticion):
        return httpx.Response(404, json={"error": "model 'dolphin3' not found"})

    with pytest.raises(CerebroNoDisponible,
                       match="Ollama respondió con un error 404: model 'dolphin3' not found"):
        list(responder(MENSAJES, cliente(ollama)))


def test_error_http_sin_json():
    def ollama(peticion):
        return httpx.Response(500, text="fallo interno")

    with pytest.raises(CerebroNoDisponible, match="error 500: fallo interno"):
        list(responder(MENSAJES, cliente(ollama)))


def test_error_dentro_del_flujo():
    def ollama(peticion):
        return flujo(parte("Ho"), {"error": "out of memory"})

    fragmentos = responder(MENSAJES, cliente(ollama))
    assert next(fragmentos) == "Ho"
    with pytest.raises(CerebroNoDisponible, match="Ollama falló al contestar: out of memory"):
        next(fragmentos)
