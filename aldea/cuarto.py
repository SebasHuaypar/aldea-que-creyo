"""El cuarto del detective: cama, ventana con luna, mesita con vela y el tablero de pistas.

Se arma con cajas de malla.py (todo código, sin modelos externos). Se dibuja en el origen, lejos del mapa:
solo se ve durante la escena de dormir. `dibujar(t, j, tiempo)` pone cámara, luces y personaje acostado.
"""
import math
from OpenGL.GL import (
    glDisable, glEnable, glColor3f, glColor4f, glPushMatrix, glPopMatrix, glTranslatef, glRotatef, glLightfv,
    glLightf, glLightModelfv, glBegin, glEnd, glVertex3f, glLineWidth, glNormal3f,
    GL_FOG, GL_LIGHTING, GL_LIGHT0, GL_LIGHT1, GL_LIGHT2, GL_LIGHT3, GL_LIGHT4, GL_LIGHT5, GL_LIGHT6, GL_LIGHT7,
    GL_TEXTURE_2D, GL_LIGHT_MODEL_AMBIENT, GL_POSITION, GL_DIFFUSE, GL_AMBIENT, GL_SPECULAR,
    GL_CONSTANT_ATTENUATION, GL_LINEAR_ATTENUATION, GL_QUADRATIC_ATTENUATION, GL_LINES, GL_QUADS,
)
from OpenGL.GLU import gluLookAt
from . import malla


def _mezcla(a, b, u):
    return tuple(a[i] + (b[i] - a[i]) * u for i in range(3))


def _caja(x0, y0, z0, x1, y1, z1, col):
    glColor3f(*col)
    malla.caja(x0, y0, z0, x1, y1, z1, tile=100.0)


def camara(u):
    """u = segundos dentro del cuarto. La cámara se acerca despacio a la cama."""
    k = min(1.0, u / 10.0)
    ojo = (2.3 - 0.7 * k, 1.9 - 0.4 * k, 1.9 - 0.6 * k)
    gluLookAt(ojo[0], ojo[1], ojo[2], 0.0 + 0.1 * k, 0.75, -1.6, 0, 1, 0)
    return ojo


def luces(u, tiempo):
    for l in (GL_LIGHT0, GL_LIGHT1, GL_LIGHT2, GL_LIGHT3, GL_LIGHT4, GL_LIGHT5, GL_LIGHT6, GL_LIGHT7):
        glDisable(l)
    alba = max(0.0, min(1.0, (u - 8.3) / 1.5))               # al final entra la luz de la mañana por la ventana
    glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (*_mezcla((0.30, 0.31, 0.42), (0.55, 0.5, 0.42), alba), 1.0))
    # vela de la mesita
    parpadeo = 0.88 + 0.12 * math.sin(tiempo * 11) * math.sin(tiempo * 4.1)
    k = 2.8 * parpadeo * (1 - 0.6 * alba)
    for n, (pos, col, kk) in enumerate((((1.25, 0.9, -2.4, 1.0), (1.0, 0.62, 0.28), k),
                                         ((2.7, 1.8, -1.3, 1.0), _mezcla((0.35, 0.42, 0.75), (1.0, 0.85, 0.55), alba),
                                          0.9 + 1.0 * alba))):
        l = GL_LIGHT0 + n
        glEnable(l)
        glLightfv(l, GL_POSITION, pos)
        glLightfv(l, GL_DIFFUSE, (col[0] * kk, col[1] * kk, col[2] * kk, 1.0))
        glLightfv(l, GL_AMBIENT, (0.0, 0.0, 0.0, 1.0))
        glLightfv(l, GL_SPECULAR, (0.0, 0.0, 0.0, 1.0))
        glLightf(l, GL_CONSTANT_ATTENUATION, 1.0)
        glLightf(l, GL_LINEAR_ATTENUATION, 0.18)
        glLightf(l, GL_QUADRATIC_ATTENUATION, 0.12)


def _sala():
    # suelo y paredes (fondo y laterales; la pared de la cámara no se dibuja)
    _caja(-3.2, -0.2, -3.2, 3.2, 0.0, 3.4, (0.42, 0.28, 0.17))
    _caja(-3.2, 0.0, -3.4, 3.2, 3.0, -3.2, (0.62, 0.52, 0.40))             # fondo
    _caja(-3.4, 0.0, -3.4, -3.2, 3.0, 3.4, (0.58, 0.48, 0.38))             # izquierda
    _caja(3.2, 0.0, -3.4, 3.4, 3.0, 3.4, (0.58, 0.48, 0.38))               # derecha
    _caja(-3.2, 2.99, -3.2, 3.2, 3.1, 3.4, (0.36, 0.25, 0.17))             # techo
    for z in (-1.0, 1.2):                                                    # vigas
        _caja(-3.2, 2.85, z, 3.2, 2.99, z + 0.2, (0.3, 0.2, 0.12))
    # alfombra
    _caja(-1.6, 0.0, -0.6, 1.6, 0.02, 2.4, (0.55, 0.2, 0.18))
    _caja(-1.4, 0.021, -0.4, 1.4, 0.03, 2.2, (0.72, 0.5, 0.28))


