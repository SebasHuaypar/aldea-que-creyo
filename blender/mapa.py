"""Arma TODO el mapa de la aldea en Blender, lo exporta (assets/mapa.obj + assets/mapa.json)
y renderiza las capturas de día / tarde / noche.

Se ejecuta después de crear los modelos (ver generar_modelos.py, que lo llama al final).
Mundo del juego: X este, Y arriba, Z sur.  En Blender: (x, -z, altura).
"""
import json
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector
import ayudas
import presentacion

RAIZ = ayudas.RAIZ
import sys as _sys
_sys.path.insert(0, RAIZ)
from aldea.relieve import altura, suave, LADO, SITIOS, LAGO, NIVEL_AGUA   # noqa: E402
POR = {}   # nombre de modelo -> objeto fuente


# ----------------------------------------------------------------------------- colocar objetos
ESTATICOS = []
DATOS = {"colisiones": [], "antorchas": [], "casas": [], "puestos": [], "camino": [], "arboles": [],
         "mercaderes": [], "puntos_camino": [], "rutas": {}, "entradas": [], "sitios": {}, "vallas": []}


def poner(nombre, x, z, yaw=0.0, esc=1.0, dy=0.0, estatico=True):
    src = POR[nombre]
    o = src.copy()
    o.data = src.data
    bpy.context.collection.objects.link(o)
    o.location = (x, -z, altura(x, z) + dy)
    o.rotation_euler = (0, 0, math.radians(yaw))
    o.scale = (esc, esc, esc)
    if estatico:
        ESTATICOS.append(o)
    return o


DECOR = []


def llama(x, z):
    """Llama emisiva de una antorcha (solo para las capturas; el juego dibuja la suya parpadeando)."""
    bpy.ops.mesh.primitive_ico_sphere_add(radius=1, subdivisions=1,
                                          location=(x, -z, altura(x, z) + 2.2))
    o = bpy.context.active_object
    o.scale = (0.13, 0.13, 0.24)
    o.data.materials.append(ayudas.material("brillo"))
    DECOR.append(o)


def rect(x, z, hw, hd, yaw):
    """Colisión rectangular girada a múltiplos de 90 grados."""
    if round(yaw / 90) % 2:
        hw, hd = hd, hw
    DATOS["colisiones"].append(["r", x - hw, z - hd, x + hw, z + hd])


def circ(x, z, r):
    DATOS["colisiones"].append(["c", x, z, r])


# ----------------------------------------------------------------------------- terreno y caminos
def malla_desde(nombre, vertices, caras, uvs, mat):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(vertices, [], caras)
    me.update()
    uv = me.uv_layers.new(name="UV")
    for p in me.polygons:
        for li, vi in zip(p.loop_indices, p.vertices):
            uv.data[li].uv = uvs[vi]
    me.materials.append(ayudas.material(mat))
    o = bpy.data.objects.new(nombre, me)
    bpy.context.collection.objects.link(o)
    ESTATICOS.append(o)
    return o


def terreno():
    paso, n = 1.5, int(2 * LADO / 1.5)
    vs, uvs, caras = [], [], []
    for i in range(n + 1):
        for j in range(n + 1):
            x, z = -LADO + i * paso, -LADO + j * paso
            vs.append((x, -z, altura(x, z)))
            uvs.append((x / 3.0, z / 3.0))
    for i in range(n):
        for j in range(n):
            a = i * (n + 1) + j
            caras.append((a, a + 1, a + n + 2, a + n + 1))
    malla_desde("terreno", vs, caras, uvs, "pasto")


def curva(p0, p1, p2, n=26):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in (i / n for i in range(n + 1))]


def cinta(nombre, puntos, ancho, y_extra=0.06):
    vs, uvs, caras = [], [], []
    s = 0.0
    for i, (px, pz) in enumerate(puntos):
        a, b = puntos[max(i - 1, 0)], puntos[min(i + 1, len(puntos) - 1)]
        tx, tz = b[0] - a[0], b[1] - a[1]
        l = math.hypot(tx, tz) or 1
        nx, nz = -tz / l, tx / l
        if i:
            s += math.hypot(px - puntos[i - 1][0], pz - puntos[i - 1][1])
        for lado, u in ((-1, 0.0), (1, ancho / 3.0)):
            qx, qz = px + nx * ancho / 2 * lado, pz + nz * ancho / 2 * lado
            vs.append((qx, -qz, altura(qx, qz) + y_extra))
            uvs.append((u, s / 3.0))
    for i in range(len(puntos) - 1):
        a = i * 2
        caras.append((a, a + 1, a + 3, a + 2))
    malla_desde(nombre, vs, caras, uvs, "tierra")


