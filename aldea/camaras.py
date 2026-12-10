"""Las dos cámaras del juego (F1 y F3; C alterna entre ellas).

1 = primera persona (ves tus brazos; mirando abajo ves tu cuerpo y pies; arriba, el cielo)
3 = tercera persona (dron que te sigue desde arriba, como en los juegos clásicos)
(La segunda persona, una cámara delante del jugador como un retrovisor, se quitó.)
"""
import math
from OpenGL.GLU import gluLookAt
from .mundo import altura

PRIMERA, TERCERA = 1, 3
NOMBRES = {PRIMERA: "Primera persona", TERCERA: "Tercera persona (dron)"}


class Camara:
    """Cámara orbital que sigue a un objetivo (estilo 3/4 de arriba, como la referencia)."""

    def __init__(self):
        self.yaw = 28.0
        self.pitch = 50.0
        self.dist = 22.0
        self.objetivo = [0.0, 0.0, 0.0]
        self.pos = [0.0, 10.0, 20.0]

    def seguir(self, x, y, z, dt):
        k = min(1.0, dt * 6.0)
        self.objetivo[0] += (x - self.objetivo[0]) * k
        self.objetivo[1] += (y + 1.2 - self.objetivo[1]) * k
        self.objetivo[2] += (z - self.objetivo[2]) * k

    def girar(self, d_yaw, d_pitch):
        self.yaw = (self.yaw + d_yaw) % 360
        self.pitch = max(15.0, min(78.0, self.pitch + d_pitch))

    def acercar(self, d):
        self.dist = max(8.0, min(48.0, self.dist - d))

    def vista(self):
        """(ojo, punto mirado)."""
        yaw, pitch = math.radians(self.yaw), math.radians(self.pitch)
        ox = self.dist * math.cos(pitch) * math.sin(yaw)
        oy = self.dist * math.sin(pitch)
        oz = self.dist * math.cos(pitch) * math.cos(yaw)
        cx, cy, cz = self.objetivo[0] + ox, self.objetivo[1] + oy, self.objetivo[2] + oz
        cy = max(cy, altura(cx, cz) + 1.8)       # que la cámara no se hunda en una colina
        self.pos = [cx, cy, cz]
        return (cx, cy, cz), tuple(self.objetivo)

    def aplicar(self):
        ojo, mira = self.vista()
        gluLookAt(*ojo, *mira, 0, 1, 0)

    def direccion_adelante(self):
        """Vector (x, z) hacia donde mira la cámara en el plano del suelo."""
        yaw = math.radians(self.yaw)
        return -math.sin(yaw), -math.cos(yaw)


class Camaras:
    """Gestiona el modo de cámara activo y cómo se mueve el jugador en cada uno."""

    def __init__(self):
        self.modo = TERCERA
        self.orbital = Camara()
        self.yaw = 0.0          # hacia dónde mira el jugador (grados; 0 = sur, +Z)
        self.pitch = 0.0        # mirar arriba (+) / abajo (-)
        self.pos = [0.0, 10.0, 0.0]

    @property
    def objetivo(self):
        return self.orbital.objetivo

    def cambiar(self, modo, jugador):
        if modo == self.modo:
            return
        if modo == PRIMERA and self.modo == TERCERA:
            # empezar mirando hacia donde miraba el jugador
            self.yaw = jugador.yaw
        self.modo = modo

    def siguiente(self, jugador):
        self.cambiar(TERCERA if self.modo == PRIMERA else PRIMERA, jugador)

    def mira_con_raton(self):
        """En primera persona el ratón mueve la mirada (en tercera, la cámara se gira con clic derecho o Q y R)."""
        return self.modo == PRIMERA

    def mirar(self, dx, dy):
        """Movimiento del ratón: gira al jugador (primera persona)."""
        dx, dy = max(-60, min(60, dx)), max(-60, min(60, dy))     # ignora saltos bruscos del cursor
        self.yaw = (self.yaw - dx * 0.16) % 360
        self.pitch = max(-62.0, min(70.0, self.pitch - dy * 0.14))

    def vectores_movimiento(self):
        """(adelante, derecha) en el plano del suelo, según la cámara activa."""
        if self.modo == TERCERA:
            fx, fz = self.orbital.direccion_adelante()
            return (fx, fz), (-fz, fx)
        y = math.radians(self.yaw)
        fx, fz = math.sin(y), math.cos(y)
        return (fx, fz), (-fz, fx)       # mirando al sur (+Z), tu derecha es el oeste (-X)

    def actualizar(self, jugador, dt):
        self.orbital.seguir(jugador.x, jugador.y, jugador.z, dt)

    def ojo(self, jugador):
        bob = math.sin(jugador.fase * 2.0) * 0.045 * jugador.anim
        return jugador.x, jugador.y + jugador.hs + 1.62 * jugador.escala + bob, jugador.z

    def vista(self, jugador):
        """(ojo, punto mirado) de la cámara activa."""
        if self.modo == TERCERA:
            return self.orbital.vista()
        ex, ey, ez = self.ojo(jugador)
        yaw, pitch = math.radians(self.yaw), math.radians(self.pitch)
        fx, fz = math.sin(yaw), math.cos(yaw)
        cx, cy, cz = ex + fx * 0.08, ey, ez + fz * 0.08
        dx = math.sin(yaw) * math.cos(pitch)
        dy = math.sin(pitch)
        dz = math.cos(yaw) * math.cos(pitch)
        return (cx, cy, cz), (cx + dx, cy + dy, cz + dz)

    def aplicar(self, jugador, mezcla=None):
        """mezcla = (peso, ojo, mira): acerca la cámara a otro plano (la venta de un amuleto)."""
        ojo, mira = self.vista(jugador)
        if mezcla and mezcla[0] > 0:
            k, ojo2, mira2 = mezcla
            ojo = tuple(a + (b - a) * k for a, b in zip(ojo, ojo2))
            mira = tuple(a + (b - a) * k for a, b in zip(mira, mira2))
        self.pos = list(ojo)
        gluLookAt(*ojo, *mira, 0, 1, 0)

    def rumbo(self):
        """Dirección (x, z) hacia donde mira la cámara en el suelo (para la brújula)."""
        if self.modo == TERCERA:
            return self.orbital.direccion_adelante()
        y = math.radians(self.yaw)
        return math.sin(y), math.cos(y)
