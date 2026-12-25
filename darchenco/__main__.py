"""Arranca Darchenco: python -m darchenco"""

import sys

from darchenco.app import Aplicacion

if __name__ == "__main__":
    sys.exit(Aplicacion(sys.argv).iniciar())
