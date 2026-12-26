"""Conducta del perrito: qué hace y dónde está en cada momento.

No sabe nada de Qt ni de Windows. Quien lo usa llama a avanzar() en cada
fotograma y lee x, y, estado y direccion. Las distancias van en píxeles de
pantalla y los tiempos en segundos.
"""

import random
from collections.abc import Callable
from dataclasses import dataclass
from math import sqrt

from darchenco.ajustes import Ajustes
from darchenco.estados import Estado
from darchenco.razas import RAZAS
from darchenco.superficies import ID_SUELO, Rect, Superficie, suelo

LADO_DIBUJO = 48
DT_MAXIMO = 0.1  # tras una suspensión no debe dar un salto enorme
GRAVEDAD = 1800
SEGUNDOS_SALTO = 0.9
PASEOS_POR_SALTO = 3
SALTO_MAXIMO = 4  # veces su ancho, hacia los lados
SEGUNDOS_CLIC = 1.5
SEGUNDOS_CARICIA = 3.0
REPOSO = {"poco": (60, 120), "normal": (15, 40), "mucho": (3, 10)}
# Entre gesto y gesto vuelve a estar quieto. Parpadear y mirar duran lo que su animación.
QUIETO_ENTRE_GESTOS = (2.0, 5.0)
GESTOS = {
    Estado.PARPADEO: (0.21, 0.21),
    Estado.MIRAR: (2.4, 2.4),
    Estado.SENTADO: (3.0, 8.0),
    Estado.RASCARSE: (3.0, 3.0),
    Estado.BOSTEZAR: (1.2, 1.2),
}


@dataclass
class _Salto:
    origen_x: float
    origen_y: float
    destino_x: float
    destino: Superficie
    tiempo: float = 0.0


def centrar(x: float, x1: float, x2: float, lado: int) -> float:
    """La x más cercana en la que el perrito no cuelga por ningún lado."""
    if x2 - x1 <= lado:
        return (x1 + x2) / 2
    return min(max(x, x1 + lado / 2), x2 - lado / 2)


def _seguir(
    superficie: Superficie, x: float, superficies: list[Superficie]
) -> tuple[Superficie, float] | None:
    """Dónde están ahora esa superficie y el punto x que se pisaba en ella.

    Si el tramo conserva el ancho, es que la ventana se ha movido y el punto va
    con ella. Si no, la han tapado o cambiado de tamaño y el punto sigue donde
    estaba. Devuelve None si ya no hay nada bajo ese punto.
    """
    posibles = []
    for s in superficies:
        if s.id != superficie.id:
            continue
        mismo_ancho = s.x2 - s.x1 == superficie.x2 - superficie.x1
        movido = x + (s.x1 - superficie.x1 if mismo_ancho else 0)
        if s.x1 <= movido <= s.x2:
            posibles.append((s, movido))
    return min(posibles, key=lambda p: abs(p[1] - x), default=None)


