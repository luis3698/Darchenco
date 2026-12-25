import json
from pathlib import Path
import pytest
from PIL import Image
from darchenco.dibujos.razas import RAZAS
from darchenco.estados import Estado

D = Path("darchenco/dibujos")
PERROS = [(nombre, color) for nombre, raza in RAZAS.items() for color in raza.colores]

@pytest.mark.parametrize("raza, color", PERROS)
@pytest.mark.parametrize("estado", list(Estado))
def test_tira_valida(raza, color, estado):
    datos = json.loads((D / "animaciones.json").read_text("utf-8"))[estado.value]
    tira = Image.open(D / raza / color / f"{estado.value}.png")
    assert tira.mode == "RGBA"
    assert tira.size == (48 * datos["fotogramas"], 48)
    assert {valor for _, valor in tira.getchannel("A").getcolors()} == {0, 255}
    assert len(tira.getcolors(maxcolors=99999)) <= 17

@pytest.mark.parametrize("raza, color", PERROS)
@pytest.mark.parametrize("estado", [e for e in Estado if e not in (Estado.SALTAR, Estado.CAER, Estado.COLGADO)])
def test_patas_en_el_suelo(raza, color, estado):
    tira = Image.open(D / raza / color / f"{estado.value}.png")
    for i in range(tira.width // 48):
        assert tira.crop((i * 48, 0, i * 48 + 48, 48)).getchannel("A").getbbox()[3] == 48
