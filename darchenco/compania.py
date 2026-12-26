"""Lo que hace compañía: sus juegos, sus cosas en pantalla, su humor y lo que pide.

Junta Juegos y Vida, que no saben nada de Qt, con la mascota y las ventanas.
"""

import logging
import random
from collections.abc import Callable
from contextlib import suppress

from PySide6.QtCore import QObject
from PySide6.QtGui import QCursor

from darchenco.estados import Estado
from darchenco.juegos import EN_EL_AIRE, FIJOS, Actividad, Juegos
from darchenco.mascota import GESTOS, Mascota
from darchenco.objetos import Objeto
from darchenco.superficies import Rect
from darchenco.ventana import VentanaPerrito
from darchenco.ventana_objeto import VentanaObjeto
from darchenco.vida import FRASES, Vida
from darchenco.windows import ordenar

POR_SU_CUENTA = (Actividad.CURSOR, Actividad.HUESO)
PARTE_DE_PASEOS = 0.25  # los que cambia por un juego
PUNTOS_CLIC, PUNTOS_CARICIA, PUNTOS_ACTIVIDAD = 5, 15, 20
ALEGRAN = {Actividad.CURSOR, Actividad.PELOTA, Actividad.HUESO, Actividad.COMER, Actividad.BEBER}
SEGUNDOS_PETICION = 8.0  # da tiempo a leerla y a llegar con el ratón

registro = logging.getLogger(__name__)


def puntero() -> tuple[float, float]:
    punto = QCursor.pos()
    return punto.x(), punto.y()


