"""Primitivas 3D en modo inmediato: cajas, cilindros, conos, esferas y sombras.

Todo se dibuja con glBegin/glEnd. Para el escenario estático se compila una sola
vez dentro de una display list; para los personajes se llama cada cuadro (son pocas).
"""
import math
from OpenGL.GL import (
    glBegin, glEnd, glNormal3f, glTexCoord2f, glVertex3f, glColor4f,
    glPushMatrix, glPopMatrix, glTranslatef, glScalef,
    GL_QUADS, GL_TRIANGLES, GL_TRIANGLE_FAN,
)
from OpenGL.GLU import (
    gluNewQuadric, gluQuadricNormals, gluQuadricTexture, gluSphere, GLU_SMOOTH,
)

_quadric = None


def _normalizar(v):
    largo = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) or 1.0
    return (v[0] / largo, v[1] / largo, v[2] / largo)


def cuadro(p0, p1, p2, p3, n, uv=(0, 0, 1, 1)):
    """Un cuadrilátero. Debe llamarse entre glBegin(GL_QUADS) y glEnd()."""
    u0, v0, u1, v1 = uv
    glNormal3f(*n)
    glTexCoord2f(u0, v0)
    glVertex3f(*p0)
    glTexCoord2f(u1, v0)
    glVertex3f(*p1)
    glTexCoord2f(u1, v1)
    glVertex3f(*p2)
    glTexCoord2f(u0, v1)
    glVertex3f(*p3)


def caja(x0, y0, z0, x1, y1, z1, tile=2.0, base=True):
    """Caja alineada a los ejes. `tile` = metros que cubre una repetición de textura."""
    t = tile
    glBegin(GL_QUADS)
    cuadro((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (0, 0, 1),
           (x0 / t, y0 / t, x1 / t, y1 / t))
    cuadro((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (0, 0, -1),
           (x0 / t, y0 / t, x1 / t, y1 / t))
    cuadro((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (1, 0, 0),
           (z0 / t, y0 / t, z1 / t, y1 / t))
    cuadro((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (-1, 0, 0),
           (z0 / t, y0 / t, z1 / t, y1 / t))
    cuadro((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), (0, 1, 0),
           (x0 / t, z0 / t, x1 / t, z1 / t))
    if base:
        cuadro((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (0, -1, 0),
               (x0 / t, z0 / t, x1 / t, z1 / t))
    glEnd()


def cilindro(cx, y0, cz, r, h, lados=8, tile=2.0, tapa=True):
    """Prisma de `lados` caras (poco detalle a propósito: estilo low-poly)."""
    glBegin(GL_QUADS)
    circ = 2 * math.pi * r / tile
    for i in range(lados):
        a0 = 2 * math.pi * i / lados
        a1 = 2 * math.pi * (i + 1) / lados
        am = (a0 + a1) / 2
        x0, z0 = cx + r * math.cos(a0), cz + r * math.sin(a0)
        x1, z1 = cx + r * math.cos(a1), cz + r * math.sin(a1)
        cuadro((x0, y0, z0), (x1, y0, z1), (x1, y0 + h, z1), (x0, y0 + h, z0),
               (math.cos(am), 0, math.sin(am)),
               (i / lados * circ, y0 / tile, (i + 1) / lados * circ, (y0 + h) / tile))
    glEnd()
    if tapa:
        glBegin(GL_TRIANGLE_FAN)
        glNormal3f(0, 1, 0)
        glTexCoord2f(0.5, 0.5)
        glVertex3f(cx, y0 + h, cz)
        for i in range(lados + 1):
            a = 2 * math.pi * i / lados
            glTexCoord2f(0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a))
            glVertex3f(cx + r * math.cos(a), y0 + h, cz + r * math.sin(a))
        glEnd()


def cono(cx, y0, cz, r, h, lados=7, tile=2.0):
    """Cono de pocas caras, con sombreado plano por cara."""
    glBegin(GL_TRIANGLES)
    for i in range(lados):
        a0 = 2 * math.pi * i / lados
        a1 = 2 * math.pi * (i + 1) / lados
        am = (a0 + a1) / 2
        n = _normalizar((math.cos(am) * h, r, math.sin(am) * h))
        glNormal3f(*n)
        glTexCoord2f(0, 0)
        glVertex3f(cx + r * math.cos(a0), y0, cz + r * math.sin(a0))
        glTexCoord2f(r * 2 / tile, 0)
        glVertex3f(cx + r * math.cos(a1), y0, cz + r * math.sin(a1))
        glTexCoord2f(r / tile, h / tile)
        glVertex3f(cx, y0 + h, cz)
    glEnd()


def esfera(x, y, z, r, achatada=1.0, cortes=8, bandas=6):
    """Esfera de baja resolución (arbustos, llamas)."""
    global _quadric
    if _quadric is None:
        _quadric = gluNewQuadric()
        gluQuadricNormals(_quadric, GLU_SMOOTH)
        gluQuadricTexture(_quadric, True)
    glPushMatrix()
    glTranslatef(x, y, z)
    glScalef(1.0, achatada, 1.0)
    gluSphere(_quadric, r, cortes, bandas)
    glPopMatrix()


def sombra_suave(x, y, z, rx, rz, alfa=0.38, lados=14):
    """Mancha oscura que se difumina hacia el borde. Debe dibujarse sin textura ni luces."""
    glBegin(GL_TRIANGLE_FAN)
    glNormal3f(0, 1, 0)
    glColor4f(0, 0, 0, alfa)
    glVertex3f(x, y, z)
    glColor4f(0, 0, 0, 0)
    for i in range(lados + 1):
        a = 2 * math.pi * i / lados
        glVertex3f(x + rx * math.cos(a), y, z + rz * math.sin(a))
    glEnd()
