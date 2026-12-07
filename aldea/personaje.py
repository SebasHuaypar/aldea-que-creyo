"""Personajes 3D low-poly hechos de partes (cabeza, torso, brazos, piernas).

Cada parte es una caja que el código mueve: no hace falta esqueleto ni animaciones
de Blender. Más adelante se pueden reemplazar las cajas por modelos .obj con la
misma estructura de partes.
"""
import math
from OpenGL.GL import (
    glPushMatrix, glPopMatrix, glTranslatef, glRotatef, glColor3f, glColor4f,
    glDisable, glEnable, glBlendFunc, glDepthMask,
    GL_TEXTURE_2D, GL_LIGHTING, GL_BLEND, GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA,
    GL_FALSE, GL_TRUE, GL_POLYGON_OFFSET_FILL, glPolygonOffset,
)
from . import malla
from .mundo import altura


class Personaje:
    RADIO = 0.45

    def __init__(self, x, z, ropa, pantalon=(0.22, 0.26, 0.42), piel=(0.96, 0.78, 0.62),
                 pelo=(0.25, 0.15, 0.08), sombrero=None, velocidad=4.6):
        self.x, self.z = x, z
        self.y = altura(x, z)
        self.yaw = 0.0
        self.ropa, self.pantalon, self.piel, self.pelo = ropa, pantalon, piel, pelo
        self.sombrero = sombrero
        self.velocidad = velocidad
        self.fase = 0.0       # fase del paso
        self.anim = 0.0       # 0 = quieto, 1 = caminando
        self.tiempo = 0.0

    # ------------------------------------------------------------------ lógica
    def mover(self, dx, dz, dt, mundo, factor=1.0):
        """Mueve en la dirección (dx, dz) (ya normalizada) y gira hacia ella."""
        self.tiempo += dt
        camina = abs(dx) + abs(dz) > 1e-4
        if camina:
            objetivo = math.degrees(math.atan2(dx, dz))
            diff = (objetivo - self.yaw + 180) % 360 - 180
            self.yaw += diff * min(1.0, dt * 12.0)
            v = self.velocidad * factor
            nx, nz = self.x + dx * v * dt, self.z + dz * v * dt
            self.x, self.z = mundo.resolver(nx, nz, self.RADIO)
            self.fase += dt * v * 2.1
        self.anim += ((1.0 if camina else 0.0) - self.anim) * min(1.0, dt * 10.0)
        self.y += (altura(self.x, self.z) - self.y) * min(1.0, dt * 14.0)

    # ------------------------------------------------------------------ dibujo
    def sombra(self):
        """Mancha suave bajo los pies (se dibuja sin luces)."""
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(-4.0, -4.0)
        malla.sombra_suave(self.x, altura(self.x, self.z) + 0.07, self.z, 0.55, 0.55, alfa=0.5)
        glDisable(GL_POLYGON_OFFSET_FILL)
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)

    def dibujar(self):
        glDisable(GL_TEXTURE_2D)
        glPushMatrix()
        glTranslatef(self.x, self.y, self.z)
        glRotatef(self.yaw, 0, 1, 0)
        paso = math.sin(self.fase) * 38.0 * self.anim
        respira = 0.012 * math.sin(self.tiempo * 2.4)
        glTranslatef(0, respira, 0)
        self._piernas(paso)
        self._torso()
        self._brazos(paso)
        self._cabeza()
        glPopMatrix()
        glEnable(GL_TEXTURE_2D)
        glColor3f(1, 1, 1)

    def _piernas(self, paso):
        for lado, ang in ((-1, paso), (1, -paso)):
            glPushMatrix()
            glTranslatef(lado * 0.15, 0.78, 0)
            glRotatef(ang, 1, 0, 0)
            glColor3f(*self.pantalon)
            malla.caja(-0.11, -0.78, -0.12, 0.11, 0.0, 0.12, base=False)
            glColor3f(0.16, 0.11, 0.09)
            malla.caja(-0.12, -0.78, -0.12, 0.12, -0.64, 0.2, base=True)
            glPopMatrix()

    def _torso(self):
        glColor3f(*self.ropa)
        malla.caja(-0.29, 0.78, -0.17, 0.29, 1.32, 0.17, base=False)
        glColor3f(0.2, 0.14, 0.1)
        malla.caja(-0.295, 0.78, -0.175, 0.295, 0.9, 0.175, base=False)

    def _brazos(self, paso):
        for lado, ang in ((-1, -paso), (1, paso)):
            glPushMatrix()
            glTranslatef(lado * 0.38, 1.28, 0)
            glRotatef(ang, 1, 0, 0)
            glColor3f(*self.ropa)
            malla.caja(-0.085, -0.46, -0.085, 0.085, 0.04, 0.085, base=False)
            glColor3f(*self.piel)
            malla.caja(-0.08, -0.58, -0.08, 0.08, -0.46, 0.08)
            glPopMatrix()

    def _cabeza(self):
        glColor3f(*self.piel)
        malla.caja(-0.25, 1.32, -0.24, 0.25, 1.82, 0.24, base=True)
        glColor3f(0.1, 0.1, 0.13)   # ojos
        malla.caja(-0.15, 1.56, 0.24, -0.07, 1.66, 0.26, base=False)
        malla.caja(0.07, 1.56, 0.24, 0.15, 1.66, 0.26, base=False)
        glColor3f(0.7, 0.35, 0.3)   # boca
        malla.caja(-0.06, 1.45, 0.24, 0.06, 1.48, 0.255, base=False)
        glColor3f(*self.pelo)       # pelo: tapa y nuca
        malla.caja(-0.265, 1.7, -0.255, 0.265, 1.87, 0.255, base=False)
        malla.caja(-0.265, 1.38, -0.255, 0.265, 1.87, -0.15, base=False)
        malla.caja(-0.265, 1.62, 0.18, 0.265, 1.78, 0.255, base=False)
        if self.sombrero == 'copa':
            glColor3f(0.16, 0.12, 0.2)
            malla.cilindro(0, 1.84, 0, 0.44, 0.05, 10)
            malla.cilindro(0, 1.88, 0, 0.26, 0.3, 10)
            glColor3f(0.85, 0.62, 0.15)
            malla.cilindro(0, 1.88, 0, 0.268, 0.06, 10, tapa=False)
        elif self.sombrero == 'gorra':
            glColor3f(0.35, 0.25, 0.15)
            malla.caja(-0.29, 1.78, -0.29, 0.29, 1.93, 0.29, base=False)
            malla.caja(-0.23, 1.78, 0.29, 0.23, 1.82, 0.5, base=False)
