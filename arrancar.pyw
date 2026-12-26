"""Para abrir Darchenco sin consola, como al encender Windows."""
import os
import runpy
import sys

# Sin consola no hay dónde escribir, y alguna librería lo intenta.
for nombre in ("stdout", "stderr"):
    if getattr(sys, nombre) is None:
        setattr(sys, nombre, open(os.devnull, "w", encoding="utf-8"))
runpy.run_module("darchenco", run_name="__main__")
