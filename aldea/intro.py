"""Introducciones animadas del comerciante y del detective, con lenguaje de cine: planos largos con
movimientos de cámara suaves (grúa, travelling, paneo), fundidos encadenados entre escenas, luz natural
(sol bajo con rayos que se cortan si algo lo tapa, luna y estrellas, halos de las antorchas, luciérnagas,
polvo en el aire, gradación de color según la hora) y subtítulos de película.

La historia se cuenta con el mundo y los personajes del juego, a su escala normal y en la ventana de
siempre. Cada intro dura exactamente lo mismo que su narración (voces/narrador/intro_<rol>): los tiempos
de abajo están medidos sobre la grabación actual; si se regraba con otra duración, todo se estira o se
encoge en proporción. Nada de lo que pasa aquí toca la partida: los actores son copias.
"""
import math
import os

import numpy
import pygame
from OpenGL.GL import (
    glPushMatrix, glPopMatrix, glTranslatef, glRotatef, glScalef, glColor4f, glColor3f, glEnable, glDisable,
    glBlendFunc, glDepthMask, glBegin, glEnd, glVertex2f, glVertex3f, glTexCoord2f, glBindTexture,
    glGenTextures, glTexParameteri, glCopyTexImage2D, glReadPixels, glGetIntegerv, glPointSize, glPolygonOffset,
    GL_TEXTURE_2D, GL_LIGHTING, GL_FOG, GL_BLEND, GL_SRC_ALPHA, GL_ONE, GL_ONE_MINUS_SRC_ALPHA, GL_DST_COLOR,
    GL_ZERO, GL_FALSE, GL_TRUE, GL_QUADS, GL_TRIANGLE_FAN, GL_TRIANGLES, GL_POINTS, GL_RGB, GL_LINEAR,
    GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER, GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE,
    GL_VIEWPORT, GL_DEPTH_COMPONENT, GL_FLOAT, GL_POLYGON_OFFSET_FILL,
)
from OpenGL.GLU import gluLookAt, gluProject

from . import audio, luces, malla, modelo
from .ajustes import A
from .config import ANCHO, ALTO
from .interfaz import Texto, rect
from .mundo import altura
from .personaje import Personaje

BESTIA_EN = (0.0, -36.0)       # tras la puerta norte, donde aparece en los finales
LENTE = 42.0                   # campo de visión de las intros (no depende del ajuste F10 del juego)
FUNDIDO = 0.8                  # segundos de un fundido encadenado


def _clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def _suave(u):
    u = _clamp(u)
    return u * u * (3 - 2 * u)


def _mezcla(a, b, u):
    return [x + (y - x) * u for x, y in zip(a, b)]


def _norm(v):
    largo = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / largo for c in v)


def _cruz(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def _azar(i, k):
    """Número fijo entre 0 y 1 para la partícula i (cada k da otro)."""
    v = math.sin(i * 127.1 + k * 311.7) * 43758.5453
    return v - math.floor(v)


def _spline(puntos, u):
    """Curva suave (Catmull-Rom) que pasa por todos los puntos; u de 0 a 1."""
    n = len(puntos) - 1
    x = _clamp(u) * n
    i = min(int(x), n - 1)
    f = x - i
    p0, p1, p2, p3 = puntos[max(i - 1, 0)], puntos[i], puntos[i + 1], puntos[min(i + 2, n)]
    return [0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)
            for a, b, c, d in zip(p0, p1, p2, p3)]


def _angulo_a(desde, hacia):
    return math.degrees(math.atan2(hacia[0] - desde[0], hacia[1] - desde[1]))


def _girar_hacia(actual, objetivo, k):
    return actual + ((objetivo - actual + 180) % 360 - 180) * k


def _duracion_narracion(clave, grabada):
    base = os.path.join(audio.RAIZ, "voces", "narrador", clave)
    for ext in audio.EXTENSIONES:
        if os.path.isfile(base + ext):
            try:
                return pygame.mixer.Sound(base + ext).get_length()
            except pygame.error:
                break
    return grabada


def _mano(angulo):
    """Posición de la mano (en el espacio del personaje) con el brazo derecho girado `angulo` grados,
    con la misma cuenta que Personaje.dibujar."""
    a = math.radians(angulo)
    return 0.38, 1.28 - 0.59 * math.cos(a), -0.59 * math.sin(a)


LUNA = _norm((-0.05, 0.42, -0.9))     # sobre la puerta norte: la Bestia se recorta contra ella


class Ruta:
    """Un actor que camina por una polilínea entre dos tiempos, a velocidad constante."""

    def __init__(self, puntos, t0, t1):
        self.puntos, self.t0, self.t1 = puntos, t0, t1
        self.largos = [math.dist(a, b) for a, b in zip(puntos, puntos[1:])]
        self.total = sum(self.largos) or 1e-6

    def en(self, t):
        """(x, z, metros recorridos, rumbo en grados, caminando 0..1)."""
        u = _clamp((t - self.t0) / (self.t1 - self.t0))
        s = self.total * u
        resto = s
        ultimo = len(self.largos) - 1
        for i, largo in enumerate(self.largos):
            if resto <= largo or i == ultimo:
                a, b = self.puntos[i], self.puntos[i + 1]
                k = _clamp(resto / largo) if largo else 0.0
                x, z = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
                rumbo = math.degrees(math.atan2(b[0] - a[0], b[1] - a[1]))
                break
            resto -= largo
        camina = _clamp((t - self.t0) / 0.25) * _clamp((self.t1 - t) / 0.25)
        return x, z, s, rumbo, camina


