"""Cargador de modelos .obj/.mtl hechos en Blender.

Cada modelo se separa por material y cada grupo se compila en una display list.
Un material con `map_Kd` usa esa textura (del conjunto de Texturas); si no, su color Kd.
Se puede teñir un material al dibujar (ropa, pelo...), y 'brillo' se dibuja sin luces.
"""
import os
from OpenGL.GL import (
    glGenLists, glNewList, glEndList, glCallList, glBegin, glEnd, glVertex3f, glNormal3f,
    glTexCoord2f, glBindTexture, glColor3f, glEnable, glDisable,
    GL_COMPILE, GL_TRIANGLES, GL_TEXTURE_2D, GL_LIGHTING,
)

CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
_cache = {}


def _leer_mtl(ruta):
    mats, actual = {}, None
    if not os.path.exists(ruta):
        return mats
    for linea in open(ruta, encoding="utf8"):
        p = linea.split()
        if not p:
            continue
        if p[0] == "newmtl":
            actual = mats[p[1]] = {"kd": (0.8, 0.8, 0.8), "tex": None}
        elif p[0] == "Kd" and actual is not None:
            actual["kd"] = tuple(float(v) for v in p[1:4])
        elif p[0] == "map_Kd" and actual is not None:
            actual["tex"] = os.path.splitext(os.path.basename(p[-1]))[0]
    return mats


class Modelo:
    def __init__(self, ruta, texturas):
        mtl = {}
        v, vt, vn = [], [], []
        grupos = {}      # material -> lista de (v, vt, vn) por vértice de triángulo
        actual = None
        for linea in open(ruta, encoding="utf8"):
            p = linea.split()
            if not p:
                continue
            c = p[0]
            if c == "v":
                v.append(tuple(float(a) for a in p[1:4]))
            elif c == "vt":
                vt.append((float(p[1]), float(p[2])))
            elif c == "vn":
                vn.append(tuple(float(a) for a in p[1:4]))
            elif c == "mtllib":
                mtl.update(_leer_mtl(os.path.join(os.path.dirname(ruta), p[1])))
            elif c == "usemtl":
                actual = p[1]
                grupos.setdefault(actual, [])
            elif c == "f":
                idx = []
                for tok in p[1:]:
                    a = (tok.split("/") + ["", ""])[:3]
                    idx.append((int(a[0]) - 1, int(a[1]) - 1 if a[1] else -1, int(a[2]) - 1 if a[2] else -1))
                for i in range(1, len(idx) - 1):
                    grupos.setdefault(actual, []).extend((idx[0], idx[i], idx[i + 1]))
        self.grupos = []     # (nombre, lista, textura, color)
        self.caja = (tuple(min(p[i] for p in v) for i in range(3)), tuple(max(p[i] for p in v) for i in range(3))) \
            if v else ((0, 0, 0), (1, 1, 1))
        for nombre, vertices in grupos.items():
            if not vertices:
                continue
            info = mtl.get(nombre, {"kd": (0.8, 0.8, 0.8), "tex": None})
            tex = getattr(texturas, info["tex"], None) if info["tex"] else None
            lista = glGenLists(1)
            glNewList(lista, GL_COMPILE)
            glBegin(GL_TRIANGLES)
            for (iv, it, inn) in vertices:
                if inn >= 0:
                    glNormal3f(*vn[inn])
                if it >= 0:
                    glTexCoord2f(*vt[it])
                glVertex3f(*v[iv])
            glEnd()
            glEndList()
            self.grupos.append((nombre, lista, tex, info["kd"]))

    def dibujar(self, tintes=None, ventanas=0.0):
        """Dibuja el modelo. `tintes` = {nombre de material: (r, g, b)} para cambiar colores.
        `ventanas` (0 a 1) enciende los vidrios con luz cálida (de noche las casas tienen luz adentro)."""
        for nombre, lista, tex, kd in self.grupos:
            if ventanas > 0.01 and nombre.split(".")[0] == "vidrio":
                glDisable(GL_LIGHTING)
                glDisable(GL_TEXTURE_2D)
                glColor3f(*(kd[i] * (1 - ventanas) + c * ventanas for i, c in enumerate((1.0, 0.78, 0.36))))
                glCallList(lista)
                glEnable(GL_LIGHTING)
                continue
            if nombre == "brillo":
                glDisable(GL_LIGHTING)
            if tex is not None:
                glEnable(GL_TEXTURE_2D)
                glBindTexture(GL_TEXTURE_2D, tex)
                glColor3f(1, 1, 1)
            else:
                glDisable(GL_TEXTURE_2D)
                glColor3f(*((tintes or {}).get(nombre.split(".")[0], kd)))
            glCallList(lista)
            if nombre == "brillo":
                glEnable(GL_LIGHTING)
        glEnable(GL_TEXTURE_2D)
        glColor3f(1, 1, 1)


def cargar(nombre, texturas, carpeta="modelos"):
    """Carga (una sola vez) assets/<carpeta>/<nombre>.obj  (para el mapa: carpeta='')."""
    clave = (nombre, carpeta)
    if clave not in _cache:
        _cache[clave] = Modelo(os.path.join(CARPETA, carpeta, nombre + ".obj"), texturas)
    return _cache[clave]
