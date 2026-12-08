"""Imagen del catálogo con los puestos:  blender -b blender/aldea_modelos.blend -P blender/catalogo_mercado.py"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
nombres = ["puesto_vacio", "puesto_fruta", "puesto_pan", "puesto_telas", "puesto_herramientas", "puesto_pescado", "puesto_ceramica"]
for o in bpy.data.objects:
    o.hide_render = o.name not in nombres
    o.hide_viewport = False
for i, n in enumerate(nombres):
    bpy.data.objects[n].location = ((i - 3) * 4.2, 0, 0)
esc = bpy.context.scene
esc.world = esc.world or bpy.data.worlds.new("Cielo")
esc.world.use_nodes = True
fondo = next(n for n in esc.world.node_tree.nodes if n.type == "BACKGROUND")
fondo.inputs["Color"].default_value = (0.55, 0.70, 0.88, 1)
fondo.inputs["Strength"].default_value = 1.2
sol = bpy.data.lights.new("sol", "SUN"); sol.energy = 3.2
so = bpy.data.objects.new("sol", sol); esc.collection.objects.link(so)
so.rotation_euler = (math.radians(50), 0, math.radians(-25))
cd = bpy.data.cameras.new("c"); cd.type = "ORTHO"; cd.ortho_scale = 29
c = bpy.data.objects.new("c", cd); esc.collection.objects.link(c)
c.location = (9, -20, 8)
c.rotation_euler = (Vector((-9, 20, -6.5)).to_track_quat("-Z", "Y")).to_euler()
esc.camera = c
esc.render.resolution_x, esc.render.resolution_y = 2000, 760
try: esc.render.engine = "BLENDER_EEVEE_NEXT"
except TypeError: esc.render.engine = "BLENDER_EEVEE"
esc.render.filepath = os.path.join(RAIZ, "docs", "catalogo", "6_mercado.png")
bpy.ops.render.render(write_still=True)