def _cama():
    _caja(-0.82, 0.0, -2.95, 0.82, 0.38, -0.45, (0.38, 0.22, 0.12))         # marco
    _caja(-0.82, 0.0, -3.0, 0.82, 1.25, -2.9, (0.32, 0.18, 0.10))           # cabecera
    _caja(-0.82, 0.0, -0.5, 0.82, 0.62, -0.42, (0.32, 0.18, 0.10))          # pie
    _caja(-0.72, 0.38, -2.88, 0.72, 0.62, -0.52, (0.86, 0.86, 0.9))         # colchón
    _caja(-0.5, 0.62, -2.8, 0.5, 0.78, -2.15, (0.95, 0.95, 1.0))            # almohada
    _caja(-0.76, 0.62, -1.75, 0.76, 0.78, -0.48, (0.62, 0.16, 0.20))        # cobija
    _caja(-0.76, 0.78, -1.75, 0.76, 0.80, -1.6, (0.9, 0.85, 0.6))           # borde


def _muebles(tiempo):
    # mesita con vela
    _caja(0.95, 0.0, -2.9, 1.65, 0.62, -2.2, (0.4, 0.26, 0.14))
    glDisable(GL_LIGHTING)
    glDisable(GL_TEXTURE_2D)
    glColor3f(0.95, 0.92, 0.8)
    malla.cilindro(1.3, 0.62, -2.55, 0.05, 0.2, 8, tile=100.0)
    glColor3f(1.0, 0.8, 0.3)
    malla.cilindro(1.3, 0.82, -2.55, 0.025, 0.07 + 0.01 * math.sin(tiempo * 14), 6, tile=100.0)
    glEnable(GL_LIGHTING)
    # estantería
    _caja(-3.15, 0.0, 0.2, -2.7, 2.0, 2.2, (0.36, 0.22, 0.12))
    for y, cols in ((0.5, (0.7, 0.2, 0.2)), (1.1, (0.2, 0.4, 0.6)), (1.7, (0.3, 0.6, 0.3))):
        _caja(-3.0, y, 0.3, -2.72, y + 0.28, 2.1, cols)
    # tablero de pistas (corcho) en la pared de fondo, a la izquierda
    _caja(-2.9, 0.95, -3.2, -1.2, 2.35, -3.14, (0.45, 0.3, 0.16))
    _caja(-2.82, 1.03, -3.14, -1.28, 2.27, -3.12, (0.66, 0.5, 0.3))
    papeles = ((-2.6, 1.9, (0.95, 0.95, 0.85)), (-2.0, 1.5, (0.9, 0.9, 0.8)), (-1.55, 1.95, (0.95, 0.9, 0.7)),
               (-2.4, 1.25, (0.85, 0.9, 0.95)))
    for x, y, c in papeles:
        _caja(x - 0.2, y - 0.15, -3.12, x + 0.2, y + 0.15, -3.1, c)
    glDisable(GL_LIGHTING)
    glColor3f(0.85, 0.12, 0.12)
    glLineWidth(2.0)
    glBegin(GL_LINES)
    pts = [(x, y, -3.08) for x, y, _ in papeles]
    for a, b in ((0, 1), (1, 2), (0, 3), (3, 1), (2, 3)):
        glVertex3f(*pts[a])
        glVertex3f(*pts[b])
    glEnd()
    glEnable(GL_LIGHTING)
    # escritorio con papeles
    _caja(-2.9, 0.0, 2.4, -1.4, 0.72, 3.1, (0.4, 0.26, 0.14))
    _caja(-2.6, 0.72, 2.5, -2.1, 0.74, 2.95, (0.95, 0.95, 0.88))


def _ventana(u):
    alba = max(0.0, min(1.0, (u - 8.3) / 1.5))
    col = _mezcla((0.45, 0.55, 0.95), (1.0, 0.88, 0.55), alba)
    _caja(3.1, 1.15, -2.05, 3.2, 2.55, -0.55, (0.25, 0.16, 0.10))           # marco
    glDisable(GL_LIGHTING)
    glDisable(GL_TEXTURE_2D)
    glColor3f(*col)
    glBegin(GL_QUADS)
    glVertex3f(3.09, 1.25, -1.95)
    glVertex3f(3.09, 1.25, -0.65)
    glVertex3f(3.09, 2.45, -0.65)
    glVertex3f(3.09, 2.45, -1.95)
    glEnd()
    glColor3f(0.2, 0.13, 0.08)                                              # travesaños
    malla.caja(3.08, 1.8, -2.0, 3.12, 1.86, -0.6, tile=100.0)
    malla.caja(3.08, 1.25, -1.33, 3.12, 2.45, -1.27, tile=100.0)
    glEnable(GL_LIGHTING)


def dibujar(u, j, tiempo):
    """Dibuja todo el cuarto. u = segundos desde que se entró."""
    glDisable(GL_FOG)
    glEnable(GL_LIGHTING)
    glDisable(GL_TEXTURE_2D)
    ojo = camara(u)
    luces(u, tiempo)
    _sala()
    _cama()
    _muebles(tiempo)
    _ventana(u)
    # el detective, acostado boca arriba
    glEnable(GL_TEXTURE_2D)
    guardado = (j.x, j.y, j.z, j.yaw, j.hs, j.anim, j.escala)
    j.x = j.y = j.z = 0.0
    j.yaw, j.hs, j.anim = 0.0, 0.0, 0.0
    j.escala = 0.78
    acc, j.accesorios = j.accesorios, []                     # sin sombrero ni lupa en la cama
    glPushMatrix()
    glTranslatef(0.0, 0.86, -0.7)
    glRotatef(-90, 1, 0, 0)
    glRotatef(math.sin(tiempo * 0.9) * 2.0, 0, 1, 0)        # respira: un leve vaivén
    j.dibujar()
    glPopMatrix()
    j.accesorios = acc
    j.x, j.y, j.z, j.yaw, j.hs, j.anim, j.escala = guardado
    glColor3f(1, 1, 1)