class Compania(QObject):
    """Se avanza en cada paso, después de la mascota, y se mira una vez por segundo."""

    def __init__(self, mascota: Mascota, ventana: VentanaPerrito, reloj: Callable[[], float],
                 hora: Callable[[], int], decir: Callable[[str, float], None],
                 apuntar: Callable[[BaseException], None]):
        super().__init__()
        azar = random.Random()
        self.juegos = Juegos(mascota, azar)
        self.vida = Vida(azar)
        self._mascota = mascota
        self._ventana = ventana
        self._reloj = reloj
        self._hora = hora
        self._decir = decir
        self._apuntar = apuntar
        self._azar = azar
        self._ultimo_segundo = reloj()
        self._vistas: dict[Objeto, VentanaObjeto] = {}
        self._tierra = Objeto("tierra", 0, 0)  # la que salta al escarbar
        self._sin_dibujo: set[str] = set()  # los que no se pueden enseñar
        self._en_espera: Actividad | None = None  # espera a que pise algo
        self._dormia = False
        self._mimoso = False  # va hacia el puntero
        mascota.al_pasear = self._al_pasear
        ventana.clic.connect(self._al_clic)
        ventana.caricia.connect(lambda: self.vida.alegrar(PUNTOS_CARICIA))

    @property
    def jugando(self) -> bool:
        return self.juegos.actividad is not None

    @property
    def duerme(self) -> bool:
        """De verdad, y no porque esté enseñando cómo lo hace."""
        return self._mascota.estado == Estado.DORMIR and not self._mascota.mostrando

    @property
    def ventanas(self) -> list[VentanaObjeto]:
        return list(self._vistas.values())

    @property
    def hueso_enterrado(self) -> bool:
        return any(o.nombre == "monton" for o in self.juegos.objetos)

    def empezar(self, actividad: Actividad) -> None:
        """Lo que se le pide. Si está en el aire, en cuanto caiga."""
        self._mimoso = False
        if not self.juegos.empezar(actividad):
            self._en_espera = actividad
            return
        self._en_espera = None
        if self.vida.peticion == actividad:
            self.vida.atender()
            self._decir("", 0)  # ya no hace falta el globo

    def avanzar(self, dt: float, area: Rect) -> None:
        try:
            self._avanzar_juegos(dt, area)
        except Exception:
            # Que un juego roto no lo deje esperando órdenes para siempre.
            with suppress(Exception):
                self.juegos.parar()
            self._mascota.ocupado = self._mascota.por_su_cuenta = False
            raise
        finally:
            self._dormia = self.duerme

    def _avanzar_juegos(self, dt: float, area: Rect) -> None:
        mascota, juegos = self._mascota, self.juegos
        if self._en_espera:
            self.empezar(self._en_espera)
        elif self.duerme and not self._dormia and mascota.ajustes.cama:
            juegos.empezar(Actividad.CAMA, pedida=False)  # se acaba de dormir: antes, a la cama
        self._seguir_mimoso()
        antes = juegos.actividad
        terminada = juegos.avanzar(dt, area, puntero())
        if terminada in ALEGRAN and juegos.pedida:
            self.vida.alegrar(PUNTOS_ACTIVIDAD)
        if antes == juegos.rendida == Actividad.CAMA:
            mascota.dormir()  # no llega: se duerme donde esté

    def cada_segundo(self, visible: bool) -> None:
        """También escondido. Es lo único que hace correr el tiempo de su humor."""
        ahora = self._reloj()
        dt, self._ultimo_segundo = ahora - self._ultimo_segundo, ahora
        mascota, vida = self._mascota, self.vida
        ajustes = mascota.ajustes
        mascota.energia, mascota.sopor = vida.horario(self._hora(), ajustes.dia_noche)
        frase = vida.avanzar(dt, not self.duerme, visible)
        # Sin globo no podría pedirlo, y lo que ya hace no lo pide.
        if not (ajustes.globo and ajustes.pide_cosas) or vida.peticion == self.juegos.actividad:
            vida.atender()
        elif frase:
            self._decir(frase, SEGUNDOS_PETICION)
        if visible:
            if self._libre() and vida.quiere_mimos():
                self._acercarse()
            self._ordenar()

    def esconder(self) -> None:
        """Lo recoge todo. La cama vuelve con él."""
        self._en_espera = None
        self._mimoso = False
        try:
            self.juegos.parar()
        finally:
            self.actualizar(visible=False)

    # Lo que hace por su cuenta

    def _al_pasear(self) -> bool:
        """Si cambia ese paseo por un juego."""
        try:
            return (self._mascota.ajustes.juegos and self._azar.random() < PARTE_DE_PASEOS
                    and self.juegos.empezar(self._azar.choice(POR_SU_CUENTA), pedida=False))
        except Exception as error:
            self._apuntar(error)
            return False

    def _al_clic(self) -> None:
        self.vida.alegrar(PUNTOS_CLIC)
        # Un juego que se le ha pedido no se corta; lo que pedía él puede esperar.
        entretenido = self._en_espera or (self.jugando and self.juegos.pedida)
        if self.vida.peticion and not entretenido:
            self.empezar(self.vida.peticion)
        self._ordenar()

    def _libre(self) -> bool:
        m = self._mascota
        return not (m.ocupado or m.mostrando or m.estado in (*EN_EL_AIRE, Estado.DORMIR))

    def _acercarse(self) -> None:
        """Va hacia el puntero y se queda a un cuerpo de él, para no taparlo."""
        m = self._mascota
        falta = puntero()[0] - m.x
        cerca = min(abs(falta), m.lado)
        m.ir_a(m.x + falta - (cerca if falta > 0 else -cerca))
        self._mimoso = True

    def _seguir_mimoso(self) -> None:
        m = self._mascota
        if not self._mimoso or m.estado == Estado.CAMINAR:
            return
        self._mimoso = False
        if self._libre():  # si no, es que algo lo ha interrumpido
            m.direccion = 1 if puntero()[0] >= m.x else -1
            m.mostrar(Estado.MIRAR, GESTOS[Estado.MIRAR][0])

    # Ventanas de los objetos

    def actualizar(self, visible: bool = True) -> None:
        """Enseña cada objeto donde esté. Sin el perrito a la vista no sale ninguno."""
        objetos = self._a_la_vista() if visible and self._ventana.isVisible() else []
        for objeto in [o for o in self._vistas if o not in objetos]:
            ventana = self._vistas.pop(objeto)
            ventana.hide()
            ventana.deleteLater()
        nuevas = []
        for objeto in objetos:
            if objeto in self._vistas:
                self._vistas[objeto].actualizar()
            elif ventana := self._crear(objeto):
                nuevas.append(ventana)
        if nuevas:
            self._ordenar()  # antes de verse, para que ni un instante lo tape
            for ventana in nuevas:
                ventana.show()
            self._ordenar()

    def _a_la_vista(self) -> list[Objeto]:
        m, juegos = self._mascota, self.juegos
        if juegos.actividad != Actividad.HUESO or m.estado != Estado.ESCARBAR:
            return juegos.objetos
        self._tierra.x, self._tierra.y, self._tierra.tamano = m.x, m.y, m.ajustes.tamano
        return [*juegos.objetos, self._tierra]

    def _crear(self, objeto: Objeto) -> VentanaObjeto | None:
        if objeto.nombre in self._sin_dibujo:
            return None
        try:
            ventana = VentanaObjeto(objeto, self._mascota, self._reloj,
                                    lambda: self._ventana.fotograma)
        except Exception:
            self._sin_dibujo.add(objeto.nombre)
            registro.warning("No se puede enseñar %s; se sigue sin él", objeto.nombre,
                             exc_info=True)
            return None
        ventana.lanzada.connect(self.juegos.lanzar_pelota)
        self._vistas[objeto] = ventana
        return ventana

    def _ordenar(self) -> None:
        """La cama y el montón, detrás de él; lo demás, delante."""
        if self._vistas:
            detras = [int(v.winId()) for o, v in self._vistas.items() if o.nombre in FIJOS]
            delante = [int(v.winId()) for o, v in self._vistas.items() if o.nombre not in FIJOS]
            ordenar(detras, int(self._ventana.winId()), delante)
