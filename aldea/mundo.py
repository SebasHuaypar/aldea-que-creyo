"""El mundo: terreno, caminos, casas, muralla, bosque y colisiones.

Todo el escenario estático se compila en display lists al iniciar, así que
dibujarlo cuesta casi nada en cada cuadro.

Convención de ejes: X = este, Y = arriba, Z = sur. El norte es -Z.
"""
import math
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
from .config import LADO


def suave(a, b, x):
    """Interpolación suave (smoothstep) de 0 a 1 entre a y b."""
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def altura(x, z):
    """Altura del terreno en (x, z). Plano en el centro, colinas hacia los bordes."""
    d = max(abs(x), abs(z))
    ondas = 2.0 * math.sin(x * 0.11 + 1.0) * math.cos(z * 0.09) \
        + 1.1 * math.sin(x * 0.23 + z * 0.17)
    return (suave(28, 48, d) * ondas
            + suave(40, 66, d) * 9.0
            + suave(36, 62, -z) * 4.0)


def _hash(i, j):
    v = math.sin(i * 127.1 + j * 311.7) * 43758.5453
    return v - math.floor(v)


class Mundo:
    def __init__(self, tex, semilla=7):
        self.tex = tex
        self.rng = random.Random(semilla)
        self.colisiones = []       # ('c', x, z, r) o ('r', x0, z0, x1, z1)
        self.antorchas = []        # posición (x, y, z) de cada llama
        self.puntos_camino = []    # puntos transitables dentro de la aldea
        self.casas = []            # datos de cada casa
        # El orden importa: los caminos definen dónde NO van los árboles ni el pasto.
        self._definir_casas()
        self.l_caminos = self._lista(self._caminos)
        self._generar_arboles()
        self.l_terreno = self._lista(self._terreno)
        self.l_sombras = self._lista(self._sombras)
        self.l_escenario = self._lista(self._escenario)
        self.l_pasto = self._lista(self._matas)

    # ------------------------------------------------------------------ utilidades
    @staticmethod
    def _lista(funcion):
        lista = glGenLists(1)
        glNewList(lista, GL_COMPILE)
        funcion()
        glEndList()
        return lista

    def dibujar(self):
        for lista in (self.l_terreno, self.l_caminos, self.l_sombras,
                      self.l_escenario, self.l_pasto):
            glCallList(lista)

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
                    else:  # el centro quedó dentro de la caja: salir por el lado más cercano
                        salidas = [(x - x0, -1, 0), (x1 - x, 1, 0), (z - z0, 0, -1), (z1 - z, 0, 1)]
                        dist, sx, sz = min(salidas)
                        x += sx * (dist + r)
                        z += sz * (dist + r)
        limite = LADO - 4
        return max(-limite, min(limite, x)), max(-limite, min(limite, z))

    # ------------------------------------------------------------------ terreno
    def _terreno(self):
        paso = 1.5
        n = int(2 * LADO / paso)
        glBindTexture(GL_TEXTURE_2D, self.tex.pasto)
        glBegin(GL_QUADS)
        for i in range(n):
            for j in range(n):
                x0 = -LADO + i * paso
                z0 = -LADO + j * paso
                for (x, z, ii, jj) in ((x0, z0, i, j), (x0, z0 + paso, i, j + 1),
                                       (x0 + paso, z0 + paso, i + 1, j + 1),
                                       (x0 + paso, z0, i + 1, j)):
                    nx = altura(x - 1, z) - altura(x + 1, z)
                    nz = altura(x, z - 1) - altura(x, z + 1)
                    largo = math.sqrt(nx * nx + 4 + nz * nz)
                    glNormal3f(nx / largo, 2 / largo, nz / largo)
                    ruido = 0.9 + 0.2 * _hash(ii, jj)
                    bosque = suave(32, 58, max(abs(x), abs(z)))
                    glColor3f(ruido * (1 - 0.18 * bosque),
                              ruido * (1 - 0.04 * bosque),
                              ruido * (1 - 0.22 * bosque))
                    glTexCoord2f(x / 3.0, z / 3.0)
                    glVertex3f(x, altura(x, z), z)
        glEnd()
        glColor3f(1, 1, 1)

    # ------------------------------------------------------------------ casas
    def _definir_casas(self):
        # (x, z, ancho, fondo, alto de pared, tinte del techo, con_porche)
        datos = [
            (15, -11, 9.0, 7.0, 3.3, (1.0, 1.0, 1.0), True),     # tienda del comerciante
            (-16, -10, 6.5, 5.5, 2.9, (0.55, 0.65, 0.95), False),  # casa de la detective
            (-19, 8, 6.0, 5.5, 2.8, (0.95, 0.75, 0.45), False),
            (17, 11, 6.5, 6.0, 2.8, (1.0, 0.85, 0.75), False),
            (1, 19, 7.0, 5.5, 2.9, (0.65, 0.95, 0.65), False),
            (-6, -22, 5.5, 5.0, 2.7, (0.9, 0.6, 0.6), False),
            (25, -2, 5.5, 5.0, 2.7, (0.75, 0.75, 0.95), False),
            (-27, -3, 5.5, 5.0, 2.7, (1.0, 0.9, 0.55), False),
        ]
        for (x, z, w, d, hp, tinte, porche) in datos:
            ang = math.degrees(math.atan2(-x, -z))      # mirar hacia la plaza
            rot = round(ang / 90.0) * 90                  # solo giros de 90 grados
            if rot % 180 == 0:
                hx, hz = w / 2, d / 2
            else:
                hx, hz = d / 2, w / 2
            self.colisiones.append(('r', x - hx - 0.3, z - hz - 0.3, x + hx + 0.3, z + hz + 0.3))
            fx, fz = math.sin(math.radians(rot)), math.cos(math.radians(rot))
            frente = d / 2 + (4.0 if porche else 2.4)
            self.casas.append({
                'x': x, 'z': z, 'w': w, 'd': d, 'hp': hp, 'tinte': tinte,
                'porche': porche, 'rot': rot,
                'puerta': (x + fx * frente, z + fz * frente),
            })

    def _techo(self, hw, hd, hp, rh, vuelo, tinte):
        """Techo a dos aguas. La cumbrera corre a lo largo de Z."""
        ax, az = hw + vuelo, hd + vuelo
        glBindTexture(GL_TEXTURE_2D, self.tex.techo)
        glColor3f(*tinte)
        largo_pend = math.sqrt(ax * ax + rh * rh)
        nl = (-rh / largo_pend, ax / largo_pend, 0)
        nr = (rh / largo_pend, ax / largo_pend, 0)
        glBegin(GL_QUADS)
        malla.cuadro((-ax, hp, az), (-ax, hp, -az), (0, hp + rh, -az), (0, hp + rh, az), nl,
                     (0, 0, 2 * az / 3.0, largo_pend / 3.0))
        malla.cuadro((ax, hp, -az), (ax, hp, az), (0, hp + rh, az), (0, hp + rh, -az), nr,
                     (0, 0, 2 * az / 3.0, largo_pend / 3.0))
        glEnd()
        # alero: franja oscura bajo el techo
        glBindTexture(GL_TEXTURE_2D, self.tex.corteza)
        glColor3f(0.8, 0.8, 0.8)
        malla.caja(-ax, hp - 0.12, -az, ax, hp, az, tile=2.0, base=True)
        # frontones triangulares (frente y fondo)
        glBindTexture(GL_TEXTURE_2D, self.tex.madera)
        glColor3f(1, 1, 1)
        glBegin(GL_TRIANGLES)
        for sz, nz in ((hd, 1), (-hd, -1)):
            glNormal3f(0, 0, nz)
            glTexCoord2f(-hw / 2.5, hp / 2.5)
            glVertex3f(-hw, hp, sz)
            glTexCoord2f(hw / 2.5, hp / 2.5)
            glVertex3f(hw, hp, sz)
            glTexCoord2f(0, (hp + rh * 0.85) / 2.5)
            glVertex3f(0, hp + rh * 0.85, sz)
        glEnd()

    def _casa(self, c):
        x, z, w, d, hp = c['x'], c['z'], c['w'], c['d'], c['hp']
        hw, hd = w / 2, d / 2
        y = altura(x, z)
        tex = self.tex
        glPushMatrix()
        glTranslatef(x, y, z)
        glRotatef(c['rot'], 0, 1, 0)
        # cimiento de piedra
        glBindTexture(GL_TEXTURE_2D, tex.piedra)
        glColor3f(0.85, 0.85, 0.85)
        malla.caja(-hw - 0.2, -1.6, -hd - 0.2, hw + 0.2, 0.4, hd + 0.2, tile=2.0)
        # paredes de troncos
        glBindTexture(GL_TEXTURE_2D, tex.madera)
        glColor3f(1, 1, 1)
        malla.caja(-hw, 0.4, -hd, hw, hp, hd, tile=2.5)
        # postes de las esquinas
        glBindTexture(GL_TEXTURE_2D, tex.corteza)
        for sx in (-1, 1):
            for sz in (-1, 1):
                malla.caja(sx * hw - 0.17, 0.3, sz * hd - 0.17, sx * hw + 0.17, hp + 0.05,
                           sz * hd + 0.17, tile=1.5, base=False)
        self._techo(hw, hd, hp, 1.8 + w * 0.12, 0.7, c['tinte'])
        # chimenea de piedra
        glBindTexture(GL_TEXTURE_2D, tex.piedra)
        glColor3f(0.9, 0.9, 0.9)
        malla.caja(hw * 0.35, hp + 0.2, -hd * 0.45, hw * 0.35 + 0.8, hp + 2.9, -hd * 0.45 + 0.8, tile=1.6)
        # puerta, marco y escalón
        glDisable(GL_TEXTURE_2D)
        glColor3f(0.12, 0.08, 0.06)
        malla.caja(-0.55, 0.4, hd, 0.55, 2.35, hd + 0.06, base=False)
        glColor3f(0.35, 0.22, 0.12)
        malla.caja(-0.7, 0.4, hd, -0.55, 2.5, hd + 0.1, base=False)
        malla.caja(0.55, 0.4, hd, 0.7, 2.5, hd + 0.1, base=False)
        malla.caja(-0.7, 2.35, hd, 0.7, 2.5, hd + 0.1, base=False)
        glColor3f(0.55, 0.55, 0.6)
        malla.caja(-0.9, 0.0, hd, 0.9, 0.38, hd + 0.7, base=False)
        # ventanas con marco
        for vx in (-hw * 0.62, hw * 0.62):
            glColor3f(0.35, 0.22, 0.12)
            malla.caja(vx - 0.62, 1.35, hd, vx + 0.62, 2.35, hd + 0.08, base=False)
            glColor3f(0.62, 0.74, 0.82)
            malla.caja(vx - 0.5, 1.47, hd + 0.05, vx + 0.5, 2.23, hd + 0.11, base=False)
            glColor3f(0.35, 0.22, 0.12)
            malla.caja(vx - 0.04, 1.47, hd + 0.1, vx + 0.04, 2.23, hd + 0.13, base=False)
        for vz in (-hd * 0.3, hd * 0.3):
            for lado in (-1, 1):
                glColor3f(0.62, 0.74, 0.82)
                xa = lado * (hw + 0.02)
                malla.caja(min(xa, xa + lado * 0.08), 1.45, vz - 0.5,
                           max(xa, xa + lado * 0.08), 2.25, vz + 0.5, base=False)
        if c['porche']:
            self._porche(hw, hd, tex)
        glEnable(GL_TEXTURE_2D)
        glColor3f(1, 1, 1)
        glPopMatrix()

    def _porche(self, hw, hd, tex):
        """Terraza con baranda, mostrador, cartel, cajas y barriles (la tienda)."""
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, tex.madera)
        glColor3f(1.0, 0.92, 0.8)
        malla.caja(-hw, 0.0, hd, hw, 0.5, hd + 2.6, tile=2.0)
        glBindTexture(GL_TEXTURE_2D, tex.corteza)
        glColor3f(1, 1, 1)
        for px in [-hw + i * (2 * hw / 6) for i in range(7)]:
            malla.caja(px - 0.08, 0.5, hd + 2.45, px + 0.08, 1.45, hd + 2.61, tile=1.5, base=False)
        malla.caja(-hw, 1.38, hd + 2.43, hw, 1.5, hd + 2.63, tile=1.5)
        # mostrador y mercadería
        glBindTexture(GL_TEXTURE_2D, tex.madera)
        glColor3f(1, 1, 1)
        malla.caja(-hw + 0.5, 0.5, hd + 1.6, -hw + 3.2, 1.35, hd + 2.2, tile=1.5)
        # cajas y barriles
        glColor3f(0.95, 0.85, 0.7)
        malla.caja(hw - 1.7, 0.5, hd + 0.5, hw - 0.7, 1.4, hd + 1.5, tile=1.2)
        malla.caja(hw - 2.4, 0.5, hd + 1.0, hw - 1.7, 1.2, hd + 1.7, tile=1.2)
        glBindTexture(GL_TEXTURE_2D, tex.corteza)
        glColor3f(0.9, 0.8, 0.7)
        malla.cilindro(hw - 0.9, 0.5, hd + 2.0, 0.42, 0.95, 8, tile=1.2)
        # cartel colgante dorado sobre la puerta
        glDisable(GL_TEXTURE_2D)
        glColor3f(0.85, 0.65, 0.2)
        malla.caja(-1.0, 2.7, hd + 0.05, 1.0, 3.2, hd + 0.2, base=False)
        glColor3f(0.3, 0.18, 0.1)
        malla.caja(-1.0, 3.2, hd + 0.05, 1.0, 3.28, hd + 0.2, base=False)

    # ------------------------------------------------------------------ muralla
    def _muralla(self):
        z_muro, grosor, alto = -30.0, 1.4, 3.6
        base_y = max(altura(x, z_muro) for x in range(-36, 37, 2))
        glBindTexture(GL_TEXTURE_2D, self.tex.piedra)
        glColor3f(1, 1, 1)

        def tramo(x0, x1):
            malla.caja(x0, base_y - 3.0, z_muro - grosor / 2, x1, base_y + alto,
                       z_muro + grosor / 2, tile=2.4, base=False)
            xm = x0
            while xm + 1.0 <= x1:
                malla.caja(xm, base_y + alto, z_muro - grosor / 2, xm + 1.0,
                           base_y + alto + 0.75, z_muro + grosor / 2, tile=1.6, base=False)
                xm += 2.0
            self.colisiones.append(('r', x0, z_muro - grosor / 2, x1, z_muro + grosor / 2))

        tramo(-36.0, -4.0)
        tramo(4.0, 36.0)
        # tramos laterales hacia el sur
        for sx in (-36.0, 36.0):
            malla.caja(sx - grosor / 2, base_y - 3.0, z_muro, sx + grosor / 2, base_y + alto,
                       z_muro + 18, tile=2.4, base=False)
            self.colisiones.append(('r', sx - grosor / 2, z_muro, sx + grosor / 2, z_muro + 18))
        # torres de la puerta
        for sx in (-1, 1):
            x0, x1 = (sx * 4.0, sx * 6.4) if sx > 0 else (sx * 6.4, sx * 4.0)
            glBindTexture(GL_TEXTURE_2D, self.tex.piedra)
            malla.caja(x0, base_y - 3.0, z_muro - 1.6, x1, base_y + 6.2, z_muro + 1.6,
                       tile=2.2, base=False)
            for ox in (0.0, 1.6):
                for oz in (-1.6, 0.8):
                    malla.caja(x0 + ox, base_y + 6.2, z_muro + oz, x0 + ox + 0.8,
                               base_y + 7.0, z_muro + oz + 0.8, tile=1.4, base=False)
            self.colisiones.append(('r', x0, z_muro - 1.6, x1, z_muro + 1.6))
            self._antorcha(sx * 3.2, z_muro + 1.2)
        # dintel de madera sobre la puerta
        glBindTexture(GL_TEXTURE_2D, self.tex.corteza)
        malla.caja(-4.1, base_y + 4.4, z_muro - 0.9, 4.1, base_y + 5.3, z_muro + 0.9, tile=1.5)

    # ------------------------------------------------------------------ detalles
    def _antorcha(self, x, z):
        y = altura(x, z)
        glBindTexture(GL_TEXTURE_2D, self.tex.corteza)
        glColor3f(1, 1, 1)
        malla.caja(x - 0.08, y - 0.2, z - 0.08, x + 0.08, y + 1.75, z + 0.08, tile=1.0, base=False)
        glDisable(GL_TEXTURE_2D)
        glColor3f(0.18, 0.13, 0.1)
        malla.caja(x - 0.17, y + 1.7, z - 0.17, x + 0.17, y + 1.9, z + 0.17, base=False)
        glEnable(GL_TEXTURE_2D)
        glColor3f(1, 1, 1)   # no dejar el color oscuro activo para lo que se dibuje después
        self.antorchas.append((x, y + 2.15, z))

    def _valla(self, x0, z0, x1, z1):
        largo = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(largo / 1.4))
        glBindTexture(GL_TEXTURE_2D, self.tex.corteza)
        glColor3f(1, 1, 1)
        for i in range(n + 1):
            t = i / n
            px, pz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            malla.cilindro(px, altura(px, pz) - 0.1, pz, 0.1, 1.25, 6, tile=1.0)
        ang = math.degrees(math.atan2(-(z1 - z0), x1 - x0))
        for alto in (0.5, 0.95):
            glPushMatrix()
            glTranslatef((x0 + x1) / 2, altura((x0 + x1) / 2, (z0 + z1) / 2) + alto,
                         (z0 + z1) / 2)
            glRotatef(ang, 0, 1, 0)
            malla.caja(-largo / 2, -0.04, -0.05, largo / 2, 0.04, 0.05, tile=1.0)
            glPopMatrix()

    def _arbusto(self, x, z):
        y = altura(x, z)
        glBindTexture(GL_TEXTURE_2D, self.tex.hojas)
        v = 0.8 + 0.3 * self.rng.random()
        glColor3f(v, v + 0.1, v)
        r = 0.55 + 0.35 * self.rng.random()
        malla.esfera(x, y + r * 0.45, z, r, achatada=0.8)
        glDisable(GL_TEXTURE_2D)
        glColor3f(0.98, 0.96, 0.9)
        for _ in range(5):
            a = self.rng.uniform(0, 6.28)
            h = self.rng.uniform(0.3, 0.9)
            malla.esfera(x + math.cos(a) * r * 0.85, y + r * 0.45 + h * 0.4,
                         z + math.sin(a) * r * 0.85, 0.09, cortes=4, bandas=3)
        glEnable(GL_TEXTURE_2D)
        glColor3f(1, 1, 1)
        self.colisiones.append(('c', x, z, r * 0.8))

    def _pino(self, x, z, esc, tinte):
        y = altura(x, z)
        glBindTexture(GL_TEXTURE_2D, self.tex.corteza)
        glColor3f(1, 1, 1)
        malla.cilindro(x, y - 0.3, z, 0.24 * esc, 1.9 * esc, 6, tile=1.5, tapa=False)
        glBindTexture(GL_TEXTURE_2D, self.tex.hojas)
        glColor3f(*tinte)
        for r, h, yo in ((1.65, 1.9, 1.1), (1.3, 1.7, 2.3), (0.9, 1.5, 3.4)):
            malla.cono(x, y + yo * esc, z, r * esc, h * esc, 7, tile=2.0)

    def _pozo(self):
        y = altura(0, 0)
        glBindTexture(GL_TEXTURE_2D, self.tex.piedra)
        glColor3f(1, 1, 1)
        malla.cilindro(0, y - 0.2, 0, 1.35, 1.2, 10, tile=1.8, tapa=False)
        glDisable(GL_TEXTURE_2D)
        glColor3f(0.08, 0.2, 0.34)
        glBegin(GL_TRIANGLE_FAN)
        glNormal3f(0, 1, 0)
        glVertex3f(0, y + 0.95, 0)
        for i in range(11):
            a = 6.2832 * i / 10
            glVertex3f(1.15 * math.cos(a), y + 0.95, 1.15 * math.sin(a))
        glEnd()
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self.tex.corteza)
        glColor3f(1, 1, 1)
        for sx in (-1.15, 1.15):
            malla.caja(sx - 0.1, y + 0.9, -0.1, sx + 0.1, y + 3.0, 0.1, tile=1.2, base=False)
        glPushMatrix()
        glTranslatef(0, y, 0)
        glRotatef(90, 0, 1, 0)
        self._techo(1.1, 0.9, 3.0, 1.0, 0.45, (0.95, 0.9, 0.85))
        glPopMatrix()
        self.colisiones.append(('c', 0, 0, 1.6))

    # ------------------------------------------------------------------ caminos
    def _curva(self, p0, p1, p2, n=26):
        return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                 (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
                for t in (i / n for i in range(n + 1))]

    def _cinta(self, puntos, ancho):
        glBindTexture(GL_TEXTURE_2D, self.tex.tierra)
        glColor3f(1, 1, 1)
        glBegin(GL_QUAD_STRIP)
        s = 0.0
        for i, (px, pz) in enumerate(puntos):
            a = puntos[max(i - 1, 0)]
            b = puntos[min(i + 1, len(puntos) - 1)]
            tx, tz = b[0] - a[0], b[1] - a[1]
            largo = math.hypot(tx, tz) or 1.0
            nx, nz = -tz / largo, tx / largo
            if i:
                s += math.hypot(px - puntos[i - 1][0], pz - puntos[i - 1][1])
            for lado, u in ((-1, 0.0), (1, ancho / 3.0)):
                qx, qz = px + nx * ancho / 2 * lado, pz + nz * ancho / 2 * lado
                glNormal3f(0, 1, 0)
                glTexCoord2f(u, s / 3.0)
                glVertex3f(qx, altura(qx, qz) + 0.05, qz)
        glEnd()

    def _caminos(self):
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(-2.0, -2.0)
        # plaza circular de tierra
        glBindTexture(GL_TEXTURE_2D, self.tex.tierra)
        glColor3f(1, 1, 1)
        glBegin(GL_TRIANGLE_FAN)
        glNormal3f(0, 1, 0)
        glTexCoord2f(0, 0)
        glVertex3f(0, altura(0, 0) + 0.05, 0)
        for i in range(31):
            a = 6.2832 * i / 30
            x, z = 7.5 * math.cos(a), 7.5 * math.sin(a)
            glTexCoord2f(x / 3.0, z / 3.0)
            glVertex3f(x, altura(x, z) + 0.05, z)
        glEnd()
        # un camino por casa
        for c in self.casas:
            px, pz = c['puerta']
            medio = (px * 0.5 - pz * 0.18, pz * 0.5 + px * 0.18)
            curva = self._curva((0.0, 0.0), medio, (px, pz))
            self._cinta(curva, 2.6)
            self.puntos_camino += curva[4:]
        # camino a la puerta de la muralla y hacia el bosque
        norte = self._curva((0.0, 0.0), (5.0, -16.0), (0.0, -30.0))
        self._cinta(norte, 3.6)
        self.puntos_camino += norte[4:]
        bosque = self._curva((0.0, -30.0), (-5.0, -44.0), (1.0, -62.0))
        self._cinta(bosque, 3.2)
        self._ruta_bosque = bosque
        glDisable(GL_POLYGON_OFFSET_FILL)

    # ------------------------------------------------------------------ sombras
    def _sombras(self):
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(-3.0, -3.0)
        for c in self.casas:
            glPushMatrix()
            glTranslatef(c['x'], altura(c['x'], c['z']) + 0.06, c['z'])
            glRotatef(c['rot'], 0, 1, 0)
            malla.sombra_suave(1.0, 0, -0.8, c['w'] * 0.85, c['d'] * 0.85, alfa=0.42)
            glPopMatrix()
        for (x, y, z, r) in self._arboles:
            malla.sombra_suave(x + 0.5, y + 0.06, z + 0.4, r * 1.5, r * 1.3, alfa=0.38)
        glDisable(GL_POLYGON_OFFSET_FILL)
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)
        glEnable(GL_TEXTURE_2D)
        glColor3f(1, 1, 1)

    # ------------------------------------------------------------------ pasto
    def _matas(self):
        glEnable(GL_ALPHA_TEST)
        glAlphaFunc(GL_GREATER, 0.5)
        glBindTexture(GL_TEXTURE_2D, self.tex.hierba)
        rng = random.Random(11)
        glBegin(GL_QUADS)
        colocadas = 0
        while colocadas < 650:
            x, z = rng.uniform(-50, 50), rng.uniform(-50, 50)
            if x * x + z * z < 8.5 ** 2 or self._cerca_camino(x, z, 1.6):
                continue
            if any(c[0] == 'r' and c[1] - 0.8 < x < c[3] + 0.8 and c[2] - 0.8 < z < c[4] + 0.8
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

    def _cerca_camino(self, x, z, radio):
        r2 = radio * radio
        for (px, pz) in self.puntos_camino[::2]:
            if (px - x) ** 2 + (pz - z) ** 2 < r2:
                return True
        for (px, pz) in self._ruta_bosque[::2]:
            if (px - x) ** 2 + (pz - z) ** 2 < r2:
                return True
        return False

    # ------------------------------------------------------------------ escenario
    def _escenario(self):
        for c in self.casas:
            self._casa(c)
        self._muralla()
        self._pozo()
        # antorchas en la plaza y junto a la tienda
        for (x, z) in ((6.0, 6.0), (-6.0, 6.0), (6.0, -6.0), (-6.0, -6.0),
                       (9.5, -4.0), (-9.5, -4.0)):
            self._antorcha(x, z)
        tienda = self.casas[0]
        self._antorcha(tienda['puerta'][0] + 2.2, tienda['puerta'][1] + 1.5)
        self._antorcha(tienda['puerta'][0] - 2.2, tienda['puerta'][1] + 1.5)
        # cercas
        self._valla(-24.0, 13.0, -14.0, 13.0)
        self._valla(-24.0, 13.0, -24.0, 5.0)
        self._valla(10.0, 16.5, 24.0, 16.5)
        self._valla(-12.0, 11.5, -5.0, 11.5)
        # arbustos junto a las casas
        for c in self.casas:
            for lado in (-1, 1):
                ax = lado * (c['w'] / 2 + 1.0)
                az = self.rng.uniform(-c['d'] / 2, c['d'] / 2)
                ang = math.radians(c['rot'])
                wx = c['x'] + ax * math.cos(ang) + az * math.sin(ang)
                wz = c['z'] - ax * math.sin(ang) + az * math.cos(ang)
                self._arbusto(wx, wz)
        # bosque
        for (x, z, esc) in self._arboles_pos:
            v = 0.8 + 0.25 * self.rng.random()
            self._pino(x, z, esc, (v * 0.9, v + 0.05, v * 0.9))
        glColor3f(1, 1, 1)
        glEnable(GL_TEXTURE_2D)

    def _generar_arboles(self):
        """Elige dónde van los pinos antes de compilar las listas."""
        rng = random.Random(21)
        pos = []
        intentos = 0
        while len(pos) < 430 and intentos < 20000:
            intentos += 1
            x, z = rng.uniform(-58, 58), rng.uniform(-58, 58)
            d = max(abs(x), abs(z))
            if -33.5 < z < -26.5 and abs(x) < 37:      # sobre la muralla
                continue
            dentro = d < 37 and z > -26.5
            if dentro and rng.random() > 0.05:
                continue
            if self._cerca_camino(x, z, 3.4):
                continue
            if any(c['x'] - c['w'] - 3 < x < c['x'] + c['w'] + 3 and
                   c['z'] - c['d'] - 3 < z < c['z'] + c['d'] + 3 for c in self.casas):
                continue
            if x * x + z * z < 12 ** 2:
                continue
            if any((x - px) ** 2 + (z - pz) ** 2 < 2.6 ** 2 for px, pz, _ in pos):
                continue
            esc = rng.uniform(1.0, 1.7) if (d > 38 or z < -33) else rng.uniform(0.9, 1.3)
            pos.append((x, z, esc))
        self._arboles_pos = pos
        self._arboles = [(x, altura(x, z), z, 1.3 * e) for x, z, e in pos]
        for x, z, e in pos:
            self.colisiones.append(('c', x, z, 0.5 * e))