class Intro:
    """Lo común a las dos intros: reloj, planos y cámara, luz natural, fundidos y subtítulos."""
    CLAVE = ""            # voces/narrador/<CLAVE>
    GRABADA = 19.0        # duración de la narración con la que se midieron los tiempos
    SUBTITULOS = ()       # (desde, hasta, línea[, línea]) en segundos de la narración
    CORTES = ()           # (segundo, plano, "corte" | "fundido")
    SONIDOS = ()          # (segundo, efecto, volumen): sonidos de la escena

    def __init__(self, mundo, vendedores, aldeanos, looks, tex):
        self.mundo, self.vendedores, self.tex = mundo, vendedores, tex
        self.duracion = _duracion_narracion(self.CLAVE, self.GRABADA)
        self.k = self.duracion / self.GRABADA
        self.t = 0.0
        self.silencio = False                 # al adelantar (capturas) no suenan los efectos
        self._sonados = 0
        self._cam = None                      # cámara de este cuadro (se calcula una vez)
        self._fundido = None                  # segundo del corte que se está fundiendo
        self._tex_fundido = None              # último cuadro del plano anterior
        fuente = pygame.font.SysFont("helveticaneue,helvetica,arial", 30)
        fuente.set_italic(True)               # voz en off: en cursiva, como en el cine
        self.subs = Texto(fuente)
        self.subs_recta = Texto(pygame.font.SysFont("helveticaneue,helvetica,arial", 30))   # diálogo en pantalla
        self.chico = Texto(pygame.font.SysFont("helveticaneue,helvetica,arial", 15))
        # el puesto vacío del comerciante (adelante = hacia la calle)
        yo = next(m for m in mundo.mercaderes if m["jugador"])
        self.V = (yo["x"], yo["z"])
        self.Y = yo["yaw"]
        self.f = (math.sin(math.radians(self.Y)), math.cos(math.radians(self.Y)))
        self.lado = (self.f[1], -self.f[0])
        self.C = self.junto(2.9, 0.0)              # donde se para un cliente
        self.comerciante = Personaje(*self.V, **looks["comerciante"])
        self.comerciante.yaw = self.Y
        self.copias = []                           # copias de los aldeanos de esta partida
        for a in aldeanos[:8]:
            t = a.tintes
            self.copias.append(Personaje(a.x, a.z, ropa=t["ropa"], pantalon=t["pantalon"], piel=t["piel"],
                                         pelo=t["pelo"], tela=t["tela"], accesorios=a.accesorios, escala=a.escala))
        self.preparar(looks)

    # ------------------------------------------------------------------ para cada intro
    def preparar(self, looks):
        pass

    def animar(self, dt):
        pass

    def hora(self):
        return 0.3

    def actores(self):
        return []

    def encuadre(self, nombre, u, lineal):
        """(ojo, mira, lente) del plano; lente < 1 cierra el encuadre (teleobjetivo)."""
        return (0, 10, 10), (0, 0, 0), 1.0

    def escena_3d(self, tiempo):
        pass

    def luces_extra(self):
        """Llamas que no son del mapa (antorchas en la mano, por ejemplo): también iluminan la escena."""
        return []

    # ------------------------------------------------------------------ tiempo
    def T(self, segundo):
        """Segundo de la grabación original -> segundo de esta narración."""
        return segundo * self.k

    def junto(self, adelante, al_lado):
        """Un punto frente al puesto del comerciante."""
        return (self.V[0] + self.f[0] * adelante + self.lado[0] * al_lado,
                self.V[1] + self.f[1] * adelante + self.lado[1] * al_lado)

    def adelantar(self, hasta):
        """Avanza sin sonido hasta un momento dado (para probar planos con --intro)."""
        self.silencio = True
        while self.t < hasta:
            self.actualizar(1 / 60)
        self.silencio = False
        self._sonados = sum(1 for s in self.SONIDOS if self.T(s[0]) <= self.t)

    def terminada(self):
        return self.t >= self.duracion

    def plano(self):
        nombre, inicio, fin = self.CORTES[0][1], 0.0, self.duracion
        for i, (cuando, n, _) in enumerate(self.CORTES):
            if self.t >= self.T(cuando):
                nombre, inicio = n, self.T(cuando)
                fin = self.T(self.CORTES[i + 1][0]) if i + 1 < len(self.CORTES) else self.duracion
        return nombre, inicio, fin

    def actualizar(self, dt):
        self.t += dt
        self._cam = None
        while not self.silencio and self._sonados < len(self.SONIDOS) and \
                self.t >= self.T(self.SONIDOS[self._sonados][0]):
            _, clave, vol = self.SONIDOS[self._sonados]
            audio.efecto(clave, vol=vol)
            self._sonados += 1
        self.animar(dt)

    @staticmethod
    def _poner(p, x, z, s, yaw, camina):
        p.x, p.z = x, z
        p.y = altura(x, z)
        p.yaw = yaw
        p.fase = s * 2.1
        p.anim = camina

    def _rutas_cola(self, llegada, puntos):
        """Clientes que llegan al puesto del comerciante (desde 2 m más atrás)."""
        return [Ruta([(p[0] + self.f[0] * 2.2 + self.lado[0] * (i - 1) * 0.8,
                       p[1] + self.f[1] * 2.2 + self.lado[1] * (i - 1) * 0.8), p],
                     self.T(llegada - 0.1 * i), self.T(llegada + 0.9 + 0.15 * i)) for i, p in enumerate(puntos)]

    # ------------------------------------------------------------------ cámara
    def camara(self):
        """(ojo, mira, lente) del plano actual, con una deriva muy leve de cámara en mano."""
        if self._cam is None:
            nombre, inicio, fin = self.plano()
            u = _suave((self.t - inicio) / max(0.01, fin - inicio))
            lineal = _clamp((self.t - inicio) / max(0.01, fin - inicio))
            ojo, mira, lente = self.encuadre(nombre, u, lineal)
            t = self.t
            ojo = (ojo[0] + 0.03 * math.sin(t * 0.63), ojo[1] + 0.02 * math.sin(t * 0.81 + 1.0),
                   ojo[2] + 0.03 * math.sin(t * 0.57 + 2.0))
            mira = (mira[0] + 0.02 * math.sin(t * 0.5 + 0.4), mira[1] + 0.015 * math.sin(t * 0.7 + 2.2), mira[2])
            self._cam = (ojo, mira, lente)
        return self._cam

    def fov(self, base=None):
        return LENTE * self.camara()[2]

    def aplicar_camara(self):
        ojo, mira, _ = self.camara()
        gluLookAt(*ojo, *mira, 0, 1, 0)
        return list(mira)

    def _ejes(self):
        """Posición, adelante, derecha y arriba de la cámara (para las luces que miran a cámara)."""
        ojo, mira, _ = self.camara()
        fw = _norm((mira[0] - ojo[0], mira[1] - ojo[1], mira[2] - ojo[2]))
        der = _norm(_cruz(fw, (0.0, 1.0, 0.0)))
        return ojo, fw, der, _cruz(der, fw)

    # ------------------------------------------------------------------ 3D
    def dibujar_3d(self, tiempo):
        self.escena_3d(tiempo)
        self._luces_3d(tiempo)
        glColor3f(1, 1, 1)

    @staticmethod
    def _sombra(x, z, r, alfa=0.55):
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(-4.0, -4.0)
        malla.sombra_suave(x, altura(x, z) + 0.07, z, r, r, alfa=alfa)
        glDisable(GL_POLYGON_OFFSET_FILL)
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)
        glEnable(GL_TEXTURE_2D)

    def _objeto(self, nombre, x, z, yaw=0.0, y_extra=0.0):
        glPushMatrix()
        glTranslatef(x, altura(x, z) + 0.04 + y_extra, z)
        glRotatef(yaw, 0, 1, 0)
        modelo.cargar(nombre, self.tex).dibujar()
        glPopMatrix()

    def _amuleto(self, m, tiempo):
        """El amuleto cuelga de la mano levantada del comerciante y gira despacio."""
        mano = _mano(m.brazos[1])
        glPushMatrix()
        glTranslatef(m.x, m.y, m.z)
        glRotatef(m.yaw, 0, 1, 0)
        glScalef(m.escala, m.escala, m.escala)
        glTranslatef(mano[0], mano[1], mano[2] + 0.05)
        glRotatef(6 * math.sin(tiempo * 2.1), 1, 0, 0)
        glRotatef(tiempo * 40.0, 0, 1, 0)
        glTranslatef(0, -1.27, 0)
        modelo.cargar("amuleto", self.tex).dibujar()
        glPopMatrix()

    def _bestia(self, k, tiempo):
        """La Bestia asoma tras la muralla (k: 0 escondida, 1 entera), con la misma escala que en los finales."""
        glPushMatrix()
        glTranslatef(BESTIA_EN[0], self._bestia_y(k, tiempo), BESTIA_EN[1])
        glScalef(1.5, 1.5, 1.5)
        modelo.cargar("bestia", self.tex).dibujar()
        glPopMatrix()

    @staticmethod
    def _bestia_y(k, tiempo):
        return altura(*BESTIA_EN) - 1.0 - 9.0 * (1 - k) + 0.25 * math.sin(tiempo * 0.7)

    # ------------------------------------------------------------------ luz natural
    def _sol(self):
        """(dirección, color, fuerza) del sol; baja hasta esconderse al anochecer. None si ya se puso."""
        h = self.hora()
        if h <= 0.5:
            d = luces._mezcla(luces.SOL_DIR, h)
        else:
            d = list(luces.SOL_DIR[1])
            d[1] = 0.30 - 0.42 * _clamp((h - 0.5) / 0.2)
        d = _norm(d)
        fuerza = _clamp(d[1] / 0.1) * (0.4 + 0.6 * _clamp(h / 0.45))
        if fuerza <= 0.01:
            return None
        return d, tuple(_mezcla((1.0, 0.94, 0.8), (1.0, 0.56, 0.24), _clamp(h / 0.56))), fuerza

    def _luna(self):
        k = _clamp((self.hora() - 0.62) / 0.25)
        return (LUNA, (0.8, 0.87, 1.0), k) if k > 0.01 else None

    @staticmethod
    def _halo(c, r, color, alfa, der, arr, lados=18):
        """Luz suave que mira a cámara: brillante en el centro y se desvanece hacia el borde."""
        glBegin(GL_TRIANGLE_FAN)
        glColor4f(*color, alfa)
        glVertex3f(*c)
        glColor4f(*color, 0.0)
        for i in range(lados + 1):
            a = 2 * math.pi * i / lados
            ca, sa = math.cos(a) * r, math.sin(a) * r
            glVertex3f(c[0] + der[0] * ca + arr[0] * sa, c[1] + der[1] * ca + arr[1] * sa,
                       c[2] + der[2] * ca + arr[2] * sa)
        glEnd()

    def _luces_3d(self, tiempo):
        ojo, fw, der, arr = self._ejes()
        h = self.hora()
        t = self.t
        distancia = 0.8 * A.p['alcance']
        glDisable(GL_LIGHTING)
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_FOG)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glDepthMask(GL_FALSE)
        sol = self._sol()
        if sol:                                   # el disco del sol y su resplandor (lo tapan casas y árboles)
            d, color, k = sol
            c = tuple(ojo[i] + d[i] * distancia for i in range(3))
            self._halo(c, distancia * 0.16, color, 0.2 * k, der, arr)
            self._halo(c, distancia * 0.03, (1.0, 0.97, 0.9), 0.95 * k, der, arr)
        luna = self._luna()
        if luna:                                  # luna y estrellas
            d, color, k = luna
            c = tuple(ojo[i] + d[i] * distancia for i in range(3))
            self._halo(c, distancia * 0.13, color, 0.14 * k, der, arr)
            self._halo(c, distancia * 0.026, (0.96, 0.97, 1.0), 0.95 * k, der, arr)
            glPointSize(2.0)
            glBegin(GL_POINTS)
            for i in range(150):
                az, el = _azar(i, 1) * 2 * math.pi, 0.12 + _azar(i, 2) * 1.25
                brillo = k * (0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * (0.8 + 2.5 * _azar(i, 3)) + i)))
                e = (math.cos(el) * math.sin(az), math.sin(el), math.cos(el) * math.cos(az))
                glColor4f(0.9, 0.93, 1.0, 0.8 * brillo)
                glVertex3f(*(ojo[j] + e[j] * distancia * 0.97 for j in range(3)))
            glEnd()
        noche = luces._mezcla(luces.ANTORCHA_INTENSIDAD, h)
        if noche > 0.02:                          # halo cálido de cada antorcha, con su parpadeo
            for i, (x, y, z) in enumerate(list(self.mundo.antorchas) + self.luces_extra()):
                if (x - ojo[0]) ** 2 + (z - ojo[2]) ** 2 > 60 * 60:
                    continue
                p = 0.85 + 0.15 * math.sin(tiempo * 11 + i * 1.7) * math.sin(tiempo * 4.3 + i)
                cerca = _clamp((math.dist((x, y, z), ojo) - 1.5) / 5.0)     # pegada a la cámara no encandila
                self._halo((x, y, z), 1.9 * p, (1.0, 0.52, 0.18), 0.2 * noche * cerca, der, arr)
                self._halo((x, y, z), 0.5 * p, (1.0, 0.82, 0.5), 0.45 * noche * cerca, der, arr)
        luciernagas = _clamp((h - 0.7) / 0.2)
        if luciernagas > 0:                       # luciérnagas sobre el pasto, de noche
            _, mira, _ = self.camara()
            for i in range(40):
                x = mira[0] + (_azar(i, 4) - 0.5) * 14 + 0.7 * math.sin(t * (0.3 + 0.3 * _azar(i, 5)) + i)
                z = mira[2] + (_azar(i, 6) - 0.5) * 14 + 0.7 * math.cos(t * (0.25 + 0.3 * _azar(i, 7)) + i * 2)
                y = altura(x, z) + 0.3 + 1.6 * _azar(i, 8) + 0.25 * math.sin(t * 0.9 + i)
                parpadea = max(0.0, math.sin(t * (1.2 + 1.8 * _azar(i, 9)) + i * 3.1)) ** 2
                a = luciernagas * parpadea
                self._halo((x, y, z), 0.18, (0.75, 1.0, 0.45), 0.45 * a, der, arr, lados=10)
                self._halo((x, y, z), 0.035, (0.95, 1.0, 0.75), 0.95 * a, der, arr, lados=6)
        polvo = _clamp((0.55 - h) / 0.2)
        if polvo > 0:                             # polvo flotando en el aire, a contraluz
            nombre, inicio, fin = self.plano()
            base = self.encuadre(nombre, 0.0, 0.0)[0]
            for i in range(45):
                x = base[0] + (_azar(i, 10) - 0.5) * 8 + 0.3 * math.sin(t * 0.21 + i)
                y = base[1] - 1.2 + _azar(i, 11) * 3.0 + 0.15 * math.sin(t * 0.17 + i * 2)
                z = base[2] + (_azar(i, 12) - 0.5) * 8 + 0.3 * math.cos(t * 0.19 + i)
                a = polvo * (0.5 + 0.5 * math.sin(t * 1.3 + i * 1.9))
                self._halo((x, y, z), 0.045, (1.0, 0.95, 0.82), 0.35 * a, der, arr, lados=6)
        glDepthMask(GL_TRUE)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDisable(GL_BLEND)
        glEnable(GL_FOG)
        glEnable(GL_LIGHTING)
        glEnable(GL_TEXTURE_2D)

    def tras_escena(self):
        """Se llama con el mundo ya dibujado: guarda el último cuadro antes de un fundido encadenado."""
        for cuando, _, transicion in self.CORTES:
            c = self.T(cuando)
            if transicion == "fundido" and 0 < c - self.t < 0.08:
                vp = glGetIntegerv(GL_VIEWPORT)
                if self._tex_fundido is None:
                    self._tex_fundido = glGenTextures(1)
                glBindTexture(GL_TEXTURE_2D, self._tex_fundido)
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
                glCopyTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, int(vp[0]), int(vp[1]), int(vp[2]), int(vp[3]), 0)
                self._fundido = c
                return

    # ------------------------------------------------------------------ 2D
    @staticmethod
    def _proyectar(ui, x, y, z):
        """Punto del mundo -> ((x, y) en la interfaz 1280x720, (x, y) en píxeles de la ventana)."""
        if ui.matrices is None:
            return None
        mv, pr, vp = ui.matrices
        try:
            sx, sy, sz = gluProject(x, y, z, mv, pr, vp)
        except Exception:
            return None
        return ((sx - vp[0]) * ANCHO / vp[2], ALTO - (sy - vp[1]) * ALTO / vp[3]), (sx, sy)

    @staticmethod
    def _cielo_libre(ui, px, py):
        """Qué parte de un punto de la pantalla deja ver el cielo (0 = tapado por algo, 1 = libre)."""
        vp = ui.matrices[2]
        libres, total = 0, 0
        for dx, dy in ((0, 0), (9, 0), (-9, 0), (0, 9), (0, -9)):
            x, y = int(px + dx), int(py + dy)
            if vp[0] <= x < vp[0] + vp[2] and vp[1] <= y < vp[1] + vp[3]:
                total += 1
                prof = float(numpy.asarray(glReadPixels(x, y, 1, 1, GL_DEPTH_COMPONENT, GL_FLOAT)).ravel()[0])
                libres += prof > 0.99999
        return libres / total if total else 0.0

    @staticmethod
    def _degradado_circular(cx, cy, r, color, alfa, lados=28):
        glBegin(GL_TRIANGLE_FAN)
        glColor4f(*color, alfa)
        glVertex2f(cx, cy)
        glColor4f(*color, 0.0)
        for i in range(lados + 1):
            a = 2 * math.pi * i / lados
            glVertex2f(cx + math.cos(a) * r, cy + math.sin(a) * r)
        glEnd()

    def _luz_2d(self, ui):
        """Rayos y resplandor del sol (o de la luna) cuando están en cuadro o cerca del borde."""
        ojo, fw, der, arr = self._ejes()
        distancia = 0.8 * A.p['alcance']
        glDisable(GL_TEXTURE_2D)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        for astro, rayos in ((self._sol(), True), (self._luna(), False)):
            if not astro:
                continue
            d, color, k = astro
            if d[0] * fw[0] + d[1] * fw[1] + d[2] * fw[2] < 0.2:
                continue
            p = self._proyectar(ui, *(ojo[i] + d[i] * distancia for i in range(3)))
            if not p:
                continue
            (ux, uy), (px, py) = p
            fuera = max(0.0, -ux, ux - ANCHO, -uy, uy - ALTO)
            borde = _clamp(1 - fuera / 320)
            if borde <= 0:
                continue
            libre = self._cielo_libre(ui, px, py) if fuera == 0 else 0.0
            if rayos:
                fuerza = k * borde * (0.35 + 0.65 * libre)
                t = self.t
                for i in range(18):
                    a = i * 2 * math.pi / 18 + 0.1 * math.sin(t * 0.13 + i * 1.3)
                    ancho = 0.025 + 0.03 * (0.5 + 0.5 * math.sin(i * 2.1 + t * 0.35))
                    largo = 950 + 350 * _azar(i, 13)
                    alfa = fuerza * 0.075 * (0.4 + 0.6 * (0.5 + 0.5 * math.sin(i * 3.1 + t * 0.5)))
                    glBegin(GL_TRIANGLES)
                    glColor4f(*color, alfa)
                    glVertex2f(ux, uy)
                    glColor4f(*color, 0.0)
                    glVertex2f(ux + math.cos(a - ancho) * largo, uy + math.sin(a - ancho) * largo)
                    glVertex2f(ux + math.cos(a + ancho) * largo, uy + math.sin(a + ancho) * largo)
                    glEnd()
                self._degradado_circular(ux, uy, 340, color, 0.28 * k * borde * libre)
                self._degradado_circular(ux, uy, 80, (1.0, 0.97, 0.9), 0.5 * k * borde * libre)
            else:
                self._degradado_circular(ux, uy, 190, color, 0.18 * k * borde * libre)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    def _gradacion(self):
        """Color de la imagen según la hora: cálido de día, dorado al atardecer, azulado de noche."""
        claves = ((0.0, (1.0, 0.985, 0.95)), (0.4, (1.0, 0.94, 0.84)), (0.56, (1.0, 0.87, 0.76)),
                  (0.75, (0.88, 0.88, 0.98)), (1.0, (0.8, 0.87, 1.0)))
        h = self.hora()
        color = claves[-1][1]
        for (h0, c0), (h1, c1) in zip(claves, claves[1:]):
            if h0 <= h <= h1:
                color = _mezcla(c0, c1, (h - h0) / (h1 - h0))
                break
        glDisable(GL_TEXTURE_2D)
        glBlendFunc(GL_DST_COLOR, GL_ZERO)          # multiplica la imagen por el color
        rect(0, 0, ANCHO, ALTO, (*color, 1.0))
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    @staticmethod
    def _vineta():
        glDisable(GL_TEXTURE_2D)
        borde = (0, 0, 0, 0.38)
        nada = (0, 0, 0, 0.0)
        for (x0, y0, x1, y1, c00, c10, c11, c01) in (
                (0, 0, ANCHO, 200, borde, borde, nada, nada),
                (0, ALTO - 220, ANCHO, ALTO, nada, nada, borde, borde),
                (0, 0, 260, ALTO, borde, nada, nada, borde),
                (ANCHO - 260, 0, ANCHO, ALTO, nada, borde, borde, nada)):
            glBegin(GL_QUADS)
            glColor4f(*c00)
            glVertex2f(x0, y0)
            glColor4f(*c10)
            glVertex2f(x1, y0)
            glColor4f(*c11)
            glVertex2f(x1, y1)
            glColor4f(*c01)
            glVertex2f(x0, y1)
            glEnd()

    def _cuadro_anterior(self):
        """Fundido encadenado: el último cuadro del plano anterior se desvanece sobre el nuevo."""
        if self._fundido is None or self._tex_fundido is None:
            return
        d = self.t - self._fundido
        if not 0 <= d < FUNDIDO:
            return
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self._tex_fundido)
        glColor4f(1, 1, 1, 1 - _suave(d / FUNDIDO))
        glBegin(GL_QUADS)
        glTexCoord2f(0, 1)
        glVertex2f(0, 0)
        glTexCoord2f(1, 1)
        glVertex2f(ANCHO, 0)
        glTexCoord2f(1, 0)
        glVertex2f(ANCHO, ALTO)
        glTexCoord2f(0, 0)
        glVertex2f(0, ALTO)
        glEnd()
        glDisable(GL_TEXTURE_2D)

    def _texto_sub(self, texto, cx, y, alfa, recta=False):
        """Una línea de subtítulo: blanca, con un borde fino oscuro y una sombra suave."""
        tex, w, h = (self.subs_recta if recta else self.subs)._textura(texto)
        x = round(cx - w / 2)
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, tex)
        pasos = [(0, 3, (0, 0, 0, 0.5 * alfa))]
        pasos += [(math.cos(a) * 1.6, math.sin(a) * 1.6, (0, 0, 0, 0.85 * alfa))
                  for a in (i * math.pi / 4 for i in range(8))]
        pasos.append((0, 0, (1.0, 1.0, 0.95, alfa)))
        for dx, dy, col in pasos:
            glColor4f(*col)
            glBegin(GL_QUADS)
            glTexCoord2f(0, 1)
            glVertex2f(x + dx, y + dy)
            glTexCoord2f(1, 1)
            glVertex2f(x + dx + w, y + dy)
            glTexCoord2f(1, 0)
            glVertex2f(x + dx + w, y + dy + h)
            glTexCoord2f(0, 0)
            glVertex2f(x + dx, y + dy + h)
            glEnd()
        glDisable(GL_TEXTURE_2D)

    def _subtitulos(self):
        t = self.t
        for i, (desde, hasta, *lineas) in enumerate(self.SUBTITULOS):
            a0 = self.T(desde)
            sig = self.T(self.SUBTITULOS[i + 1][0]) if i + 1 < len(self.SUBTITULOS) else self.duracion
            a1 = min(self.T(hasta) + 0.4, sig)
            if a0 <= t < a1:
                alfa = min(_clamp((t - a0) / 0.12), _clamp((a1 - t) / 0.15))
                y = ALTO - 78 - (len(lineas) - 1) * 40
                recta = lineas[0].startswith("«")       # «...»: lo dice un personaje en pantalla
                for linea in lineas:
                    self._texto_sub(linea.strip("«»"), ANCHO / 2, y, alfa, recta)
                    y += 40
                return

    def dibujar_2d(self, ui):
        t = self.t
        self._cuadro_anterior()
        self._luz_2d(ui)
        self._gradacion()
        self._vineta()
        self._subtitulos()
        self.chico.dibujar("Enter: saltar", ANCHO - 112, 18, (1, 1, 1, 0.35), sombra=False)
        # abre desde negro, como una película
        if t < 0.6:
            rect(0, 0, ANCHO, ALTO, (0, 0, 0, 1 - _suave(t / 0.6)))
        self._cierre_2d(ui)

    def _cierre_2d(self, ui):
        """Cómo termina la imagen: a negro (las intros siguen con la pantalla de "Noche 1")."""
        fin = _clamp((self.t - (self.duracion - 0.55)) / 0.55)
        if fin > 0:
            rect(0, 0, ANCHO, ALTO, (0, 0, 0, _suave(fin)))


