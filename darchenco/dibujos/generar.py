"""Crea los dibujos del perrito: una tira PNG por raza, color y estado, `animaciones.json`, los
`objetos` y, por raza, `medidas.json`.

    python -m darchenco.dibujos.generar [--raza ID] [--muestra RUTA]

Aquí están las posturas, los gestos y los tiempos comunes. La forma de cada raza está en
`perros`, los rasgos de la cara, en `rasgos.py`, los objetos, en `cosas.py` y las
herramientas de dibujo, en `trazo.py`.
"""

import argparse
import json
import math
from dataclasses import replace
from pathlib import Path

from PIL import Image

from darchenco.dibujos.cosas import dibujar_cosas
from darchenco.dibujos.muestra import guardar_muestra
from darchenco.dibujos.piezas import PIEZAS, SUPLENTES, Piezas
from darchenco.dibujos.rasgos import RASGOS
from darchenco.dibujos.trazo import Sitio, contorno, mapa, plano, poner, recortar, volumen
from darchenco.estados import Estado

LADO = 48
SUELO = LADO - 2  # última fila de relleno; debajo solo va el borde
PISADA = 44.6     # altura del centro de un pie apoyado
CARPETA = Path(__file__).parent

# --- Gafas y símbolos comunes a todas las razas ------------------------------

GAFAS = (["kkkkkkk", *["kGGGGGk"] * 5, "kkkkkkk"], ["kkkkkk", *["kGGGGk"] * 5, "kkkkkk"])
CHAPA = [".kk.", "kdYk", "kYYk", ".kk."]

INTERROGACION = [".ddd.", "dd.dd", "...dd", "..dd.", "..dd.", ".....", "..dd."]
PUNTO = ["dd", "dd"]
ZETA = ["dddddd", "...dd.", "..dd..", ".dd...", "dddddd"]
ZETA_PEQUEÑA = ["dddd", "..d.", ".d..", "dddd"]
# De mayor a menor.
TERRONES = ([".eee.", "eeeeE", "eeEEE", ".EEE."], ["ee.", "eeE", ".EE"], ["ee", "eE"])
HUECO_TIERRA = 8  # columnas libres delante de él para que se vean saltar
TIERRA = {"e": "#bf8a56", "E": "#7c4c30"}  # dos tonos del montón