def plaza(radio):
    vs, uvs = [(0, 0, altura(0, 0) + 0.05)], [(0, 0)]
    for i in range(41):
        a = 6.2832 * i / 40
        x, z = radio * math.cos(a), radio * math.sin(a)
        vs.append((x, -z, altura(x, z) + 0.05))
        uvs.append((x / 3.0, z / 3.0))
    caras = [(0, i + 2, i + 1) for i in range(40)]
    malla_desde("plaza", vs, caras, uvs, "tierra")


# ----------------------------------------------------------------------------- aldea
R_PLAZA = 10.5
CASAS = [  # modelo, x, z, ancho, fondo (cuerpo), rol
    ("tienda", 22, -12, 9.0, 7.0, "tienda del comerciante"),
    ("casa_b", -22, -11, 6.8, 5.5, "casa de la detective"),
    ("casa_a", -25, 9, 6.0, 5.5, ""),
    ("casa_alta", 22, 14, 5.6, 5.2, ""),
    ("casa_piedra", 2, 25, 6.4, 5.6, ""),
    ("choza", -13, -24, 4.4, 4.2, ""),
    ("granero", 32, 0, 8.5, 9.0, "granero"),
    ("choza", -33, -4, 4.4, 4.2, ""),
    ("casa_a", 15, -26, 6.0, 5.5, ""),
]


def aldea():
    puertas = []
    for (m, x, z, w, d, rol) in CASAS:
        ang = math.degrees(math.atan2(-x, -z))
        rot = round(ang / 90.0) * 90
        poner(m, x, z, rot)
        rect(x, z, w / 2 + 0.3, d / 2 + 0.3, rot)
        fx, fz = math.sin(math.radians(rot)), math.cos(math.radians(rot))
        frente = d / 2 + (4.5 if m == "tienda" else 2.4)
        puerta = (x + fx * frente, z + fz * frente)
        puertas.append(puerta)
        DATOS["casas"].append({"modelo": m, "x": x, "z": z, "rot": rot, "puerta": puerta, "rol": rol})
    return puertas


def caminos(puertas):
    plaza(R_PLAZA)
    DATOS["_angulos"] = []
    for (px, pz) in puertas:
        a = math.atan2(pz, px)
        DATOS["_angulos"].append(a)
        inicio = ((R_PLAZA - 0.8) * math.cos(a), (R_PLAZA - 0.8) * math.sin(a))
        medio = ((px + inicio[0]) / 2 - (pz - inicio[1]) * 0.12, (pz + inicio[1]) / 2 + (px - inicio[0]) * 0.12)
        c = curva(inicio, medio, (px, pz))
        cinta("camino", c, 2.6)
        DATOS["puntos_camino"] += c[3:]
    norte = curva((0.0, -R_PLAZA + 0.8), (5.0, -20.0), (0.0, -30.0))
    cinta("camino_norte", norte, 3.6)
    DATOS["puntos_camino"] += norte[3:]
    bosque = curva((0.0, -30.0), (-5.0, -44.0), (1.0, -62.0))
    cinta("camino_bosque", bosque, 3.2)
    DATOS["_bosque"] = bosque
    # caminos hacia los lugares de trabajo (fuera de la aldea)
    oeste = curva((-9.7, 1.5), (-40.0, -3.0), (-61.0, 6.0), 40)
    este = curva((9.7, 6.5), (40.0, 12.0), (61.0, 8.0), 40)
    sur = curva((-6.5, 9.8), (-3.0, 40.0), (-8.0, 58.0), 40)
    k = min(range(len(sur)), key=lambda i: abs(sur[i][1] - 42))
    lago = curva(sur[k], (6.0, 52.0), (27.0, 55.5), 24)
    for nombre, c, ancho in (("camino_oeste", oeste, 3.4), ("camino_este", este, 3.4),
                             ("camino_sur", sur, 3.6), ("camino_lago", lago, 2.8)):
        cinta(nombre, c, ancho)
        DATOS["puntos_camino"] += c[3:]
    DATOS["rutas"] = {            # de la aldea hacia afuera (los aldeanos vuelven recorriéndolas al revés)
        "aserradero": oeste, "cantera": este, "campo": sur, "lago": sur[:k + 1] + lago[1:]}
    # puntos de entrada a la aldea: ahí se colocan las trampas para que los aldeanos las vean al volver
    DATOS["entradas"] = [oeste[14], este[14], sur[12]]
    DATOS["_norte"] = norte
    DATOS["_angulos"].append(-math.pi / 2)