# ====================================================================== comerciante
class IntroComerciante(Intro):
    """Todos venden menos él; el acreedor encapuchado llega a cobrarle; al anochecer se imagina a la
    Bestia sobre la muralla y termina vendiendo amuletos a la luz de las antorchas."""
    CLAVE = "intro_comerciante"
    GRABADA = 19.03
    SUBTITULOS = [
        (0.03, 3.00, "En la aldea, todos los comerciantes venden..."),
        (3.29, 4.36, "...todos menos tú."),
        (5.07, 9.63, "Le debes 280 monedas", "a un acreedor encapuchado."),
        (10.35, 12.30, "Tienes tres noches para pagarle."),
        (13.07, 14.87, "Solo te queda una salida:"),
        (15.32, 16.64, "inventar una Bestia..."),
        (17.18, 18.89, "...y venderles protección."),
    ]
    CORTES = [(0.00, "mercado", "corte"), (5.07, "acreedor", "corte"), (8.40, "mostrador", "corte"),
              (10.35, "trato", "corte"), (13.07, "piensa", "corte"), (15.32, "bestia", "fundido"),
              (17.18, "cola", "fundido")]
    SONIDOS = [(5.10, "pasos_acreedor", 0.7), (15.40, "aullido_lejano", 0.5), (16.30, "rugido", 0.35),
               (18.16, "venta", 0.7)]
    ACREEDOR_ESCALA = 1.15   # la misma del final en que se lleva todo

    def preparar(self, looks):
        T = self.T
        otros = [m for m in self.mundo.mercaderes if not m["jugador"]]

        def frente(m, d=2.6):
            a = math.radians(m["yaw"])
            return (m["x"] + math.sin(a) * d, m["z"] + math.cos(a) * d), (m["yaw"] + 180) % 360

        copias = self.copias
        self.clientes = copias[:5]
        self.paseante = copias[5] if len(copias) > 5 else None
        self.caminantes = copias[6:8]
        self.en_puestos = [frente(m) for m in otros[:5]]
        # al final, la cola frente a SU puesto (nadie entre la cámara y él)
        self.cola = [self.junto(3.0, -1.4), self.junto(3.0, 1.4), self.junto(3.7, 2.7)]
        # pasa frente a su puesto justo en "todos menos tú" y sigue de largo hacia la plaza
        self.r_paseante = Ruta([(3.0, -27.0), (3.3, -10.5), (6.0, -5.0)], T(-0.3), T(5.6))
        self.r_caminantes = [Ruta([(0.9, -7.0), (1.3, -29.0)], T(-1.0), T(6.5)),
                             Ruta([(3.2, -8.0), (3.0, -29.0)], T(-2.0), T(5.0))]
        llegada = (self.C[0], self.C[1])
        # cruza la plaza, sube por el lado oeste de la calle y gira hacia el puesto
        self.r_acreedor = Ruta([(2.2, 2.5), (1.3, -6.0), (0.7, -12.2), llegada], T(4.0), T(9.6))
        self.r_acreedor_sale = Ruta([llegada, (0.8, -12.0), (0.5, -4.0), (1.0, 4.0)], T(12.45), T(16.5))
        self.r_cola = self._rutas_cola(17.18, self.cola)
        self.acreedor = None              # [x, z, yaw, inclinación, caminando, metros] o None
        self.bestia_k = 0.0

    def hora(self):
        """De la tarde a la noche: la historia acaba de noche, como empieza la partida."""
        t, T = self.t, self.T
        if t < T(13.07):
            return 0.28 + 0.17 * _clamp(t / T(13.07))
        if t < T(15.32):
            return 0.45 + 0.13 * _suave((t - T(13.07)) / (T(15.32) - T(13.07)))
        return 0.58 + 0.32 * _suave((t - T(15.32)) / T(1.2))

    def animar(self, dt):
        t, T = self.t, self.T
        en_cola = t >= T(17.18)
        # clientes: en los otros puestos; al final, en la cola del comerciante
        for i, c in enumerate(self.clientes):
            c.tiempo += dt
            if en_cola and i < len(self.r_cola):
                x, z, s, rumbo, camina = self.r_cola[i].en(t)
                self._poner(c, x, z, s, rumbo if camina > 0.02 else _angulo_a((x, z), self.V), camina)
            elif i < len(self.en_puestos):
                (x, z), yaw = self.en_puestos[i]
                self._poner(c, x, z, 0.0, yaw, 0.0)
        for c, r in zip(self.caminantes, self.r_caminantes):
            c.tiempo += dt
            x, z, s, rumbo, camina = r.en(t)
            self._poner(c, x, z, s, rumbo, camina)
        if self.paseante:
            self.paseante.tiempo += dt
            x, z, s, rumbo, camina = self.r_paseante.en(t)
            self._poner(self.paseante, x, z, s, rumbo, camina)
        # el acreedor
        if T(5.07) <= t < T(12.45):
            x, z, s, rumbo, camina = self.r_acreedor.en(t)
            mira = rumbo if camina > 0.3 else _angulo_a((x, z), self.V)
            inclina = 9.0 * _suave((t - T(10.5)) / 0.5) * (1 - _suave((t - T(11.9)) / 0.5))
            self.acreedor = [x, z, mira, inclina, camina, s]
        elif T(12.45) <= t < T(16.5):
            x, z, s, rumbo, camina = self.r_acreedor_sale.en(t)
            self.acreedor = [x, z, rumbo, 0.0, camina, s]
        else:
            self.acreedor = None
        # el comerciante: mira a quien pasa, al acreedor, a la muralla y por fin a sus clientes
        m = self.comerciante
        m.tiempo += dt
        objetivo = self.Y
        if T(3.29) <= t < T(5.07) and self.paseante:
            objetivo = _angulo_a(self.V, (self.paseante.x, self.paseante.z))
        elif self.acreedor and t < T(13.6):
            objetivo = _angulo_a(self.V, self.acreedor[:2])
        elif T(14.1) <= t < T(17.18):
            objetivo = _angulo_a(self.V, BESTIA_EN)
        m.yaw = _girar_hacia(m.yaw, objetivo, min(1.0, dt * 4.0))
        sube = _suave((t - T(17.5)) / 0.6)
        m.brazos = (6.0 * sube, -150.0 * sube) if sube > 0 else None
        m.x, m.z = self.V
        m.y = altura(*self.V)
        m.anim = 0.0
        # la Bestia que imagina se alza despacio tras la muralla
        self.bestia_k = _suave((t - T(15.7)) / T(1.2)) if T(15.32) <= t < T(17.18) else 0.0

    def actores(self):
        gente = [] if self.plano()[0] == "mostrador" else [self.comerciante]      # en ese plano somos él
        gente += self.clientes + self.caminantes
        if self.paseante:
            gente.append(self.paseante)
        return gente

    def encuadre(self, nombre, u, lineal):
        V, C, f, lado = self.V, self.C, self.f, self.lado
        hv = altura(*V)
        t, T = self.t, self.T
        if nombre == "mercado":
            # grúa: baja sobre el mercado, recorre la calle y se detiene frente a su puesto vacío
            fin = self.junto(5.0, -0.3)
            ojo = _spline([(2.3, 14.0, 5.0), (2.1, 8.5, -3.0), (1.7, 3.6, -9.0), (1.55, 2.1, -12.4),
                           (fin[0], hv + 1.6, fin[1])], u)
            calle = _spline([(2.0, 0.0, -20.0), (2.2, 0.6, -22.0), (2.5, 1.1, -22.0)], _clamp(t / T(3.0)))
            mira = _mezcla(calle, (V[0], hv + 1.45, V[1]), _suave((t - T(3.0)) / T(1.7)))
            return ojo, mira, 1.0
        if nombre == "acreedor":
            # grúa que desciende siguiendo a la figura encapuchada que cruza la plaza
            x, z = self.acreedor[:2] if self.acreedor else (1.5, -2.0)
            ojo = _mezcla((-3.2, 9.0, 5.0), (-1.6, 3.4, -5.4), u)
            return ojo, (x, altura(x, z) + 1.5, z), 0.95
        if nombre == "mostrador":
            # con los ojos del comerciante: el acreedor llega hasta su mostrador
            ojo = (V[0] + f[0] * 0.9, hv + 1.55, V[1] + f[1] * 0.9)
            x, z = self.acreedor[:2] if self.acreedor else C
            return ojo, (x, altura(x, z) + 1.75, z), 0.9
        if nombre == "trato":
            mid = ((V[0] + C[0]) / 2, (V[1] + C[1]) / 2)
            dist = 5.4 - 0.8 * lineal
            return (mid[0] + lado[0] * dist, hv + 1.8, mid[1] + lado[1] * dist), (mid[0], hv + 1.45, mid[1]), 0.9
        if nombre == "piensa":
            a, b = self.junto(3.9, -0.9), self.junto(3.0, -0.6)
            p = _mezcla(a, b, u)
            return (p[0], hv + 1.65, p[1]), (V[0], hv + 1.55, V[1]), 0.75
        if nombre == "bestia":
            # la calle del mercado al anochecer; al fondo, la puerta norte bajo la luna
            ojo = _mezcla((2.4, hv + 1.6, -8.6), (2.25, hv + 1.75, -9.5), u)
            return ojo, (0.4, altura(*BESTIA_EN) + 7.5, BESTIA_EN[1]), 0.9
        # "cola": su puesto de noche, a la luz de las antorchas
        p = self.junto(6.6 - 1.0 * lineal, 0.2)
        return (p[0], hv + 2.05, p[1]), (V[0], hv + 1.65, V[1]), 0.95

    def escena_3d(self, tiempo):
        if self.acreedor:
            x, z, yaw, inclina, camina, s = self.acreedor
            y = altura(x, z)
            self._sombra(x, z, 0.8)
            glPushMatrix()
            paso = s * 2.1
            glTranslatef(x, y + abs(math.sin(paso)) * 0.05 * camina, z)
            glRotatef(yaw, 0, 1, 0)
            glRotatef(math.sin(paso) * 2.0 * camina, 0, 0, 1)
            glRotatef(inclina, 1, 0, 0)
            glScalef(self.ACREEDOR_ESCALA, self.ACREEDOR_ESCALA, self.ACREEDOR_ESCALA)
            modelo.cargar("encapuchado", self.tex).dibujar()
            glPopMatrix()
        if self.comerciante.brazos:
            self._amuleto(self.comerciante, tiempo)
        if self.bestia_k > 0:
            self._bestia(self.bestia_k, tiempo)