CRANEO_MINIMO = 5.5   # radio desde el que una forma de la cabeza es cráneo o moflete, y no hocico
ALCANCE_BOCA_ARRIBA = 0.8  # con menos, tumbado no se le distinguen las patas
OREJA_POR_DETRAS = 6  # ancho máximo de una oreja caída vista desde atrás
# Con estos ojos, el brillo de la nariz parecería un ojo abierto.
OJOS_SIN_BRILLO = ("dormidos", "bostezo", "risa", "muertos")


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

    def __init__(self, piezas: Piezas, acerca=0, hueco=0):
        """`acerca` es lo que se arrima la cabeza al cuerpo, para que quepan los más largos, y
        `hueco`, lo que se deja libre delante."""
        self.piezas = piezas
        self.acerca = acerca
        self.hueco = hueco
        self.rasgos = RASGOS | piezas.cabeza.rasgos
        for ojos, otros in ("risa", "felices"), ("bostezo", "cerrados"):
            if not self.rasgos["ojos", ojos]:
                self.rasgos["ojos", ojos] = self.rasgos["ojos", otros]
        self.sombra = piezas.pelajes["base"][0]  # separa las partes de un mismo color
        self.borde_patas = piezas.borde_patas or self.sombra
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
        return Sitio(x - self.acerca, y, giro, self.piezas.cabeza.eje, espejo)

    def cabeza(self, sitio, ojos="abiertos", boca="cerrada", orejas="normal", mira=(0, 0),
               gafas=None, abre=0):
        """`mira` desplaza los rasgos, `gafas` es la columna del brillo del cristal y `abre`, lo que
        baja la mandíbula, en píxeles."""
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
        rasgo(self.rasgos["nariz_dormida" if ojos in OJOS_SIN_BRILLO else "nariz"], cabeza.nariz)
        if abre:
            cara = self.abrir_boca(cara, sitio.pixel(*cabeza.boca), abre)
        else:
            rasgo(self.rasgos["boca", boca], cabeza.boca)
        if gafas is None:
            for filas, punto in zip(self.rasgos["ojos", ojos], cabeza.ojos):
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

    @staticmethod
    def abrir_boca(cara, boca, abre):
        """Baja la mandíbula, con su pelo, y deja ver la lengua en el hueco.

        Por delante la cierra una línea del color de la boca, que en los perros oscuros es clara:
        sobre un escritorio negro, el hueco no se distinguiría del fondo.
        """
        bx, by = boca
        abierta = {}
        for (x, y), letra in cara.items():
            baja = min(abre, (x - bx + 6) * 2) if x > bx - 6 and y > by else 0
            abierta[x, y + baja] = letra
        for x in range(bx - 5, bx + 5):
            baja = min(abre, (x - bx + 6) * 2)
            if (x, by) in cara and (x, by + 1) in cara:
                for i in range(1, baja + 1):
                    lengua = i > baja / 2 and bx - 3 < x < bx + 4 and i < baja
                    abierta[x, by + i] = "p" if lengua else "k"
                if abre > 4 and x in (bx - 1, bx + 2):
                    abierta[x, by + 1] = "d"  # colmillos
        for i in range(1, abre + 1):
            fila = [x for x in range(bx - 5, bx + 5) if abierta.get((x, by + i)) in ("k", "p", "d")]
            if fila:
                abierta[max(fila), by + i] = "M"
        for x in range(bx - 3, bx + 5):
            if (x, by + abre) in abierta:
                abierta[x, by + abre] = "M"
        return abierta

    def nuca(self, sitio):
        """La cabeza vista por detrás: sin cara ni hocico, con una oreja a cada lado."""
        cabeza, pelajes = self.piezas.cabeza, self.piezas.pelajes
        # El hocico son las formas pequeñas o que acaban en punta.
        craneo = tuple(f for f in cabeza.cuerpo.formas if min(f[2], f[-1]) >= CRANEO_MINIMO)
        cuadro = volumen(craneo, {"base": pelajes.get("manto", pelajes["base"])}, sitio)
        letra, puntos = cabeza.orejas["normal"][0][0]
        if cabeza.orejas_delante:
            fuera, dentro = min(x for x, _ in puntos), max(x for x, _ in puntos)
            estrecha = min(1, OREJA_POR_DETRAS / (dentro - fuera))
            puntos = tuple((fuera + (x - fuera) * estrecha, y) for x, y in puntos)
        for lado in (sitio, replace(sitio, espejo=True)):
            oreja = plano(letra, puntos, lado)
            if cabeza.orejas_delante:
                poner(cuadro, oreja, self.sombra)
            else:
                cuadro = oreja | cuadro
        return cuadro

    def collar(self, sitio, chapa=2):
        """Collar que asoma bajo la cabeza puesta en ese sitio; `chapa` es lo que se aparta esta."""
        cx, cy, rx, ry = self.piezas.cabeza.collar
        banda = volumen([(cx, cy, rx, ry)], {"base": "TTTTT"}, sitio, suave=1)
        canto = {(x, y): "t" for x, y in banda if (x, y + 1) not in banda}
        x, y = sitio.pixel(cx + chapa, cy + ry - 2)
        return banda | canto | mapa(CHAPA, x, y)

    def poner_cabeza(self, cuadro, sitio, **gesto):
        collar = self.collar(sitio)
        if gesto.get("abre"):  # la mandíbula abierta no deja ver el collar por delante
            tope = sitio.pixel(*self.piezas.cabeza.boca)[0] + 1
            collar = {p: letra for p, letra in collar.items() if p[0] <= tope}
        poner(cuadro, collar, "K")
        poner(cuadro, self.cabeza(sitio, **gesto), "K")

    def pata(self, cual, cadera, pie, pisa=True, capas=(), grosor=1.0, firme=0.0):
        """Pata que va de la cadera al pie; si no pisa, se estira hacia él.

        `capas` son las manchas del tronco que siguen sobre ella, como en `volumen`; `grosor`, lo
        que ensancha el muslo. Con `firme`, la pata cambia de largo para llegar al pie: 1 es recta y
        algo más la deja doblada.
        """
        lejana = cual.endswith("lejana")
        medidas = self.piezas.trasera if cual.startswith("trasera") else self.piezas.delantera
        r_cadera, r_rodilla, r_tobillo, r_pie = medidas.radios
        r_cadera, r_rodilla = r_cadera * grosor, r_rodilla * grosor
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
        huesos = medidas.huesos
        if firme:
            largo = firme * math.dist(cadera, tobillo) / sum(huesos)
            huesos = tuple(hueso * max(0.5, min(1.8, largo)) for hueso in huesos)
        rodilla = articular(cadera, tobillo, huesos, medidas.codo)
        formas = ((x, y, r_cadera, *rodilla, r_rodilla), (*rodilla, r_rodilla, *tobillo, r_tobillo),
                  (*tobillo, r_tobillo, px, py, r_pie), (px, py, r_pie, *punta, r_pie * 0.9))
        puntos = {"cadera": cadera, "rodilla": rodilla, "pie": pie}
        return volumen(formas, self.piezas.pelajes_lejanos if lejana else self.piezas.pelajes,
                       capas=[(pelo, forma, Sitio(*puntos[donde], giro))
                              for donde, pelo, forma in medidas.manchas] + list(capas),
                       suave=1)

    def poner_pata(self, cuadro, postura, sitio, cual, pie, pisa=True, bordeada=False,
                   firme=0.0, capa=True, borde=None):
        """Pata del tronco puesto en `sitio`; `pie` recibe la cadera y da el punto al que llega.

        Las lejanas van detrás del cuerpo. Las cercanas nacen de él sin borde, salvo `bordeada`.
        """
        cadera = sitio.punto(*postura.patas[cual][:2])
        if cual.endswith("lejana"):
            pata, borde, desde = self.pata(cual, cadera, pie(*cadera), pisa,
                                              grosor=postura.grosor, firme=firme), "k", -LADO
        else:
            pata = self.pata(cual, cadera, pie(*cadera), pisa,
                             [(*mancha, sitio) for mancha in postura.capa if capa], postura.grosor,
                             firme)
            borde, desde = borde or self.borde_patas, -LADO if bordeada else cadera[1] + 1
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
        poner(cuadro, self.tronco(postura, sitio), postura.borde_panza)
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
        postura = self.piezas.posturas[nombre]
        alcance = postura.alcance or self.piezas.alcance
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
                            pisa=False, bordeada=cual in postura.patas_bordeadas)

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

    def inclinado(self, giro=0.0, dx=0, dy=0, pasos=((0, 0),) * 4, cabeza=(0, 0), vaiven=0.0,
                  cabeza_giro=0.0, **gesto):
        """A cuatro patas con el cuerpo girado sobre la grupa: con `giro` positivo baja el pecho.

        `dx` y `dy` mueven el cuerpo y no los pies; `pasos` va como en `de_pie`, pero en píxeles.
        `cabeza` se mide desde donde queda de pie; si está muy baja, asoma el cuello.
        """
        postura = self.piezas.posturas["de_pie"]
        sitio = Sitio(dx, dy, giro, postura.patas["trasera"][:2])
        # Hasta dónde llega un pie sin salirse del cuadro.
        tope = LADO - self.hueco - 3.2 - 1.9 * self.piezas.delantera.radios[3]
        if cabeza[1] > 6:
            postura = self.con_cuello(postura, sitio, cabeza)

        def pisar(cual, paso):
            pie = min(tope, postura.patas[cual][2] + paso[0]), PISADA - paso[1]
            self.poner_pata(cuadro, postura, sitio, cual, lambda x, y: pie, firme=1.1)

        tras, dela, tras_lejos, dela_lejos = pasos
        cuadro = self.cuerpo(self.piezas.cola, Sitio(*sitio.pixel(*postura.cola), giro + vaiven),
                             suave=1)
        pisar("trasera_lejana", tras_lejos)
        pisar("delantera_lejana", dela_lejos)
        poner(cuadro, self.tronco(postura, sitio), postura.borde_panza)
        pisar("delantera", dela)
        pisar("trasera", tras)
        x, y = postura.cabeza
        self.poner_cabeza(cuadro, self.sitio_cabeza(x + cabeza[0], y + cabeza[1], cabeza_giro),
                          **gesto)
        return recortar(cuadro, SUELO)

    def con_cuello(self, postura, sitio, cabeza):
        """La postura de pie con el cuello que va de la cruz a la cabeza agachada."""
        tronco, (x, y), (ex, ey) = postura.tronco, postura.cabeza, self.piezas.cabeza.eje
        lomo = tronco.formas[0][1] - tronco.formas[0][2]

        def bajar(x, y, radio):  # el cuello levantado de algunas razas no pasa del lomo
            return x, max(y, lomo + radio), radio

        formas = tuple(bajar(*forma[:3]) + bajar(*forma[3:]) if len(forma) == 6 else forma
                       for forma in tronco.formas)
        cx, cy = postura.patas["delantera"][:2]
        cruz = cx - 1, max(cy - 3.5, lomo + 5.4)
        nuca = sitio.original(x + cabeza[0] + ex - 3, y + cabeza[1] + ey)
        # Encima lleva el pelo del lomo, aunque caiga donde el pecho es claro.
        encima = (cruz[0], cruz[1] - 2, 5.4, nuca[0], nuca[1] - 2, 5.4)
        return replace(postura, tronco=replace(
            tronco, formas=formas + ((*cruz, 5.4, *nuca, 5.4),),
            manchas=tronco.manchas + (("base", encima),)))

    def hasta(self, y, rasgo="boca"):
        """Lo que baja la cabeza, desde donde queda de pie, para llevar ese rasgo a la fila `y`."""
        return y - self.piezas.posturas["de_pie"].cabeza[1] - getattr(self.piezas.cabeza, rasgo)[1]

    def hasta_el_suelo(self):
        """Lo que baja la cabeza, desde donde queda de pie, para apoyar la barbilla."""
        x, y = self.piezas.posturas["de_pie"].cabeza
        return SUELO - max(y for _, y in self.cabeza(self.sitio_cabeza(x, y)))

    def sentado(self, vaiven=0.0, cabeza_dy=0, cabeza_dx=0, giro=0.0, delantera=None,
                trasera=None, **gesto):
        """`delantera` y `trasera` son los puntos a los que se levanta esa pata cercana."""
        postura = self.piezas.posturas["sentado"]

        def pisar(cual):
            pie = postura.patas[cual][2], PISADA
            self.poner_pata(cuadro, postura, Sitio(), cual, lambda x, y: pie)

        cuadro = recortar(self.cuerpo(self.piezas.cola, Sitio(*postura.cola, vaiven), suave=1),
                          SUELO)
        pisar("delantera_lejana")
        poner(cuadro, recortar(self.tronco(postura), SUELO), "K")
        if not delantera:
            pisar("delantera")
        if not trasera:
            pisar("trasera")
        x, y = postura.cabeza
        self.poner_cabeza(cuadro, self.sitio_cabeza(x + cabeza_dx, y + cabeza_dy, giro), **gesto)
        for cual, pie in ("delantera", delantera), ("trasera", trasera):
            if pie:
                self.poner_pata(cuadro, postura, Sitio(), cual, lambda x, y: pie, pisa=False,
                                bordeada=True, firme=1.1, capa=False)
        return cuadro

    def boca_arriba(self, giro, delanteras, traseras, cabeza=(0, 0), vuelta=False, vaiven=1.0,
                    **gesto):
        """Tumbado, con el lomo en el suelo. Las patas van como en `en_el_aire`; con `vuelta`, la
        cabeza queda del revés."""
        postura = self.piezas.posturas["panza_arriba"]
        alcance = postura.alcance or self.piezas.alcance
        cortas = alcance < ALCANCE_BOCA_ARRIBA
        if cortas:  # se estiran y se bordean, que si no se funden con el cuerpo
            alcance = ALCANCE_BOCA_ARRIBA
            postura = replace(postura, grosor=min(postura.grosor, 0.75))
        sitio = Sitio(giro=giro, eje=postura.eje)
        tronco = self.tronco(postura, sitio)
        dy = SUELO - max(y for _, y in tronco)
        sitio = replace(sitio, dy=dy)

        def estirar(cual, pie):
            self.poner_pata(cuadro, postura, sitio, cual,
                            lambda x, y: (x + pie[0] * alcance, y + pie[1] * alcance),
                            pisa=False, bordeada=True, firme=1.02 if cortas else 0,
                            borde="K" if cortas else None)

        cuadro = self.cuerpo(self.piezas.cola, Sitio(*sitio.pixel(*postura.cola), giro + vaiven),
                             suave=1)
        estirar("trasera_lejana", traseras[1])
        estirar("delantera_lejana", delanteras[1])
        poner(cuadro, self.tronco(postura, sitio), "K")
        estirar("trasera", traseras[0])
        estirar("delantera", delanteras[0])
        x, y = postura.cabeza
        cara = {}
        self.poner_cabeza(cara, self.sitio_cabeza(x + cabeza[0], y + dy + cabeza[1]), **gesto)
        if vuelta:
            arriba, abajo = min(y for _, y in cara), max(y for _, y in cara)
            cara = {(x, arriba + abajo - y): letra for (x, y), letra in cara.items()}
        poner(cuadro, cara, "K")
        return recortar(cuadro, SUELO)

    def echado(self, cabeza_dy=0, de_espaldas=False, asoman=False, **gesto):
        """Con la panza en el suelo; `de_espaldas` no se le ve la cara, y las patas, solo si
        `asoman` por detrás."""
        postura = self.piezas.posturas["de_pie"]
        tronco = self.tronco(postura)
        dy = SUELO - max(y for _, y in tronco)
        sitio = Sitio(0, dy)
        x, y = postura.cola
        cuadro = self.cuerpo(self.piezas.cola, Sitio(x, y + dy), suave=1)
        x, y = postura.cabeza
        lugar = self.sitio_cabeza(x, y + dy + cabeza_dy)
        if de_espaldas:
            if asoman:
                for px, alto in (14, 2), (18, 3):
                    lomo = min(y for x, y in tronco if x == px) + dy
                    pie = [(px, lomo, 2, px + 0.5, lomo - alto, 2.2)]
                    poner(cuadro, volumen(pie, self.piezas.pelajes_lejanos, suave=1), "k")
            lomo = replace(postura.tronco, manchas=())
            poner(cuadro, self.tronco(replace(postura, tronco=lomo), sitio), "K")
            # Por detrás no se ve la chapa: lo que cuelga se quita y lo demás es cinta.
            collar = self.collar(lugar)
            canto = max(y for (_, y), letra in collar.items() if letra == "t")
            poner(cuadro, {(x, y): letra if letra in "tT" else "T"
                           for (x, y), letra in collar.items() if y <= canto}, "K")
            poner(cuadro, self.nuca(lugar), "K")
            return recortar(cuadro, SUELO)
        poner(cuadro, self.tronco(postura, sitio), "K")
        for cual, avance in ("delantera", 8), ("trasera", 5):
            pie = postura.patas[cual][2] + avance * self.piezas.alcance, PISADA
            self.poner_pata(cuadro, postura, sitio, cual, lambda x, y: pie, firme=1.1)
        self.poner_cabeza(cuadro, lugar, **gesto)
        return recortar(cuadro, SUELO)


