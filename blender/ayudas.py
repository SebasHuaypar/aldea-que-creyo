"""Funciones de ayuda para modelar en Blender con scripts (bpy).

Se ejecuta con:  blender -b -P blender/generar_modelos.py

Convención: 1 unidad de Blender = 1 metro. Los modelos miran hacia -Y (el frente) y
se exportan a OBJ con Y arriba y -Z adelante, que es lo que espera el juego.
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA_TEX = os.path.join(RAIZ, "assets", "texturas")
CARPETA_OBJ = os.path.join(RAIZ, "assets", "modelos")
os.makedirs(CARPETA_OBJ, exist_ok=True)

ACTUAL = []          # partes del modelo que se está construyendo
_estado = {"x": 0.0}  # posición en la fila de exhibición


# ----------------------------------------------------------------------------- materiales
# nombre: (color, textura o None, emite)
PALETA = {
    "madera": ((1, 1, 1), "madera", False),
    "techo": ((1, 1, 1), "techo", False),
    "piedra": ((1, 1, 1), "piedra", False),
    "corteza": ((1, 1, 1), "corteza", False),
    "hojas": ((1, 1, 1), "hojas", False),
    "tierra": ((1, 1, 1), "tierra", False),
    "paja": ((1, 1, 1), "paja", False),
    "abedul": ((1, 1, 1), "abedul", False),
    "pasto": ((1, 1, 1), "pasto", False),
    "tela": ((0.80, 0.25, 0.25), None, False),     # sombreros, bufandas, abrigos: se tiñe en el juego
    "ropa": ((0.80, 0.50, 0.20), None, False),
    "piel": ((0.96, 0.78, 0.62), None, False),
    "pantalon": ((0.22, 0.26, 0.42), None, False),
    "pelo": ((0.25, 0.15, 0.08), None, False),
    "cinto": ((0.20, 0.14, 0.10), None, False),
    "zapato": ((0.16, 0.11, 0.09), None, False),
    "hebilla": ((0.85, 0.65, 0.20), None, False),
    "ojo": ((0.10, 0.10, 0.13), None, False),
    "blanco": ((0.95, 0.95, 0.95), None, False),
    "boca": ((0.70, 0.35, 0.30), None, False),
    "copa": ((0.16, 0.12, 0.20), None, False),
    "dorado": ((0.85, 0.65, 0.20), None, False),
    "gorra": ((0.35, 0.25, 0.15), None, False),
    "vidrio": ((0.62, 0.74, 0.82), None, False),
    "puerta": ((0.12, 0.08, 0.06), None, False),
    "marco": ((0.35, 0.22, 0.12), None, False),
    "agua": ((0.08, 0.20, 0.34), None, False),
    "hierro": ((0.22, 0.22, 0.26), None, False),
    "flor": ((0.98, 0.96, 0.90), None, False),
    "flor_roja": ((0.90, 0.20, 0.25), None, False),
    "bestia": ((0.04, 0.04, 0.06), None, False),
    "brillo": ((1.0, 0.65, 0.15), None, True),
    "capa": ((0.13, 0.10, 0.17), None, False),
    "oscuro": ((0.02, 0.02, 0.03), None, False),
    "papel": ((0.92, 0.88, 0.75), None, False),
    "pan": ((0.78, 0.52, 0.22), None, False),
    "naranja": ((0.95, 0.55, 0.10), None, False),
    "verde": ((0.35, 0.65, 0.22), None, False),
    "pescado": ((0.62, 0.72, 0.80), None, False),
    "ceramica": ((0.72, 0.36, 0.20), None, False),
    "tela_azul": ((0.25, 0.40, 0.75), None, False),
    "tela_verde": ((0.30, 0.62, 0.38), None, False),
    "hueso": ((0.93, 0.90, 0.80), None, False),
    "barro": ((0.33, 0.22, 0.13), None, False),
    "rojo": ((0.85, 0.15, 0.15), None, False),
}


def material(nombre):
    m = bpy.data.materials.get(nombre)
    if m:
        return m
    color, tex, emite = PALETA[nombre]
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nodos, enlaces = m.node_tree.nodes, m.node_tree.links
    b = nodos["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = 1.0
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.0
    m.diffuse_color = (*color, 1)
    if tex:
        img = bpy.data.images.load(os.path.join(CARPETA_TEX, tex + ".png"))
        t = nodos.new("ShaderNodeTexImage")
        t.image = img
        t.interpolation = "Closest"       # pixel art: sin suavizar
        enlaces.new(t.outputs["Color"], b.inputs["Base Color"])
    if emite:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = 3.0
    return m


# ----------------------------------------------------------------------------- UVs
def _uv_proyeccion(obj, tile, modo=None):
    """UV por cara según su eje dominante (cada `tile` metros se repite la textura).

    modo = ('pendiente', ángulo, lado) proyecta a lo largo de una pendiente (techos).
    """
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    capa = bm.loops.layers.uv.verify()
    bm.normal_update()
    mw = obj.matrix_world
    for f in bm.faces:
        n = mw.to_3x3() @ f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lazo in f.loops:
            p = mw @ lazo.vert.co
            if modo and modo[0] == "pendiente":
                _, ang, lado = modo
                tx, tz = math.cos(ang), -lado * math.sin(ang)
                lazo[capa].uv = (p.y / tile, (p.x * tx + p.z * tz) / tile)
            elif az >= ax and az >= ay:
                lazo[capa].uv = (p.x / tile, p.y / tile)
            elif ax >= ay:
                lazo[capa].uv = (p.y / tile, p.z / tile)
            else:
                lazo[capa].uv = (p.x / tile, p.z / tile)
    bm.to_mesh(obj.data)
    bm.free()


def _terminar(obj, mat, tile, bisel, uv_modo=None):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if bisel > 0:
        mod = obj.modifiers.new("Bisel", "BEVEL")
        mod.width = bisel
        mod.segments = 1
        mod.limit_method = "ANGLE"
        bpy.ops.object.modifier_apply(modifier="Bisel")
    obj.data.materials.append(material(mat))
    _uv_proyeccion(obj, tile, uv_modo)
    obj.select_set(False)
    ACTUAL.append(obj)
    return obj


# ----------------------------------------------------------------------------- primitivas
def caja(centro, dims, mat, rot=(0, 0, 0), tile=2.0, bisel=0.0, uv_modo=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=centro)
    o = bpy.context.active_object
    o.scale = dims
    o.rotation_euler = rot
    return _terminar(o, mat, tile, bisel, uv_modo)


def cilindro(base, radio, alto, lados, mat, tile=2.0, rot=(0, 0, 0), bisel=0.0):
    x, y, z = base
    bpy.ops.mesh.primitive_cylinder_add(vertices=lados, radius=radio, depth=alto,
                                        location=(x, y, z + alto / 2))
    o = bpy.context.active_object
    o.rotation_euler = rot
    return _terminar(o, mat, tile, bisel)


def cono(base, radio, alto, lados, mat, radio_arriba=0.0, tile=2.0, rot=(0, 0, 0)):
    x, y, z = base
    bpy.ops.mesh.primitive_cone_add(vertices=lados, radius1=radio, radius2=radio_arriba,
                                    depth=alto, location=(x, y, z + alto / 2))
    o = bpy.context.active_object
    o.rotation_euler = rot
    return _terminar(o, mat, tile, 0.0)


def esfera(centro, radio, mat, esc=(1, 1, 1), sub=1, tile=2.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=radio, location=centro)
    o = bpy.context.active_object
    o.scale = esc
    o.rotation_euler = rot
    return _terminar(o, mat, tile, 0.0)


def toro(centro, radio, grosor, mat, rot=(0, 0, 0), lados=12):
    """Anillo (aros de lupa, ruedas)."""
    bpy.ops.mesh.primitive_torus_add(major_radius=radio, minor_radius=grosor,
                                     major_segments=lados, minor_segments=5, location=centro)
    o = bpy.context.active_object
    o.rotation_euler = rot
    return _terminar(o, mat, 1.0, 0.0)


def segmento(p0, p1, r0, r1, mat, lados=6, tile=2.0):
    """Tronco cónico que une dos puntos (patas, brazos, astas, colas)."""
    a, b = Vector(p0), Vector(p1)
    eje = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=lados, radius1=r0, radius2=r1,
                                    depth=eje.length, location=(a + b) / 2)
    o = bpy.context.active_object
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference(eje.normalized()).to_euler()
    return _terminar(o, mat, tile, 0.0)


def malla(nombre_mat, vertices, caras, tile=2.0):
    """Malla propia a partir de vértices y caras."""
    datos = bpy.data.meshes.new("malla")
    datos.from_pydata(vertices, [], caras)
    datos.update()
    o = bpy.data.objects.new("malla", datos)
    bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    return _terminar(o, nombre_mat, tile, 0.0)


def prisma_triangular(y, grosor, hw, base_z, alto, mat):
    """Frontón triangular hecho de franjas de tablas horizontales (se ve con textura de madera)."""
    n = 8
    h = alto / n
    for k in range(n):
        ancho = 2 * hw * (1 - (k + 0.5) / n)
        caja((0, y, base_z + h * (k + 0.5)), (ancho, grosor, h * 1.02), mat, tile=1.2)


# ----------------------------------------------------------------------------- exportación
def cerrar(nombre, mostrar=True):
    """Une las partes en un solo objeto, lo exporta a .obj y lo deja en la fila de exhibición."""
    global ACTUAL
    objetos = list(ACTUAL)
    ACTUAL = []
    bpy.ops.object.select_all(action="DESELECT")
    for o in objetos:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objetos[0]
    if len(objetos) > 1:
        bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = nombre
    obj.data.name = nombre
    bpy.ops.object.shade_flat()
    # recalcular normales hacia afuera
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(True)
    # fijar la geometría en coordenadas del mundo (el origen queda en 0,0,0)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    ruta = os.path.join(CARPETA_OBJ, nombre + ".obj")
    bpy.ops.wm.obj_export(
        filepath=ruta, export_selected_objects=True, export_materials=True,
        export_uv=True, export_normals=True, export_triangulated_mesh=True,
        forward_axis="NEGATIVE_Z", up_axis="Y", path_mode="STRIP",
    )
    # dejarlo en la fila para el archivo .blend de exhibición
    if mostrar:
        xs = [v.co.x for v in obj.data.vertices]
        obj.location = (_estado["x"] - min(xs), 0, 0)
        _estado["x"] += (max(xs) - min(xs)) + 2.0
    print(f"modelo exportado: {nombre}  ({len(obj.data.polygons)} caras)")
    return obj


def reiniciar():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)
    ACTUAL.clear()
    _estado["x"] = 0.0