class Mascota:
    """x, y es el centro de las patas. ajustes y raza se pueden cambiar en cualquier momento."""

    def __init__(self, ajustes: Ajustes, area: Rect, azar: random.Random):
        self.ajustes = ajustes
        self.raza: str = ajustes.raza
        self.direccion = 1
        self.andado = 0.0  # píxeles dados a pie, sin contar lo que lo lleva una ventana
        self.ocupado = False  # otro lo dirige: ni pasea, ni gesticula ni se duerme solo
        self.por_su_cuenta = False  # si está ocupado, que nadie se lo ha pedido
        self.gestos = 0  # clics y caricias que ha recibido
        self.agarres = 0  # veces que lo han agarrado, para notar también las muy breves
        self.energia = 1.0  # multiplica el rasgo paseo
        self.sopor = 1.0  # multiplica el rasgo sueno
        # Se le pregunta justo antes de pasear; si da verdadero, ese paseo no se da.
        self.al_pasear: Callable[[], bool] | None = None
        self._azar = azar
        self._area = area
        self._previas: list[Superficie] = []  # las del fotograma anterior
        self._agarrado = False
        self._superficie: Superficie | None = suelo(area)  # None en el aire
        self._salto: _Salto | None = None
        self._velocidad_caida = 0.0
        self._mostrado: Estado | None = None
        self._resta_mostrado = 0.0
        self._dormido = False
        self._sin_atencion = 0.0
        self._paseos = 0
        self._destino: float | None = None  # hacia dónde anda
        self._ordenado = False  # si ese destino es de ir_a() y no un paseo suyo
        self._prisa = 1.0
        self._reposado = 0.0
        self._suerte_reposo = 0.0
        self._gesto = Estado.QUIETO
        self._resta_gesto = 0.0
        self.x: float = area.x + area.ancho / 2
        self.y: float = area.abajo
        self._empezar_reposo()

    @property
    def lado(self) -> int:
        return LADO_DIBUJO * self.ajustes.tamano

    @property
    def estado(self) -> Estado:
        if self._agarrado:
            return Estado.COLGADO
        if self._salto:
            return Estado.SALTAR
        if self._superficie is None:
            return Estado.CAER
        if self._mostrado:
            return self._mostrado
        if self._dormido:
            return Estado.DORMIR
        if self._destino is not None:
            return Estado.CAMINAR
        return self._gesto

    @property
    def mostrando(self) -> bool:
        """Si enseña una animación sin moverse, por mostrar()."""
        return self._mostrado is not None and self.estado == self._mostrado

    def avanzar(self, dt: float, superficies: list[Superficie], area: Rect) -> None:
        dt = min(max(dt, 0.0), DT_MAXIMO)
        self._area = area
        if not self.ajustes.subir_ventanas:
            superficies = [s for s in superficies if s.id == ID_SUELO]
        self._descontar_mostrado(dt)
        if not self._agarrado:
            # Lo que se le pide cuenta como atención: no se duerme nada más acabar.
            # Lo que hace solo, no: se duerme a su hora, en cuanto acabe.
            atendido = self.ocupado and not self.por_su_cuenta
            self._sin_atencion = 0.0 if atendido else self._sin_atencion + dt
            self._moverse(dt, superficies)
            self._mantener_en_el_area()
        self._previas = superficies

    def _moverse(self, dt: float, superficies: list[Superficie]) -> None:
        if self._salto:
            self._saltar(dt, superficies)
        elif self._superficie:
            self._sostener(superficies)
        if self._superficie:
            self._decidir(dt, superficies)
        elif not self._salto:
            self._caer(dt, superficies)

    # Lo que le hace el usuario

    def clic(self) -> None:
        self.gestos += 1
        dormia = self._dormido
        self._atender()
        if not dormia:
            self.mostrar(Estado.FELIZ, SEGUNDOS_CLIC)

    def acariciar(self) -> None:
        self.gestos += 1
        self._atender()
        self.mostrar(Estado.FELIZ, SEGUNDOS_CARICIA)

    def agarrar(self) -> None:
        self._atender()
        self._mostrado = None
        self._agarrado = True
        self.agarres += 1
        self._superficie = None
        self._salto = None

    def mover(self, x: float, y: float) -> None:
        if self._agarrado:
            self.x, self.y = x, y

    def soltar(self) -> None:
        """Lo deja caer desde donde está, o desde el borde si asomaba fuera."""
        if self._agarrado:
            self._atender()
            self._agarrado = False
            self._velocidad_caida = 0.0
            self.x = centrar(self.x, self._area.x, self._area.derecha, self.lado)
            self.y = max(self.y, self._area.y)

    def hacer_caso(self) -> None:
        """Cuenta como atención sin cortar lo que esté haciendo."""
        self._sin_atencion = 0.0

    def dormir(self) -> None:
        self._mostrado = None
        self._dejar_de_andar()
        self._dormido = True

    def mostrar(self, estado: Estado, segundos: float = 3.0) -> None:
        """Enseña esa animación sin moverse y después vuelve al reposo."""
        self._despertar()
        self._mostrado = estado
        self._resta_mostrado = segundos
        self._empezar_reposo()

    # Órdenes de juegos y demás

    def ir_a(self, x: float, prisa: float = 1.0) -> float:
        """Anda hasta x por donde pisa y devuelve la x a la que llegará.

        En el aire o agarrado no hace nada y devuelve la x actual.
        La orden va con la ventana si esta se mueve; se pierde, sin reanudarse, si
        lo agarran, cae, duerme, muestra algo (clic y caricia) o recibe otra orden.
        Sigue en curso mientras estado sea CAMINAR.
        """
        if self._superficie is None:
            return self.x
        self._interrumpir()
        self._destino = self._dentro_de(self._superficie, x)
        self._ordenado = True
        self._prisa = prisa
        return self._destino

    def bajar_al_suelo(self) -> bool:
        """True si ya pisa el suelo; si está en una ventana, salta recto hasta él.

        En el aire o agarrado no hace nada: hay que repetirlo hasta que dé True.
        """
        if self._superficie is None:
            return False
        if self._superficie.id == ID_SUELO:
            return True
        self._interrumpir()
        self._salto = _Salto(self.x, self.y, self.x, suelo(self._area))
        self._superficie = None
        return False

    def _interrumpir(self) -> None:
        """Deja lo que hacía, dormir incluido, para cumplir una orden."""
        self._despertar()
        self._mostrado = None
        self._empezar_reposo()

    def _despertar(self) -> None:
        if self._dormido:
            self._atender()

    def _atender(self) -> None:
        """Lo despierta si dormía y reinicia la cuenta para dormir."""
        self._dormido = False
        self._sin_atencion = 0.0
        self._empezar_reposo()

    # Dónde se apoya

    def _sostener(self, superficies: list[Superficie]) -> None:
        """Va con la superficie que pisa, o empieza a caer si ya no está."""
        seguida = _seguir(self._superficie, self.x, superficies)
        if seguida is None:
            self._empezar_caida()
            return
        self._superficie, x = seguida
        if self._destino is not None:
            self._destino += x - self.x
        self.x = self._dentro_de(self._superficie, x)
        self.y = self._superficie.y

    def _empezar_caida(self) -> None:
        self._dejar_de_andar()
        self._superficie = None
        self._salto = None
        self._velocidad_caida = 0.0

    def _caer(self, dt: float, superficies: list[Superficie]) -> None:
        self._velocidad_caida += GRAVEDAD * dt
        y = self.y + self._velocidad_caida * dt
        alcanzadas = [
            s for s in superficies
            if s.x1 <= self.x <= s.x2 and s.y <= y and self.y <= max(s.y, self._altura_previa(s))
        ]
        if alcanzadas:
            self._posar(min(alcanzadas, key=lambda s: s.y))
        else:
            self.y = y

    def _altura_previa(self, superficie: Superficie) -> float:
        """La y que tenía bajo el perrito, para que lo recoja si sube mientras él cae."""
        alturas = [
            p.y for p in self._previas if p.id == superficie.id and p.x1 <= self.x <= p.x2
        ]
        return max(alturas, default=superficie.y)

    def _posar(self, superficie: Superficie) -> None:
        self._superficie = superficie
        self._salto = None
        self.x = self._dentro_de(superficie, self.x)
        self.y = superficie.y
        self._empezar_reposo()

    def _mantener_en_el_area(self) -> None:
        area = self._area
        if not (area.x <= self.x <= area.derecha and area.y <= self.y <= area.abajo):
            self._posar(suelo(area))
        self.x = centrar(self.x, area.x, area.derecha, self.lado)

    def _dentro_de(self, superficie: Superficie, x: float) -> float:
        return centrar(x, superficie.x1, superficie.x2, self.lado)

    # Qué hace cuando está apoyado

    def rasgo(self, nombre: str) -> float:
        """Multiplicador de la raza: paseo, velocidad o sueno."""
        raza = RAZAS.get(self.raza) if self.ajustes.caracter else None
        return getattr(raza, nombre) if raza else 1.0

    def _descontar_mostrado(self, dt: float) -> None:
        if self._mostrado:
            self._resta_mostrado -= dt
            if self._resta_mostrado <= 0:
                self._mostrado = None

    def _decidir(self, dt: float, superficies: list[Superficie]) -> None:
        if self._mostrado:
            return
        if not self._ordenado:  # una orden se cumple antes de dormirse
            if self.ocupado:
                self._quedarse_quieto()
                return
            sueno = self.rasgo("sueno") * self.sopor
            if self._sin_atencion * sueno >= self.ajustes.minutos_dormir * 60:
                self.dormir()
            if self._dormido:
                return
            if self._destino is None:
                self._reposar(dt)
        if self._destino is not None:
            self._andar(dt, superficies)

    def _dejar_de_andar(self) -> None:
        self._destino = None
        self._ordenado = False
        self._prisa = 1.0

    def _quedarse_quieto(self) -> None:
        """Corta el paseo o el gesto que tuviera al quedar ocupado."""
        if self._destino is not None or self._reposado or self._gesto != Estado.QUIETO:
            self._empezar_reposo()

    def _empezar_reposo(self) -> None:
        self._dejar_de_andar()
        self._reposado = 0.0
        # Se guarda la suerte y no los segundos, para que un cambio de ajustes
        # o de raza valga también para el reposo que ya ha empezado.
        self._suerte_reposo = self._azar.random()
        self._poner_gesto(Estado.QUIETO, QUIETO_ENTRE_GESTOS)

    def _poner_gesto(self, gesto: Estado, duracion: tuple[float, float]) -> None:
        self._gesto = gesto
        self._resta_gesto = self._azar.uniform(*duracion)

    def _reposar(self, dt: float) -> None:
        self._reposado += dt
        minimo, maximo = REPOSO[self.ajustes.paseo]
        reposo = minimo + (maximo - minimo) * self._suerte_reposo
        if self._reposado * self.rasgo("paseo") * self.energia >= reposo:
            if self.al_pasear and self.al_pasear():
                self._empezar_reposo()
                return
            self._destino = self._elegir_destino()
            return
        self._resta_gesto -= dt
        if self._resta_gesto <= 0:
            if self._gesto == Estado.QUIETO:
                gesto = self._azar.choice(list(GESTOS))
                self._poner_gesto(gesto, GESTOS[gesto])
            else:
                self._poner_gesto(Estado.QUIETO, QUIETO_ENTRE_GESTOS)

    def _elegir_destino(self) -> float:
        # El más lejano de dos al azar, para que casi nunca ande solo un paso.
        s = self._superficie
        opciones = [self._dentro_de(s, self._azar.uniform(s.x1, s.x2)) for _ in range(2)]
        return max(opciones, key=lambda x: abs(x - self.x))

    def _andar(self, dt: float, superficies: list[Superficie]) -> None:
        destino = self._dentro_de(self._superficie, self._destino)
        falta = destino - self.x
        if falta:
            self.direccion = 1 if falta > 0 else -1
        paso = self.ajustes.velocidad * self.rasgo("velocidad") * self._prisa * dt
        if abs(falta) > paso:
            self.x += self.direccion * paso
            self.andado += paso
            return
        self.x = destino
        self.andado += abs(falta)
        ordenado = self._ordenado
        self._empezar_reposo()
        if ordenado:
            return  # no es un paseo: no acerca el siguiente salto
        self._paseos += 1
        if self._paseos >= PASEOS_POR_SALTO:  # pendiente hasta que haya algo cerca
            self._empezar_salto(superficies)

    # Saltos entre superficies

    def _empezar_salto(self, superficies: list[Superficie]) -> None:
        # Solo las que tienen dónde posarse cerca; en altura no hay límite.
        limite = SALTO_MAXIMO * self.lado
        otras = [
            s for s in superficies
            if s != self._superficie and abs(self._dentro_de(s, self.x) - self.x) <= limite
        ]
        if not otras:
            return
        destino = self._azar.choice(otras)
        # Hacia delante y no muy lejos, si la superficie lo permite.
        alcance = self.lado * self._azar.uniform(1, 3)
        destino_x = self._dentro_de(destino, self.x + self.direccion * alcance)
        if destino_x != self.x:
            self.direccion = 1 if destino_x > self.x else -1
        self._salto = _Salto(self.x, self.y, destino_x, destino)
        self._superficie = None
        self._paseos = 0

    def _saltar(self, dt: float, superficies: list[Superficie]) -> None:
        salto = self._salto
        seguido = _seguir(salto.destino, salto.destino_x, superficies)
        if seguido is None:
            self._empezar_caida()
            return
        salto.destino, salto.destino_x = seguido
        salto.tiempo += dt
        avance = salto.tiempo / SEGUNDOS_SALTO
        if avance >= 1:
            self.x = salto.destino_x
            self._posar(salto.destino)
            return
        # Parábola que pasa por encima de los dos puntos, sin que la cabeza se
        # salga de la pantalla por arriba.
        techo = min(salto.origen_y, salto.destino.y)
        cima = techo - max(0, min(self.lado, techo - self.lado - self._area.y))
        subida, bajada = sqrt(salto.origen_y - cima), sqrt(salto.destino.y - cima)
        self.x = salto.origen_x + (salto.destino_x - salto.origen_x) * avance
        self.y = cima + ((subida + bajada) * avance - subida) ** 2