def encajar(dibujar, piezas, hueco=0):
    """Los fotogramas de un estado, sin tocar los lados del cuadro y con `hueco` libre delante.

    Si no caben, se arrima la cabeza al cuerpo, lo justo para moverlos lo menos posible. Se mueven
    todos igual, para que no resbale, salvo el que ni así cabe.
    """
    tope, mejor = LADO - 2 - hueco, None
    for acerca in range(9):
        tira = dibujar(Perro(piezas, acerca, hueco))
        lados = [(min(x for x, _ in cuadro), max(x for x, _ in cuadro)) for cuadro in tira]
        izquierda, derecha = min(i for i, _ in lados), max(d for _, d in lados)
        comun = max(1 - izquierda, 0) or min(tope - derecha, 0)
        pasos = [max(1 - i, min(tope - d, comun)) for i, d in lados]
        # Peor que mover es que resbale, y peor aún que no quepa.
        coste = (any(d + paso > tope for (_, d), paso in zip(lados, pasos)), len(set(pasos)) > 1,
                 max(map(abs, pasos)))
        if mejor is None or coste < mejor[0]:
            mejor = coste, tira, pasos
        if derecha + max(comun, 0) <= tope:  # arrimarla más ya no serviría de nada
            break
    _, tira, pasos = mejor
    return [{(x + dx, y): letra for (x, y), letra in cuadro.items()}
            for cuadro, dx in zip(tira, pasos)]


