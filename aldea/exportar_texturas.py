"""Guarda las texturas generadas por código como PNG, para usarlas también en Blender.

Uso:  python -m aldea.exportar_texturas
"""
import os
from PIL import Image
from . import texturas

CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "assets", "texturas")


def exportar():
    os.makedirs(CARPETA, exist_ok=True)
    for nombre in ("pasto", "tierra", "madera", "techo", "piedra", "corteza", "hojas", "paja", "abedul", "hierba"):
        arreglo = getattr(texturas, nombre)()
        Image.fromarray(arreglo).save(os.path.join(CARPETA, nombre + ".png"))
        print("textura guardada:", nombre)


if __name__ == "__main__":
    exportar()
