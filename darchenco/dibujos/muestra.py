"""Muestra para revisar los dibujos a ojo: un GIF con todo en marcha y una lámina PNG."""

from PIL import Image, ImageDraw, ImageFont

from darchenco.estados import Estado

ESCALA = 4
MARGEN = 12
ROTULO = 26
FONDO = "#8fa3b0"
LETRA = ImageFont.load_default(15)


def ampliar(imagen):
    return imagen.resize((imagen.width * ESCALA, imagen.height * ESCALA), Image.Resampling.NEAREST)


def hoja(dibujos):
    """Lámina fija con todos los fotogramas de todos los estados."""
    filas = [(f"{raza} {color}: {estado}", [ampliar(cuadro) for cuadro in cuadros])
             for (raza, color), tiras in dibujos.items() for estado, cuadros in tiras.items()]
    celda = filas[0][1][0].width
    alto = celda + ROTULO + MARGEN
    lamina = Image.new("RGB", (max(len(cuadros) for _, cuadros in filas) * celda + 2 * MARGEN,
                               alto * len(filas) + MARGEN), FONDO)
    pincel = ImageDraw.Draw(lamina)
    for i, (nombre, cuadros) in enumerate(filas):
        y = MARGEN + i * alto
        pincel.text((MARGEN, y), nombre, "black", LETRA)
        for j, cuadro in enumerate(cuadros):
            lamina.paste(cuadro, (MARGEN + j * celda, y + ROTULO), cuadro)
    return lamina


def animacion(dibujos, tiempos, segundos=12, paso=30, columnas=5):
    """Fotogramas y duraciones de un GIF con todos los dibujos a la vez, cada uno a su ritmo.

    Los que no se repiten vuelven a empezar tras un segundo quietos, solo para poder verlos.
    """
    tiras = {(perro, estado): [ampliar(cuadro) for cuadro in cuadros]
             for perro, estados in dibujos.items() for estado, cuadros in estados.items()}

    def cual(clave, ms):
        """Fotograma que toca: el estado del que sale y su número."""
        perro, estado = clave
        duracion, repite = tiempos[estado]
        cuantos = len(tiras[clave])
        i = ms % (duracion * cuantos + (0 if repite else 1000)) // duracion
        return (clave, i) if i < cuantos else ((perro, Estado.QUIETO), 0)

    celda = next(iter(tiras.values()))[0].width
    ancho, alto = celda + MARGEN, celda + ROTULO + MARGEN
    filas = -(-len(tiras) // columnas)
    vacia = Image.new("RGB", (ancho * columnas + MARGEN, alto * filas + MARGEN), FONDO)
    pincel = ImageDraw.Draw(vacia)
    sitios = {clave: (MARGEN + i % columnas * ancho, MARGEN + i // columnas * alto)
              for i, clave in enumerate(tiras)}
    for ((raza, color), estado), (x, y) in sitios.items():
        pincel.text((x + celda // 2, y), f"{raza} {color}: {estado}", "black", LETRA, anchor="mt")

    imagenes, duraciones, anterior = [], [], None
    for ms in range(0, segundos * 1000, paso):
        actual = {clave: cual(clave, ms) for clave in tiras}
        if actual == anterior:
            duraciones[-1] += paso
            continue
        anterior = actual
        imagen = vacia.copy()
        for clave, (x, y) in sitios.items():
            origen, i = actual[clave]
            cuadro = tiras[origen][i]
            imagen.paste(cuadro, (x, y + ROTULO), cuadro)
        imagenes.append(imagen.quantize(64, dither=Image.Dither.NONE))
        duraciones.append(paso)
    return imagenes, duraciones


def guardar_muestra(ruta, dibujos, tiempos):
    """Escribe RUTA.gif y RUTA.png. `tiempos` da los milisegundos de cada estado y si se repite."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    hoja(dibujos).save(ruta.with_suffix(".png"))
    (primera, *resto), duraciones = animacion(dibujos, tiempos)
    primera.save(ruta.with_suffix(".gif"), save_all=True, append_images=resto,
                 duration=duraciones, loop=0)