def encajado(dibujar):
    return lambda perro: encajar(dibujar, perro.piezas)


def echar_tierra(cuadro, fase):
    """Terrones que saltan en arco desde las patas de delante, sin tocar al perro ni entre sí."""
    paso = max(x for x, y in cuadro if y > SUELO - 4)
    ocupado = set(cuadro)
    for i, terron in enumerate(TERRONES):
        t = (0.2 + 0.3 * i + 0.25 * fase) % 1
        x, y = paso + 1 + 9 * t, 41 - 92 * t * (1 - t)
        sitios = []
        for a in range(paso - 4, LADO - 1 - len(terron[0])):
            for b in range(2, SUELO + 1 - len(terron)):
                borde = contorno(mapa(terron, a, b), {})
                if not any((c + e, d + f) in ocupado for c, d in borde
                           for e in (-1, 0, 1) for f in (-1, 0, 1)):
                    sitios.append((math.dist((a, b), (x, y)), a, b))
        _, a, b = min(sitios)
        pieza = contorno(mapa(terron, a, b), {})
        cuadro = cuadro | pieza
        ocupado |= set(pieza)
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


@encajado
def atrapar(perro):
    baja = perro.hasta(33)
    return [perro.terminar(cuadro) for cuadro in (
        perro.inclinado(0.3, 0, 0, ((0, 0), (7, 0), (0, 0), (6, 0)), (0, baja), -0.3),
        perro.inclinado(0.3, -1, 1, ((0, 0), (6, 0), (0, 0), (5, 0)), (-1, baja + 1), 0.2),
        perro.inclinado(-0.2, 0, 0, ((0, 0), (14, 9), (1, 0), (9, 12)), (0, 0), 0.3,
                        orejas="baja", boca="grande"),
        perro.inclinado(0.25, 0, 0, ((-1, 0), (13, 0), (0, 0), (9, 0)), (0, baja), 0.1,
                        ojos="risa"))]


