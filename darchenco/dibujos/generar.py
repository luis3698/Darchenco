"""Crea los dibujos del perrito: una tira PNG por raza, color y estado, y `animaciones.json`.

    python -m darchenco.dibujos.generar [--muestra RUTA.gif]

Cada pieza es un diccionario {(x, y): letra de la paleta}. Las piezas se rellenan sin borde,
`contorno` les pone el suyo y `unir` las apila: la última queda delante.
"""

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from darchenco.dibujos.piezas import PIEZAS, Bulto, Piezas
from darchenco.estados import Estado

LADO = 48
SUELO = LADO - 2  # última fila de relleno; debajo solo va el borde
EJE_AIRE = 24  # columna sobre la que se inclina el cuerpo en el aire
CARPETA = Path(__file__).parent

# --- Rasgos y símbolos comunes a todas las razas -----------------------------

OJOS = {
    "abiertos": ["NNN", "NWN", "NNN", "NNN"],
    "medio": ["...", "KKK", "NNN", "NNN"],
    "cerrados": ["....", "....", "N..N", ".NN."],
    "felices": ["....", ".NN.", "N..N", "N..N"],
    "arriba": ["NWN", "NNN", "NNN", "WWW"],
    "grandes": ["NNNN", "NWWN", "NWNN", "NNNN", "NNNN"],
    "tras_gafas": ["...", "WNN", "NNN", "NNN"],
    "aburridos": ["KKKK", "NNNN", "WNNW", "...."],
}

BOCAS = {
    "cerrada": ["N..N..N", ".NN.NN."],
    "abierta": ["NNNNN", ".NPN.", "..N.."],
    "grande": ["NNNNN", "NMMMN", "NMPMN", ".NNN."],
    "lengua": ["NNNNN", "NMMMN", ".PPP.", ".PPP.", "..P.."],
    "recta": [".....", ".NNN."],
    "torcida": ["...NN", ".NN.."],
}

NARIZ = ["NNN", ".N."]
CRISTAL = [".NNNNN.", "NGGGGGN", "NGGGGGN", "NGGGGGN", "NGGGGGN", "NGGGGGN", ".NNNNN."]

INTERROGACION = [
    ".CCCC.",
    "CC..CC",
    "....CC",
    "..CCC.",
    "..CC..",
    "......",
    "..CC..",
]

# Pliegue del cogote del que lo sujeta el ratón.
PELLEJO = ["...OO...", "..OOKO..", "..OOKO..", "..OKOO..", ".OOKOKO.", ".OKOOKOO", "OOKOOOKO",
           "OOOOOOOO", "OOOOOOOO"]

ZETA = ["CCCCCC", "...CC.", "..CC..", ".CC...", "CCCCCC"]
ZETA_PEQUEÑA = ["CCCC", "..C.", ".C..", "CCCC"]


# --- Herramientas ------------------------------------------------------------

def mapa(filas, x, y):
    return {(x + i, y + j): letra
            for j, fila in enumerate(filas) for i, letra in enumerate(fila) if letra != "."}


def elipse(x0, y0, x1, y1, letra):
    """Elipse que ocupa justo esa caja, bordes incluidos."""
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0 + 1) / 2, (y1 - y0 + 1) / 2
    return {(x, y): letra for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1}


def caja(x0, y0, x1, y1, letra):
    return {(x, y): letra for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}


def unir(*piezas):
    total = {}
    for pieza in piezas:
        total |= pieza
    return total


def pintar(pieza, *manchas):
    """Colorea la pieza con manchas que no se salen de ella."""
    return pieza | {p: letra for p, letra in unir(*manchas).items() if p in pieza}


def contorno(pieza):
    borde = {(x + a, y + b): "K" for x, y in pieza
             for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))}
    return borde | pieza


def reflejar(filas):
    return [fila[::-1] for fila in filas]


def inclinar(pieza, k, cx):
    """Sube o baja columnas enteras. Con `k` positivo baja el lado derecho."""
    return {(x, y + round((x - cx) * k)): letra for (x, y), letra in pieza.items()}