# ====================================================================== detective
class IntroDetective(Intro):
    """Se corre el rumor de la Bestia; el detective no se lo cree; alguien deja pistas falsas de noche
    para vender amuletos; el detective las desmiente y, antes de la noche final, la Bestia no llega a
    aparecer."""
    CLAVE = "intro_detective"
    GRABADA = 19.46
    SUBTITULOS = [
        (0.05, 2.86, "Dicen que una Bestia acecha la aldea."),
        (3.36, 4.96, "Tú no crees en monstruos."),
        (5.25, 9.57, "Alguien deja huellas, cuernos", "y vallas rotas"),
        (9.61, 11.37, "para que todos compren protección."),
        (12.69, 16.20, "Desmiente tres pistas falsas", "antes de la noche final..."),
        (16.94, 19.34, "...y la Bestia nunca aparecerá."),
    ]
    CORTES = [(0.00, "rumor", "corte"), (2.00, "acecha", "fundido"), (3.36, "detective", "fundido"),
              (5.25, "alguien", "fundido"), (7.00, "cuernos", "corte"), (7.96, "vallas", "corte"),
              (9.61, "compran", "corte"), (12.69, "desmiente", "fundido"), (14.50, "anochece", "fundido"),
              (16.94, "nunca", "corte")]
    SONIDOS = [(0.90, "aullido_lejano", 0.6), (5.80, "fabricar_huella", 0.45), (7.05, "fabricar_aullido", 0.35),
               (8.80, "fabricar_destrozo", 0.35), (10.83, "venta", 0.7), (14.05, "desmentida", 0.5),
               (15.70, "aullido_lejano", 0.5), (17.55, "rugido", 0.3)]
    # dónde ocurre cada cosa
    CHISME = ((-1.0, 7.5), (0.3, 7.1))               # dos aldeanos en la plaza
    PUERTA = (-15.4, -11.0)                          # frente a la casa del detective
    HUELLA = (-23.2, 0.3)                            # camino de entrada del oeste
    CUERNO = (27.0, 8.9)                             # camino de entrada del este
    VALLA = (-5.2, 24.0)                             # camino de entrada del sur
    CALLE = (3.4, -19.3)                             # calle del mercado, mirando a la puerta norte

    def preparar(self, looks):
        T = self.T
        look = dict(looks["detective"])
        look["accesorios"] = [a for a in look["accesorios"] if a != "acc_lupa"]   # la lupa la lleva en la mano
        self.detective = Personaje(*self.PUERTA, **look)
        # alguien de ropa oscura: no se sabe quién es
        self.figura = Personaje(-21.0, 0.35, ropa=(0.13, 0.11, 0.13), pantalon=(0.1, 0.1, 0.12),
                                piel=(0.55, 0.42, 0.33), pelo=(0.08, 0.07, 0.07), tela=(0.16, 0.13, 0.13),
                                accesorios=["acc_gorro", "acc_abrigo"])
        copias = self.copias
        self.chismosos = copias[:2]
        self.clientes = copias[2:5]
        self.paseantes = copias[5:7]
        self.r_figura = Ruta([(-21.0, 0.35), (-26.5, 0.05)], T(5.0), T(6.9))
        self.r_paseantes = [Ruta([(-7.0, 12.0), (7.0, 12.5)], T(-1.0), T(5.0)),
                            Ruta([(6.0, 13.5), (-6.0, 13.0)], T(-0.5), T(4.5))]
        self.cola = [self.junto(3.0, -1.4), self.junto(3.0, 1.4), self.junto(3.7, 2.7)]
        self.r_cola = self._rutas_cola(9.61, self.cola)
        self.bestia_k = 0.0
        self.lupa = (0.0, 0.0)          # (ángulo del brazo derecho, inclinación de la lupa)

    def hora(self):
        nombre, inicio, fin = self.plano()
        u = (self.t - inicio) / max(0.01, fin - inicio)
        return {"rumor": 0.42, "acecha": 0.52 + 0.06 * u, "detective": 0.45, "alguien": 0.95, "cuernos": 0.95,
                "vallas": 0.95, "compran": 0.9, "desmiente": 0.15,
                "anochece": 0.25 + 0.75 * _suave(u)}.get(nombre, 1.0)

    def animar(self, dt):
        t, T = self.t, self.T
        nombre = self.plano()[0]
        # los que cuchichean: uno señala hacia la muralla y el otro se gira a mirar
        for p in self.chismosos:
            p.tiempo += dt
        if self.chismosos:
            a = self.chismosos[0]
            hacia = 180.0 if t >= T(0.6) else _angulo_a(self.CHISME[0], self.CHISME[1])
            self._poner(a, *self.CHISME[0], 0.0, _girar_hacia(a.yaw, hacia, min(1.0, dt * 5)), 0.0)
            sube = _suave((t - T(0.7)) / 0.5)
            a.brazos = (0.0, -115.0 * sube) if sube > 0 else None
        if len(self.chismosos) > 1:
            b = self.chismosos[1]
            hacia = 195.0 if t >= T(0.9) else _angulo_a(self.CHISME[1], self.CHISME[0])
            self._poner(b, *self.CHISME[1], 0.0, _girar_hacia(b.yaw, hacia, min(1.0, dt * 4)), 0.0)
        for p, r in zip(self.paseantes, self.r_paseantes):
            p.tiempo += dt
            x, z, s, rumbo, camina = r.en(t)
            self._poner(p, x, z, s, rumbo, camina)
        # la figura que deja la huella
        x, z, s, rumbo, camina = self.r_figura.en(t)
        self.figura.tiempo += dt
        self._poner(self.figura, x, z, s, rumbo, camina)
        # el comerciante, en su puesto; en "compran" levanta un amuleto
        m = self.comerciante
        m.tiempo += dt
        m.x, m.z = self.V
        m.y = altura(*self.V)
        m.yaw, m.anim = self.Y, 0.0
        sube = _suave((t - T(10.0)) / 0.6) * (1.0 if t < T(12.69) else 0.0)
        m.brazos = (6.0 * sube, -150.0 * sube) if sube > 0 else None
        for c, r in zip(self.clientes, self.r_cola):
            c.tiempo += dt
            x, z, s, rumbo, camina = r.en(t)
            self._poner(c, x, z, s, rumbo if camina > 0.02 else _angulo_a((x, z), self.V), camina)
        # el detective
        d = self.detective
        d.tiempo += dt
        if nombre == "desmiente":
            self._poner(d, self.HUELLA[0] + 1.2, self.HUELLA[1] + 0.05, 0.0, -90.0, 0.0)
            self.lupa = (-55.0, 40.0)
        elif nombre in ("anochece", "nunca"):
            self._poner(d, *self.CALLE, 0.0, 180.0, 0.0)
            self.lupa = (-95.0 * _suave((t - T(17.3)) / 0.6), 0.0)
        else:
            # frente a su casa: levanta la lupa y niega despacio con la cabeza ("no crees")
            no = 0.0
            if T(3.55) <= t < T(4.6):
                no = 12.0 * math.sin((t - T(3.55)) * 2 * math.pi * 1.6) * (1 - (t - T(3.55)) / 1.05)
            self._poner(d, *self.PUERTA, 0.0, 90.0 + no, 0.0)
            self.lupa = (-95.0 * _suave((t - T(3.9)) / 0.6), 0.0)
        d.brazos = (0.0, self.lupa[0]) if self.lupa[0] < -1 else None
        # la Bestia: el rumor la muestra sobre la muralla; al final intenta asomar y se hunde en la noche
        if nombre == "acecha":
            self.bestia_k = 1.0
        elif nombre == "nunca":
            self.bestia_k = 0.55 * _suave((t - T(17.4)) / 0.6) * (1 - _suave((t - T(18.0)) / 0.9))
        else:
            self.bestia_k = 0.0

    def actores(self):
        gente = [self.comerciante, self.detective] + self.chismosos + self.paseantes + self.clientes
        if self.plano()[0] == "alguien":
            gente.append(self.figura)
        return gente

    def encuadre(self, nombre, u, lineal):
        if nombre == "rumor":
            (ax, az), (bx, bz) = self.CHISME
            mx, mz = (ax + bx) / 2, (az + bz) / 2
            h = altura(mx, mz)
            ojo = _mezcla((mx + 0.5, h + 1.75, mz - 3.7), (mx + 0.35, h + 1.65, mz - 3.0), u)
            return ojo, (mx, h + 1.45, mz), 0.85
        if nombre == "acecha":
            # tras los hombros de la Bestia: la aldea a sus pies
            hb = altura(*BESTIA_EN)
            ojo = _mezcla((4.5, hb + 15.5, -45.0), (3.6, hb + 14.8, -43.8), u)
            return ojo, (0.0, 1.0, 2.0), 1.0
        if nombre == "detective":
            # a contraluz: el sol bajo detrás de su casa
            x, z = self.PUERTA
            h = altura(x, z)
            ojo = _mezcla((x + 4.0, h + 1.45, z + 1.1), (x + 3.0, h + 1.5, z + 0.8), u)
            return ojo, (x, h + 1.6, z), 0.85
        if nombre == "alguien":
            # desde el borde del camino: la figura se aleja y deja la huella atrás
            p = self.figura
            h = altura(-19.5, 1.8)
            ojo = _mezcla((-18.6, h + 0.9, 2.0), (-19.4, h + 0.85, 1.7), u)
            return ojo, (p.x - 0.6, altura(p.x, p.z) + 0.9, p.z), 0.9
        if nombre == "cuernos":
            x, z = self.CUERNO
            h = altura(x, z)
            ojo = _mezcla((x - 2.7, h + 0.8, z - 2.0), (x - 2.35, h + 0.85, z - 1.75), u)
            return ojo, (x + 0.1, h + 1.3, z), 0.85
        if nombre == "vallas":
            x, z = self.VALLA
            h = altura(x, z)
            ang = math.radians(205 - 35 * u)
            return (x + math.sin(ang) * 3.6, h + 1.3, z + math.cos(ang) * 3.6), (x, h + 0.45, z), 0.9
        if nombre == "compran":
            hv = altura(*self.V)
            p = self.junto(6.6 - 1.0 * lineal, 0.2)
            return (p[0], hv + 2.05, p[1]), (self.V[0], hv + 1.65, self.V[1]), 0.95
        if nombre == "desmiente":
            x, z = self.HUELLA
            h = altura(x, z)
            ojo = _mezcla((x + 0.3, h + 1.75, z + 4.2), (x + 0.4, h + 1.65, z + 3.6), u)
            return ojo, (x + 0.6, h + 0.95, z), 0.9
        if nombre == "anochece":
            # la aldea desde lo alto mientras el sol se pone por el oeste
            return _mezcla((30.0, 13.0, -16.0), (26.0, 12.0, -9.0), u), (-14.0, 6.5, 8.0), 1.0
        # "nunca": la puerta norte de noche; el detective, de espaldas, vigila
        hv = altura(*self.CALLE)
        ojo = _mezcla((2.9, hv + 1.25, -15.4), (2.6, hv + 1.35, -16.6), u)
        return ojo, (0.5, altura(*BESTIA_EN) + 7.0, BESTIA_EN[1]), 0.9

    def escena_3d(self, tiempo):
        t, T = self.t, self.T
        # las pistas falsas (la huella aparece cuando la dejan)
        if t >= T(5.80):
            self._objeto("pista_huella", *self.HUELLA, 90.0)
        self._objeto("pista_aullido", *self.CUERNO, -115.0)
        self._objeto("pista_destrozo", *self.VALLA, 0.0)
        if t >= T(14.05) and self.plano()[0] == "desmiente":     # la marca roja del juego: pista desmentida
            self._objeto("marca_falsa", *self.HUELLA, 0.0, 0.2 + 0.3 * math.sin(tiempo * 3))
        # la lupa en la mano del detective
        if self.lupa[0] < -1:
            d = self.detective
            ang, inclina = self.lupa
            glPushMatrix()
            glTranslatef(d.x, d.y, d.z)
            glRotatef(d.yaw, 0, 1, 0)
            glScalef(d.escala, d.escala, d.escala)
            glTranslatef(*_mano(ang))
            glRotatef(inclina, 1, 0, 0)
            modelo.cargar("acc_lupa", self.tex).dibujar(d.tintes)
            glPopMatrix()
        if self.comerciante.brazos:
            self._amuleto(self.comerciante, tiempo)
        if self.bestia_k > 0:
            self._bestia(self.bestia_k, tiempo)


INTROS = {"comerciante": IntroComerciante, "detective": IntroDetective}