@encajado
def comer(perro):
    baja = perro.hasta(36)
    return [perro.terminar(perro.inclinado(0.16, cabeza=(0, baja + c), vaiven=v, cabeza_giro=0.1,
                                           ojos=o, boca=b))
            for c, v, o, b in ((2, 0, "medio", "grande"), (0, 0.15, "medio", "cerrada"),
                               (0, 0.3, "risa", "abierta"), (0, 0.15, "risa", "cerrada"))]


@encajado
def beber(perro):
    baja = perro.hasta(29)
    return [perro.terminar(perro.inclinado(0.16, cabeza=(0, baja + c), cabeza_giro=0.1, ojos=o,
                                           boca=b))
            for c, o, b in ((0, "medio", "cerrada"), (0, "medio", "lengua"),
                            (2, "medio", "lengua"), (1, "bostezo", "cerrada"))]


@encajado
def rascarse(perro):
    x, y = perro.piezas.posturas["sentado"].cabeza
    ox, oy = perro.sitio_cabeza(x - 4, y + 6, -0.3).punto(2, 8)  # la oreja cercana
    return [perro.terminar(perro.sentado(0.1 * (i % 2), 6 + i % 2, -4, -0.3,
                                         trasera=(ox + a, oy + b), ojos="risa", boca=boca))
            for i, (a, b, boca) in enumerate(((0, 0, "abierta"), (-3, 5, "lengua"),
                                              (1, 1, "abierta"), (-2, 6, "lengua")))]


