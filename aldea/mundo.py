"""El mundo: terreno, caminos, casas, muralla, bosque y colisiones.

Todo el escenario estático se compila en display lists al iniciar, así que
dibujarlo cuesta casi nada en cada cuadro.

Convención de ejes: X = este, Y = arriba, Z = sur. El norte es -Z.
"""
import json
import math
import os
import random
from OpenGL.GL import (
    glGenLists, glNewList, glEndList, glCallList, glBindTexture, glColor3f,
    glColor4f, glBegin, glEnd, glVertex3f, glNormal3f, glTexCoord2f,
    glPushMatrix, glPopMatrix, glTranslatef, glRotatef, glEnable, glDisable,
    glAlphaFunc, glDepthMask, glBlendFunc, glPolygonOffset,
    GL_COMPILE, GL_TEXTURE_2D, GL_QUADS, GL_QUAD_STRIP, GL_TRIANGLES,
    GL_TRIANGLE_FAN, GL_ALPHA_TEST, GL_GREATER, GL_BLEND, GL_SRC_ALPHA,
    GL_ONE_MINUS_SRC_ALPHA, GL_FALSE, GL_TRUE, GL_LIGHTING,
    GL_POLYGON_OFFSET_FILL,
)
from . import malla
from . import modelo
from .guia import Guia
from .ajustes import A
from .config import LADO


from .relieve import altura, suave  # noqa: E402  (el relieve vive aparte para compartirlo con Blender)


def _hash(i, j):
    v = math.sin(i * 127.1 + j * 311.7) * 43758.5453
    return v - math.floor(v)