def cerca_camino(x, z, r):
    r2 = r * r
    for (px, pz) in DATOS["puntos_camino"][::2] + DATOS["_bosque"][::2]:
        if (px - x) ** 2 + (pz - z) ** 2 < r2:
            return True
    return False


# ----------------------------------------------------------------------------- mercado
MERCADO = ["puesto_fruta", "puesto_pan", "puesto_telas", "puesto_herramientas", "puesto_pescado",
           "puesto_ceramica"]
VENDEDORES = {   # puesto -> (escala, colores, accesorios)
    "puesto_fruta": (1.0, dict(ropa=(0.35, 0.62, 0.32), pantalon=(0.4, 0.3, 0.2), piel=(0.90, 0.70, 0.52),
                               pelo=(0.30, 0.18, 0.08), tela=(0.9, 0.9, 0.85)), ["acc_paja", "acc_delantal"]),
    "puesto_pan": (1.05, dict(ropa=(0.92, 0.88, 0.80), pantalon=(0.4, 0.3, 0.25), piel=(0.98, 0.80, 0.68),
                              pelo=(0.55, 0.30, 0.12), tela=(0.95, 0.95, 0.9)), ["acc_gorro", "acc_delantal"]),
    "puesto_telas": (0.98, dict(ropa=(0.30, 0.45, 0.75), pantalon=(0.25, 0.22, 0.35), piel=(0.96, 0.78, 0.62),
                                pelo=(0.15, 0.08, 0.05), tela=(0.30, 0.45, 0.75)), ["acc_pelo_largo", "acc_falda"]),
    "puesto_herramientas": (1.1, dict(ropa=(0.45, 0.32, 0.24), pantalon=(0.2, 0.18, 0.18), piel=(0.84, 0.64, 0.48),
                                      pelo=(0.1, 0.08, 0.07), tela=(0.35, 0.25, 0.18)), ["acc_barba", "acc_delantal"]),
    "puesto_pescado": (1.0, dict(ropa=(0.40, 0.58, 0.68), pantalon=(0.25, 0.30, 0.40), piel=(0.88, 0.68, 0.52),
                                 pelo=(0.5, 0.5, 0.52), tela=(0.30, 0.50, 0.70)), ["acc_gorro", "acc_barba"]),
    "puesto_ceramica": (0.95, dict(ropa=(0.72, 0.40, 0.22), pantalon=(0.35, 0.25, 0.2), piel=(0.90, 0.72, 0.58),
                                   pelo=(0.25, 0.15, 0.08), tela=(0.72, 0.36, 0.20)), ["acc_panuelo", "acc_falda"]),
}
COMERCIANTE = (1.0, dict(ropa=(0.88, 0.50, 0.16), pantalon=(0.20, 0.22, 0.38), piel=(0.96, 0.78, 0.62),
                         pelo=(0.30, 0.18, 0.08), tela=(0.5, 0.2, 0.2)), ["acc_copa"])
PERSONAJES = []   # padres de los personajes (solo para las capturas; el juego los crea aparte)


def personaje(nombre, x, z, yaw, esc, colores, accesorios, y_extra=0.0):
    padre = bpy.data.objects.new("pj_" + nombre, None)
    bpy.context.collection.objects.link(padre)
    padre.location = (x, -z, altura(x, z) + y_extra)
    padre.rotation_euler = (0, 0, math.radians(yaw))
    padre.scale = (esc, esc, esc)
    presentacion._copia("personaje_torso", padre, (0, 0, 0), colores)
    presentacion._copia("personaje_cabeza", padre, (0, 0, 0), colores)
    for s in (-1, 1):
        presentacion._copia("personaje_brazo", padre, (s * 0.38, 0, 1.28), colores)
        presentacion._copia("personaje_pierna", padre, (s * 0.15, 0, 0.78), colores)
    for a in accesorios:
        loc = (0, 0, 0)
        if a == "acc_lupa":
            loc = (0.38, -0.05, 0.76)
        elif a == "acc_baston":
            loc = (-0.38, -0.05, 0.76)
        presentacion._copia(a, padre, loc, colores)
    PERSONAJES.append(padre)
    return padre


