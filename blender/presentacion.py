"""Monta un catálogo visual de todos los modelos para revisarlos y aprobarlos.

Carga blender/aldea_modelos.blend en la escena abierta, acomoda cada categoría en una fila con
su etiqueta y arma el elenco de personajes con sus colores y accesorios.

    import sys; sys.path.insert(0, r"<ruta>/blender")
    import presentacion; presentacion.montar()
"""
import os
import bpy

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in globals() \
    else r"C:\Users\sebas\Documents\Projects\CompGrafica"
BLEND = os.path.join(RAIZ, "blender", "aldea_modelos.blend")

GRUPOS = [
    ("CASAS", ["choza", "casa_a", "casa_b", "casa_piedra", "casa_alta", "granero", "tienda"], 0),
    ("ARBOLES", ["pino_a", "pino_b", "abeto", "roble", "abedul", "arbol_seco", "manzano", "tocon"], -22),
    ("ESCENARIO", ["pozo", "antorcha", "valla", "caja", "barril", "carreta", "pajar", "banco",
                   "cartel", "fogata", "espantapajaros", "arbusto", "roca"], -40),
    ("MURALLA", ["muralla_tramo", "torre_puerta", "dintel"], -55),
    ("CRIATURAS", ["bestia", "encapuchado"], -75),
]

# nombre, escala, colores (ropa, pantalon, piel, pelo, tela), accesorios
ELENCO = [
    ("1 Comerciante (jugador)", 1.0, dict(ropa=(0.88, 0.50, 0.16), pantalon=(0.20, 0.22, 0.38), piel=(0.96, 0.78, 0.62),
                                          pelo=(0.30, 0.18, 0.08), tela=(0.5, 0.2, 0.2)), ["acc_copa"]),
    ("2 Detective (jugador)", 1.0, dict(ropa=(0.35, 0.40, 0.55), pantalon=(0.25, 0.25, 0.30), piel=(0.90, 0.72, 0.58),
                                        pelo=(0.08, 0.07, 0.07), tela=(0.45, 0.33, 0.22)),
     ["acc_gorra", "acc_abrigo", "acc_lupa"]),
    ("3 Miedoso", 0.97, dict(ropa=(0.45, 0.72, 0.45), pantalon=(0.30, 0.30, 0.45), piel=(0.98, 0.82, 0.70),
                             pelo=(0.85, 0.70, 0.30), tela=(0.30, 0.60, 0.90)), ["acc_gorro", "acc_bufanda"]),
    ("4 Bromista (nino)", 0.75, dict(ropa=(0.85, 0.25, 0.25), pantalon=(0.25, 0.40, 0.60), piel=(0.92, 0.72, 0.55),
                                     pelo=(0.35, 0.20, 0.10), tela=(0.95, 0.60, 0.15)), ["acc_gorro"]),
    ("5 Valiente (herrero)", 1.12, dict(ropa=(0.50, 0.35, 0.25), pantalon=(0.20, 0.18, 0.18), piel=(0.85, 0.65, 0.50),
                                        pelo=(0.10, 0.08, 0.07), tela=(0.35, 0.25, 0.18)), ["acc_barba", "acc_delantal"]),
    ("6 Chismosa", 1.0, dict(ropa=(0.62, 0.35, 0.70), pantalon=(0.40, 0.20, 0.50), piel=(0.98, 0.80, 0.68),
                             pelo=(0.20, 0.10, 0.06), tela=(0.95, 0.93, 0.88)),
     ["acc_pelo_largo", "acc_falda", "acc_delantal"]),
    ("7 Anciana", 0.93, dict(ropa=(0.55, 0.55, 0.60), pantalon=(0.35, 0.33, 0.40), piel=(0.88, 0.72, 0.62),
                             pelo=(0.82, 0.82, 0.84), tela=(0.60, 0.30, 0.35)),
     ["acc_panuelo", "acc_falda", "acc_baston"]),
    ("8 Granjero", 1.05, dict(ropa=(0.80, 0.75, 0.55), pantalon=(0.25, 0.35, 0.60), piel=(0.90, 0.70, 0.52),
                              pelo=(0.40, 0.25, 0.10), tela=(0.5, 0.4, 0.2)), ["acc_paja", "acc_barba"]),
]


def _limpiar():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)   # materiales y mallas huérfanos (evita nombres con .001)


