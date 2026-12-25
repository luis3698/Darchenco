"""Crea los dibujos del perrito: una tira PNG por raza, color y estado, `animaciones.json` y, por
raza, `medidas.json`.

    python -m darchenco.dibujos.generar [--muestra RUTA]

Aquí están las posturas, los gestos y los tiempos comunes. La forma de cada raza está en
`perros` y las herramientas de dibujo, en `trazo.py`.
"""

import argparse
import json
import math
from dataclasses import replace
from pathlib import Path

from PIL import Image

from darchenco.dibujos.muestra import guardar_muestra
from darchenco.dibujos.piezas import PIEZAS, SUPLENTES, Piezas
from darchenco.dibujos.trazo import Sitio, contorno, mapa, plano, poner, recortar, volumen
from darchenco.estados import Estado

LADO = 48
SUELO = LADO - 2  # última fila de relleno; debajo solo va el borde
PISADA = 44.6     # altura del centro de un pie apoyado
CARPETA = Path(__file__).parent

# --- Rasgos y símbolos comunes a todas las razas -----------------------------

OJOS = {  # el cercano y el lejano, algo más estrecho
    "abiertos": ([".kkk.", "kddIk", "kdkIk", "kIkIk", "kIIdk", ".kkk."],
                 [".kk.", "kdIk", "kdIk", "kIkk", "kIdk", ".kk."]),
    "medio": ([".....", ".....", ".kkk.", "kdkIk", "kIIIk", ".kkk."],
              ["....", "....", ".kk.", "kdIk", "kIIk", ".kk."]),
    "cerrados": ([".....", ".....", ".....", "L...L", ".LLL."],
                 ["....", "....", "....", "L..L", ".LL."]),
    "dormidos": ([".....", ".....", ".....", "L...L", ".LLL."], ["...."]),  # la cola tapa uno
    "felices": ([".....", ".LLL.", "LLLLL", "L...L"], ["....", ".LL.", "LLLL", "L..L"]),
    "arriba": ([".kkk.", "kIddk", "kIkdk", "kIIIk", "ddkdd", ".ddd."],
               [".kk.", "kIdk", "kIIk", "kIIk", "dkkd", ".dd."]),
    "grandes": ([".kkkk.", "kddddk", "kddddk", "kdkkdk", "kdIIdk", "kddddk", ".kkkk."],
                [".kkk.", "kdddk", "kdddk", "kdkdk", "kdIdk", "kdddk", ".kkk."]),
    "aburridos": ([".....", "PPPPP", "kkkkk", "kdIId", ".kkk."],
                  ["....", "PPPP", "kkkk", "kdId", ".kk."]),
}

BOCAS = {
    "cerrada": ["....M..", "M...M.M", ".MMM.M."],
    "abierta": ["....M..", "kkkkkk.", ".kppk..", "..kk..."],
    "grande": ["kkkkkk.", "kkkkkk.", "kppppk.", ".kppk.."],
    "lengua": ["kkkkkkk", ".kkkkk.", "..kppp.", "...ppp.", "...pp.."],
    "recta": [".......", "..MMMM."],
    "torcida": ["....MM.", ".MMM..."],
}