def mercado():
    """Calle del mercado: dos hileras de puestos a ambos lados del camino norte, de cara al camino.
    El puesto del comerciante (el vacío) está en la primera posición, del lado de su tienda."""
    ruta = DATOS["_norte"]
    nombres = ["puesto_vacio", "puesto_fruta", "puesto_pan", "puesto_telas", "puesto_herramientas",
               "puesto_pescado", "puesto_ceramica", "puesto_pan"]
    plan = []   # (indice en el camino, lado)
    for i in (5, 10, 15, 20):
        for lado in (1, -1):
            plan.append((i, lado))
    plan.sort(key=lambda p: (p[0], -p[1]))
    resto = [n for n in ("puesto_fruta", "puesto_pan", "puesto_telas", "puesto_herramientas",
                         "puesto_pescado", "puesto_ceramica", "puesto_fruta")]
    nombres = ["puesto_vacio"] + resto
    for (idx, lado), nombre in zip(plan, nombres):
        a, b = ruta[idx - 1], ruta[idx + 1]
        tx, tz = b[0] - a[0], b[1] - a[1]
        l = math.hypot(tx, tz)
        nx, nz = lado * (-tz / l), lado * (tx / l)
        # el lado 'este' es x positivo
        if lado == 1 and nx < 0:
            nx, nz = -nx, -nz
        if lado == -1 and nx > 0:
            nx, nz = -nx, -nz
        px, pz = ruta[idx]
        x, z = px + nx * 4.7, pz + nz * 4.7
        yaw = math.degrees(math.atan2(-nx, -nz))
        poner(nombre, x, z, yaw, dy=-0.05)
        rect(x, z, 1.9, 1.5, 0) if round(yaw / 90) % 2 == 0 else rect(x, z, 1.5, 1.9, 0)
        sy, cy = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
        vx, vz = x + (-0.3 * sy), z - (0.3 * cy)
        DATOS["puestos"].append({"modelo": nombre, "x": x, "z": z, "yaw": yaw, "vendedor": [vx, vz]})
        if nombre == "puesto_vacio":
            esc, col, acc = COMERCIANTE
        else:
            esc, col, acc = VENDEDORES[nombre]
        personaje("vendedor_" + nombre, vx, vz, yaw, esc, col, acc, y_extra=0.07)
        DATOS["mercaderes"].append({"puesto": nombre, "x": vx, "z": vz, "yaw": yaw,
                                    "jugador": nombre == "puesto_vacio"})
    for idx in (7, 12, 17, 22):          # antorchas entre puestos, al borde del camino
        a, b = ruta[idx - 1], ruta[idx + 1]
        l = math.hypot(b[0] - a[0], b[1] - a[1])
        nx, nz = -(b[1] - a[1]) / l, (b[0] - a[0]) / l
        for lado in (1, -1):
            x, z = ruta[idx][0] + lado * nx * 2.3, ruta[idx][1] + lado * nz * 2.3
            poner("antorcha", x, z)
            DATOS["antorchas"].append([x, z])


# ----------------------------------------------------------------------------- muralla y detalles
def muralla():
    z = -30.0
    for lado in (-1, 1):
        for k in range(8):
            x = lado * (8.0 + 4 * k)
            poner("muralla_tramo", x, z, 0, dy=-0.2)
        # tramos hacia el sur, girados 90 grados
        for k in range(5):
            zz = z + 2 + 4 * k
            poner("muralla_tramo", lado * 36.0, zz, 90, dy=-0.2)
        poner("torre_puerta", lado * 5.2, z, 0, dy=-0.2)
        poner("antorcha", lado * 3.2, z + 1.4)
        DATOS["antorchas"].append([lado * 3.2, z + 1.4])
        DATOS["colisiones"].append(["r", min(lado * 4.0, lado * 36), z - 0.8, max(lado * 4.0, lado * 36), z + 0.8]
                                   if False else ["r", (4.0 if lado > 0 else -36.0), z - 0.9,
                                                  (36.0 if lado > 0 else -4.0), z + 0.9])
        DATOS["colisiones"].append(["r", lado * 36 - 0.9, z, lado * 36 + 0.9, z + 20])
    poner("dintel", 0, z, 0, dy=4.6)


