"""Reconocer y quitar el nombre "Darchenco" en lo que transcribe Whisper."""
import re
import unicodedata

from rapidfuzz import fuzz

UMBRAL = 85  # parecido mínimo (0 a 100) para darlo por dicho


def _como_suena(palabra: str) -> str:
    """Minúsculas, sin acentos y escrita según suena, para comparar por sonido."""
    descompuesta = unicodedata.normalize("NFKD", palabra.lower())
    plana = "".join(c for c in descompuesta if not unicodedata.combining(c))
    plana = plana.replace("sh", "ch")
    plana = re.sub(r"c(?=[ei])", "s", plana)
    # La "ch" es un sonido propio: su "c" no se toca.
    return re.sub(r"qu|c(?!h)", "k", plana)


NOMBRE = _como_suena("Darchenco")


def _buscar(texto: str) -> list[tuple[int, int]]:
    """Posiciones (inicio, fin) del nombre dentro del texto original, en orden."""
    palabras = list(re.finditer(r"\w+", texto))
    candidatos = []
    # Whisper a veces parte el nombre en dos ("dar chenco").
    for largo in (1, 2):
        for i in range(len(palabras) - largo + 1):
            grupo = palabras[i:i + largo]
            unido = "".join(_como_suena(p.group()) for p in grupo)
            parecido = fuzz.ratio(unido, NOMBRE)
            if parecido >= UMBRAL:
                candidatos.append((parecido, grupo[0].start(), grupo[-1].end()))

    # Gana el más parecido: en "oye Darchenco" no hay que llevarse el "oye".
    elegidos: list[tuple[int, int]] = []
    for _, inicio, fin in sorted(candidatos, key=lambda c: -c[0]):
        if all(fin <= a or inicio >= b for a, b in elegidos):
            elegidos.append((inicio, fin))
    return sorted(elegidos)


def contiene_nombre(texto: str) -> bool:
    return bool(_buscar(texto))


def quitar_nombre(texto: str) -> str:
    """El texto sin el nombre ni la puntuación que lo acompañaba."""
    for inicio, fin in reversed(_buscar(texto)):
        antes = texto[:inicio].rstrip()
        despues = texto[fin:].lstrip(" \t\n,.;:")
        if not re.search(r"\w", despues):
            # El nombre cerraba la frase: "¿Estás ahí, Darchenco?" -> "¿Estás ahí?"
            antes = antes.rstrip(",;:")
            texto = antes + despues
        else:
            texto = f"{antes} {despues}".strip()
    return texto if re.search(r"\w", texto) else ""
