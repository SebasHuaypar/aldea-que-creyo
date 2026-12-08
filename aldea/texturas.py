"""Texturas pixel art generadas por código (no hacen falta archivos de imagen).

Cada función devuelve un arreglo numpy (alto, ancho, canales) con valores 0-255.
La clase Texturas las sube a la tarjeta gráfica y guarda los identificadores.
"""
import numpy as np
from OpenGL.GL import (
    glGenTextures, glBindTexture, glTexParameteri, glPixelStorei, glTexEnvi,
    GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_MIN_FILTER, GL_NEAREST, GL_NEAREST_MIPMAP_LINEAR, GL_REPEAT,
    GL_CLAMP_TO_EDGE, GL_UNPACK_ALIGNMENT, GL_RGB, GL_RGBA, GL_UNSIGNED_BYTE,
    GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE,
)
from OpenGL.GLU import gluBuild2DMipmaps


def _azar(semilla):
    return np.random.default_rng(semilla)


def _de_paleta(paleta, indices):
    return np.array(paleta, dtype=np.uint8)[indices]


def pasto():
    r, n = _azar(1), 32
    paleta = [(70, 145, 42), (88, 168, 50), (104, 184, 60), (122, 198, 74)]
    img = _de_paleta(paleta, r.choice(4, size=(n, n), p=[.22, .36, .28, .14]))
    for _ in range(46):  # briznas de pasto
        x, y = int(r.integers(0, n)), int(r.integers(0, n))
        for k in range(3):
            img[(y + k) % n, x] = paleta[3] if k == 0 else paleta[0]
    return img


def tierra():
    r, n = _azar(2), 32
    paleta = [(204, 160, 118), (190, 144, 102), (174, 130, 92), (214, 172, 130)]
    img = _de_paleta(paleta, r.choice(4, size=(n, n), p=[.3, .3, .25, .15]))
    for _ in range(26):  # piedritas
        x, y = int(r.integers(0, n)), int(r.integers(0, n))
        img[y, x] = (140, 106, 76)
        img[y, (x + 1) % n] = (150, 114, 82)
    return img


def madera():
    """Tablones horizontales, como una cabaña de troncos."""
    r, n = _azar(3), 32
    img = np.zeros((n, n, 3), dtype=np.uint8)
    for fila in range(4):
        base = np.array([150, 100, 58]) + r.integers(-10, 11)
        for y in range(8):
            for x in range(n):
                v = base + r.integers(-7, 8)
                if y == 7:
                    v = base * 0.62
                elif y == 0:
                    v = base * 1.08
                img[fila * 8 + y, x] = np.clip(v, 0, 255)
        for _ in range(8):  # vetas
            x = int(r.integers(0, n - 5))
            img[fila * 8 + int(r.integers(1, 6)), x:x + 5] = (base * 0.85).astype(np.uint8)
    return img