def detalles(puertas):
    # pozo y antorchas de la plaza
    poner("pozo", 0, 0)
    circ(0, 0, 1.9)
    for (x, z) in ((7.0, -9.0), (-7.0, -9.0), (9.5, 4.5), (-9.5, 4.5), (4.0, 10.0), (-4.0, 10.0)):
        pass
    for a in range(8):
        ang = a * math.pi / 4 + math.pi / 8
        x, z = 11.8 * math.cos(ang), 11.8 * math.sin(ang)
        if all(abs((ang - b + math.pi) % (2 * math.pi) - math.pi) > 0.3 for b in DATOS["_angulos"]):
            poner("antorcha", x, z)
            DATOS["antorchas"].append([x, z])
    tienda = DATOS["casas"][0]
    tx, tz = tienda["puerta"]
    for dx in (-2.4, 2.4):
        poner("antorcha", tx + dx, tz + 0.5)
        DATOS["antorchas"].append([tx + dx, tz + 0.5])
    # vida alrededor del granero y la tienda
    gx, gz = 32, 0
    poner("pajar", 24, -3.5)
    circ(24, -3.5, 1.4)
    poner("pajar", 25.5, -1.4, esc=0.85)
    circ(25.5, -1.4, 1.2)
    poner("carreta", 27, -8, 25)
    circ(27, -8, 1.6)
    poner("espantapajaros", 30, 14)
    for (x, z, yaw) in ((tx + 3.6, tz - 0.4, 20), (tx - 3.6, tz - 0.2, -10), (tx + 4.5, tz + 0.8, 40)):
        poner("barril" if yaw % 2 == 0 else "caja", x, z, yaw)
        circ(x, z, 0.6)
    poner("caja", tx - 3.6, tz + 1.4, 15)
    poner("caja", tx - 3.0, tz + 1.8, 50)
    poner("cartel", 4.0, -29.0 + 4.5, 15)     # señal del camino al bosque
    poner("fogata", -14, 4)
    poner("banco", -14, 6.0, 0)
    poner("banco", -14, 2.0, 180)
    poner("banco", 11.5, 7.0, 40)
    poner("banco", -11.5, 8.0, -30)
    # vallas simples como hileras de piezas de 1.4 m. No van dentro del mapa: el juego las dibuja una por una
    # (mapa.json "vallas") para poder romper una cuando el comerciante deja el destrozo
    def valla(x0, z0, x1, z1):
        largo = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(largo / 1.4))
        yaw = -math.degrees(math.atan2(z1 - z0, x1 - x0))   # el modelo extiende hacia +X de Blender
        linea = len({p[3] for p in DATOS["vallas"]})
        for i in range(n):
            t = i / n
            x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            DECOR.append(poner("valla", x, z, yaw, estatico=False))      # sale en las capturas, no en mapa.obj
            DATOS["vallas"].append([round(x, 4), round(z, 4), round(yaw, 3), linea])
        DATOS["colisiones"].append(["r", min(x0, x1) - 0.2, min(z0, z1) - 0.2, max(x0, x1) + 0.2, max(z0, z1) + 0.2])
    valla(-30, 15, -19, 15)
    valla(-30, 15, -30, 4)
    valla(26, 20, 38, 20)
    valla(26, -14, 38, -14)
    valla(38, -14, 38, 3)
    valla(38, 12, 38, 20)
    # arbustos junto a las casas
    rng = random.Random(5)
    for c in DATOS["casas"]:
        for lado in (-1, 1):
            ax = lado * 4.2
            az = rng.uniform(-2, 2)
            a = math.radians(c["rot"])
            wx = c["x"] + ax * math.cos(a) + az * math.sin(a)
            wz = c["z"] - ax * math.sin(a) + az * math.cos(a)
            poner("arbusto", wx, wz, rng.uniform(0, 360), esc=rng.uniform(0.9, 1.3))
            circ(wx, wz, 0.7)
    # algunos árboles del pueblo (manzano, roble, abedul) y rocas
    for (m, x, z) in (("manzano", -12, -14), ("roble", 14, 22), ("abedul", -30, 20), ("manzano", 36, 10),
                      ("roble", -16, 20), ("abedul", 8, -18), ("manzano", -35, 6)):
        if not cerca_camino(x, z, 2.5):
            poner(m, x, z, rng.uniform(0, 360))
            circ(x, z, 0.55)
    for (x, z) in ((-20, 26), (30, -20), (15, 32), (-34, 22)):
        poner("roca", x, z, rng.uniform(0, 360), esc=rng.uniform(1.0, 1.7))
        circ(x, z, 1.0)