class Mundo:
    """El mapa se modela en Blender (blender/mapa.py): assets/mapa.obj + assets/mapa.json."""

    def __init__(self, tex, semilla=7):
        self.tex = tex
        ruta = os.path.join(modelo.CARPETA, "mapa.json")
        with open(ruta, encoding="utf8") as f:
            d = json.load(f)
        self.colisiones = d["colisiones"]
        self.puntos_camino = [tuple(p) for p in d["puntos_camino"]]
        self.casas = d["casas"]
        self.puestos = d["puestos"]
        self.mercaderes = d["mercaderes"]
        self.sitios = d["sitios"]
        self.rutas = d["rutas"]
        self.entradas = [tuple(p) for p in d["entradas"]]
        self.arboles = d["arboles"]
        self.antorchas = [(x, altura(x, z) + 2.15, z) for x, z in d["antorchas"]]
        # vallas de la aldea: van aparte del mapa para poder romperlas (la pista del destrozo)
        self.vallas = [(x, altura(x, z), z, yaw, linea) for x, z, yaw, linea in d.get("vallas", [])]
        self.rotas = set()                  # piezas de valla que no se dibujan (las tapa un destrozo)
        self._l_vallas, self._rotas_lista = None, None
        self.mapa = modelo.cargar("mapa", tex, carpeta="")
        self.noche = 0.0                    # 0 de día, 1 de noche: enciende las ventanas
        self.guia = Guia(self)              # por dónde rodear murallas, vallas y casas (las flechas del suelo)
        self.aplicar_calidad()

    @staticmethod
    def _lista(funcion):
        lista = glGenLists(1)
        glNewList(lista, GL_COMPILE)
        funcion()
        glEndList()
        return lista

    def aplicar_calidad(self):
        """Recompila las sombras y el pasto según la calidad elegida."""
        self.l_sombras = self._lista(self._sombras)
        self.l_pasto = self._lista(self._matas)

    def dibujar(self):
        self.mapa.dibujar(ventanas=self.noche)
        if self._rotas_lista != self.rotas:      # las vallas sanas, en una display list que se rehace si algo cambia
            self._rotas_lista = set(self.rotas)
            valla = modelo.cargar("valla", self.tex)        # (antes de abrir la lista: cargarlo crea las suyas)
            self._l_vallas = self._l_vallas or glGenLists(1)
            glNewList(self._l_vallas, GL_COMPILE)
            for i, (x, y, z, yaw, _) in enumerate(self.vallas):
                if i not in self.rotas:
                    glPushMatrix()
                    glTranslatef(x, y, z)
                    glRotatef(yaw, 0, 1, 0)
                    valla.dibujar()
                    glPopMatrix()
            glEndList()
        glCallList(self._l_vallas)
        glCallList(self.l_sombras)
        glCallList(self.l_pasto)

    def resolver(self, x, z, r):
        """Empuja un círculo (x, z, r) fuera de todos los obstáculos."""
        for _ in range(2):
            for c in self.colisiones:
                if c[0] == 'c':
                    dx, dz = x - c[1], z - c[2]
                    min_d = r + c[3]
                    d2 = dx * dx + dz * dz
                    if d2 < min_d * min_d:
                        d = math.sqrt(d2) or 1e-4
                        x, z = c[1] + dx / d * min_d, c[2] + dz / d * min_d
                else:
                    _, x0, z0, x1, z1 = c
                    cx, cz = min(max(x, x0), x1), min(max(z, z0), z1)
                    dx, dz = x - cx, z - cz
                    d2 = dx * dx + dz * dz
                    if d2 >= r * r:
                        continue
                    if d2 > 1e-8:
                        d = math.sqrt(d2)
                        x, z = cx + dx / d * r, cz + dz / d * r
                    else:
                        salidas = [(x - x0, -1, 0), (x1 - x, 1, 0), (z - z0, 0, -1), (z1 - z, 0, 1)]
                        dist, sx, sz = min(salidas)
                        x += sx * (dist + r)
                        z += sz * (dist + r)
        limite = LADO - 4
        return max(-limite, min(limite, x)), max(-limite, min(limite, z))

    def _sombras(self):
        """Manchas suaves bajo árboles y edificios (se dibujan sin luces)."""
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(-3.0, -3.0)
        for c in self.colisiones:
            if c[0] == 'r' and (c[3] - c[1]) * (c[4] - c[2]) < 120:
                cx, cz = (c[1] + c[3]) / 2, (c[2] + c[4]) / 2
                malla.sombra_suave(cx + 0.8, altura(cx, cz) + 0.06, cz - 0.6,
                                   (c[3] - c[1]) * 0.85, (c[4] - c[2]) * 0.85, alfa=0.4)
        for (x, z, m, esc) in (self.arboles if A.p['sombras_arboles'] else []):
            malla.sombra_suave(x + 0.5, altura(x, z) + 0.06, z + 0.4, 1.9 * esc, 1.7 * esc, alfa=0.36)
        glDisable(GL_POLYGON_OFFSET_FILL)
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)
        glEnable(GL_TEXTURE_2D)
        glColor3f(1, 1, 1)

    def _matas(self):
        glEnable(GL_ALPHA_TEST)
        glAlphaFunc(GL_GREATER, 0.5)
        glBindTexture(GL_TEXTURE_2D, self.tex.hierba)
        rng = random.Random(11)
        glBegin(GL_QUADS)
        colocadas = 0
        intentos = 0
        while colocadas < A.p['pasto'] and intentos < 20000:
            intentos += 1
            x, z = rng.uniform(-70, 70), rng.uniform(-70, 85)
            if x * x + z * z < 11.5 ** 2 or self._cerca_camino(x, z, 1.8):
                continue
            if any(c[0] == 'r' and c[1] - 0.8 < x < c[3] + 0.8 and c[2] - 0.8 < z < c[4] + 0.8
                   for c in self.colisiones):
                continue
            if any(c[0] == 'c' and (c[1] - x) ** 2 + (c[2] - z) ** 2 < (c[3] + 0.4) ** 2
                   for c in self.colisiones):
                continue
            y = altura(x, z)
            tam = rng.uniform(0.55, 0.9)
            v = rng.uniform(0.85, 1.15)
            glColor3f(v, v, v)
            for ang in (0.0, math.pi / 2):
                dx, dz = math.cos(ang) * tam * 0.5, math.sin(ang) * tam * 0.5
                glNormal3f(0, 1, 0)
                glTexCoord2f(0, 0)
                glVertex3f(x - dx, y, z - dz)
                glTexCoord2f(1, 0)
                glVertex3f(x + dx, y, z + dz)
                glTexCoord2f(1, 1)
                glVertex3f(x + dx, y + tam * 0.9, z + dz)
                glTexCoord2f(0, 1)
                glVertex3f(x - dx, y + tam * 0.9, z - dz)
            colocadas += 1
        glEnd()
        glDisable(GL_ALPHA_TEST)
        glColor3f(1, 1, 1)

    def suelo(self, x, z):
        """'tierra' en la plaza y los caminos, 'pasto' en el resto (para el sonido de los pasos)."""
        return "tierra" if x * x + z * z < 11.5 ** 2 or self._cerca_camino(x, z, 1.8) else "pasto"

    def _cerca_camino(self, x, z, radio):
        r2 = radio * radio
        return any((px - x) ** 2 + (pz - z) ** 2 < r2 for (px, pz) in self.puntos_camino[::2])
