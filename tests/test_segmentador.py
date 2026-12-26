from darchenco.habla.segmentador import Frase, Segmentador

SEG = 0.1  # segundos por bloque de prueba


def bloque(voz: int, n: int) -> bytes:
    """Bloque falso: el primer byte dice si hay voz y el segundo lo identifica."""
    return bytes([voz, n % 256])


def nuevo() -> Segmentador:
    return Segmentador(lambda b: float(b[0]), bytes_bloque=2, segundos_bloque=SEG)


def pasar(seg: Segmentador, patron: list[int]) -> tuple[list[bytes], list[tuple[int, Frase]]]:
    """Mete un bloque por cada 1 (voz) o 0 (silencio) del patrón.

    Devuelve los bloques usados y las frases, cada una con el número de bloque
    (desde 1) en el que salió. El bloque i acaba en el instante i * SEG.
    """
    bloques = [bloque(voz, i) for i, voz in enumerate(patron, 1)]
    frases = []
    for i, b in enumerate(bloques, 1):
        frase = seg.procesar(b, i * SEG)
        if frase:
            frases.append((i, frase))
    return bloques, frases


def test_frase_normal():
    bloques, frases = pasar(nuevo(), [1] * 10 + [0] * 6)
    assert frases == [(16, Frase(b"".join(bloques), 10 * SEG))]


def test_ruido_corto():
    seg = nuevo()
    _, frases = pasar(seg, [1] * 2 + [0] * 6)
    assert frases == []
    # Tras descartar sigue sirviendo, y como previo quedan solo 0,3 s de silencio.
    bloques, frases = pasar(seg, [1] * 3 + [0] * 6)
    cola = b"".join(bloque(0, n) for n in (6, 7, 8))
    assert frases == [(9, Frase(cola + b"".join(bloques), 3 * SEG))]


def test_pausa_breve():
    bloques, frases = pasar(nuevo(), [1] * 5 + [0] * 3 + [1] * 5 + [0] * 6)
    assert frases == [(19, Frase(b"".join(bloques), 13 * SEG))]


def test_maximo():
    seg = nuevo()
    bloques, frases = pasar(seg, [1] * 150)
    assert frases == [(150, Frase(b"".join(bloques), 150 * SEG))]
    # La siguiente frase empieza de cero, sin repetir audio de la cortada.
    bloques, frases = pasar(seg, [1] * 3 + [0] * 6)
    assert frases == [(9, Frase(b"".join(bloques), 3 * SEG))]


def test_previo():
    bloques, frases = pasar(nuevo(), [0] * 3 + [1] * 5 + [0] * 6)
    assert frases == [(14, Frase(b"".join(bloques), 8 * SEG))]