def sitios():
    """Campo de cultivo, aserradero, cantera y lago con muelle: los trabajos fuera de la aldea."""
    def sitio(nombre, puestos):
        cx, cz, _ = SITIOS[nombre]
        DATOS["sitios"][nombre] = {"x": cx, "z": cz, "puestos": puestos}
    # aserradero (mira al este, hacia la aldea)
    poner("aserradero", -68, 6, 90)
    rect(-68, 6, 4.2, 3.1, 90)
    poner("tocon", -60, 11)
    poner("carreta", -61, 0, -80)
    circ(-61, 0, 1.6)
    poner("barril", -59.5, 3.5)
    sitio("aserradero", [[-62.5, 6.0], [-62.5, 2.5], [-62.0, 10.0], [-64.0, 13.0]])
    # cantera (mira al oeste)
    poner("cantera", 68, 8, -90)
    rect(70, 8, 3.5, 6.5, -90)
    for (x, z) in ((62, 14), (64, 1), (72, 18), (58, 4)):
        poner("roca", x, z, x * 7 % 360, esc=1.3)
        circ(x, z, 1.1)
    poner("carreta", 60, 12, 70)
    circ(60, 12, 1.6)
    sitio("cantera", [[62.0, 8.0], [62.0, 4.5], [61.0, 12.0], [64.0, 16.0]])
    # campo de cultivo (hacia el sur)
    poner("campo_surcos", -8, 66, 0)
    for (x, z) in ((-19, 66), (3, 72)):
        poner("espantapajaros", x, z)
    for (x0, z0, x1, z1) in ((-19, 58.5, -10.5, 58.5), (-5.5, 58.5, 3, 58.5), (3, 58.5, 3, 74), (3, 74, -19, 74),
                             (-19, 74, -19, 58.5)):
        largo = math.hypot(x1 - x0, z1 - z0)
        for i in range(max(1, int(largo / 1.4))):
            t = i / max(1, int(largo / 1.4))
            poner("valla", x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, -math.degrees(math.atan2(z1 - z0, x1 - x0)))
    poner("pajar", 6, 66)
    poner("pajar", 7.5, 69, esc=0.9)
    circ(6, 66, 1.4)
    circ(7.5, 69, 1.2)
    poner("caja", -21, 60, 20)
    sitio("campo", [[-13.0, 62.0], [-8.0, 66.0], [-3.0, 69.0], [-14.0, 70.0]])
    # lago con muelle
    lx, lz, lr = LAGO
    vs, uvs = [(lx, -lz, NIVEL_AGUA)], [(0, 0)]
    for i in range(41):
        a = 6.2832 * i / 40
        vs.append((lx + (lr + 1.0) * math.cos(a), -(lz + (lr + 1.0) * math.sin(a)), NIVEL_AGUA))
        uvs.append((0, 0))
    malla_desde("lago", vs, [(0, i + 2, i + 1) for i in range(40)], uvs, "agua")
    DATOS["colisiones"].append(["c", lx, lz, lr - 0.8])         # no se puede entrar al agua
    poner("muelle", lx, lz - lr - 0.2, 0)
    poner("banco", lx - 7, lz - lr - 2, 0)
    poner("barril", lx + 5, lz - lr - 1.5)
    poner("fogata", lx + 8, lz - lr - 3)
    poner("caja", lx - 4, lz - lr - 2.0, 30)
    for k in range(7):
        a = 3.9 + k * 0.62
        x, z = lx + (lr + 2.5) * math.cos(a), lz + (lr + 2.5) * math.sin(a)
        poner("arbusto", x, z, k * 50, esc=1.1)
    sitio("lago", [[lx - 4, lz - lr - 2.8], [lx + 2, lz - lr - 3.2], [lx + 6, lz - lr - 2.0], [lx, lz - lr + 3.0]])


def libre_de_sitios(x, z, margen=4.0):
    for (cx, cz, r) in SITIOS.values():
        if math.hypot(x - cx, z - cz) < r + margen:
            return False
    return True