@encajado
def bostezar(perro):
    return [perro.terminar(perro.de_pie(giro=g, cabeza_dy=d, ojos=o, **gesto))
            for g, d, o, gesto in (
                (-0.1, 0, "medio", {"boca": "grande"}),
                (-0.2, 0, "bostezo", {"abre": 7, "orejas": "baja"}),
                (-0.25, 0, "bostezo", {"abre": 8, "orejas": "baja"}),
                (-0.05, 1, "bostezo", {"boca": "abierta"}))]


@encajado
def pata(perro):
    x, y = perro.piezas.posturas["sentado"].patas["delantera"][:2]
    largo = 0.7 + 0.3 * perro.piezas.alcance
    return [perro.terminar(perro.sentado(v, 0, -2, delantera=(x + a * largo, y + b), boca=boca))
            for a, b, v, boca in ((5, 7, 0, "cerrada"), (12, 1, -0.2, "abierta"),
                                  (15, -3, 0, "lengua"), (15, -1, -0.2, "lengua"))]


@encajado
def rodar(perro):
    risa = {"ojos": "risa", "boca": "lengua"}
    return [perro.terminar(cuadro) for cuadro in (
        perro.echado(ojos="risa"),
        perro.boca_arriba(0, ((2, -7), (6, -9)), ((-4, -7), (1, -9)), boca="abierta"),
        perro.boca_arriba(0.05, ((3, -12), (5, -13)), ((2, -12), (4, -13)), vuelta=True, **risa),
        perro.boca_arriba(-0.05, ((-3, -12), (0, -13)), ((-4, -12), (-1, -13)), vuelta=True,
                          **risa),
        perro.echado(1, de_espaldas=True, asoman=True),
        perro.echado(0, de_espaldas=True),
        perro.echado(2, ojos="bostezo"),
        perro.inclinado(0.1, vaiven=0.3, **risa))]


