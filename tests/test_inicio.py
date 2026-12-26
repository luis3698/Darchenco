from darchenco import inicio


class Registro:
    HKEY_CURRENT_USER, REG_SZ = 0, 1

    def __init__(self):
        self.valores = {}

    def OpenKey(self, *a):
        class Clave:
            def __enter__(s): return s
            def __exit__(s, *e): return False
        return Clave()

    CreateKey = OpenKey

    def QueryValueEx(self, clave, nombre):
        if nombre not in self.valores:
            raise FileNotFoundError
        return self.valores[nombre], 1

    def SetValueEx(self, clave, nombre, _, tipo, valor):
        self.valores[nombre] = valor

    def DeleteValue(self, clave, nombre):
        if self.valores.pop(nombre, None) is None:
            raise FileNotFoundError


def test_poner_y_quitar():
    r = Registro()
    assert not inicio.activado(r)
    inicio.poner(True, r)
    assert inicio.activado(r) and "arrancar.pyw" in r.valores["Darchenco"]
    inicio.poner(False, r)
    inicio.poner(False, r)
    assert not inicio.activado(r)