def bosque():
    rng = random.Random(21)
    pos = []
    intentos = 0
    ocupado = [(c[1], c[2], c[3], c[4]) for c in DATOS["colisiones"] if c[0] == "r"]
    while len(pos) < 720 and intentos < 90000:
        intentos += 1
        x, z = rng.uniform(-LADO + 3, LADO - 3), rng.uniform(-LADO + 3, LADO - 3)
        d = max(abs(x), abs(z))
        if not libre_de_sitios(x, z):
            continue
        if -33.5 < z < -26.5 and abs(x) < 38:
            continue
        dentro = d < 40 and z > -26.5
        if dentro and rng.random() > 0.04:
            continue
        if cerca_camino(x, z, 3.4) or x * x + z * z < 13 ** 2:
            continue
        if any(x0 - 3.5 < x < x1 + 3.5 and z0 - 3.5 < z < z1 + 3.5 for (x0, z0, x1, z1) in ocupado):
            continue
        if any((x - px) ** 2 + (z - pz) ** 2 < 2.6 ** 2 for px, pz, _, _ in pos):
            continue
        afuera = z < -33 or d > 40
        r = rng.random()
        if afuera:
            m = "arbol_seco" if (z < -40 and r < 0.28) else ("pino_a" if r < 0.45 else "pino_b" if r < 0.7 else
                                                              "abeto" if r < 0.9 else "tocon")
        else:
            m = ("roble" if r < 0.3 else "abedul" if r < 0.5 else "manzano" if r < 0.65 else
                 "pino_a" if r < 0.8 else "abeto")
        esc = rng.uniform(0.9, 1.5) if afuera else rng.uniform(0.85, 1.2)
        pos.append((x, z, m, esc))
    for x, z, m, esc in pos:
        poner(m, x, z, rng.uniform(0, 360), esc)
        circ(x, z, 0.5 * esc if m != "tocon" else 0.35)
        DATOS["arboles"].append([x, z, m, esc])
    # sotobosque
    for _ in range(260):
        x, z = rng.uniform(-LADO + 5, LADO - 5), rng.uniform(-LADO + 5, LADO - 5)
        if not libre_de_sitios(x, z, 1.0) or cerca_camino(x, z, 2) or (max(abs(x), abs(z)) < 38 and z > -26):
            continue
        poner("arbusto", x, z, rng.uniform(0, 360), esc=rng.uniform(0.9, 1.5))


# ----------------------------------------------------------------------------- luces y renders
def configurar_luces(momento):
    for o in list(bpy.data.objects):
        if o.type == "LIGHT" or o.name.startswith("cam_"):
            bpy.data.objects.remove(o, do_unlink=True)
    ajustes = {   # color del sol, intensidad, elevación, giro, cielo (color), intensidad cielo, luces de antorcha
        "dia": ((1.0, 0.96, 0.88), 3.2, 55, 35, (0.50, 0.68, 0.90), 1.1, 0),
        "tarde": ((1.0, 0.55, 0.25), 2.6, 12, 115, (0.95, 0.52, 0.38), 0.75, 90),
        "noche": ((0.45, 0.55, 1.0), 0.45, 40, 200, (0.015, 0.025, 0.08), 0.35, 420),
    }
    col, fuerza, elev, giro, cielo, fcielo, antorcha = ajustes[momento]
    sol = bpy.data.lights.new("sol", "SUN")
    sol.color = col
    sol.energy = fuerza
    sol.angle = math.radians(2)
    o = bpy.data.objects.new("sol", sol)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = (math.radians(90 - elev), 0, math.radians(giro))
    mundo = bpy.context.scene.world
    mundo.use_nodes = True
    nodos = mundo.node_tree.nodes
    fondo = next(n for n in nodos if n.type == "BACKGROUND")
    fondo.inputs["Color"].default_value = (*cielo, 1)
    fondo.inputs["Strength"].default_value = fcielo
    if antorcha:
        for (x, z) in DATOS_ANTORCHAS():
            l = bpy.data.lights.new("antorcha", "POINT")
            l.color = (1.0, 0.62, 0.25)
            l.energy = antorcha
            l.shadow_soft_size = 0.2
            l.use_shadow = False
            lo = bpy.data.objects.new("luz_antorcha", l)
            bpy.context.collection.objects.link(lo)
            lo.location = (x, -z, altura(x, z) + 2.35)


def DATOS_ANTORCHAS():
    return DATOS["antorchas"]