@encajado
def muerto(perro):
    tiesas, vencidas = ((0, -13), (3, -13)), ((4, -12), (7, -11))
    # Las de delante no se inclinan: asomarían sueltas por encima de la cabeza.
    delante, delante_vencidas = ((0, -13), (-3, -13)), ((-1, -12), (-4, -11))
    susto, teatro = ({"ojos": o, "boca": b} for o, b in (("grandes", "grande"),
                                                         ("muertos", "lengua")))
    return [perro.terminar(cuadro) for cuadro in (
        perro.de_pie(giro=-0.3, cabeza_dy=2, **susto),
        perro.boca_arriba(-0.35, ((6, -8), (9, -6)), ((-6, -10), (-2, -12)), **susto),
        perro.boca_arriba(0, delante, tiesas, **teatro),
        perro.boca_arriba(0, delante_vencidas, vencidas, (-1, 1), **teatro))]


def escarbar(perro):
    cercana, lejana = ((15, 6), (6, 0), (0, 0), (8, 4)), ((0, 0), (6, 4), (10, 6), (4, 0))

    def dibujar(perro):
        baja = perro.hasta(28)
        return [perro.terminar(perro.inclinado(0.24, 0, 0, ((0, 0), cerca, (0, 0), lejos),
                                               (-1, baja + i % 2), v, boca="lengua"))
                for i, (cerca, lejos, v) in enumerate(zip(cercana, lejana, (0, 0.2, 0.3, 0.1)))]

    return [echar_tierra(cuadro, i)
            for i, cuadro in enumerate(encajar(dibujar, perro.piezas, HUECO_TIERRA))]


