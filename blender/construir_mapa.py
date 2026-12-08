"""Genera modelos + mapa + capturas:  blender -b -P blender/construir_mapa.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generar_modelos, mapa, bpy
generar_modelos.todo()
mapa.construir()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(mapa.RAIZ, "blender", "aldea_mapa.blend"), copy=True)
if 'sinrender' not in sys.argv:
    mapa.renderizar()
mapa.exportar()