VISTAS = [  # nombre, posición de cámara (x, z, altura), objetivo (x, z, altura), lente
    ("1_aerea_sur", (6, 62, 36), (0, -4, 0), 28),
    ("2_mercado", (0, -1, 6.5), (1, -22, 1.2), 34),
    ("3_tienda_y_puestos", (5, -1, 7.5), (22, -12, 1.5), 32),
    ("4_puerta_muralla", (0, -3, 8), (0, -33, 3.0), 36),
    ("5_casas_oeste", (-9, 14, 6), (-25, -2, 2.5), 32),
    ("6_granero_este", (14, 16, 6), (28, 2, 2.5), 28),
    ("7_bosque_exterior", (-6, -52, 5), (0, -26, 4), 28),
]


def camara(nombre, pos, objetivo, lente):
    cd = bpy.data.cameras.new(nombre)
    cd.lens = lente
    cd.clip_end = 600
    c = bpy.data.objects.new("cam_" + nombre, cd)
    bpy.context.collection.objects.link(c)
    c.location = (pos[0], -pos[1], pos[2])
    destino = Vector((objetivo[0], -objetivo[1], objetivo[2]))
    d = destino - c.location
    c.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return c


def renderizar(momentos=("dia", "tarde", "noche"), carpeta=None, ancho=1600, alto=900, muestras=24):
    carpeta = carpeta or os.path.join(RAIZ, "docs", "capturas")
    os.makedirs(carpeta, exist_ok=True)
    esc = bpy.context.scene
    if esc.world is None:
        esc.world = bpy.data.worlds.new("Cielo")
    esc.render.resolution_x, esc.render.resolution_y = ancho, alto
    esc.render.image_settings.file_format = "PNG"
    motor = None
    for nombre in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            esc.render.engine = nombre
            motor = nombre
            break
        except TypeError:
            continue
    try:
        esc.eevee.taa_render_samples = muestras
    except Exception:
        pass
    try:
        esc.view_settings.view_transform = "Standard"
    except Exception:
        pass
    print("motor:", motor)
    for momento in momentos:
        configurar_luces(momento)
        for (nombre, pos, obj, lente) in VISTAS:
            c = camara(nombre, pos, obj, lente)
            esc.camera = c
            esc.render.filepath = os.path.join(carpeta, f"{momento}_{nombre}.png")
            bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(c, do_unlink=True)
        print("listo", momento)


# ----------------------------------------------------------------------------- exportar
def exportar():
    """Une todo lo estático en un solo objeto y lo exporta (no incluye personajes)."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in ESTATICOS:
        o.select_set(True)
    bpy.context.view_layer.objects.active = ESTATICOS[0]
    # las copias comparten malla: hacerlas únicas antes de unir
    bpy.ops.object.make_single_user(object=True, obdata=True)
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = "mapa"
    bpy.ops.object.shade_flat()
    ruta = os.path.join(RAIZ, "assets", "mapa.obj")
    bpy.ops.wm.obj_export(filepath=ruta, export_selected_objects=True, export_materials=True, export_uv=True,
                          export_normals=True, export_triangulated_mesh=True, forward_axis="NEGATIVE_Z",
                          up_axis="Y", path_mode="STRIP")
    limpio = {k: v for k, v in DATOS.items() if not k.startswith("_")}
    with open(os.path.join(RAIZ, "assets", "mapa.json"), "w", encoding="utf8") as f:
        json.dump(limpio, f, indent=1)
    print("mapa exportado:", len(obj.data.polygons), "caras")


def construir():
    for k in ("colisiones", "antorchas", "casas", "puestos", "arboles", "mercaderes", "puntos_camino", "vallas"):
        DATOS[k] = []
    ESTATICOS.clear()
    PERSONAJES.clear()
    DECOR.clear()
    POR.clear()
    for o in bpy.data.objects:
        if o.type == "MESH":
            POR[o.name] = o
            o.hide_render = True
            o.hide_viewport = True
    presentacion._cache_mat.clear()
    terreno()
    puertas = aldea()
    caminos(puertas)
    muralla()
    detalles(puertas)
    sitios()
    mercado()
    bosque()
    # el terreno puede quedar sobre el borde: la cámara no sale de él
    for (x, z) in DATOS["antorchas"]:
        llama(x, z)
    for o in ESTATICOS + PERSONAJES + DECOR:
        o.hide_render = False
        o.hide_viewport = False
    for p in PERSONAJES:
        for h in p.children:
            h.hide_render = False
            h.hide_viewport = False
    print("objetos:", len(ESTATICOS), "personajes:", len(PERSONAJES))
