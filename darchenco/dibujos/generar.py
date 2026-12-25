"""Crea los dibujos del perrito: una tira PNG por raza, color y estado, y `animaciones.json`.

    python -m darchenco.dibujos.generar [--muestra RUTA]

Aquí están las posturas, los gestos y los tiempos comunes. La forma de cada raza está en
`piezas.py` y las herramientas de dibujo, en `trazo.py`.
"""

import argparse
import json
import math
from dataclasses import replace
from pathlib import Path

from PIL import Image

from darchenco.dibujos.muestra import guardar_muestra
from darchenco.dibujos.piezas import PIEZAS, Piezas
from darchenco.dibujos.trazo import Sitio, contorno, mapa, plano, poner, recortar, volumen
from darchenco.estados import Estado

LADO = 48
SUELO = LADO - 2  # última fila de relleno; debajo solo va el borde
PISADA = 44.6     # altura del centro de un pie apoyado
EJE_AIRE = (20, 30)  # centro sobre el que gira el cuerpo en el aire
PELLIZCO = (17, 4)   # por donde lo sujeta el ratón
CARPETA = Path(__file__).parent

# --- Rasgos y símbolos comunes a todas las razas -----------------------------

OJOS = {  # el cercano y el lejano, algo más estrecho
    "abiertos": ([".kkk.", "kddkk", "kdkkk", "kkkkk", "kkkdk", ".kkk."],
                 [".kk.", "kdkk", "kdkk", "kkkk", "kkdk", ".kk."]),
    "medio": ([".....", ".....", ".kkk.", "kdkkk", "kkkkk", ".kkk."],
              ["....", "....", ".kk.", "kdkk", "kkkk", ".kk."]),
    "cerrados": ([".....", ".....", ".....", "k...k", ".kkk."],
                 ["....", "....", "....", "k..k", ".kk."]),
    "felices": ([".....", ".kkk.", "kkkkk", "k...k"], ["....", ".kk.", "kkkk", "k..k"]),
    "arriba": ([".kkk.", "kkddk", "kkkdk", "kkkkk", "ddkdd", ".ddd."],
               [".kk.", "kkdk", "kkkk", "kkkk", "dkkd", ".dd."]),
    "grandes": ([".kkkk.", "kddddk", "kddddk", "kdkkdk", "kdkkdk", "kddddk", ".kkkk."],
                [".kkk.", "kdddk", "kdddk", "kdkdk", "kdkdk", "kdddk", ".kkk."]),
    "aburridos": ([".....", "KKKKK", "kkkkk", "kdkkd", ".kkk."],
                  ["....", "KKKK", "kkkk", "kdkd", ".kk."]),
}

BOCAS = {
    "cerrada": ["....K..", "K...K.K", ".KKK.K."],
    "abierta": ["....K..", "kkkkkk.", ".kppk..", "..kk..."],
    "grande": ["kkkkkk.", "kkkkkk.", "kppppk.", ".kppk.."],
    "lengua": ["kkkkkkk", ".kkkkk.", "..kppp.", "...ppp.", "...pp.."],
    "recta": [".......", "..KKKK."],
    "torcida": ["....KK.", ".KKK..."],
}

NARIZ = ["kkkk", "kdkk", ".kk."]
GAFAS = (["kkkkkkk", "kGGGGGk", "kGGGGGk", "kGGGGGk", "kGGGGGk", "kGGGGGk", "kkkkkkk"],
         ["kkkkkk", "kGGGGk", "kGGGGk", "kGGGGk", "kGGGGk", "kGGGGk", "kkkkkk"])
CHAPA = [".kk.", "kdYk", "kYYk", ".kk."]

INTERROGACION = [".ddd.", "dd.dd", "...dd", "..dd.", "..dd.", ".....", "..dd."]
PUNTO = ["dd", "dd"]
ZETA = ["dddddd", "...dd.", "..dd..", ".dd...", "dddddd"]
ZETA_PEQUEÑA = ["dddd", "..d.", ".d..", "dddd"]