def ladear(pieza, k, cx, cy):
    """Giro pequeño: inclina y luego corre filas enteras, sin dejar huecos."""
    pieza = inclinar(pieza, k, cx)
    return {(x - round((y - cy) * k / 2), y): letra for (x, y), letra in pieza.items()}


def ladear_punto(x, y, k, cx, cy):
    """Dónde queda un punto tras `ladear`; sirve para mover piezas enteras sin deformarlas."""
    (punto,) = ladear({(x, y): ""}, k, cx, cy)
    return punto


def pata(x, y, grosor, colores, dx=0, alza=0):
    """Pata desde (x, y) hasta el suelo. `dx` adelanta el pie y `alza` lo levanta."""
    fin = SUELO - alza
    pierna, pie = colores
    dibujo = {}
    for fila in range(y, fin + 1):
        px = x + round(dx * (fila - y) / max(fin - y, 1))
        dibujo |= caja(px, fila, px + grosor - 1 + (fila > fin - 2), fila,
                       pie if fila > fin - 3 else pierna)
    return dibujo


def pata_suelta(x, y, grosor, colores, dx, dy):
    """Pata en cualquier dirección, para cuando no pisa."""
    pasos = max(abs(dx), abs(dy), 1)
    dibujo = {}
    for i in range(pasos + 1):
        px, py = x + round(dx * i / pasos), y + round(dy * i / pasos)
        dibujo |= elipse(px, py, px + grosor - 1, py + grosor - 1, colores[i > pasos - 3])
    return dibujo


def pintar_bulto(bulto: Bulto, dy=0):
    relleno, manchas = ([elipse(x0, y0 + dy, x1, y1 + dy, letra) for x0, y0, x1, y1, letra in grupo]
                        for grupo in (bulto.relleno, bulto.manchas))
    return pintar(unir(*relleno), *manchas)


# --- Posturas ----------------------------------------------------------------

