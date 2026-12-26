"""Convertir el audio continuo del micrófono en frases sueltas."""
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

UMBRAL_VOZ = 0.5     # probabilidad a partir de la cual un bloque es voz
SILENCIO_FINAL = 0.6  # segundos de silencio que cierran la frase
MINIMO_VOZ = 0.3     # con menos voz que esto es un ruido, no una frase
MAXIMO = 15.0        # duración a la que se corta la frase aunque sigan hablando
PREVIO = 0.3         # audio anterior a la voz que se conserva


@dataclass
class Frase:
    audio: bytes
    fin_voz: float  # instante del último bloque con voz


class Segmentador:
    def __init__(self, prob_voz: Callable[[bytes], float], bytes_bloque: int,
                 segundos_bloque: float):
        self.prob_voz = prob_voz
        self.bytes_bloque = bytes_bloque  # tamaño que debe tener cada bloque
        # Se cuenta en bloques enteros: sumar decimales acumula error.
        self._silencio_final = round(SILENCIO_FINAL / segundos_bloque)
        self._minimo_voz = round(MINIMO_VOZ / segundos_bloque)
        self._maximo = round(MAXIMO / segundos_bloque)
        self._previo: deque[bytes] = deque(maxlen=round(PREVIO / segundos_bloque))
        self._empezar_de_cero()

    def _empezar_de_cero(self) -> None:
        self._bloques: list[bytes] = []  # la frase en curso; vacía si no hay
        self._con_voz = 0
        self._silencio = 0  # bloques seguidos sin voz
        self._fin_voz = 0.0

    def procesar(self, bloque: bytes, ahora: float) -> Frase | None:
        """Añade un bloque, que acaba en `ahora`, y devuelve la frase si se cierra."""
        voz = self.prob_voz(bloque) >= UMBRAL_VOZ
        if not self._bloques:
            if not voz:
                self._previo.append(bloque)
                return None
            self._bloques = list(self._previo)
            self._previo.clear()

        self._bloques.append(bloque)
        if voz:
            self._con_voz += 1
            self._silencio = 0
            self._fin_voz = ahora
        else:
            self._silencio += 1

        callado = self._silencio >= self._silencio_final
        if not callado and len(self._bloques) < self._maximo:
            return None

        frase = None
        if self._con_voz >= self._minimo_voz:
            frase = Frase(b"".join(self._bloques), self._fin_voz)
        if callado:
            # El silencio del final sirve de previo a la frase siguiente.
            self._previo.extend(self._bloques)
        self._empezar_de_cero()
        return frase