def _cargar():
    with bpy.data.libraries.load(BLEND, link=False) as (origen, destino):
        destino.objects = list(origen.objects)
    for o in destino.objects:
        if o:
            bpy.context.collection.objects.link(o)


def _etiqueta(texto, x, y, tam):
    curva = bpy.data.curves.new("txt_" + texto, "FONT")
    curva.body = texto
    curva.size = tam
    curva.align_x = "CENTER"
    o = bpy.data.objects.new("etiqueta_" + texto, curva)
    bpy.context.collection.objects.link(o)
    o.location = (x, y, 0)
    o.rotation_euler = (1.5708, 0, 0)
    m = bpy.data.materials.get("etiqueta") or bpy.data.materials.new("etiqueta")
    m.diffuse_color = (1, 1, 1, 1)
    o.data.materials.append(m)
    return o


def _x_min_max(o):
    xs = [v.co.x for v in o.data.vertices]
    return min(xs), max(xs)


def _ordenar_filas():
    for titulo, nombres, y in GRUPOS:
        x = 0.0
        for n in nombres:
            o = bpy.data.objects.get(n)
            if not o:
                continue
            lo, hi = _x_min_max(o)
            o.location = (x - lo, y, 0)
            _etiqueta(n, x + (hi - lo) / 2, y - 3.2, 0.7)
            x += (hi - lo) + 3.0
        _etiqueta(titulo, -4, y, 1.4)


_cache_mat = {}


def _material_teñido(base, color):
    clave = (base.name, tuple(round(c, 3) for c in color))
    if clave in _cache_mat:
        return _cache_mat[clave]
    m = base.copy()
    m.name = f"{base.name}_{len(_cache_mat)}"
    nodo = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if nodo:
        nodo.inputs["Base Color"].default_value = (*color, 1)
    m.diffuse_color = (*color, 1)
    _cache_mat[clave] = m
    return m


def _copia(nombre, padre, loc, colores):
    src = bpy.data.objects[nombre]
    o = src.copy()
    o.data = src.data.copy()
    bpy.context.collection.objects.link(o)
    o.parent = padre
    o.location = loc
    for i, m in enumerate(o.data.materials):
        base = m.name.split(".")[0] if m else None
        if base in colores:
            o.data.materials[i] = _material_teñido(m, colores[base])
    return o


def _armar_personaje(nombre, x, y, escala, colores, accesorios):
    padre = bpy.data.objects.new("pj_" + nombre, None)
    bpy.context.collection.objects.link(padre)
    padre.location = (x, y, 0)
    padre.scale = (escala, escala, escala)
    _copia("personaje_torso", padre, (0, 0, 0), colores)
    _copia("personaje_cabeza", padre, (0, 0, 0), colores)
    for s in (-1, 1):
        _copia("personaje_brazo", padre, (s * 0.38, 0, 1.28), colores)
        _copia("personaje_pierna", padre, (s * 0.15, 0, 0.78), colores)
    for a in accesorios:
        loc = (0, 0, 0)
        if a == "acc_lupa":
            loc = (0.38, -0.05, 0.76)
        elif a == "acc_baston":
            loc = (-0.38, -0.05, 0.76)
        _copia(a, padre, loc, colores)
    _etiqueta(nombre, x, y - 1.7, 0.32)
    return padre


def _elenco():
    x0 = 300   # lejos de las demás filas, para verlos sin nada detrás
    for i, (nombre, escala, colores, acc) in enumerate(ELENCO):
        _armar_personaje(nombre, x0 + i * 3.2, 0, escala, colores, acc)
    _etiqueta("PERSONAJES", x0 - 4, 0, 1.4)


def montar():
    _limpiar()
    _cache_mat.clear()
    _cargar()
    _ordenar_filas()
    _elenco()
    print("catalogo montado:", len(bpy.data.objects), "objetos")


def ocultar_originales_de_personaje():
    """Esconde las partes sueltas del personaje (solo quedan los personajes armados)."""
    for n in ("personaje_torso", "personaje_cabeza", "personaje_brazo", "personaje_pierna") + tuple(
            o.name for o in bpy.data.objects if o.name.startswith("acc_") and o.parent is None):
        o = bpy.data.objects.get(n)
        if o and o.parent is None:
            o.hide_viewport = True
            o.hide_render = True


# ----------------------------------------------------------------------------- imágenes del catálogo
def _con_hijos(o):
    yield o
    for c in o.children:
        yield from _con_hijos(c)


