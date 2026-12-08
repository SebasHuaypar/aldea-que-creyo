"""Personajes 3D hechos con las partes modeladas en Blender (torso, cabeza, brazos, piernas
y accesorios). Las partes se mueven desde el código para caminar; no hace falta esqueleto.
"""
import math
from OpenGL.GL import (
    glPushMatrix, glPopMatrix, glTranslatef, glRotatef, glScalef, glColor3f,
    glDisable, glEnable, glBlendFunc, glDepthMask,
    GL_TEXTURE_2D, GL_LIGHTING, GL_BLEND, GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA,
    GL_FALSE, GL_TRUE, GL_POLYGON_OFFSET_FILL, glPolygonOffset,
)
from . import malla, modelo
from .mundo import altura

PARTES = ("personaje_torso", "personaje_cabeza", "personaje_brazo", "personaje_pierna")
# Accesorios que se sujetan a la mano (posición en el mundo del personaje: x, y, z)
EN_MANO = {"acc_lupa": (0.38, 0.76, 0.05), "acc_baston": (-0.38, 0.76, 0.05)}


class Personaje:
    RADIO = 0.45
    texturas = None      # lo asigna el juego antes de crear personajes

    def __init__(self, x, z, ropa=(0.8, 0.5, 0.2), pantalon=(0.22, 0.26, 0.42), piel=(0.96, 0.78, 0.62),
                 pelo=(0.25, 0.15, 0.08), tela=(0.6, 0.25, 0.25), accesorios=(), escala=1.0,
                 velocidad=4.6):
        self.x, self.z = x, z
        self.y = altura(x, z)
        self.yaw = 0.0
        self.tintes = {"ropa": ropa, "pantalon": pantalon, "piel": piel, "pelo": pelo, "tela": tela}
        self.accesorios = list(accesorios)
        self.escala = escala
        self.velocidad = velocidad
        self.fase = 0.0       # fase del paso
        self.anim = 0.0       # 0 = quieto, 1 = caminando
        self.tiempo = 0.0
        self.modelos = {n: modelo.cargar(n, Personaje.texturas) for n in PARTES + tuple(self.accesorios)}

    # ------------------------------------------------------------------ lógica
    def mover(self, dx, dz, dt, mundo, factor=1.0, yaw=None):
        """Mueve en la dirección (dx, dz) (ya normalizada) y gira hacia ella."""
        self.tiempo += dt
        camina = abs(dx) + abs(dz) > 1e-4
        if yaw is not None:                  # 1ª / 2ª persona: el cuerpo mira hacia donde apuntas
            self.yaw = yaw
        if camina:
            if yaw is None:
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
        r = 0.55 * self.escala
        malla.sombra_suave(self.x, altura(self.x, self.z) + 0.07, self.z, r, r, alfa=0.5)
        glDisable(GL_POLYGON_OFFSET_FILL)
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)

    def dibujar(self, primera_persona=False):
        t = self.tintes
        glPushMatrix()
        glTranslatef(self.x, self.y, self.z)
        glRotatef(self.yaw, 0, 1, 0)
        glScalef(self.escala, self.escala, self.escala)
        paso = math.sin(self.fase) * 38.0 * self.anim
        glTranslatef(0, 0.012 * math.sin(self.tiempo * 2.4), 0)
        self.modelos["personaje_torso"].dibujar(t)
        if not primera_persona:
            self.modelos["personaje_cabeza"].dibujar(t)
        for lado, ang in ((-1, paso), (1, -paso)):        # piernas
            glPushMatrix()
            glTranslatef(lado * 0.15, 0.78, 0)
            glRotatef(ang, 1, 0, 0)
            self.modelos["personaje_pierna"].dibujar(t)
            glPopMatrix()
        for lado, ang in ((-1, -paso), (1, paso)):        # brazos
            if primera_persona:
                break
            glPushMatrix()
            glTranslatef(lado * 0.38, 1.28, 0)
            glRotatef(ang, 1, 0, 0)
            self.modelos["personaje_brazo"].dibujar(t)
            glPopMatrix()
        for a in ([] if primera_persona else self.accesorios):
            if a in EN_MANO:
                glPushMatrix()
                glTranslatef(*EN_MANO[a])
                self.modelos[a].dibujar(t)
                glPopMatrix()
            else:
                self.modelos[a].dibujar(t)
        glPopMatrix()
        glEnable(GL_TEXTURE_2D)
        glColor3f(1, 1, 1)

    def dibujar_brazos_vista(self):
        """Brazos en primera persona: se dibujan pegados a la cámara (con el origen en el ojo)."""
        t = self.tintes
        paso = math.sin(self.fase) * 14.0 * self.anim
        sube = abs(math.sin(self.fase)) * 0.03 * self.anim
        for lado, ang in ((-1, paso), (1, -paso)):
            glPushMatrix()
            glTranslatef(lado * 0.27, -0.30 + sube, -0.55)
            glRotatef(66 + ang, 1, 0, 0)
            glRotatef(lado * -6, 0, 0, 1)
            glScalef(0.8, 0.8, 0.8)
            self.modelos["personaje_brazo"].dibujar(t)
            glPopMatrix()
        # herramienta en la mano derecha (lupa del detective, etc.)
        if "acc_lupa" in self.accesorios:
            glPushMatrix()
            glTranslatef(0.3, -0.27, -0.88)
            glRotatef(-20, 1, 0, 0)
            self.modelos["acc_lupa"].dibujar(t)
            glPopMatrix()
        glEnable(GL_TEXTURE_2D)
        glColor3f(1, 1, 1)
