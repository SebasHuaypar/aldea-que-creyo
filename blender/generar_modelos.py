"""Genera todos los modelos del juego y los exporta a assets/modelos/*.obj.

Desde la terminal (Blender en segundo plano):
    blender -b -P blender/generar_modelos.py

Desde un Blender abierto (por ejemplo con el MCP):
    import sys; sys.path.insert(0, r"<ruta>/blender")
    import generar_modelos; generar_modelos.todo()
"""
import importlib
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else None
if AQUI and AQUI not in sys.path:
    sys.path.insert(0, AQUI)

import ayudas


def todo(solo=None):
    """Construye los modelos. `solo` = lista de módulos a ejecutar (por defecto todos)."""
    importlib.reload(ayudas)
    ayudas.reiniciar()
    nombres = ["modelos_personaje", "modelos_edificios", "modelos_naturaleza", "modelos_criaturas", "modelos_mercado", "modelos_pistas", "modelos_trabajo"]
    for nombre in nombres:
        if solo and nombre not in solo:
            continue
        try:
            modulo = importlib.import_module(nombre)
        except ModuleNotFoundError:
            print("(aún no existe", nombre + ")")
            continue
        importlib.reload(modulo)
        modulo.todo()
    ruta = os.path.join(ayudas.RAIZ, "blender", "aldea_modelos.blend")
    import bpy
    bpy.ops.wm.save_as_mainfile(filepath=ruta, copy=True)   # copia: no cambia el archivo abierto
    print("guardado:", ruta)


if __name__ == "__main__" or AQUI:
    if "bpy" in sys.modules and __name__ == "__main__":
        todo()