def _render(ruta, objetos, ancho, alto, direccion=(0.2, -1.0, 0.3), margen=1.12):
    """Renderiza (Workbench, con texturas) solo los objetos dados, encuadrados en ortográfica."""
    from mathutils import Vector
    escena = bpy.context.scene
    conjunto = set()
    for o in objetos:
        conjunto.update(_con_hijos(o))
    originales = {o.name: o.hide_render for o in bpy.data.objects}
    for o in bpy.data.objects:
        if o.type in ("MESH", "FONT", "EMPTY"):
            o.hide_render = o not in conjunto
    puntos = [o.matrix_world @ Vector(c) for o in conjunto if o.type in ("MESH", "FONT") for c in o.bound_box]
    centro = sum(puntos, Vector()) / len(puntos)
    d = Vector(direccion).normalized()
    q = (-d).to_track_quat("-Z", "Y")
    inv = q.inverted()
    local = [inv @ (p - centro) for p in puntos]
    minx, maxx = min(p.x for p in local), max(p.x for p in local)
    miny, maxy = min(p.y for p in local), max(p.y for p in local)
    cam_datos = bpy.data.cameras.new("cam_catalogo")
    cam_datos.type = "ORTHO"
    cam_datos.ortho_scale = max(maxx - minx, (maxy - miny) * ancho / alto) * margen
    cam_datos.clip_end = 2000
    cam = bpy.data.objects.new("cam_catalogo", cam_datos)
    bpy.context.collection.objects.link(cam)
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = q
    cam.location = centro + q @ Vector(((minx + maxx) / 2, (miny + maxy) / 2, 300))
    # ajustes de render (se restauran al final)
    guardado = (escena.camera, escena.render.engine, escena.render.resolution_x, escena.render.resolution_y,
                escena.render.filepath, escena.display.shading.light, escena.display.shading.color_type)
    escena.camera = cam
    escena.render.engine = "BLENDER_WORKBENCH"
    escena.render.resolution_x, escena.render.resolution_y = ancho, alto
    escena.render.resolution_percentage = 100
    escena.render.image_settings.file_format = "PNG"
    escena.display.shading.light = "STUDIO"
    escena.display.shading.color_type = "TEXTURE"
    escena.display.shading.show_shadows = True
    escena.display.shading.show_cavity = False
    if escena.world is None:
        escena.world = bpy.data.worlds.new("Mundo")
    escena.world.color = (0.30, 0.34, 0.42)
    escena.render.filepath = ruta
    try:
        bpy.ops.render.render(write_still=True)
    finally:
        (escena.camera, escena.render.engine, escena.render.resolution_x, escena.render.resolution_y,
         escena.render.filepath, escena.display.shading.light, escena.display.shading.color_type) = guardado
        for o in bpy.data.objects:
            if o.name in originales:
                o.hide_render = originales[o.name]
        bpy.data.objects.remove(cam, do_unlink=True)
        bpy.data.cameras.remove(cam_datos)


def _objetos(nombres, incluir_etiquetas=True):
    res = []
    for n in nombres:
        for clave in (n, "etiqueta_" + n):
            o = bpy.data.objects.get(clave)
            if o and (incluir_etiquetas or clave == n):
                res.append(o)
    return res


def render_catalogo():
    carpeta = os.path.join(RAIZ, "docs", "catalogo")
    os.makedirs(carpeta, exist_ok=True)
    grupos = {g[0]: g[1] for g in GRUPOS}
    _render(os.path.join(carpeta, "1_casas.png"), _objetos(grupos["CASAS"]), 2000, 760)
    _render(os.path.join(carpeta, "2_arboles.png"), _objetos(grupos["ARBOLES"]), 2000, 900)
    _render(os.path.join(carpeta, "3_escenario.png"), _objetos(grupos["ESCENARIO"]), 2000, 640)
    _render(os.path.join(carpeta, "4_muralla_y_criaturas.png"),
            _objetos(grupos["MURALLA"] + grupos["CRIATURAS"]), 2000, 1000,
            direccion=(0.1, -1.0, 0.15))
    pjs = [o for o in bpy.data.objects if o.name.startswith("pj_")]
    labs = [o for o in bpy.data.objects if o.name.startswith("etiqueta_") and o.location.x > 250]
    _render(os.path.join(carpeta, "5_personajes.png"), pjs + labs, 2000, 700, direccion=(0.12, -1.0, 0.08),
            margen=1.05)
    print("imagenes en", carpeta)