@encajado
def olfatear(perro):
    baja = perro.hasta_el_suelo()
    return [perro.terminar(perro.inclinado(0.3, cabeza=(x, baja + y), vaiven=v, cabeza_giro=g,
                                           mira=(m, 0), ojos="medio", boca="recta"))
            for x, y, g, m, v in ((-1, 0, 0.25, 0, 0), (0, 1, 0.35, 0, 0.12),
                                  (1, 0, 0.25, 1, 0.24), (0, 1, 0.35, 1, 0.12))]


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
    Estado.ATRAPAR: (atrapar, 100, False),
    Estado.COMER: (comer, 160, True),
    Estado.BEBER: (beber, 140, True),
    Estado.RASCARSE: (rascarse, 90, True),
    Estado.BOSTEZAR: (bostezar, 300, False),
    Estado.PATA: (pata, 200, False),
    Estado.RODAR: (rodar, 110, False),
    Estado.MUERTO: (muerto, 350, False),
    Estado.ESCARBAR: (escarbar, 100, True),
    Estado.OLFATEAR: (olfatear, 180, True),
}


def punto_boca(piezas):
    """Dónde queda, de pie, el centro de lo que lleva en la boca: bajo el hocico, sin taparlo."""
    x, y = piezas.posturas["de_pie"].cabeza
    return [x + piezas.cabeza.boca[0] + 2, y + piezas.cabeza.boca[1] + 4]


# --- Salida ------------------------------------------------------------------

def con_tierra(paleta):
    """Añade los tonos de la tierra; si ya hay 16 colores, los del perro que más se acercan."""
    def rgb(color):
        return bytes.fromhex(color[1:])

    paleta, propios = dict(paleta), {paleta[x] for x in set(paleta) - set("kKtTYGp")}
    for letra, color in TIERRA.items():
        if len(set(paleta.values())) >= 16:
            color = min(propios - {paleta.get("e")}, key=lambda c: math.dist(rgb(c), rgb(color)))
        paleta[letra] = color
    return paleta


def a_imagen(dibujo, paleta, nombre):
    paleta = {letra: paleta[otra] for letra, otra in SUPLENTES.items()} | con_tierra(paleta)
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


def guardar(dibujos, carpeta=CARPETA, comunes=True):
    """Escribe las tiras de cada (raza, color) y las medidas de cada raza: el alcance del paso, que
    la ventana usa para que no le resbalen los pies, y el punto donde lleva algo en la boca. Si
    `comunes`, también lo que es igual para todas: los tiempos y los objetos."""
    for (raza, color), tiras in dibujos.items():
        destino = carpeta / raza / color
        destino.mkdir(parents=True, exist_ok=True)
        for estado, cuadros in tiras.items():
            en_fila(cuadros).save(destino / f"{estado}.png")
        piezas = PIEZAS[raza]
        guardar_json(carpeta / raza / "medidas.json",
                     {"alcance": piezas.alcance, "boca": punto_boca(piezas)})
    if not comunes:
        return
    tiras = next(iter(dibujos.values()))
    datos = {estado: {"fotogramas": len(tiras[estado]), "ms": ms, "repite": repite}
             for estado, (_, ms, repite) in ANIMACIONES.items()}
    guardar_json(carpeta / "animaciones.json", datos)
    destino = carpeta / "objetos"
    destino.mkdir(exist_ok=True)
    for nombre, imagen in dibujar_cosas().items():
        imagen.save(destino / f"{nombre}.png")


def dibujar_todo(razas=PIEZAS):
    return {(raza, color): tiras
            for raza in razas for color, tiras in dibujar_colores(PIEZAS[raza]).items()}


def main(argumentos=None, carpeta=CARPETA):
    opciones = argparse.ArgumentParser(description="Crea los dibujos del perrito.")
    opciones.add_argument("--muestra", type=Path, metavar="RUTA",
                          help="crea además un GIF animado y, al lado, una lámina PNG")
    opciones.add_argument("--raza", choices=PIEZAS, help="dibuja y escribe solo esa raza")
    elegido = opciones.parse_args(argumentos)
    ruta = elegido.muestra
    dibujos = dibujar_todo([elegido.raza] if elegido.raza else PIEZAS)
    guardar(dibujos, carpeta, comunes=not elegido.raza)
    if ruta:
        tiempos = {estado: (ms, repite) for estado, (_, ms, repite) in ANIMACIONES.items()}
        guardar_muestra(ruta, dibujos, tiempos)


if __name__ == "__main__":
    main()