class Perro:
    """Monta las piezas de una raza en las posturas comunes."""

    def __init__(self, piezas: Piezas):
        self.piezas = piezas

    def cabeza(self, x, y, ojos="abiertos", boca="cerrada", orejas=("normal", "normal"),
               giro=0.0, gafas=None, mira=(0, 0), espejo=False, giro_collar=0.0):
        """Cabeza con collar y cara.

        `mira` desplaza los rasgos, `gafas` es el sitio del brillo del cristal y `espejo` la
        vuelve hacia atrás. `giro_collar` lo ladea para que siga a una barbilla levantada.
        """
        piezas, cara = self.piezas, self.piezas.cara
        cx, cy = x + cara.eje[0], y + cara.eje[1]

        def sitio(px, py):
            return ladear_punto(x + px, y + py, giro, cx, cy)

        def rasgo(filas, rx, ry):
            """Pone un rasgo centrado en (rx, ry) de la cabeza, sin deformarlo al ladearla."""
            px, py = sitio(rx + mira[0], ry + mira[1])
            dibujo.update(mapa(filas, px - len(filas[0]) // 2, py))

        fondo = ladear(mapa(piezas.cabeza, x, y), giro, cx, cy)
        izquierda, derecha = (piezas.orejas[forma] for forma in orejas)
        for filas, punto in zip((izquierda, reflejar(derecha)), cara.orejas):
            ox, oy = sitio(*punto)
            fondo = mapa(filas, ox - len(filas[0]) // 2, oy + 1 - len(filas)) | fondo
        dibujo = self.collar(x, y, giro_collar) | contorno(fondo)

        if gafas is None:
            for punto in cara.cejas:
                rasgo(piezas.ceja, *punto)
            for punto in cara.ojos:
                rasgo(OJOS[ojos], *punto)
        else:
            for rx, ry in cara.ojos:
                rasgo(CRISTAL, rx, ry - 3)
                rasgo(["WW"], rx + gafas, ry - 2)
                rasgo(OJOS["tras_gafas"], rx, ry - 2)
            (ix, iy), (dx, _) = cara.ojos
            rasgo(["NNNN"], ix - 5, iy - 1)  # patilla
            for px in range(ix + 4, dx - 3):
                rasgo(["N"], px, iy - 1)     # puente
        rasgo(NARIZ, *cara.nariz)
        rasgo(BOCAS[boca], *cara.boca)
        if espejo:
            return {(2 * cx - px, py): letra for (px, py), letra in dibujo.items()}
        return dibujo

    def collar(self, x, y, giro=0.0):
        """Collar que asoma bajo una cabeza puesta en (x, y)."""
        cara = self.piezas.cara
        cx, cy = x + cara.eje[0], y + cara.eje[1]
        dx, dy, ancho, alto = cara.collar
        x, y = x + dx, y + dy
        if y + alto > SUELO:
            return {}  # tumbado no se ve
        banda = elipse(x, y, x + ancho - 1, y + alto - 1, "R")
        px, py = ladear_punto(x + ancho // 2 + 1, y + alto - 1, giro, cx, cy)
        return unir(contorno(ladear(banda, giro, cx, cy)),
                    contorno(caja(px, py, px + 1, py + 1, "Y")))

    def cola(self, x, y, vaiven=0):
        """`vaiven` inclina la punta hacia los lados dejando fija la base."""
        base = y + len(self.piezas.cola) - 1
        return contorno({(px + round(vaiven * (base - py) / 10), py): letra
                         for (px, py), letra in mapa(self.piezas.cola, x, y).items()})

    def pata(self, postura, cual, avance=0, alza=0, dy=0):
        """Pata apoyada en el suelo."""
        x, y = postura.patas[cual]
        alcance = self.piezas.alcance
        return pata(x, y + dy, self.piezas.grosor_pata, self._pelo(cual),
                    round(avance * alcance), round(alza * alcance))

    def pata_suelta(self, postura, cual, pie, pelo=None, k=0.0):
        """Pata en el aire; `pie` es (dx, dy) desde su nacimiento y `k`, lo inclinado del cuerpo."""
        x, y = postura.patas[cual]
        dx, dy = (round(d * self.piezas.alcance) for d in pie)
        return pata_suelta(x, y + round((x - EJE_AIRE) * k), self.piezas.grosor_pata,
                           pelo or self._pelo(cual), dx, dy)

    def _pelo(self, cual):
        return self.piezas.pelo_patas["lejana" if cual.endswith("lejana") else cual]

    def de_pie(self, dy=0, pasos=((0, 0),) * 4, cola_dy=0, cabeza_dy=0, vaiven=0, **gesto):
        """A cuatro patas; `gesto` va a `cabeza`.

        `pasos` es (avance, alzada) de: trasera cercana, delantera cercana, trasera lejana,
        delantera lejana.
        """
        postura = self.piezas.posturas["de_pie"]
        tras, dela, tras_lejos, dela_lejos = pasos
        (cola_x, cola_y), (cabeza_x, cabeza_y) = postura.cola, postura.cabeza
        return unir(contorno(self.pata(postura, "trasera_lejana", *tras_lejos, dy)),
                    contorno(self.pata(postura, "delantera_lejana", *dela_lejos, dy)),
                    contorno(unir(pintar_bulto(postura.tronco, dy),
                                  self.pata(postura, "trasera", *tras, dy),
                                  self.pata(postura, "delantera", *dela, dy))),
                    self.cola(cola_x, cola_y + dy + cola_dy, vaiven),
                    self.cabeza(cabeza_x, cabeza_y + dy + cabeza_dy, **gesto))

    def en_el_aire(self, k, delanteras, traseras, **gesto):
        """Estirado y sin suelo, con el morro hacia arriba si `k` es negativo.

        Cada pata, primero la cercana, es (dx, dy) del pie respecto a su nacimiento.
        """
        postura = self.piezas.posturas["aire"]
        tronco = pintar_bulto(postura.tronco)
        # La cola y la cabeza suben o bajan con el extremo del tronco al que van unidas.
        columnas = [x for x, _ in tronco]
        (cola_x, cola_y), (cabeza_x, cabeza_y) = postura.cola, postura.cabeza
        cola_y += round((min(columnas) + 1 - EJE_AIRE) * k)
        cabeza_y += round((max(columnas) - EJE_AIRE) * k)
        return unir(contorno(self.pata_suelta(postura, "delantera_lejana", delanteras[1], k=k)),
                    contorno(self.pata_suelta(postura, "trasera_lejana", traseras[1], k=k)),
                    contorno(unir(inclinar(tronco, k, EJE_AIRE),
                                  self.pata_suelta(postura, "delantera", delanteras[0], k=k),
                                  self.pata_suelta(postura, "trasera", traseras[0], k=k))),
                    self.cola(cola_x, cola_y),
                    self.cabeza(cabeza_x, cabeza_y, **gesto))

    def tumbado(self, respira=0):
        postura = self.piezas.posturas["tumbado"]

        def apoyar(pieza):
            return contorno({p: letra for p, letra in pieza.items() if p[1] <= SUELO})

        return unir(apoyar(pintar_bulto(postura.tronco, -respira)),
                    apoyar(pintar_bulto(postura.rabo)),
                    self.cabeza(*postura.cabeza, ojos="cerrados"))

    def en_vilo(self, k):
        """Cogido por el pellejo; `k` es la inclinación con la que se balancea."""
        postura = self.piezas.posturas["en_vilo"]
        x, y = postura.cabeza
        pellejo = mapa(PELLEJO, x + self.piezas.cara.eje[0] - 3, y - 7)

        pelo = self._pelo("trasera")  # de frente las cuatro se ven igual

        def balanceo(pieza):
            return contorno({(px - round((py - 22) * k), py): letra
                             for (px, py), letra in pieza.items()})

        return unir(balanceo(pintar_bulto(postura.rabo)),
                    balanceo(unir(pintar_bulto(postura.tronco),
                                  self.pata_suelta(postura, "trasera", (-1, 6), pelo),
                                  self.pata_suelta(postura, "trasera_lejana", (1, 6), pelo))),
                    balanceo(self.pata_suelta(postura, "delantera", (-1, 6), pelo)),
                    balanceo(self.pata_suelta(postura, "delantera_lejana", (1, 6), pelo)),
                    contorno(pellejo),
                    self.cabeza(x, y, ojos="aburridos", boca="recta", mira=(-1, 0)),
                    pellejo)

    def sentado(self, vaiven=0, cabeza_dy=0):
        postura = self.piezas.posturas["sentado"]
        pie_x, pie_y = postura.patas["trasera"]
        x, y = postura.cabeza
        return unir(contorno(self.pata(postura, "delantera_lejana")),
                    self.cola(*postura.cola, vaiven),
                    contorno(unir(pintar_bulto(postura.tronco), self.pata(postura, "delantera"))),
                    contorno(caja(pie_x, pie_y, pie_x + self.piezas.grosor_pata + 2, SUELO,
                                  self._pelo("trasera")[1])),
                    self.cabeza(x, y + cabeza_dy))


# --- Estados: cada función devuelve los fotogramas de un perro ---------------

def quieto(perro):
    return [perro.de_pie(cabeza_dy=c, cola_dy=k) for c, k in ((0, 0), (1, 0), (1, 1), (0, 1))]


def parpadeo(perro):
    return [perro.de_pie(ojos=o) for o in ("medio", "cerrados", "medio")]


def mirar(perro):
    return [perro.de_pie(mira=(2, 0)), perro.de_pie(mira=(2, -1)), perro.de_pie(),
            perro.de_pie(mira=(1, 0), espejo=True)]


def caminar(perro):
    # Un pie: apoyado va hacia atrás a 2 px por fotograma; luego vuelve por el aire.
    ciclo = [(4, 0), (2, 0), (0, 0), (-2, 0), (-4, 0), (-2, 2), (1, 3), (4, 1)]
    return [perro.de_pie(dy=(0, 0, -1, -1)[i % 4], cabeza_dy=(0, 1, 1, 0)[i % 4],
                         pasos=[ciclo[(i + desfase) % 8] for desfase in (0, 2, 4, 6)])
            for i in range(8)]


def saltar(perro):
    bajas = ("baja", "baja")
    return [perro.en_el_aire(-0.2, ((10, 3), (11, 1)), ((-5, 8), (-1, 9)), orejas=bajas),
            perro.en_el_aire(0, ((11, 6), (11, 3)), ((-5, 6), (-2, 8)), orejas=bajas,
                             boca="abierta")]


def caer(perro):
    return [perro.en_el_aire(0.25, delanteras, traseras, ojos="grandes", boca="grande",
                             orejas=("arriba", "arriba"))
            for delanteras, traseras in ((((3, 9), (10, 5)), ((-6, -3), (-5, 7))),
                                         (((6, 8), (10, 1)), ((-6, 2), (-2, 9))))]


def escuchar(perro):
    return [perro.de_pie(giro=0.18, orejas=("arriba", derecha)) for derecha in ("arriba", "normal")]


def pensar(perro):
    puntos = [contorno(caja(x, 2, x + 1, 3, "C")) for x in (26, 32, 38)]
    return [unir(perro.de_pie(ojos="arriba", mira=(1, -1), boca="recta"), *puntos[:n])
            for n in range(4)]


def hablar(perro):
    return [perro.de_pie(boca=b, cabeza_dy=d)
            for b, d in (("cerrada", 0), ("abierta", 0), ("grande", -1), ("abierta", 0))]


def feliz(perro):
    return [perro.de_pie(ojos="felices", boca="lengua", vaiven=v, cabeza_dy=d)
            for v, d in ((-3, 0), (0, -1), (3, 0), (0, -1))]


def confundido(perro):
    return [unir(perro.de_pie(giro=-0.22, giro_collar=-0.22, boca="torcida",
                             orejas=("normal", "baja")),
                 contorno(mapa(INTERROGACION, 7, y))) for y in (4, 5)]


def dormir(perro):
    zetas = [{}, contorno(mapa(ZETA_PEQUEÑA, 27, 17)), contorno(mapa(ZETA, 30, 10)),
             contorno(mapa(ZETA, 33, 4))]
    return [unir(perro.tumbado(respira), zeta) for respira, zeta in zip((0, 1, 1, 0), zetas)]


def gafitas(perro):
    return [perro.de_pie(gafas=brillo) for brillo in (-1, 2)]


def colgado(perro):
    return [perro.en_vilo(k) for k in (-0.14, 0, 0.14, 0)]


def sentado(perro):
    return [perro.sentado(), perro.sentado(vaiven=-2, cabeza_dy=1)]


ANIMACIONES = {  # fotogramas, milisegundos de cada uno y si se repite
    Estado.QUIETO: (quieto, 350, True),
    Estado.PARPADEO: (parpadeo, 70, False),
    Estado.MIRAR: (mirar, 600, False),
    Estado.CAMINAR: (caminar, 90, True),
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

def a_imagen(dibujo, paleta):
    imagen = Image.new("RGBA", (LADO, LADO))
    for (x, y), letra in dibujo.items():
        if not (0 <= x < LADO and 0 <= y < LADO):
            raise ValueError(f"el dibujo se sale del cuadro en ({x}, {y})")
        imagen.putpixel((x, y), (*bytes.fromhex(paleta[letra][1:]), 255))
    return imagen


def dibujar(piezas, paleta):
    """Todas las tiras de una raza en un color: {estado: [fotogramas]}."""
    perro = Perro(piezas)
    return {estado: [a_imagen(dibujo, paleta) for dibujo in cuadros(perro)]
            for estado, (cuadros, _, _) in ANIMACIONES.items()}


def en_fila(cuadros):
    tira = Image.new("RGBA", (LADO * len(cuadros), LADO))
    for i, cuadro in enumerate(cuadros):
        tira.paste(cuadro, (i * LADO, 0))
    return tira


def guardar(dibujos):
    """Escribe las tiras de cada (raza, color) y los tiempos comunes a todas."""
    for (raza, color), tiras in dibujos.items():
        carpeta = CARPETA / raza / color
        carpeta.mkdir(parents=True, exist_ok=True)
        for estado, cuadros in tiras.items():
            en_fila(cuadros).save(carpeta / f"{estado}.png")
    tiras = next(iter(dibujos.values()))
    datos = {estado: {"fotogramas": len(tiras[estado]), "ms": ms, "repite": repite}
             for estado, (_, ms, repite) in ANIMACIONES.items()}
    (CARPETA / "animaciones.json").write_text(json.dumps(datos, indent=2) + "\n", "utf-8",
                                              newline="\n")


# --- Muestra para revisar los dibujos a ojo ----------------------------------

ESCALA = 4
CELDA = LADO * ESCALA
MARGEN = 12
ROTULO = 26
FONDO = "#8fa3b0"
LETRA = ImageFont.load_default(15)


def ampliar(imagen):
    return imagen.resize((imagen.width * ESCALA, imagen.height * ESCALA), Image.Resampling.NEAREST)


def hoja(dibujos):
    """Lámina fija con todos los fotogramas de todos los estados."""
    filas = [(f"{raza} {color}: {estado}", ampliar(en_fila(cuadros)))
             for (raza, color), tiras in dibujos.items() for estado, cuadros in tiras.items()]
    alto = CELDA + ROTULO + MARGEN
    lamina = Image.new("RGB", (max(tira.width for _, tira in filas) + 2 * MARGEN,
                               alto * len(filas) + MARGEN), FONDO)
    pincel = ImageDraw.Draw(lamina)
    for i, (nombre, tira) in enumerate(filas):
        y = MARGEN + i * alto
        pincel.text((MARGEN, y), nombre, "black", LETRA)
        lamina.paste(tira, (MARGEN, y + ROTULO), tira)
    return lamina


def animacion(dibujos, segundos=12, paso=30, columnas=5):
    """Fotogramas y duraciones de un GIF con todos los dibujos a la vez, cada uno a su ritmo.

    Los que no se repiten vuelven a empezar tras un segundo quietos, solo para poder verlos.
    """
    tiras = {(perro, estado): cuadros
             for perro, estados in dibujos.items() for estado, cuadros in estados.items()}

    def cual(clave, ms):
        perro, estado = clave
        cuadros, (_, duracion, repite) = tiras[clave], ANIMACIONES[estado]
        i = ms % (duracion * len(cuadros) + (0 if repite else 1000)) // duracion
        return cuadros[i] if i < len(cuadros) else tiras[perro, Estado.QUIETO][0]

    grandes = {id(c): ampliar(c) for cuadros in tiras.values() for c in cuadros}
    ancho, alto = CELDA + MARGEN, CELDA + ROTULO + MARGEN
    filas = -(-len(tiras) // columnas)
    vacia = Image.new("RGB", (ancho * columnas + MARGEN, alto * filas + MARGEN), FONDO)
    pincel = ImageDraw.Draw(vacia)
    sitios = {clave: (MARGEN + i % columnas * ancho, MARGEN + i // columnas * alto)
              for i, clave in enumerate(tiras)}
    for ((raza, color), estado), (x, y) in sitios.items():
        pincel.text((x + CELDA // 2, y), f"{raza} {color}: {estado}", "black", LETRA, anchor="mt")

    imagenes, duraciones, anterior = [], [], None
    for ms in range(0, segundos * 1000, paso):
        actual = {clave: cual(clave, ms) for clave in tiras}
        if actual == anterior:
            duraciones[-1] += paso
            continue
        anterior = actual
        imagen = vacia.copy()
        for clave, (x, y) in sitios.items():
            grande = grandes[id(actual[clave])]
            imagen.paste(grande, (x, y + ROTULO), grande)
        imagenes.append(imagen.quantize(64, dither=Image.Dither.NONE))
        duraciones.append(paso)
    return imagenes, duraciones


def main():
    opciones = argparse.ArgumentParser(description="Crea los dibujos del perrito.")
    opciones.add_argument("--muestra", type=Path, metavar="RUTA.gif",
                          help="crea además un GIF animado y, al lado, una lámina PNG")
    ruta = opciones.parse_args().muestra
    dibujos = {(nombre, color): dibujar(piezas, paleta)
               for nombre, piezas in PIEZAS.items() for color, paleta in piezas.colores.items()}
    guardar(dibujos)
    if ruta:
        hoja(dibujos).save(ruta.with_suffix(".png"))
        (primera, *resto), duraciones = animacion(dibujos)
        primera.save(ruta, save_all=True, append_images=resto, duration=duraciones, loop=0)


if __name__ == "__main__":
    main()
