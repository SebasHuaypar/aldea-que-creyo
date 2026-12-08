"""Ciclo día/noche: cielo, niebla, luz principal, luz ambiente y antorchas.

`hora` va de 0 (día) a 0.5 (atardecer) y 1 (noche profunda).
Se interpola entre tres "fotogramas clave" de color.
"""
import math
from .ajustes import A
from OpenGL.GL import (
    glClearColor, glFogfv, glLightfv, glLightf, glLightModelfv, glEnable, glDisable,
    glMatrixMode, glPushMatrix, glPopMatrix, glLoadIdentity, glOrtho, glBegin, glEnd,
    glColor3f, glVertex2f, glFogi, glFogf,
    GL_FOG_COLOR, GL_FOG, GL_FOG_MODE, GL_LINEAR, GL_FOG_START, GL_FOG_END,
    GL_LIGHT0, GL_POSITION, GL_DIFFUSE, GL_AMBIENT, GL_SPECULAR,
    GL_CONSTANT_ATTENUATION, GL_LINEAR_ATTENUATION, GL_QUADRATIC_ATTENUATION,
    GL_LIGHT_MODEL_AMBIENT, GL_PROJECTION, GL_MODELVIEW, GL_DEPTH_TEST,
    GL_LIGHTING, GL_TEXTURE_2D, GL_QUADS,
)

# fotogramas clave: (día, atardecer, noche)
SOL_COLOR = ((1.00, 0.96, 0.86), (1.00, 0.52, 0.28), (0.34, 0.40, 0.70))
SOL_DIR = ((-0.45, 0.85, 0.45), (-0.80, 0.30, 0.40), (0.35, 0.85, -0.45))
AMBIENTE = ((0.46, 0.50, 0.56), (0.30, 0.25, 0.36), (0.15, 0.17, 0.31))
CIELO_ARRIBA = ((0.30, 0.58, 0.92), (0.22, 0.17, 0.42), (0.015, 0.025, 0.09))
CIELO_ABAJO = ((0.78, 0.90, 0.98), (0.98, 0.55, 0.28), (0.07, 0.09, 0.22))
ANTORCHA_INTENSIDAD = (0.0, 0.7, 1.0)
COLOR_FUEGO = (1.0, 0.60, 0.24)
MAX_ANTORCHAS = 7   # OpenGL clásico: 8 luces; la 0 es el sol/luna (el ajuste de calidad usa menos)


def _mezcla(claves, hora):
    if hora <= 0.5:
        t, a, b = hora / 0.5, claves[0], claves[1]
    else:
        t, a, b = (hora - 0.5) / 0.5, claves[1], claves[2]
    if isinstance(a, (int, float)):
        return a + (b - a) * t
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(len(a)))


class Ambiente:
    def __init__(self, hora=0.0):
        self.hora = hora
        self.objetivo = hora

    def actualizar(self, dt, velocidad=0.6):
        delta = self.objetivo - self.hora
        paso = velocidad * dt
        if abs(delta) <= paso:
            self.hora = self.objetivo
        else:
            self.hora += paso if delta > 0 else -paso

    def siguiente_hora(self):
        """Salta al siguiente momento del día: día -> atardecer -> noche -> día."""
        pasos = (0.0, 0.5, 1.0)
        actual = min(pasos, key=lambda p: abs(p - self.objetivo))
        self.objetivo = pasos[(pasos.index(actual) + 1) % 3]

    # ------------------------------------------------------------------ dibujo
    def color_niebla(self):
        return _mezcla(CIELO_ABAJO, self.hora)

    def fondo(self):
        """Degradado de cielo a pantalla completa (sin profundidad ni luces)."""
        arriba = _mezcla(CIELO_ARRIBA, self.hora)
        abajo = _mezcla(CIELO_ABAJO, self.hora)
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, 1, 0, 1, -1, 1)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_LIGHTING)
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_FOG)
        glBegin(GL_QUADS)
        glColor3f(*abajo)
        glVertex2f(0, 0)
        glVertex2f(1, 0)
        glColor3f(*arriba)
        glVertex2f(1, 1)
        glVertex2f(0, 1)
        glEnd()
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_FOG)
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)

    def aplicar(self, antorchas, foco, tiempo):
        """Configura niebla y luces. Llamar DESPUÉS de colocar la cámara."""
        h = self.hora
        niebla = self.color_niebla()
        glEnable(GL_FOG)
        glFogi(GL_FOG_MODE, GL_LINEAR)
        glFogfv(GL_FOG_COLOR, (*niebla, 1.0))
        glFogf(GL_FOG_START, A.p['niebla'][0])
        glFogf(GL_FOG_END, A.p['niebla'][1])

        amb = _mezcla(AMBIENTE, h)
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (*amb, 1.0))

        # luz principal: sol de día, luna de noche
        dx, dy, dz = _mezcla(SOL_DIR, h)
        largo = math.sqrt(dx * dx + dy * dy + dz * dz)
        glEnable(GL_LIGHT0)
        glLightfv(GL_LIGHT0, GL_POSITION, (dx / largo, dy / largo, dz / largo, 0.0))
        glLightfv(GL_LIGHT0, GL_DIFFUSE, (*_mezcla(SOL_COLOR, h), 1.0))
        glLightfv(GL_LIGHT0, GL_AMBIENT, (0.0, 0.0, 0.0, 1.0))
        glLightfv(GL_LIGHT0, GL_SPECULAR, (0.0, 0.0, 0.0, 1.0))

        # antorchas más cercanas al foco, con parpadeo
        intensidad = _mezcla(ANTORCHA_INTENSIDAD, h)
        cercanas = sorted(antorchas, key=lambda a: (a[0] - foco[0]) ** 2 + (a[2] - foco[2]) ** 2)
        for i in range(MAX_ANTORCHAS):
            luz = GL_LIGHT0 + 1 + i
            if i < min(A.p['luces'], len(cercanas)) and intensidad > 0.01:
                x, y, z = cercanas[i]
                parpadeo = 0.86 + 0.14 * math.sin(tiempo * 9.0 + i * 2.1) \
                    * math.sin(tiempo * 5.3 + i)
                k = 2.3 * intensidad * parpadeo
                glEnable(luz)
                glLightfv(luz, GL_POSITION, (x, y, z, 1.0))
                glLightfv(luz, GL_DIFFUSE, (COLOR_FUEGO[0] * k, COLOR_FUEGO[1] * k,
                                            COLOR_FUEGO[2] * k, 1.0))
                glLightfv(luz, GL_AMBIENT, (0.0, 0.0, 0.0, 1.0))
                glLightfv(luz, GL_SPECULAR, (0.0, 0.0, 0.0, 1.0))
                glLightf(luz, GL_CONSTANT_ATTENUATION, 1.0)
                glLightf(luz, GL_LINEAR_ATTENUATION, 0.10)
                glLightf(luz, GL_QUADRATIC_ATTENUATION, 0.055)
            else:
                glDisable(luz)

    def factor_noche(self):
        return _mezcla(ANTORCHA_INTENSIDAD, self.hora)