NARIZ = ["kkkk", "kdkk", ".kk."]
GAFAS = (["kkkkkkk", *["kGGGGGk"] * 5, "kkkkkkk"], ["kkkkkk", *["kGGGGk"] * 5, "kkkkkk"])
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
        self.bordes = {letra: self.sombra if letra in piezas.borde_claro else "K"
                       for letra in "".join(piezas.pelajes.values())}

    def terminar(self, cuadro, *simbolos):
        """Pone el borde al perro y, aparte, a los símbolos que lo acompañan."""
        cuadro = contorno(cuadro, self.bordes, "B")
        for simbolo in simbolos:
            cuadro = contorno(simbolo, {}) | cuadro
        return cuadro

    def cuerpo(self, cuerpo, sitio=Sitio(), suave=3):
        return volumen(cuerpo.formas, self.piezas.pelajes, sitio, cuerpo.manchas,
                       cuerpo.mechones, cuerpo.surcos, suave)

    def tronco(self, postura, sitio=Sitio()):
        cuerpo = postura.tronco
        return self.cuerpo(replace(cuerpo, manchas=cuerpo.manchas + postura.capa), sitio)

    def sitio_cabeza(self, x, y, giro=0.0, espejo=False):
        return Sitio(x, y, giro, self.piezas.cabeza.eje, espejo)

    def cabeza(self, sitio, ojos="abiertos", boca="cerrada", orejas="normal", mira=(0, 0),
               gafas=None):
        """`mira` desplaza los rasgos y `gafas` es la columna del brillo del cristal."""
        cabeza = self.piezas.cabeza
        cara = self.cuerpo(cabeza.cuerpo, sitio)
        cercana, lejana = ([plano(letra, puntos, sitio) for letra, puntos in oreja]
                           for oreja in cabeza.orejas[orejas])

        def rasgo(filas, punto, dx=0, dy=0):
            """Pone un rasgo centrado en ese punto, sin deformarlo al ladear la cabeza."""
            x, y = sitio.pixel(punto[0] + mira[0], punto[1] + mira[1])
            if sitio.espejo:
                filas = [fila[::-1] for fila in filas]
                dx = -dx
            cara.update(mapa(filas, x + dx - len(filas[0]) // 2, y + dy))

        detras, delante = [], lejana + cercana
        if not cabeza.orejas_delante:
            detras, delante = delante, []
        elif cabeza.lejana_detras:
            detras, delante = lejana, cercana
        atras = {}
        for forma in detras:
            atras |= forma
        cara = atras | cara
        for forma in delante:
            poner(cara, forma, self.sombra)
        for punto in cabeza.rubor:
            rasgo(["RR"], punto)
        for punto in cabeza.cejas:
            rasgo(["CC"], punto)
        rasgo(cabeza.rasgos.get("nariz", NARIZ), cabeza.nariz)
        rasgo(cabeza.rasgos.get(("boca", boca), BOCAS[boca]), cabeza.boca)
        if gafas is None:
            for filas, punto in zip(cabeza.rasgos.get(("ojos", ojos), OJOS[ojos]), cabeza.ojos):
                rasgo(filas, punto)
        else:
            for cristal, punto, dx in zip(GAFAS, cabeza.ojos, (-1, 0)):
                rasgo(cristal, punto, dx)
                rasgo(["kk", "kI", "kk"], punto, dx, 2)
                rasgo(["d"], punto, dx + gafas, 1)
                rasgo(["d"], punto, dx + gafas - 1, 2)
            (x, y), (lejos, _) = cabeza.ojos
            patilla = min(4, x - 5)  # sin salirse de la cabeza
            rasgo(["k" * patilla], (x, y), patilla // 2 - patilla - 4, 2)
            puente = max(0, lejos - x - 6)
            rasgo(["k" * puente], (x, y), 3 + puente // 2, 2)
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

    def pata(self, cual, cadera, pie, pisa=True, capas=()):
        """Pata que va de la cadera al pie; si no pisa, se estira hacia él.

        `capas` son las manchas del tronco que siguen sobre ella, como en `volumen`.
        """
        lejana = cual.endswith("lejana")
        medidas = self.piezas.trasera if cual.startswith("trasera") else self.piezas.delantera
        r_cadera, r_rodilla, r_tobillo, r_pie = medidas.radios
        (x, y), (px, py) = cadera, pie
        if pisa:
            tobillo = px + medidas.tobillo[0], py + medidas.tobillo[1]
            punta = px + r_pie, py + 0.3
            giro = 0.0
        else:
            lejos = math.hypot(px - x, py - y) or 1
            tobillo = pie
            punta = px + (px - x) / lejos, py + (py - y) / lejos
            giro = math.atan2(x - px, py - y)
        rodilla = articular(cadera, tobillo, medidas.huesos, medidas.codo)
        formas = ((x, y, r_cadera, *rodilla, r_rodilla), (*rodilla, r_rodilla, *tobillo, r_tobillo),
                  (*tobillo, r_tobillo, px, py, r_pie), (px, py, r_pie, *punta, r_pie * 0.9))
        puntos = {"cadera": cadera, "rodilla": rodilla, "pie": pie}
        return volumen(formas, self.piezas.pelajes_lejanos if lejana else self.piezas.pelajes,
                       capas=[(pelo, forma, Sitio(*puntos[donde], giro))
                              for donde, pelo, forma in medidas.manchas] + list(capas),
                       suave=1)

    def poner_pata(self, cuadro, postura, sitio, cual, pie, pisa=True, bordeada=False):
        """Pata del tronco puesto en `sitio`; `pie` recibe la cadera y da el punto al que llega.

        Las lejanas van detrás del cuerpo. Las cercanas nacen de él sin borde, salvo `bordeada`.
        """
        cadera = sitio.punto(*postura.patas[cual][:2])
        if cual.endswith("lejana"):
            pata, borde, desde = self.pata(cual, cadera, pie(*cadera), pisa), "k", -LADO
        else:
            pata = self.pata(cual, cadera, pie(*cadera), pisa,
                             [(*mancha, sitio) for mancha in postura.capa])
            borde, desde = self.sombra, -LADO if bordeada else cadera[1] + 1
        poner(cuadro, recortar(pata, SUELO), borde, desde)

    def de_pie(self, dy=0, pasos=((0, 0),) * 4, cola_dy=0, cabeza_dy=0, vaiven=0.0, giro=0.0,
               espejo=False, **gesto):
        """A cuatro patas; `gesto` va a `cabeza`.

        `pasos` es (avance, alzada) de: trasera cercana, delantera cercana, trasera lejana,
        delantera lejana.
        """
        postura, alcance = self.piezas.posturas["de_pie"], self.piezas.alcance
        sitio = Sitio(0, dy)

        def pisar(cual, paso):
            pie = postura.patas[cual][2] + paso[0] * alcance, PISADA - paso[1] * alcance
            self.poner_pata(cuadro, postura, sitio, cual, lambda x, y: pie)

        tras, dela, tras_lejos, dela_lejos = pasos
        x, y = postura.cola
        cuadro = self.cuerpo(self.piezas.cola, Sitio(x, y + dy + cola_dy, vaiven), suave=1)
        pisar("trasera_lejana", tras_lejos)
        pisar("delantera_lejana", dela_lejos)
        poner(cuadro, self.tronco(postura, sitio), "K")
        pisar("delantera", dela)
        pisar("trasera", tras)
        x, y = postura.cabeza
        if espejo:
            x += postura.vuelta
        self.poner_cabeza(cuadro, self.sitio_cabeza(x, y + dy + cabeza_dy, giro, espejo), **gesto)
        return cuadro

    def en_el_aire(self, nombre, giro, delanteras, traseras, vaiven=0.0, cabeza_giro=0.0,
                   patas_bordeadas=False, **gesto):
        """Sin suelo, con el morro hacia arriba si `giro` es negativo.

        Cada pata, primero la cercana, es (dx, dy) del pie respecto a su nacimiento.
        """
        postura, alcance = self.piezas.posturas[nombre], self.piezas.alcance
        sitio = Sitio(giro=giro, eje=postura.eje)

        def estirar(cual, pie):
            self.poner_pata(cuadro, postura, sitio, cual,
                            lambda x, y: (x + pie[0] * alcance, y + pie[1] * alcance),
                            pisa=False, bordeada=patas_bordeadas)

        cola = sitio.pixel(*postura.cola)
        cuadro = self.cuerpo(self.piezas.cola, Sitio(*cola, giro + vaiven), suave=1)
        estirar("trasera_lejana", traseras[1])
        estirar("delantera_lejana", delanteras[1])
        poner(cuadro, self.tronco(postura, sitio), "K")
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
        cuadro = recortar(self.tronco(postura, Sitio(0, -respira)), SUELO)
        sitio = self.sitio_cabeza(*postura.cabeza, giro=-0.12, espejo=True)
        dx, dy, chapa = postura.nuca
        nuca = replace(sitio, dx=sitio.dx + dx, dy=sitio.dy + dy)
        poner(cuadro, recortar(self.collar(nuca, chapa), SUELO), "K")
        poner(cuadro, recortar(self.cabeza(sitio, ojos="dormidos"), SUELO), "K")
        poner(cuadro, recortar(self.cuerpo(postura.rabo, suave=1), SUELO), "K")
        return cuadro

    def en_vilo(self, giro):
        """Cogido por el pellejo de la nuca; `giro` es lo que se ha balanceado."""
        postura = self.piezas.posturas["en_vilo"]
        sitio = Sitio(giro=giro, eje=postura.eje)

        def colgar(cual):
            dx, dy = postura.patas[cual][2:]
            self.poner_pata(cuadro, postura, sitio, cual, lambda x, y: (x + dx, y + dy),
                            pisa=False)

        cuadro = self.cuerpo(postura.rabo, sitio, suave=1)
        colgar("trasera_lejana")
        colgar("delantera_lejana")
        poner(cuadro, self.tronco(postura, sitio), "K")
        colgar("trasera")
        colgar("delantera")
        ex, ey = self.piezas.cabeza.eje
        x, y = postura.cabeza
        x, y = sitio.pixel(x + ex, y + ey)
        self.poner_cabeza(cuadro, self.sitio_cabeza(x - ex, y - ey, 0.12 + giro), ojos="aburridos",
                          boca="recta")
        return cuadro

    def sentado(self, vaiven=0.0, cabeza_dy=0):
        postura = self.piezas.posturas["sentado"]

        def pisar(cual):
            pie = postura.patas[cual][2], PISADA
            self.poner_pata(cuadro, postura, Sitio(), cual, lambda x, y: pie)

        cuadro = recortar(self.cuerpo(self.piezas.cola, Sitio(*postura.cola, vaiven), suave=1),
                          SUELO)
        pisar("delantera_lejana")
        poner(cuadro, recortar(self.tronco(postura), SUELO), "K")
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
                orejas="arriba", cabeza_giro=-0.15, vaiven=vaiven,
                patas_bordeadas=True))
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
    return [perro.terminar(perro.en_vilo(giro)) for giro in (-0.1, 0, 0.1, 0)]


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
    paleta = {letra: paleta[otra] for letra, otra in SUPLENTES.items()} | paleta
    imagen = Image.new("RGBA", (LADO, LADO))
    for (x, y), letra in dibujo.items():
        if not (0 <= x < LADO and 0 <= y < LADO):
            raise ValueError(f"{nombre}: el dibujo se sale del cuadro en ({x}, {y})")
        imagen.putpixel((x, y), (*bytes.fromhex(paleta[letra][1:]), 255))
    return imagen


def dibujar_colores(piezas):
    """Todas las tiras de una raza en cada color: {color: {estado: [fotogramas]}}."""
    perro = Perro(piezas)
    tiras = {estado: cuadros(perro) for estado, (cuadros, _, _) in ANIMACIONES.items()}
    return {color: {estado: [a_imagen(dibujo, paleta, estado) for dibujo in dibujos]
                    for estado, dibujos in tiras.items()}
            for color, paleta in piezas.colores.items()}


def en_fila(cuadros):
    tira = Image.new("RGBA", (LADO * len(cuadros), LADO))
    for i, cuadro in enumerate(cuadros):
        tira.paste(cuadro, (i * LADO, 0))
    return tira


def guardar_json(ruta, datos):
    ruta.write_text(json.dumps(datos, indent=2) + "\n", "utf-8", newline="\n")


def guardar(dibujos, carpeta=CARPETA):
    """Escribe las tiras de cada (raza, color), el alcance del paso de cada raza, que la ventana usa
    para que no le resbalen los pies, y los tiempos comunes a todas."""
    for (raza, color), tiras in dibujos.items():
        destino = carpeta / raza / color
        destino.mkdir(parents=True, exist_ok=True)
        for estado, cuadros in tiras.items():
            en_fila(cuadros).save(destino / f"{estado}.png")
        guardar_json(carpeta / raza / "medidas.json", {"alcance": PIEZAS[raza].alcance})
    tiras = next(iter(dibujos.values()))
    datos = {estado: {"fotogramas": len(tiras[estado]), "ms": ms, "repite": repite}
             for estado, (_, ms, repite) in ANIMACIONES.items()}
    guardar_json(carpeta / "animaciones.json", datos)


def dibujar_todo():
    return {(raza, color): tiras
            for raza, piezas in PIEZAS.items() for color, tiras in dibujar_colores(piezas).items()}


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
