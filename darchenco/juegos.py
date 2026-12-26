"""Lo que hace el perrito con sus cosas: jugar, comer, trucos e irse a la cama.

Cada actividad es un guion: una función que se para en cada yield hasta el
fotograma siguiente, así que se lee de arriba abajo en el orden en que ocurre.
"""

import random
from collections.abc import Callable, Iterator
from enum import StrEnum

from darchenco.estados import Estado
from darchenco.mascota import DT_MAXIMO, SEGUNDOS_CLIC, Mascota, centrar
from darchenco.objetos import Objeto, Pelota
from darchenco.superficies import Rect

PRISA = 2.0
PRISA_PELOTA = 2.5
VELOCIDAD_MAXIMA = 2.5  # veces su ancho por segundo; más deprisa, las patas saltan dibujos
# Si un paso del guion dura más, se rinde. Con los ajustes de fábrica cruza en ese
# tiempo una pantalla de 5400 píxeles, y ninguna actividad sin pelota llega a 60 s.
LIMITE_PASO = 45

SEGUNDOS_CURSOR = 8
ESPERA_PELOTA = 20
LANZAMIENTOS = 3
REACCION = 0.3  # si no, atraparía la pelota nada más salir, aún a su lado
SEGUNDOS_ESCARBAR = 3.0
SEGUNDOS_COMER = 6.0
SEGUNDOS_MUERTO = 3.0
HASTA_DESENTERRAR = (5 * 60, 15 * 60)
# Lo que duran sus animaciones; la de olfatear, dos vueltas.
SEGUNDOS_ATRAPAR = 0.4
SEGUNDOS_PATA = 0.8
SEGUNDOS_RODAR = 0.88
SEGUNDOS_OLFATEAR = 1.44

EN_EL_AIRE = (Estado.COLGADO, Estado.SALTAR, Estado.CAER)
FIJOS = ("cama", "monton")  # no se van al acabar una actividad


class Actividad(StrEnum):
    CURSOR = "cursor"
    PELOTA = "pelota"
    HUESO = "hueso"
    COMER = "comer"
    BEBER = "beber"
    CAMA = "cama"
    PATA = "pata"
    RODAR = "rodar"
    MUERTO = "muerto"