def articular(cadera, tobillo, huesos, codo):
    """Punto donde se dobla la pata para que sus dos huesos lleguen de la cadera al tobillo."""
    (x, y), (a, b) = cadera, huesos
    dx, dy = tobillo[0] - x, tobillo[1] - y
    lejos = max(abs(a - b) + 0.01, min(math.hypot(dx, dy), a + b - 0.01))
    angulo = math.atan2(dy, dx) + codo * math.acos((a * a + lejos * lejos - b * b)
                                                   / (2 * a * lejos))
    return x + a * math.cos(angulo), y + a * math.sin(angulo)


# --- Posturas ----------------------------------------------------------------

class Perro:
    """Monta las piezas de una raza en las posturas comunes."""

    def __init__(self, piezas: Piezas):
        self.piezas = piezas
        self.sombra = piezas.pelajes["base"][0]  # separa las partes de un mismo color
        self.bordes = {letra: self.sombra if tono > 1 else "K"
                       for pelo in piezas.pelajes.values() for tono, letra in enumerate(pelo)}

    def terminar(self, cuadro, *simbolos):
        """Pone el borde al perro y, aparte, a los símbolos que lo acompañan."""
        cuadro = contorno(cuadro, self.bordes)
        for simbolo in simbolos:
            cuadro = contorno(simbolo, {}) | cuadro
        return cuadro

    def cuerpo(self, cuerpo, sitio=Sitio(), suave=3):
        return volumen(cuerpo.formas, self.piezas.pelajes, sitio, cuerpo.manchas,
                       cuerpo.mechones, suave)

    def sitio_cabeza(self, x, y, giro=0.0, espejo=False):
        return Sitio(x, y, giro, self.piezas.cabeza.eje, espejo)

    def cabeza(self, sitio, ojos="abiertos", boca="cerrada", orejas="normal", mira=(0, 0),
               gafas=None):
        """`mira` desplaza los rasgos y `gafas` es la columna del brillo del cristal."""
        cabeza = self.piezas.cabeza
        cara = self.cuerpo(cabeza.cuerpo, sitio)
        formas = [plano(letra, puntos, sitio)
                  for oreja in reversed(cabeza.orejas[orejas]) for letra, puntos in oreja]

        def rasgo(filas, punto, dx=0, dy=0):
            """Pone un rasgo centrado en ese punto, sin deformarlo al ladear la cabeza."""
            x, y = sitio.pixel(punto[0] + mira[0], punto[1] + mira[1])
            if sitio.espejo:
                filas = [fila[::-1] for fila in filas]
                dx = -dx
            cara.update(mapa(filas, x + dx - len(filas[0]) // 2, y + dy))

        if cabeza.orejas_delante:
            for forma in formas:
                poner(cara, forma, self.sombra)
        else:
            atras = {}
            for forma in formas:
                atras |= forma
            cara = atras | cara
        for punto in cabeza.rubor:
            rasgo(["pp"], punto)
        for punto in cabeza.cejas:
            rasgo(["dd"], punto)
        rasgo(NARIZ, cabeza.nariz)
        rasgo(BOCAS[boca], cabeza.boca)
        if gafas is None:
            for filas, punto in zip(OJOS[ojos], cabeza.ojos):
                rasgo(filas, punto)
        else:
            for cristal, punto, dx in zip(GAFAS, cabeza.ojos, (-1, 0)):
                rasgo(cristal, punto, dx)
                rasgo(["kk"] * 3, punto, dx, 2)
                rasgo(["d"], punto, dx + gafas, 1)
                rasgo(["d"], punto, dx + gafas - 1, 2)
            rasgo(["kkkk"], cabeza.ojos[0], -6, 2)  # patilla
            rasgo(["k"], cabeza.ojos[0], 3, 2)      # puente
        return cara

    def collar(self, sitio, chapa=2):
        """Collar que asoma bajo la cabeza puesta en ese sitio; `chapa` es lo que se aparta esta."""
        cx, cy, rx, ry = self.piezas.cabeza.collar
        banda = volumen([(cx, cy, rx, ry)], {"base": "TTTTT"}, sitio, suave=1)
        canto = {(x, y): "t" for x, y in banda if (x, y + 1) not in banda}
        x, y = sitio.pixel(cx + chapa, cy + ry - 2)
        return banda | canto | mapa(CHAPA, x, y)

    def poner_cabeza(self, cuadro, sitio, **gesto):
        poner(cuadro, self.collar(sitio), "K")
        poner(cuadro, self.cabeza(sitio, **gesto), "K")

    def pata(self, cual, cadera, pie, pisa=True):
        """Pata que va de la cadera al pie; si no pisa, se estira hacia él."""
        lejana = cual.endswith("lejana")
        medidas = self.piezas.trasera if cual.startswith("trasera") else self.piezas.delantera
        r_cadera, r_rodilla, r_tobillo, r_pie = medidas.radios
        (x, y), (px, py) = cadera, pie
        if pisa:
            tobillo = px + medidas.tobillo[0], py + medidas.tobillo[1]
            punta = px + r_pie, py + 0.3
        else:
            lejos = math.hypot(px - x, py - y) or 1
            tobillo = pie
            punta = px + (px - x) / lejos, py + (py - y) / lejos
        rodilla = articular(cadera, tobillo, medidas.huesos, medidas.codo)
        formas = ((x, y, r_cadera, *rodilla, r_rodilla), (*rodilla, r_rodilla, *tobillo, r_tobillo),
                  (*tobillo, r_tobillo, px, py, r_pie), (px, py, r_pie, *punta, r_pie * 0.9))
        calcetin = medidas.calcetin
        return volumen(formas, self.piezas.pelajes_lejanos if lejana else self.piezas.pelajes,
                       manchas=[("claro", (px, py, calcetin, calcetin))] if calcetin else (),
                       suave=1)

    def poner_pata(self, cuadro, cual, cadera, pie, pisa=True, desde=None):
        """Las lejanas van detrás del cuerpo; las cercanas nacen de él sin borde."""
        pata = recortar(self.pata(cual, cadera, pie, pisa), SUELO)
        if cual.endswith("lejana"):
            poner(cuadro, pata, "k")
        else:
            poner(cuadro, pata, self.sombra, cadera[1] + 1 if desde is None else desde)

    def de_pie(self, dy=0, pasos=((0, 0),) * 4, cola_dy=0, cabeza_dy=0, vaiven=0.0, giro=0.0,
               espejo=False, **gesto):
        """A cuatro patas; `gesto` va a `cabeza`.

        `pasos` es (avance, alzada) de: trasera cercana, delantera cercana, trasera lejana,
        delantera lejana.
        """
        postura, alcance = self.piezas.posturas["de_pie"], self.piezas.alcance

        def pisar(cual, paso):
            x, y, pie = postura.patas[cual]
            self.poner_pata(cuadro, cual, (x, y + dy),
                            (pie + paso[0] * alcance, PISADA - paso[1] * alcance))

        tras, dela, tras_lejos, dela_lejos = pasos
        x, y = postura.cola
        cuadro = self.cuerpo(self.piezas.cola, Sitio(x, y + dy + cola_dy, vaiven), suave=1)
        pisar("trasera_lejana", tras_lejos)
        pisar("delantera_lejana", dela_lejos)
        poner(cuadro, self.cuerpo(postura.tronco, Sitio(0, dy)), "K")
        pisar("delantera", dela)
        pisar("trasera", tras)
        x, y = postura.cabeza
        self.poner_cabeza(cuadro, self.sitio_cabeza(x, y + dy + cabeza_dy, giro, espejo), **gesto)
        return cuadro

    def en_el_aire(self, nombre, giro, delanteras, traseras, vaiven=0.0, cabeza_giro=0.0,
                   **gesto):
        """Sin suelo, con el morro hacia arriba si `giro` es negativo.

        Cada pata, primero la cercana, es (dx, dy) del pie respecto a su nacimiento.
        """
        postura, alcance = self.piezas.posturas[nombre], self.piezas.alcance
        sitio = Sitio(giro=giro, eje=EJE_AIRE)

        def estirar(cual, pie):
            x, y, _ = postura.patas[cual]
            x, y = sitio.punto(x, y)
            self.poner_pata(cuadro, cual, (x, y), (x + pie[0] * alcance, y + pie[1] * alcance),
                            pisa=False, desde=-99 if nombre == "panza_arriba" else None)

        cola = sitio.pixel(*postura.cola)
        cuadro = self.cuerpo(self.piezas.cola, Sitio(*cola, giro + vaiven), suave=1)
        estirar("trasera_lejana", traseras[1])
        estirar("delantera_lejana", delanteras[1])
        poner(cuadro, self.cuerpo(postura.tronco, sitio), "K")
        estirar("trasera", traseras[0])
        estirar("delantera", delanteras[0])
        # La cabeza sube o baja con el cuello, pero no se deforma ni gira con él.
        ex, ey = self.piezas.cabeza.eje
        x, y = postura.cabeza
        x, y = sitio.pixel(x + ex, y + ey)
        self.poner_cabeza(cuadro, self.sitio_cabeza(x - ex, y - ey, cabeza_giro), **gesto)
        return cuadro

    def ovillo(self, respira=0):
        """Enroscado, con la cola por delante del hocico."""
        postura = self.piezas.posturas["ovillo"]
        cuadro = recortar(self.cuerpo(postura.tronco, Sitio(0, -respira)), SUELO)
        sitio = self.sitio_cabeza(*postura.cabeza, giro=-0.12, espejo=True)
        nuca = replace(sitio, dx=sitio.dx + 7, dy=sitio.dy - 6)
        poner(cuadro, recortar(self.collar(nuca, -6), SUELO), "K")
        poner(cuadro, recortar(self.cabeza(sitio, ojos="cerrados"), SUELO), "K")
        poner(cuadro, recortar(self.cuerpo(postura.rabo, suave=1), SUELO), "K")
        return cuadro

    def en_vilo(self, giro):
        """Cogido por el pellejo de la nuca; `giro` es lo que se ha balanceado."""
        postura, alcance = self.piezas.posturas["en_vilo"], self.piezas.alcance
        sitio = Sitio(giro=giro, eje=PELLIZCO)

        def colgar(cual, pie):
            x, y, _ = postura.patas[cual]
            x, y = sitio.punto(x, y)
            self.poner_pata(cuadro, cual, (x, y), (x + pie[0] * alcance, y + pie[1] * alcance),
                            pisa=False)

        cuadro = {}
        colgar("trasera_lejana", (6, 8))
        colgar("delantera_lejana", (8, 8))
        poner(cuadro, self.cuerpo(postura.tronco, sitio), "K")
        for x, largo in ((-0.5, 8), (0, 10)):  # pliegues de la piel estirada
            for paso in range(2, largo):
                cuadro[sitio.pixel(PELLIZCO[0] + x * paso, PELLIZCO[1] + paso)] = self.sombra
        poner(cuadro, self.cuerpo(postura.rabo, sitio, suave=1), self.sombra)
        colgar("trasera", (4, 8))
        colgar("delantera", (5, 10))
        ex, ey = self.piezas.cabeza.eje
        x, y = postura.cabeza
        x, y = sitio.pixel(x + ex, y + ey)
        self.poner_cabeza(cuadro, self.sitio_cabeza(x - ex, y - ey, 0.12), ojos="aburridos",
                          boca="recta", orejas="baja")
        return cuadro

    def sentado(self, vaiven=0.0, cabeza_dy=0):
        postura = self.piezas.posturas["sentado"]

        def pisar(cual):
            x, y, pie = postura.patas[cual]
            self.poner_pata(cuadro, cual, (x, y), (pie, PISADA))

        cuadro = recortar(self.cuerpo(self.piezas.cola, Sitio(*postura.cola, vaiven), suave=1),
                          SUELO)
        pisar("delantera_lejana")
        poner(cuadro, recortar(self.cuerpo(postura.tronco), SUELO), "K")
        pisar("delantera")
        pisar("trasera")
        x, y = postura.cabeza
        self.poner_cabeza(cuadro, self.sitio_cabeza(x, y + cabeza_dy))
        return cuadro


# --- Estados: cada función devuelve los fotogramas de un perro ---------------

def quieto(perro):
    return [perro.terminar(perro.de_pie(cabeza_dy=c, cola_dy=k))
            for c, k in ((0, 0), (1, 0), (1, 1), (0, 1))]


def parpadeo(perro):
    return [perro.terminar(perro.de_pie(ojos=o)) for o in ("medio", "cerrados", "medio")]


def mirar(perro):
    return [perro.terminar(perro.de_pie(**gesto))
            for gesto in ({"mira": (1, 0)}, {"mira": (1, -1)}, {}, {"espejo": True})]


def caminar(perro):
    # Trote: cada pata va a la vez que la contraria del otro lado. Un pie apoyado va hacia atrás
    # a 2 px por fotograma, lo mismo que avanza el perrito; luego vuelve por el aire.
    ciclo = [(4, 0), (2, 0), (0, 0), (-2, 0), (-4, 1), (-2, 3.5), (2, 4), (5, 2)]
    return [perro.terminar(perro.de_pie(
                dy=(0, 1, 0, -1)[i % 4], cabeza_dy=(0, 0, 1, 0)[i % 4],
                vaiven=(0, 0.12, 0.2, 0.12, 0, -0.12, -0.2, -0.12)[i],
                pasos=[ciclo[(i + desfase) % 8] for desfase in (0, 4, 4, 0)]))
            for i in range(8)]


def saltar(perro):
    return [perro.terminar(perro.en_el_aire("aire", giro, delanteras, traseras, orejas="baja",
                                            boca=boca))
            for giro, delanteras, traseras, boca in (
                (-0.3, ((8, 5), (11, 2)), ((-5, 10), (-1, 11)), "cerrada"),
                (0, ((9, 4), (12, 1)), ((-9, 6), (-6, 9)), "abierta"))]


def caer(perro):
    return [perro.terminar(perro.en_el_aire(
                "panza_arriba", giro, delanteras, traseras, ojos="grandes", boca="grande",
                orejas="arriba", cabeza_giro=-0.15, vaiven=vaiven))
            for giro, delanteras, traseras, vaiven in (
                (0.06, ((-1, -13), (1, -14)), ((-5, -11), (0, -14)), 1.0),
                (-0.06, ((-3, -12), (0, -12)), ((-3, -13), (-2, -13)), 1.4))]


def escuchar(perro):
    return [perro.terminar(perro.de_pie(giro=0.16, orejas=orejas))
            for orejas in ("arriba", "normal")]


def pensar(perro):
    puntos = [mapa(PUNTO, x, 4) for x in (3, 8, 13)]
    return [perro.terminar(perro.de_pie(ojos="arriba", mira=(0, -1), boca="recta"), *puntos[:n])
            for n in range(4)]


def hablar(perro):
    return [perro.terminar(perro.de_pie(boca=b, cabeza_dy=d))
            for b, d in (("cerrada", 0), ("abierta", 0), ("grande", -1), ("abierta", 0))]


def feliz(perro):
    return [perro.terminar(perro.de_pie(ojos="felices", boca="lengua", vaiven=v, dy=d))
            for v, d in ((-0.2, 0), (0, -2), (0.3, 0), (0, -2))]


def confundido(perro):
    return [perro.terminar(perro.de_pie(giro=-0.2, boca="torcida"), mapa(INTERROGACION, 5, y))
            for y in (3, 4)]


def dormir(perro):
    zetas = [[], [mapa(ZETA_PEQUEÑA, 27, 16)], [mapa(ZETA, 30, 9)], [mapa(ZETA, 33, 3)]]
    return [perro.terminar(perro.ovillo(respira), *zeta)
            for respira, zeta in zip((0, 1, 1, 0), zetas)]


def gafitas(perro):
    return [perro.terminar(perro.de_pie(gafas=brillo)) for brillo in (-1, 2)]


def colgado(perro):
    return [perro.terminar(perro.en_vilo(giro)) for giro in (-0.15, 0, 0.15, 0)]


def sentado(perro):
    return [perro.terminar(perro.sentado()), perro.terminar(perro.sentado(-0.2, 1))]


ANIMACIONES = {  # fotogramas, milisegundos de cada uno y si se repite
    Estado.QUIETO: (quieto, 350, True),
    Estado.PARPADEO: (parpadeo, 70, False),
    Estado.MIRAR: (mirar, 600, False),
    Estado.CAMINAR: (caminar, 100, True),
    Estado.SALTAR: (saltar, 180, False),
    Estado.CAER: (caer, 120, True),
    Estado.ESCUCHAR: (escuchar, 500, True),
    Estado.PENSAR: (pensar, 400, True),
    Estado.HABLAR: (hablar, 110, True),
    Estado.FELIZ: (feliz, 110, True),
    Estado.CONFUNDIDO: (confundido, 450, True),
    Estado.DORMIR: (dormir, 600, True),
    Estado.GAFITAS: (gafitas, 600, True),
    Estado.COLGADO: (colgado, 220, True),
    Estado.SENTADO: (sentado, 500, True),
}


# --- Salida ------------------------------------------------------------------

def a_imagen(dibujo, paleta, nombre):
    imagen = Image.new("RGBA", (LADO, LADO))
    for (x, y), letra in dibujo.items():
        if not (0 <= x < LADO and 0 <= y < LADO):
            raise ValueError(f"{nombre}: el dibujo se sale del cuadro en ({x}, {y})")
        imagen.putpixel((x, y), (*bytes.fromhex(paleta[letra][1:]), 255))
    return imagen


def dibujar(piezas, paleta):
    """Todas las tiras de una raza en un color: {estado: [fotogramas]}."""
    perro = Perro(piezas)
    return {estado: [a_imagen(dibujo, paleta, estado) for dibujo in cuadros(perro)]
            for estado, (cuadros, _, _) in ANIMACIONES.items()}


def en_fila(cuadros):
    tira = Image.new("RGBA", (LADO * len(cuadros), LADO))
    for i, cuadro in enumerate(cuadros):
        tira.paste(cuadro, (i * LADO, 0))
    return tira


def guardar(dibujos, carpeta=CARPETA):
    """Escribe las tiras de cada (raza, color) y los tiempos comunes a todas."""
    for (raza, color), tiras in dibujos.items():
        destino = carpeta / raza / color
        destino.mkdir(parents=True, exist_ok=True)
        for estado, cuadros in tiras.items():
            en_fila(cuadros).save(destino / f"{estado}.png")
    tiras = next(iter(dibujos.values()))
    datos = {estado: {"fotogramas": len(tiras[estado]), "ms": ms, "repite": repite}
             for estado, (_, ms, repite) in ANIMACIONES.items()}
    (carpeta / "animaciones.json").write_text(json.dumps(datos, indent=2) + "\n", "utf-8",
                                              newline="\n")


def dibujar_todo():
    return {(nombre, color): dibujar(piezas, paleta)
            for nombre, piezas in PIEZAS.items() for color, paleta in piezas.colores.items()}


def main():
    opciones = argparse.ArgumentParser(description="Crea los dibujos del perrito.")
    opciones.add_argument("--muestra", type=Path, metavar="RUTA",
                          help="crea además un GIF animado y, al lado, una lámina PNG")
    ruta = opciones.parse_args().muestra
    dibujos = dibujar_todo()
    guardar(dibujos)
    if ruta:
        tiempos = {estado: (ms, repite) for estado, (_, ms, repite) in ANIMACIONES.items()}
        guardar_muestra(ruta, dibujos, tiempos)


if __name__ == "__main__":
    main()
