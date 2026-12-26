"""Crea las imágenes del README a partir de los dibujos y las ventanas del programa.

    uv run python docs/crear_imagenes.py

No enseña nada en pantalla ni toca los ajustes de quien lo ejecuta.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

os.environ["DARCHENCO_DATOS"] = tempfile.mkdtemp()
os.environ["DARCHENCO_SIN_VOZ"] = "1"
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from PySide6.QtCore import QRect, Qt  # noqa: E402
from PySide6.QtGui import QColor, QPalette  # noqa: E402
from PySide6.QtWidgets import QApplication, QFrame  # noqa: E402

from darchenco.ajustes import Ajustes  # noqa: E402
from darchenco.globo import Globo  # noqa: E402
from darchenco.icono import ANIMACIONES, Icono  # noqa: E402
from darchenco.panel import Panel  # noqa: E402
from darchenco.razas import RAZAS  # noqa: E402

DIBUJOS = RAIZ / "darchenco" / "dibujos"
SALIDA = Path(__file__).with_name("imagenes")
TIEMPOS = json.loads((DIBUJOS / "animaciones.json").read_text("utf-8"))
LADO = 48
CIELO, SUELO, HIERBA = "#23304d", "#3a2a24", "#5b8c4a"
CREMA, TINTA, SUAVE, NARANJA = "#fff8e7", "#2a1d18", "#6b554a", "#ffad42"


def letra(tamano, negrita=False):
    return ImageFont.truetype("segoeuib.ttf" if negrita else "segoeui.ttf", tamano)


def cuadros(raza, color, estado, escala):
    tira = Image.open(DIBUJOS / raza / color / f"{estado}.png").convert("RGBA")
    return [tira.crop((x, 0, x + LADO, LADO)).resize((LADO * escala,) * 2, Image.Resampling.NEAREST)
            for x in range(0, tira.width, LADO)]


def en_el_momento(lista, estado, ms):
    datos = TIEMPOS[estado]
    vuelta = datos["ms"] * len(lista) + (0 if datos["repite"] else 1000)
    return lista[min(ms % vuelta // datos["ms"], len(lista) - 1)]


def guardar_gif(nombre, imagenes, paso):
    # Una paleta común evita que los colores parpadeen entre fotogramas.
    paleta = imagenes[0].quantize(128, dither=Image.Dither.NONE)
    primera, *resto = [i.quantize(palette=paleta, dither=Image.Dither.NONE) for i in imagenes]
    primera.save(SALIDA / nombre, save_all=True, append_images=resto, duration=paso, loop=0,
                 optimize=True)


def escenario(ancho, alto, suelo):
    imagen = Image.new("RGB", (ancho, alto), CIELO)
    pincel = ImageDraw.Draw(imagen)
    for i in range(46):  # estrellas siempre en el mismo sitio
        x, y = (i * 197 + 31) % ancho, (i * 89 + 17) % (alto - suelo - 60)
        pincel.rectangle((x, y, x + 2, y + 2), fill="#cdd8f0" if i % 3 else NARANJA)
    pincel.rectangle((0, alto - suelo, ancho, alto), fill=SUELO)
    pincel.rectangle((0, alto - suelo, ancho, alto - suelo + 8), fill=HIERBA)
    return imagen


def portada():
    ancho, alto, suelo, escala = 1200, 420, 48, 3
    fondo = escenario(ancho, alto, suelo)
    pincel = ImageDraw.Draw(fondo)
    pincel.text((ancho // 2, 96), "DARCHENCO", CREMA, letra(92, True), anchor="mm")
    pincel.text((ancho // 2, 172), "El perrito que vive en tu escritorio y te escucha", NARANJA,
                letra(30), anchor="mm")
    perros = [("shiba", "naranja"), ("husky", "gris"), ("corgi", "tricolor"), ("pug", "arena"),
              ("dalmata", "manchas_negras"), ("golden", "dorado"), ("rottweiler", "negro_y_caoba"),
              ("salchicha", "rojizo")]
    tiras = [cuadros(*p, "caminar", escala) for p in perros]
    hueco, pasos, mata = ancho // len(perros), 8, 80
    imagenes = []
    for n in range(pasos):
        # Andan en su sitio y lo que corre es el suelo: así el GIF se repite sin saltos.
        imagen = fondo.copy()
        pincel = ImageDraw.Draw(imagen)
        for x in range(-n * mata // pasos, ancho, mata):
            pincel.rectangle((x, alto - suelo - 6, x + 8, alto - suelo), fill=HIERBA)
            pincel.rectangle((x + 34, alto - suelo + 22, x + 46, alto - suelo + 27), fill="#57473f")
        for i, tira in enumerate(tiras):
            cuadro = tira[(n + 3 * i) % len(tira)]
            imagen.paste(cuadro, (i * hueco + (hueco - cuadro.width) // 2,
                                  alto - suelo - cuadro.height + 4), cuadro)
        imagenes.append(imagen)
    guardar_gif("portada.gif", imagenes, 100)


def razas():
    columnas, celda, alto_celda, escala = 4, 290, 236, 3
    filas = -(-len(RAZAS) // columnas)
    imagen = Image.new("RGB", (columnas * celda + 20, filas * alto_celda + 20), CREMA)
    pincel = ImageDraw.Draw(imagen)
    for n, raza in enumerate(RAZAS.values()):
        x, y = 10 + n % columnas * celda, 10 + n // columnas * alto_celda
        pincel.rounded_rectangle((x + 6, y + 6, x + celda - 6, y + alto_celda - 6), 10, "#fffdf6",
                                 "#dccbb0", 2)
        dibujo = cuadros(raza.id, next(iter(raza.colores)), "quieto", escala)[0]
        imagen.paste(dibujo, (x + (celda - dibujo.width) // 2, y + 12), dibujo)
        nombre = letra(19 if len(raza.nombre) > 20 else 22, True)
        pincel.text((x + celda // 2, y + 172), raza.nombre, TINTA, nombre, anchor="mm")
        colores = " · ".join(raza.colores.values())
        pincel.text((x + celda // 2, y + 202), colores, SUAVE,
                    letra(12 if len(colores) > 38 else 14), anchor="mm")
    imagen.save(SALIDA / "razas.png", optimize=True)


def animaciones():
    columnas, celda, alto_celda, escala = 5, 176, 186, 3
    estados = [str(e) for e in ANIMACIONES]
    nombres = dict(zip(estados, ANIMACIONES.values()))
    filas = -(-len(estados) // columnas)
    fondo = Image.new("RGB", (columnas * celda + 20, filas * alto_celda + 20), "#cfe0e8")
    pincel = ImageDraw.Draw(fondo)
    tiras = {}
    for n, estado in enumerate(estados):
        x, y = 10 + n % columnas * celda, 10 + n // columnas * alto_celda
        pincel.text((x + celda // 2, y + 164), nombres[estado], TINTA, letra(17, True), anchor="mm")
        tiras[estado] = ((x + (celda - LADO * escala) // 2, y + 6),
                         cuadros("shiba", "naranja", estado, escala))
    imagenes = []
    for ms in range(0, 4800, 100):
        imagen = fondo.copy()
        for estado, (sitio, lista) in tiras.items():
            cuadro = en_el_momento(lista, estado, ms)
            imagen.paste(cuadro, sitio, cuadro)
        imagenes.append(imagen)
    guardar_gif("animaciones.gif", imagenes, 100)


def de_qt(pixmap, nombre):
    pixmap.save(str(SALIDA / nombre))
    return Image.open(SALIDA / nombre).convert("RGBA")


def globo(texto):
    burbuja = Globo()
    burbuja.setAttribute(Qt.WA_DontShowOnScreen)
    burbuja.decir(texto, QRect(400, 500, 144, 144), QRect(0, 0, 1000, 800))
    imagen = de_qt(burbuja.grab(), "_globo.png")
    burbuja.hide()
    return imagen


def conversacion():
    """El perrito con su globo en los tres momentos de una conversación."""
    ancho, alto, suelo, escala = 1200, 330, 44, 3
    imagen = escenario(ancho, alto, suelo)
    pincel = ImageDraw.Draw(imagen)
    escenas = [("escuchar", "«Pon un temporizador de 10 minutos»", None),
               ("pensar", "Entiende la orden", None),
               ("hablar", "Responde con voz y globo", "Temporizador de 10 minutos.")]
    for n, (estado, pie, dice) in enumerate(escenas):
        centro = ancho // 6 * (2 * n + 1)
        dibujo = cuadros("shiba", "naranja", estado, escala)[1]
        arriba = alto - suelo - dibujo.height + 4
        imagen.paste(dibujo, (centro - dibujo.width // 2, arriba), dibujo)
        pincel.text((centro, 34), pie, CREMA, letra(17, True), anchor="mm")
        if dice:
            burbuja = globo(dice)
            imagen.paste(burbuja, (centro - burbuja.width // 2, arriba - burbuja.height + 14), burbuja)
    imagen.save(SALIDA / "conversacion.png", optimize=True)
    (SALIDA / "_globo.png").unlink()


def ventanas(app):
    """La ventana de ajustes por secciones y el menú del icono, tal como los pinta el programa."""
    app.setStyle("windowsvista")
    paleta = QPalette()
    for papel, color in ((QPalette.Window, "#fdfaf3"), (QPalette.Base, "#ffffff"),
                         (QPalette.Button, "#f3ecdd"), (QPalette.WindowText, TINTA),
                         (QPalette.Text, TINTA), (QPalette.ButtonText, TINTA),
                         (QPalette.PlaceholderText, "#8a7a6d"), (QPalette.Highlight, "#c2560c"), (QPalette.HighlightedText, "#ffffff")):
        paleta.setColor(papel, QColor(color))
    app.setPalette(paleta)
    panel = Panel(Ajustes(ciudad="Bogotá", nombres={"shiba": "Canela"}), ("shiba", "naranja"))
    panel.modelo.clear()  # los modelos instalados en este PC no interesan a nadie
    panel.modelo.addItem("qwen3.5:4b")
    panel.inicio.setChecked(False)
    panel.setAttribute(Qt.WA_DontShowOnScreen)
    panel.resize(680, 1500)
    panel.show()
    app.processEvents()
    contenido = panel.contenido
    rayas = [r.mapTo(contenido, r.rect().center()).y()
             for r in contenido.findChildren(QFrame, options=Qt.FindDirectChildrenOnly)
             if r.frameShape() == QFrame.HLine]
    cortes = [0, *sorted(rayas), contenido.height()]
    nombres = ("ajustes-perro", "ajustes-perrito", "ajustes-asistente", "ajustes-sistema")
    foto = contenido.grab()
    escala = foto.devicePixelRatio()
    for nombre, arriba, abajo in zip(nombres, cortes, cortes[1:]):
        if nombre == nombres[-1]:
            abajo = min(abajo, arriba + 110)
        trozo = foto.copy(QRect(0, round((arriba + 3) * escala), foto.width(),
                                round((abajo - arriba - 6) * escala)))
        trozo.save(str(SALIDA / f"{nombre}.png"))
    panel.hide()

    icono = Icono()
    icono.poner_cara("shiba", "naranja")
    icono.refrescar(True, False, False, True, False, False)
    icono.microfono.setChecked(True)
    icono.voz.setChecked(True)
    icono.menu.setAttribute(Qt.WA_DontShowOnScreen)
    icono.menu.adjustSize()
    icono.menu.grab().save(str(SALIDA / "menu.png"))


if __name__ == "__main__":
    SALIDA.mkdir(parents=True, exist_ok=True)
    app = QApplication(sys.argv)
    portada()
    razas()
    animaciones()
    conversacion()
    ventanas(app)
    for archivo in sorted(SALIDA.iterdir()):
        print(archivo.name, archivo.stat().st_size // 1024, "KB")