def techo():
    """Tejas rojas desfasadas por filas."""
    r, n = _azar(4), 32
    img = np.zeros((n, n, 3), dtype=np.uint8)
    brillo = {}
    for y in range(n):
        fila, v = divmod(y, 8)
        desfase = 0 if fila % 2 == 0 else 8
        for x in range(n):
            u = (x + desfase) % 16
            idx = ((x + desfase) // 16, fila)
            if idx not in brillo:
                brillo[idx] = int(r.integers(-14, 15))
            c = np.array([192, 62, 52]) + brillo[idx]
            if v == 7:
                c = c * 0.62
            elif v == 0:
                c = c * 1.14
            if u == 0:
                c = c * 0.8
            img[y, x] = np.clip(c, 0, 255)
    return img


def piedra():
    r, n = _azar(5), 32
    img = np.zeros((n, n, 3), dtype=np.uint8)
    brillo = {}
    for y in range(n):
        fila, v = divmod(y, 8)
        desfase = 0 if fila % 2 == 0 else 8
        for x in range(n):
            u = (x + desfase) % 16
            idx = ((x + desfase) // 16, fila)
            if idx not in brillo:
                brillo[idx] = int(r.integers(-18, 19))
            c = np.array([142, 144, 154]) + brillo[idx] + r.integers(-4, 5)
            if v == 7 or u == 15:
                c = np.array([84, 86, 98])
            elif v == 0:
                c = c * 1.1
            img[y, x] = np.clip(c, 0, 255)
    return img


def corteza():
    r, n = _azar(6), 32
    niveles = [(92, 58, 34), (108, 70, 42), (124, 82, 50), (80, 50, 30)]
    columnas = r.choice(4, size=n)
    img = np.zeros((n, n, 3), dtype=np.uint8)
    for x in range(n):
        for y in range(n):
            img[y, x] = niveles[int(columnas[x])]
    for _ in range(40):
        img[int(r.integers(0, n)), int(r.integers(0, n))] = (60, 38, 22)
    return img


def hojas():
    r = _azar(7)
    paleta = [(28, 92, 48), (36, 110, 56), (46, 128, 62), (22, 78, 42)]
    chico = _de_paleta(paleta, r.choice(4, size=(16, 16), p=[.3, .3, .2, .2]))
    return np.kron(chico, np.ones((2, 2, 1), dtype=np.uint8))


def hierba():
    """Mata de pasto con transparencia (RGBA 16x16)."""
    r, n = _azar(8), 16
    img = np.zeros((n, n, 4), dtype=np.uint8)
    verdes = [(84, 170, 52), (104, 190, 62), (64, 140, 44)]
    for bx in (2, 5, 8, 11, 13):
        alto = int(r.integers(8, 15))
        inclina = int(r.integers(-1, 2))
        for k in range(alto):
            x = int(np.clip(bx + (k * inclina) // 4, 0, n - 1))
            y = n - 1 - k
            img[y, x] = (*verdes[k * 3 // alto], 255)
    return img


def paja():
    """Paja de techo y heno: vetas verticales con amarres horizontales."""
    r, n = _azar(9), 32
    paleta = [(214, 178, 84), (196, 160, 70), (228, 198, 112), (170, 134, 58)]
    columnas = r.choice(4, size=n)
    img = np.zeros((n, n, 3), dtype=np.uint8)
    for x in range(n):
        for y in range(n):
            c = columnas[x] if r.random() < 0.7 else r.integers(0, 4)
            img[y, x] = paleta[int(c)]
    for y in (7, 15, 23, 31):  # amarres
        img[y, :] = (140, 108, 44)
    return img


def abedul():
    """Corteza blanca con marcas oscuras (abedul)."""
    r, n = _azar(10), 32
    img = np.full((n, n, 3), (232, 230, 222), dtype=np.uint8)
    for _ in range(26):
        y, x = int(r.integers(0, n)), int(r.integers(0, n - 6))
        largo = int(r.integers(3, 7))
        img[y, x:x + largo] = (44, 42, 40)
    for _ in range(30):
        img[int(r.integers(0, n)), int(r.integers(0, n))] = (190, 188, 180)
    return img


class Texturas:
    """Sube todas las texturas a la GPU. Requiere un contexto OpenGL activo."""

    def __init__(self):
        self.pasto = self._subir(pasto())
        self.tierra = self._subir(tierra())
        self.madera = self._subir(madera())
        self.techo = self._subir(techo())
        self.piedra = self._subir(piedra())
        self.corteza = self._subir(corteza())
        self.hojas = self._subir(hojas())
        self.paja = self._subir(paja())
        self.abedul = self._subir(abedul())
        self.hierba = self._subir(hierba(), repetir=False, mipmaps=False)

    @staticmethod
    def _subir(arreglo, repetir=True, mipmaps=True):
        alto, ancho, canales = arreglo.shape
        tex = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, tex)
        glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
        modo = GL_REPEAT if repetir else GL_CLAMP_TO_EDGE
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, modo)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, modo)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)  # look pixel art
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER,
                        GL_NEAREST_MIPMAP_LINEAR if mipmaps else GL_NEAREST)
        glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)
        formato = GL_RGBA if canales == 4 else GL_RGB
        datos = np.ascontiguousarray(arreglo).tobytes()
        if mipmaps:
            gluBuild2DMipmaps(GL_TEXTURE_2D, canales, ancho, alto, formato,
                              GL_UNSIGNED_BYTE, datos)
        else:
            from OpenGL.GL import glTexImage2D
            glTexImage2D(GL_TEXTURE_2D, 0, formato, ancho, alto, 0, formato,
                         GL_UNSIGNED_BYTE, datos)
        return tex