class Juegos:
    """Dirige a la mascota. Se avanza en cada fotograma, después de ella."""

    def __init__(self, mascota: Mascota, azar: random.Random):
        self.mascota = mascota
        self.actividad: Actividad | None = None
        self.pedida = False  # si la última se la han pedido o es cosa suya
        self.rendida: Actividad | None = None  # la que dejó por tardar, hasta que empiece otra
        self.objetos: list[Objeto] = []  # de detrás a delante
        self._azar = azar
        self._guion: Iterator[None] = iter(())
        self._dt = 0.0
        self._area: Rect | None = None  # la da avanzar(), antes de cualquier guion
        self._cursor = (0.0, 0.0)
        self._reloj = 0.0  # segundos de la actividad
        self._limite = 0.0  # cuándo se rinde, en ese reloj
        self._agarres = self._gestos = 0  # los de la mascota al empezar
        self._lanzada = False
        self._hasta_desenterrar = 0.0

    def empezar(self, actividad: Actividad, pedida: bool = True) -> bool:
        """Cambia a esa actividad. Falso, sin tocar nada, si está agarrado o en el aire.

        Con pedida=False es cosa suya y no cuenta como atención.
        """
        if self.mascota.estado in EN_EL_AIRE:
            return False
        self._acabar()
        self._quedarse_ahi()
        self.actividad = actividad
        self.rendida = None
        self.pedida = pedida
        self._agarres = self.mascota.agarres
        self._gestos = self.mascota.gestos
        self.mascota.ocupado = True
        self.mascota.por_su_cuenta = not pedida
        self._reloj = 0.0
        self._nuevo_paso()
        self._guion = self._escribir_guion(actividad)
        return True

    def parar(self) -> None:
        """Deja lo que hacía y quita los objetos salvo la cama, también el hueso enterrado."""
        self._cancelar()
        self.objetos = [o for o in self.objetos if o.nombre == "cama"]

    def lanzar_pelota(self, vx: float, vy: float) -> None:
        pelota = self._buscar("pelota")
        if pelota and not pelota.en_boca:
            pelota.lanzar(vx, vy)
            self._lanzada = True
            self.mascota.hacer_caso()

    def avanzar(self, dt: float, area: Rect, cursor: tuple[float, float]) -> Actividad | None:
        """Devuelve la actividad que acaba de terminar bien, si la hay.

        Si la deja porque tarda demasiado, devuelve None y queda apuntada en rendida.
        """
        self._dt = min(max(dt, 0.0), DT_MAXIMO)
        self._area = area
        self._cursor = cursor
        self._acordarse_del_hueso()
        terminada = self._seguir_guion() if self.actividad else None
        self._colocar_objetos()
        return terminada

    def _seguir_guion(self) -> Actividad | None:
        pelota = self._buscar("pelota")
        # Con ella en la mano no corre ningún plazo; de la boca no se le quita.
        if not (pelota and pelota.agarrada and not pelota.en_boca):
            self._reloj += self._dt
        # Agarrarlo o mandarlo a dormir manda más que el juego. Enseñar cómo duerme, no.
        m = self.mascota
        if m.agarres != self._agarres or (m.estado == Estado.DORMIR and not m.mostrando):
            self._cancelar()
            return None
        if (self.actividad == Actividad.CAMA and not self.pedida
                and m.gestos != self._gestos):
            self._acabar()  # iba a dormir porque nadie le hacía caso
            return None
        if self._reloj > self._limite:
            self.rendida = self.actividad
            self._cancelar()
            return None
        if not self.mascota.bajar_al_suelo():
            return None
        try:
            next(self._guion)
        except StopIteration:
            terminada = self.actividad
            self._acabar()
            return terminada
        return None

    def _cancelar(self) -> None:
        if self.actividad:
            self._acabar()
            if self.mascota.mostrando:
                self._quedarse_ahi()

    def _acabar(self) -> None:
        """Lo deja libre y recoge lo que hubiera sacado."""
        if self.actividad == Actividad.HUESO:
            self._hasta_desenterrar = self._azar.uniform(*HASTA_DESENTERRAR)
        if self.actividad and self.mascota.estado == Estado.CAMINAR:
            self._quedarse_ahi()
        self.actividad = None
        self.mascota.ocupado = self.mascota.por_su_cuenta = False
        self.objetos = [o for o in self.objetos if o.nombre in FIJOS]

    def _quedarse_ahi(self) -> None:
        """Corta lo que estuviera haciendo, dormir incluido."""
        self.mascota.ir_a(self.mascota.x)

    def _acordarse_del_hueso(self) -> None:
        """Al cabo de un rato va él solo a por el hueso, cuando no tenga otra cosa."""
        if not self._buscar("monton"):
            return
        self._hasta_desenterrar -= self._dt
        m = self.mascota
        libre = not (m.ocupado or m.mostrando or m.estado in (*EN_EL_AIRE, Estado.DORMIR))
        if self._hasta_desenterrar <= 0 and libre and m.ajustes.juegos:
            self.empezar(Actividad.HUESO, pedida=False)

    # Guiones

    def _escribir_guion(self, actividad: Actividad) -> Iterator[None]:
        guiones = {
            Actividad.CURSOR: self._perseguir_cursor,
            Actividad.PELOTA: self._jugar_a_la_pelota,
            Actividad.HUESO: self._desenterrar if self._buscar("monton") else self._enterrar,
            Actividad.COMER: lambda: self._tomar("cuenco_comida", Estado.COMER),
            Actividad.BEBER: lambda: self._tomar("cuenco_agua", Estado.BEBER),
            Actividad.CAMA: self._acostarse,
            Actividad.PATA: lambda: self._ensenar(Estado.PATA, SEGUNDOS_PATA),
            Actividad.RODAR: lambda: self._ensenar(Estado.RODAR, SEGUNDOS_RODAR),
            Actividad.MUERTO: self._hacerse_el_muerto,
        }
        return guiones[actividad]()

    def _perseguir_cursor(self) -> Iterator[None]:
        fin = self._reloj + SEGUNDOS_CURSOR
        yield from self._ir(
            lambda: self._cursor[0],
            listo=lambda: self._a_mano(self._cursor[0]) or self._reloj >= fin,
        )
        if self._a_mano(self._cursor[0]):
            self._mirar_a(self._cursor[0])
            yield from self._ensenar(Estado.ATRAPAR, SEGUNDOS_ATRAPAR)
            yield from self._ensenar(Estado.FELIZ, SEGUNDOS_CLIC)

    def _jugar_a_la_pelota(self) -> Iterator[None]:
        m = self.mascota
        sitio = m.x
        pelota = self._sacar(Pelota("pelota", m.x, m.y))
        self._dejar_delante(pelota)
        self._lanzada = False
        traidas = 0
        while traidas < LANZAMIENTOS:
            yield from self._vigilar(pelota, ESPERA_PELOTA, lambda: self._lanzada)
            if not self._lanzada:
                return
            self._lanzada = False
            yield from self._vigilar(pelota, REACCION)
            yield from self._ir(
                lambda: pelota.x,
                PRISA_PELOTA,
                listo=lambda: pelota.agarrada or self._lanzada or self._alcanza(pelota),
            )
            if pelota.agarrada or self._lanzada:
                continue  # se la han quitado por el camino: vuelta a esperar
            self._mirar_a(pelota.x)
            pelota.parar()
            pelota.en_boca = True
            yield from self._ensenar(Estado.ATRAPAR, SEGUNDOS_ATRAPAR)
            yield from self._ir(lambda: sitio, PRISA_PELOTA)
            self._dejar_delante(pelota)
            traidas += 1
            yield  # que se vea en el suelo, también la última vez

    def _enterrar(self) -> Iterator[None]:
        hueso = self._sacar(Objeto("hueso", self.mascota.x, self.mascota.y, en_boca=True))
        sitio = self._azar.uniform(self._area.x, self._area.derecha)
        yield from self._ir(lambda: sitio)
        self._dejar_delante(hueso)
        # Desde ya: si lo cortan a medias, el hueso queda enterrado.
        self._sacar(Objeto("monton", hueso.x, hueso.y))
        yield from self._ensenar(Estado.ESCARBAR, SEGUNDOS_ESCARBAR)
        self.objetos.remove(hueso)

    def _desenterrar(self) -> Iterator[None]:
        monton = self._buscar("monton")
        yield from self._ir(lambda: self._junto_a(monton.x))
        self._mirar_a(monton.x)
        yield from self._ensenar(Estado.OLFATEAR, SEGUNDOS_OLFATEAR)
        yield from self._ensenar(Estado.ESCARBAR, SEGUNDOS_ESCARBAR)
        self.objetos.remove(monton)
        self._sacar(Objeto("hueso", monton.x, monton.y, en_boca=True))
        yield from self._ensenar(Estado.FELIZ, SEGUNDOS_CLIC)

    def _tomar(self, cuenco: str, estado: Estado) -> Iterator[None]:
        self._dejar_delante(self._sacar(Objeto(cuenco, self.mascota.x, self.mascota.y)))
        yield from self._ensenar(estado, SEGUNDOS_COMER)

    def _acostarse(self) -> Iterator[None]:
        yield from self._ir(self._x_cama)
        self.mascota.dormir()

    def _hacerse_el_muerto(self) -> Iterator[None]:
        yield from self._ensenar(Estado.MUERTO, SEGUNDOS_MUERTO)
        yield from self._ensenar(Estado.FELIZ, SEGUNDOS_CLIC)

    # Pasos de los guiones

    def _nuevo_paso(self) -> None:
        self._limite = self._reloj + LIMITE_PASO

    def _ir(
        self,
        destino: Callable[[], float],
        prisa: float = PRISA,
        listo: Callable[[], bool] | None = None,
    ) -> Iterator[None]:
        """Corre hacia destino(), que puede moverse, hasta llegar o hasta que listo().

        Si un clic o una caricia lo paran, espera a que acaben y sigue.
        """
        m = self.mascota
        self._nuevo_paso()
        orden = None
        while True:
            x = centrar(destino(), self._area.x, self._area.derecha, m.lado)
            ahi = abs(m.x - x) <= 1
            if not m.mostrando:
                if listo() if listo else ahi:
                    return
                nueva = (x, self._limitar(prisa))
                if not ahi and (m.estado != Estado.CAMINAR or nueva != orden):
                    orden = nueva
                    m.ir_a(*orden)
            yield

    def _limitar(self, prisa: float) -> float:
        m = self.mascota
        andando = m.ajustes.velocidad * m.rasgo("velocidad")
        return min(prisa, VELOCIDAD_MAXIMA * m.lado / andando)

    def _ensenar(self, estado: Estado, segundos: float) -> Iterator[None]:
        """Muestra esa animación. Si un clic la tapa, la retoma con lo que quede."""
        self._nuevo_paso()
        fin = self._reloj + segundos
        self.mascota.mostrar(estado, segundos)
        while self._reloj < fin:
            if not self.mascota.mostrando:
                self.mascota.mostrar(estado, fin - self._reloj)
            yield

    def _vigilar(
        self, objeto: Objeto, segundos: float, listo: Callable[[], bool] = lambda: False
    ) -> Iterator[None]:
        """Se queda mirando ese objeto ese tiempo, o hasta que listo()."""
        self._nuevo_paso()
        if self.mascota.estado == Estado.CAMINAR:
            self._quedarse_ahi()
        fin = self._reloj + segundos
        while self._reloj < fin and not listo():
            self._mirar_a(objeto.x)
            yield

    # Dónde va cada cosa

    def _a_mano(self, x: float) -> bool:
        return abs(self.mascota.x - x) <= self.mascota.lado / 2

    def _alcanza(self, pelota: Pelota) -> bool:
        """Si ha pasado a su lado y baja; mientras bota por encima de él, no.

        Se mira todo su recorrido: una rápida lo cruza entre dos fotogramas.
        """
        m = self.mascota
        return any(self._a_mano(x) and m.y - y <= m.lado / 2 for x, y in pelota.recorrido)

    def _mirar_a(self, x: float) -> None:
        if x != self.mascota.x:
            self.mascota.direccion = 1 if x > self.mascota.x else -1

    def _junto_a(self, x: float) -> float:
        """Dónde ponerse para tener x justo delante, mejor por el lado del que viene."""
        m = self.mascota
        lado = -1 if m.x <= x else 1
        sitio = x + lado * m.lado / 2
        cabe = sitio == centrar(sitio, self._area.x, self._area.derecha, m.lado)
        return sitio if cabe else x - lado * m.lado / 2

    def _x_cama(self) -> float:
        return self._area.x + self.mascota.ajustes.cama_x * self._area.ancho

    def _buscar(self, nombre: str) -> Objeto | None:
        return next((o for o in self.objetos if o.nombre == nombre), None)

    def _sacar(self, objeto: Objeto) -> Objeto:
        objeto.tamano = self.mascota.ajustes.tamano
        self.objetos.append(objeto)
        return objeto

    def _dejar_delante(self, objeto: Objeto) -> None:
        """Lo pone en el suelo a su lado; si delante no cabe, se da la vuelta."""
        m = self.mascota
        objeto.en_boca = False
        objeto.y = self._area.abajo
        for direccion in (m.direccion, -m.direccion):
            m.direccion = direccion
            objeto.x = x = m.x + direccion * m.lado / 2
            objeto.entrar(self._area)
            if objeto.x == x:
                return

    def _colocar_objetos(self) -> None:
        """Pone cada cosa en su sitio, aunque cambien la pantalla o los ajustes."""
        m = self.mascota
        cama = self._buscar("cama")
        if m.ajustes.cama and not cama:
            self.objetos.insert(0, Objeto("cama", 0, 0))
        elif cama and not m.ajustes.cama:
            self.objetos.remove(cama)
        for objeto in self.objetos:
            objeto.tamano = m.ajustes.tamano
            if objeto.en_boca:
                if isinstance(objeto, Pelota):
                    objeto.agarrada = False  # de la boca no se le quita
                # Más o menos en el hocico; el punto exacto depende del dibujo.
                objeto.x = m.x + m.direccion * m.lado / 3
                objeto.y = m.y - m.lado / 3
            elif isinstance(objeto, Pelota):
                objeto.avanzar(self._dt, self._area)
            else:
                objeto.y = self._area.abajo
            if objeto.nombre == "cama":
                objeto.x = self._x_cama()
            if not (isinstance(objeto, Pelota) and objeto.agarrada):
                objeto.entrar(self._area)
