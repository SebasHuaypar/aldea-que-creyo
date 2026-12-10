"""Interfaz 2D: menú, HUD, minimapa, burbujas de los aldeanos y pantallas finales."""
import math
import pygame
from OpenGL.GL import (
    glBindTexture, glGenTextures, glTexParameteri, glTexImage2D, glColor4f, glColor3f, glBegin, glEnd,
    glVertex2f, glTexCoord2f, glOrtho, glPushMatrix, glPopMatrix, glMatrixMode, glLoadIdentity,
    glEnable, glDisable, glBlendFunc, glGetDoublev, glGetIntegerv,
    GL_TEXTURE_2D, GL_PROJECTION, GL_MODELVIEW, GL_DEPTH_TEST, GL_LIGHTING, GL_FOG, GL_BLEND,
    GL_SRC_ALPHA, GL_ONE, GL_ONE_MINUS_SRC_ALPHA, GL_QUADS, GL_TRIANGLES, GL_TRIANGLE_FAN, GL_QUAD_STRIP,
    GL_LINE_LOOP, GL_LINES,
    GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER, GL_LINEAR, GL_RGBA, GL_UNSIGNED_BYTE,
    GL_MODELVIEW_MATRIX, GL_PROJECTION_MATRIX, GL_VIEWPORT,
)
from OpenGL.GLU import gluProject
from .config import ANCHO, ALTO
from . import audio, guion, reglas, ronda
from .camaras import NOMBRES
from .mundo import altura
from .ajustes import A

COLOR_PISTA = {"huella": (0.65, 0.45, 0.25), "ofrenda": (0.9, 0.8, 0.3), "destrozo": (0.8, 0.5, 0.5)}
COLOR_RECURSO = {"troncos": (0.6, 0.4, 0.2), "huesos": (0.95, 0.95, 0.85), "barro": (0.45, 0.3, 0.15)}
CLARO_RECURSO = {"troncos": (0.95, 0.62, 0.3), "huesos": (0.95, 0.95, 0.88), "barro": (0.78, 0.55, 0.35)}
TECLA_PISTA = (("Z", "huella"), ("X", "ofrenda"), ("V", "destrozo"))


def unidades(k, n):
    """'1 tronco', '2 troncos', '1 barro'..."""
    return f"{n} {k[:-1] if n == 1 and k.endswith('s') else k}"


class Texto:
    """Texto de pantalla: se renderiza con pygame.font y se sube como textura."""

    def __init__(self, fuente):
        self.fuente = fuente
        self.cache = {}

    def _textura(self, texto):
        if texto in self.cache:
            return self.cache[texto]
        sup = self.fuente.render(texto or " ", True, (255, 255, 255))
        datos = pygame.image.tostring(sup, "RGBA", True)
        tex = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, tex)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, sup.get_width(), sup.get_height(), 0,
                     GL_RGBA, GL_UNSIGNED_BYTE, datos)
        self.cache[texto] = (tex, sup.get_width(), sup.get_height())
        return self.cache[texto]

    def ancho(self, texto):
        return self._textura(texto)[1]

    def dibujar(self, texto, x, y, color=(1, 1, 1, 1), sombra=True):
        tex, w, h = self._textura(texto)
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, tex)
        for (dx, dy, col) in (((2, 2, (0, 0, 0, 0.75)),) if sombra else ()) + ((0, 0, color),):
            glColor4f(*(col if len(col) == 4 else (*col, 1)))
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

    def centrado(self, texto, cx, y, color=(1, 1, 1, 1), sombra=True):
        self.dibujar(texto, cx - self.ancho(texto) / 2, y, color, sombra)


def rect(x, y, w, h, color):
    glDisable(GL_TEXTURE_2D)
    glColor4f(*(color if len(color) == 4 else (*color, 1)))
    glBegin(GL_QUADS)
    glVertex2f(x, y)
    glVertex2f(x + w, y)
    glVertex2f(x + w, y + h)
    glVertex2f(x, y + h)
    glEnd()


def barra(x, y, w, h, frac, color, fondo=(0, 0, 0, 0.55)):
    rect(x - 2, y - 2, w + 4, h + 4, fondo)
    rect(x, y, w * max(0.0, min(1.0, frac)), h, color)


def rrect(x, y, w, h, r, color):
    """Rectángulo con esquinas redondeadas."""
    r = max(0.0, min(r, w / 2, h / 2))
    rect(x + r, y, w - 2 * r, h, color)
    rect(x, y + r, r, h - 2 * r, color)
    rect(x + w - r, y + r, r, h - 2 * r, color)
    for cx, cy, a0 in ((x + r, y + r, 180), (x + w - r, y + r, 270), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90)):
        glBegin(GL_TRIANGLE_FAN)
        glVertex2f(cx, cy)
        for i in range(9):
            a = math.radians(a0 + 90 * i / 8)
            glVertex2f(cx + r * math.cos(a), cy + r * math.sin(a))
        glEnd()


def tarjeta(x, y, w, h, r=14, fondo=(0.07, 0.08, 0.11, 0.86), borde=None):
    """Tarjeta de interfaz: sombra suave, fondo opaco (legible sobre el cielo) y borde opcional."""
    rrect(x - 1, y + 3, w + 2, h + 2, r + 1, (0, 0, 0, 0.25))
    if borde:
        rrect(x - 1, y - 1, w + 2, h + 2, r + 1, borde)
    rrect(x, y, w, h, r, fondo)


def arco(cx, cy, r, grosor, frac, color, n=40):
    """Anillo parcial (temporizador circular), empieza arriba y gira en sentido horario."""
    glDisable(GL_TEXTURE_2D)
    glColor4f(*color)
    glBegin(GL_QUAD_STRIP)
    for i in range(int(n * max(0.0, min(1.0, frac))) + 1):
        a = -math.pi / 2 + 2 * math.pi * i / n
        glVertex2f(cx + (r - grosor) * math.cos(a), cy + (r - grosor) * math.sin(a))
        glVertex2f(cx + r * math.cos(a), cy + r * math.sin(a))
    glEnd()


def _suave01(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def _rebote(u):
    """De 0 a 1, pasándose un poco al final y volviendo: algo que llega con impulso."""
    u = max(0.0, min(1.0, u)) - 1.0
    return 1.0 + 2.70158 * u ** 3 + 1.70158 * u ** 2


def _azar(i, k=0):
    """Un número fijo entre 0 y 1 para la partícula i (las monedas del remate se calculan sin guardar estado)."""
    v = math.sin(i * 12.9898 + k * 78.233) * 43758.5453
    return v - math.floor(v)


def circulo(cx, cy, r, color, n=18):
    glDisable(GL_TEXTURE_2D)
    glColor4f(*(color if len(color) == 4 else (*color, 1)))
    glBegin(GL_TRIANGLE_FAN)
    glVertex2f(cx, cy)
    for i in range(n + 1):
        a = 6.2832 * i / n
        glVertex2f(cx + r * math.cos(a), cy + r * math.sin(a))
    glEnd()


def panel(x, y, w, h, acento=(1, 1, 1), alpha=0.66):
    """Fondo de los cuadros: tarjeta oscura de esquinas redondeadas (legible sobre cielo y pasto)."""
    rrect(x - 1, y + 3, w + 2, h + 2, 13, (0, 0, 0, 0.22))
    rrect(x, y, w, h, 12, (0.07, 0.08, 0.11, min(0.9, 0.5 + 0.4 * alpha)))


def icono_fase(nombre, cx, cy, r, a=1.0):
    """Icono pequeño de cada fase del día: luna, sol, atardecer, gente en la plaza."""
    if nombre == "noche":
        circulo(cx, cy, r, (0.85, 0.9, 1.0, a))
        circulo(cx + r * 0.55, cy - r * 0.35, r * 0.85, (0.12, 0.14, 0.3, a))
    elif nombre == "manana":
        glDisable(GL_TEXTURE_2D)
        glColor4f(1.0, 0.85, 0.3, a)
        glBegin(GL_LINES)
        for k in range(8):
            ang = k * math.pi / 4
            glVertex2f(cx + math.cos(ang) * r * 1.15, cy + math.sin(ang) * r * 1.15)
            glVertex2f(cx + math.cos(ang) * r * 1.7, cy + math.sin(ang) * r * 1.7)
        glEnd()
        circulo(cx, cy, r, (1.0, 0.85, 0.3, a))
    elif nombre == "regreso":
        circulo(cx, cy, r, (1.0, 0.55, 0.25, a))
        rect(cx - r * 1.6, cy + r * 0.25, r * 3.2, r * 1.2, (0.12, 0.1, 0.12, a))
    else:
        for k in (-1, 0, 1):
            circulo(cx + k * r * 0.95, cy + (0 if k else -r * 0.3), r * 0.5, (0.7, 0.8, 1.0, a), 10)


class Interfaz:
    def __init__(self):
        self.chico = Texto(pygame.font.SysFont("segoeui,arial", 16))
        self.medio = Texto(pygame.font.SysFont("segoeui,arial", 22, bold=True))
        self.grande = Texto(pygame.font.SysFont("segoeui,arial", 54, bold=True))
        self.mini = Texto(pygame.font.SysFont("segoeui,arial", 13, bold=True))
        self.cifra = Texto(pygame.font.SysFont("segoeui,arial", 28, bold=True))
        self.pensar = Texto(pygame.font.SysFont("segoeuisemibold,segoeui,arial", 21, italic=True))
        self._ops = []               # rectángulos de las opciones del quiz (para el clic)
        self.matrices = None
        self.tick = 0.0
        self.flotantes = []          # textos que suben desde un punto del mundo: [texto, x, y, z, nacido, color]
        self._tex_mascara = None     # lo que se ve desde dentro de la máscara (se crea la primera vez)
        self._cred, self._cred_golpe = None, -9.0     # para que la vela de la credibilidad reaccione al bajar
        self._velas_out = {}         # detective: cuándo se apagó cada una de sus tres velas (para el humo)
        self._inv = None             # inventario del cuadro anterior (para el +1 al recoger)
        self._destello = {}          # insumo -> cuándo subió (la fila del panel brilla)

    # ------------------------------------------------------------------ proyección de burbujas
    def guardar_matrices(self):
        self.matrices = (glGetDoublev(GL_MODELVIEW_MATRIX), glGetDoublev(GL_PROJECTION_MATRIX),
                         glGetIntegerv(GL_VIEWPORT))

    def proyectar(self, x, y, z):
        if self.matrices is None:
            return None
        try:
            sx, sy, sz = gluProject(x, y, z, *self.matrices)
        except Exception:
            return None
        if sz > 1.0 or sz < 0.0:
            return None
        vp = self.matrices[2]                # la interfaz se dibuja en 1280x720 aunque la ventana mida otra cosa
        return (sx - vp[0]) * ANCHO / vp[2], ALTO - (sy - vp[1]) * ALTO / vp[3]

    # ------------------------------------------------------------------ marco 2D
    def inicio(self):
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, ANCHO, ALTO, 0, -1, 1)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_LIGHTING)
        glDisable(GL_FOG)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    def fin(self):
        glDisable(GL_BLEND)
        glEnable(GL_FOG)
        glEnable(GL_LIGHTING)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_TEXTURE_2D)
        glColor3f(1, 1, 1)
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)

    # ------------------------------------------------------------------ burbujas
    def burbujas(self, aldeanos, partida=None):
        for a in aldeanos:
            texto, t = a.burbuja
            if t <= 0 or not texto:
                continue
            p = self.proyectar(a.x, a.y + 2.15 * a.escala, a.z)
            if p is None:
                continue
            w = self.chico.ancho(texto) + 16
            rect(p[0] - w / 2, p[1] - 30, w, 26, (1, 1, 1, 0.92))
            self.chico.dibujar(texto, p[0] - w / 2 + 8, p[1] - 28, (0.1, 0.1, 0.15, 1), sombra=False)
        if partida is not None:
            for a in aldeanos:                    # marca de convencido sobre la cabeza
                if a.convencido:
                    p = self.proyectar(a.x, a.y + 2.3 * a.escala, a.z)
                    if p and a.burbuja[1] <= 0:
                        self.medio.centrado("!", p[0], p[1] - 24, (1.0, 0.35, 0.25, 1))

    def etiquetas(self, partida):
        """Barras de análisis sobre pistas y marcas de nombre del detective/comerciante IA."""
        for p in partida.pistas:
            if p.progreso > 0 and not p.falsa:
                s = self.proyectar(p.x, p.y + 1.4, p.z)
                if s:
                    barra(s[0] - 30, s[1], 60, 8, p.progreso, (0.4, 0.8, 1.0))
                    self.chico.centrado("analizando...", s[0], s[1] + 8, (0.8, 0.95, 1, 1))

    # ------------------------------------------------------------------ minimapa
    def minimapa(self, partida, camaras_yaw):
        r = 78
        cx, cy = ANCHO - r - 16, ALTO - r - 16
        radio_m = 52.0
        escala = r / radio_m
        j = partida.jugador
        circulo(cx, cy, r + 3, (0, 0, 0, 0.55), 40)
        circulo(cx, cy, r, (0.15, 0.30, 0.15, 0.78), 40)

        def pt(x, z):
            return cx + (x - j.x) * escala, cy + (z - j.z) * escala

        def dentro(sx, sy):
            return (sx - cx) ** 2 + (sy - cy) ** 2 < (r - 3) ** 2
        # caminos
        for (px, pz) in partida.mundo.puntos_camino[::3]:
            sx, sy = pt(px, pz)
            if dentro(sx, sy):
                rect(sx - 1.2, sy - 1.2, 2.4, 2.4, (0.75, 0.6, 0.4, 0.8))
        rotas = partida.rotas()
        for i, (x, y, z, yaw, _) in enumerate(partida.mundo.vallas):
            sx, sy = pt(x, z)
            if dentro(sx, sy):
                rect(sx - 1.1, sy - 1.1, 2.2, 2.2, (1.0, 0.3, 0.25, 1) if i in rotas else (0.5, 0.34, 0.2, 0.95))
        # lugares de trabajo y entradas
        for nombre, s in partida.mundo.sitios.items():
            sx, sy = pt(s["x"], s["z"])
            if dentro(sx, sy):
                rect(sx - 5, sy - 5, 10, 10, (0.35, 0.5, 0.75, 0.9))
        if partida.fase_dia() == "manana":
            for (ex, ez) in partida.mundo.entradas:
                sx, sy = pt(ex, ez)
                if dentro(sx, sy):
                    circulo(sx, sy, 5, (1.0, 0.85, 0.3, 0.9), 10)
        for c in partida.mundo.casas:
            sx, sy = pt(c["x"], c["z"])
            if dentro(sx, sy):
                rect(sx - 3, sy - 3, 6, 6, (0.55, 0.38, 0.2, 0.95))
        if partida.rol == "detective":
            for p in partida.activas():
                if p.revelada:
                    sx, sy = pt(p.x, p.z)
                    if dentro(sx, sy):
                        circulo(sx, sy, 4, (1, 0.25, 0.25, 0.95))
        else:
            for p in partida.activas():
                sx, sy = pt(p.x, p.z)
                if dentro(sx, sy):
                    circulo(sx, sy, 3.5, (*COLOR_PISTA[p.tipo], 1), 8)
        if partida.rol == "comerciante":
            for rc in partida.recursos:
                if rc.activo:
                    sx, sy = pt(rc.x, rc.z)
                    if dentro(sx, sy):
                        circulo(sx, sy, 3.2, (*COLOR_RECURSO[rc.tipo], 1), 8)
        for a in partida.visibles():
            sx, sy = pt(a.x, a.z)
            if dentro(sx, sy):
                if a.ronda is not None:                 # chismoso de ronda: naranja, como su antorcha
                    circulo(sx, sy, 4, (1.0, 0.55, 0.15, 1), 10)
                    continue
                col = (1.0, 0.3, 0.25, 1) if a.convencido else ((1, 0.85, 0.3, 1) if a.vistas_ids else (0.85, 0.85, 0.85, 1))
                circulo(sx, sy, 3, col, 8)
        sx, sy = pt(partida.ia.x, partida.ia.z)
        if dentro(sx, sy) and not partida.ia_dormido:           # de noche el detective rival duerme en su casa
            circulo(sx, sy, 4, (0.3, 0.55, 1.0, 1), 10)
        # objetivo (si está fuera del mapa, se marca en el borde)
        txt, dest = partida.objetivo()
        if dest:
            sx, sy = pt(*dest)
            d = math.hypot(sx - cx, sy - cy)
            if d > r - 6:
                sx, sy = cx + (sx - cx) / d * (r - 6), cy + (sy - cy) / d * (r - 6)
            circulo(sx, sy, 5, (0.3, 0.95, 1.0, 1), 12)
        circulo(cx, cy, 4.5, (1, 1, 1, 1), 10)
        a = math.radians(j.yaw)
        glColor4f(1, 1, 1, 1)
        glBegin(GL_LINE_LOOP)
        glVertex2f(cx + math.sin(a) * 10, cy + math.cos(a) * 10)
        glVertex2f(cx + math.sin(a + 2.5) * 4, cy + math.cos(a + 2.5) * 4)
        glVertex2f(cx + math.sin(a - 2.5) * 4, cy + math.cos(a - 2.5) * 4)
        glEnd()

    FASE_NOMBRE = {"noche": ("Noche", "los aldeanos duermen"), "manana": ("Mañana", "salen a trabajar"),
                   "regreso": ("Tarde", "vuelven por los caminos"), "plaza": ("Anochecer", "se reúnen en la plaza")}
    FASE_COLOR = {"noche": (0.55, 0.65, 1.0), "manana": (1.0, 0.85, 0.4), "regreso": (1.0, 0.62, 0.32), "plaza": (0.7, 0.6, 1.0)}

    def objetivo(self, partida, camaras):
        """Tarjeta superior central, mínima: momento del día y una sola línea con lo que toca hacer."""
        texto, destino = partida.objetivo()
        fase = partida.fase_dia()
        col = self.FASE_COLOR[fase]
        texto = self._acortar(texto, 520)          # 520 + 110 cabe entre las tarjetas de los lados
        w = max(300, self.chico.ancho(texto) + (110 if destino else 56))
        x0 = ANCHO / 2 - w / 2
        tarjeta(x0, 12, w, 68, 16)
        nombre = f"{self.FASE_NOMBRE[fase][0].upper()}  ·  DÍA {partida.ronda}/{reglas.RONDAS}"
        icono_fase(fase, x0 + 24, 29, 5)
        self.mini.dibujar(nombre, x0 + 36, 21, (*col, 1))
        # jornada: línea fina con el momento actual
        bx = x0 + 52 + self.mini.ancho(nombre)
        bw = x0 + w - 20 - bx
        f = min(1.0, partida.t / reglas.RONDA_SEG)
        rrect(bx, 27, bw, 3, 1.5, (1, 1, 1, 0.12))
        rrect(bx, 27, max(3.0, bw * f), 3, 1.5, (*col, 0.9))
        self.chico.dibujar(texto, x0 + 20, 44, (1, 1, 1, 0.95))
        if destino:
            j = partida.jugador
            fx, fz = camaras.rumbo()
            dist = math.hypot(destino[0] - j.x, destino[1] - j.z)
            guia = partida.paso_guia(destino) or destino
            tx, tz = guia[0] - j.x, guia[1] - j.z
            ang = math.atan2(-fz * tx + fx * tz, fx * tx + fz * tz)
            ax, ay = x0 + w - 30, 54
            glDisable(GL_TEXTURE_2D)
            glColor4f(0.45, 0.95, 1.0, 1)
            glBegin(GL_TRIANGLE_FAN)
            glVertex2f(ax + math.sin(ang) * 10, ay - math.cos(ang) * 10)
            glVertex2f(ax + math.sin(ang + 2.5) * 7, ay - math.cos(ang + 2.5) * 7)
            glVertex2f(ax, ay)
            glVertex2f(ax + math.sin(ang - 2.5) * 7, ay - math.cos(ang - 2.5) * 7)
            glEnd()
            d = f"{dist:.0f} m"
            self.mini.dibujar(d, ax - 16 - self.mini.ancho(d), 47, (0.6, 0.95, 1, 0.85))

    def _acortar(self, texto, limite):
        """Recorta el objetivo si no cabe. El rodeo del final («· rodea la casa») queda entero, porque es lo que
        dice por dónde ir: se recorta lo de antes. Se mide sin crear texturas y se recuerda el resultado."""
        cortes = self.__dict__.setdefault("_cortes", {})
        if texto not in cortes:
            medir = lambda t: self.chico.fuente.size(t or " ")[0]
            corto = texto
            if medir(texto) > limite:
                cabeza, sep, cola = texto.rpartition("  ·  ")
                if not sep or medir(sep + cola) > limite / 2:
                    cabeza, sep, cola = texto, "", ""
                while cabeza and medir(cabeza.rstrip() + "…" + sep + cola) > limite:
                    cabeza = cabeza[:-1]
                corto = cabeza.rstrip() + "…" + sep + cola
            if len(cortes) > 300:
                cortes.clear()
            cortes[texto] = corto
        return cortes[texto]

    def etiquetas_aldeanos(self, partida, camaras):
        """Nombre y personalidad sobre cada aldeano cercano, y un icono de lo que puedes hacer con él, que se ve
        de más lejos (moneda: quiere comprar · globo: falta contarle el chisme · ?: sin interrogar)."""
        j = partida.jugador
        mer = partida.rol == "comerciante"
        listos = {id(a) for a in partida.clientes_listos()} if mer else set()
        chisme = {id(a) for a in partida.sin_chisme()} if mer else set()
        for a in partida.visibles():
            d2 = (a.x - j.x) ** 2 + (a.z - j.z) ** 2
            if d2 > 45 * 45 or a.burbuja[1] > 0:
                continue
            p = self.proyectar(a.x, a.y + a.hs + 2.1 * a.escala, a.z)
            if not p:
                continue
            icono = None
            if mer and id(a) in listos:
                icono = "compra"
            elif id(a) in chisme:
                icono = "chisme"
            elif not mer and not a.interrogado:
                icono = "pregunta"
            if d2 <= 20 * 20:
                col = (1.0, 0.4, 0.3, 1) if a.convencido else ((1, 0.9, 0.4, 1) if a.vistas_ids else (0.9, 0.9, 0.9, 0.95))
                self.chico.centrado(f"{a.nombre} · {a.personalidad}", p[0], p[1] - 22, col)
                if icono:
                    self._icono_aldeano(p[0], p[1] - 40, icono)
            elif icono:
                self._icono_aldeano(p[0], p[1] - 14, icono)

    DURACION_NARRACION = 19.0

    def subtitulos(self, partida):
        """Historia del rol como subtítulos mientras suena el narrador; el jugador ya puede moverse."""
        if partida.narracion_saltada:
            return
        textos = [t.format(deuda=reglas.DEUDA) for t, col in guion.INTRO[partida.rol][:3]]
        total = sum(len(t) for t in textos)
        t0, ahora = 0.0, partida.reloj
        for texto in textos:
            dur = self.DURACION_NARRACION * len(texto) / total
            if t0 <= ahora < t0 + dur + 0.4:
                a = min(1.0, (ahora - t0) / 0.5, (t0 + dur + 0.4 - ahora) / 0.5)
                ancho = self.medio.ancho(texto) + 40
                rrect(ANCHO / 2 - ancho / 2, ALTO - 250, ancho, 44, 22, (0.05, 0.06, 0.09, 0.6 * max(0.0, a)))
                self.medio.centrado(texto, ANCHO / 2, ALTO - 242, (1, 1, 1, max(0.0, a)))
                self.chico.centrado("Enter: saltar la narración", ANCHO / 2, ALTO - 202, (1, 1, 1, 0.6))
                return
            t0 += dur
        partida.narracion_saltada = True

    def transicion(self, partida):
        """Fundido a negro cuando amanece un nuevo día, con el resumen de la noche anterior."""
        if partida.transicion > 0:
            a = min(1.0, partida.transicion / 1.4)
            rect(0, 0, ANCHO, ALTO, (0, 0, 0, a))
            self.grande.centrado(f"Noche {partida.ronda}", ANCHO / 2, ALTO / 2 - 60, (1, 0.95, 0.8, a))
            if partida.ronda > 1:
                if partida.rol == "comerciante":
                    r = f"Llevas ${partida.dinero} de ${reglas.DEUDA}  ·  {partida.n_convencidos()} aldeanos creen en la Bestia"
                else:
                    r = f"Pistas desmentidas: {partida.desmentidas}/3  ·  {partida.n_convencidos()} aldeanos ya creen en la Bestia"
                self.medio.centrado(r, ANCHO / 2, ALTO / 2 + 20, (1, 1, 1, a))

    # ------------------------------------------------------------------ HUD
    def opcion_bajo(self, raton):
        for i, (x, y, w, h) in enumerate(self._ops):
            if raton and x <= raton[0] <= x + w and y <= raton[1] <= y + h:
                return i
        return None

    def quiz(self, q, raton=None):
        """Análisis de una pista: pregunta y tres respuestas (tecla 1, 2, 3 o clic), con reloj circular."""
        rect(0, 0, ANCHO, ALTO, (0.02, 0.02, 0.04, 0.55))
        acento = {"huella": (0.95, 0.72, 0.4), "ofrenda": (0.75, 0.8, 1.0), "destrozo": (1.0, 0.55, 0.5)}.get(
            q["pista"].tipo, (0.55, 0.9, 1.0))
        w = 760
        preg = self._partir(q["pregunta"], 60)
        h = 128 + 30 * len(preg) + 3 * 62 + (78 if q["resultado"] is not None else 34)
        x0, y0 = ANCHO / 2 - w / 2, max(30, ALTO / 2 - h / 2 - 10)
        tarjeta(x0, y0, w, h, 22, (0.08, 0.09, 0.12, 0.97))
        # cabecera: etiqueta de la pista y reloj
        etq = f"PISTA · {q['pista'].tipo.upper()}"
        rrect(x0 + 32, y0 + 26, self.mini.ancho(etq) + 24, 24, 12, (*acento, 0.18))
        self.mini.dibujar(etq, x0 + 44, y0 + 30, (*acento, 1))
        cx, cy = x0 + w - 52, y0 + 46
        if q["resultado"] is None:
            frac = max(0.0, q["t"] / q["tmax"])
            arco(cx, cy, 22, 4, 1.0, (1, 1, 1, 0.08))
            arco(cx, cy, 22, 4, frac, (1, 0.5, 0.42, 1) if frac < 0.3 else (*acento, 1))
            self.chico.centrado(f"{max(0, int(q['t']) + 1)}", cx, cy - 11, (1, 1, 1, 0.9))
        self.mini.dibujar("¿QUÉ DICE ESTA PISTA?", x0 + 34, y0 + 66, (1, 1, 1, 0.35))
        y = y0 + 88
        for linea in preg:
            self.medio.dibujar(linea, x0 + 34, y, (1, 1, 1, 1))
            y += 30
        y += 14
        self._ops = []
        for n, op in enumerate(q["opciones"]):
            ox, ow, oh = x0 + 30, w - 60, 52
            enc = q["resultado"] is None and raton is not None and ox <= raton[0] <= ox + ow and y <= raton[1] <= y + oh
            fondo, num, col = (1, 1, 1, 0.1 if enc else 0.045), (*acento, 1), (1, 1, 1, 0.95)
            if q["resultado"] is not None:
                if n == q["correcta"]:
                    fondo, num, col = (0.3, 0.85, 0.45, 0.22), (0.45, 1, 0.6, 1), (0.85, 1, 0.88, 1)
                elif n == q["elegido"]:
                    fondo, num, col = (1, 0.35, 0.3, 0.2), (1, 0.5, 0.45, 1), (1, 0.85, 0.82, 1)
                else:
                    fondo, num, col = (1, 1, 1, 0.025), (1, 1, 1, 0.2), (1, 1, 1, 0.35)
            rrect(ox, y, ow, oh, 14, fondo)
            circulo(ox + 30, y + oh / 2, 14, num, 20)
            self.chico.centrado(str(n + 1), ox + 30, y + oh / 2 - 11, (0.06, 0.06, 0.08, 1), sombra=False)
            self.chico.dibujar(op, ox + 58, y + oh / 2 - 11, col)
            self._ops.append((ox, y, ow, oh))
            y += oh + 10
        if q["resultado"] is not None:
            ok = q["resultado"]
            titulo = "¡Bien visto! La pista era falsa." if ok else (
                "Se acabó el tiempo." if q["elegido"] is None else "No era eso.")
            self.medio.dibujar(titulo, x0 + 34, y + 6, (0.55, 1, 0.68, 1) if ok else (1, 0.62, 0.55, 1))
            self.chico.dibujar(q["explica"], x0 + 34, y + 40, (1, 1, 1, 0.7))
        else:
            self.mini.dibujar("ELIGE CON CLIC O CON LAS TECLAS 1, 2, 3", x0 + 34, y + 8, (1, 1, 1, 0.3))

    def sueno(self, p, tiempo):
        """Escena de dormir del detective: pensamientos en el cuarto y fundidos a negro."""
        s = p.sueno
        t = s["t"]
        if p.en_cuarto():
            u = t - 5.2
            frases = guion.PENSAMIENTOS[s["noche"]]
            cabeza = self.proyectar(0.0, 1.45, -2.45) or (ANCHO / 2, ALTO / 2)
            for n, f in enumerate(frases):
                u0, dur = s["pens"][n]          # cuándo empieza y cuánto dura su voz (ver reglas.iniciar_sueno)
                dur += 0.3
                if u0 <= u < u0 + dur:
                    if not s.setdefault("voz", set()) >= {n}:
                        s["voz"].add(n)
                        audio.narrar(f"pensamiento_{s['noche']}_{n + 1}")
                    a = max(0.0, min(1.0, (u - u0) / 0.6, (u0 + dur - u) / 0.6))
                    sube = 8 * (1 - min(1.0, (u - u0) / 0.6))
                    lineas = self._partir(f, 44)
                    w = max(self.pensar.ancho(l) for l in lineas) + 64
                    h = 30 + 28 * len(lineas)
                    cx = max(w / 2 + 20, min(ANCHO - w / 2 - 20, cabeza[0] - 60))
                    cy = max(30.0, cabeza[1] - 150 - h) + sube
                    nube = (0.97, 0.95, 0.9, 0.93 * a)
                    sombra = (0, 0, 0, 0.18 * a)
                    rrect(cx - w / 2 + 3, cy + 5, w, h, h / 2 if len(lineas) == 1 else 28, sombra)
                    rrect(cx - w / 2, cy, w, h, h / 2 if len(lineas) == 1 else 28, nube)
                    # burbujas que bajan hacia la cabeza
                    for k, r in enumerate((10, 7, 4.5)):
                        t_ = (k + 1) / 4.0
                        bx = cx + (cabeza[0] - cx) * t_ * 0.9
                        by = cy + h + (cabeza[1] - 20 - (cy + h)) * t_
                        circulo(bx, by, r, nube, 16)
                    for k, l in enumerate(lineas):
                        self.pensar.centrado(l, cx, cy + 14 + 28 * k, (0.2, 0.18, 0.25, a), sombra=False)
            pos = self.proyectar(0.0, 1.45, -2.45)
            if pos:
                for k in range(3):
                    ph = (tiempo * 0.5 + k / 3.0) % 1.0
                    self.medio.dibujar("z", pos[0] + 16 * k + 10 * ph, pos[1] - 40 * ph - 20 * k,
                                       (0.8, 0.9, 1, 0.9 * math.sin(ph * math.pi)))
        a = p.alfa_sueno()
        if a > 0:
            rect(0, 0, ANCHO, ALTO, (0, 0, 0, a))
            if t < 1.5 and a > 0.4:
                self.grande.centrado(f"Noche {s['ronda']}", ANCHO / 2, ALTO / 2 - 40, (1, 0.95, 0.8, a))
                self.chico.centrado("De noche el detective descansa. El comerciante actúa.", ANCHO / 2, ALTO / 2 + 20, (1, 1, 1, a * 0.8))
            elif p._te() > 14.3 and a > 0.4:
                self.grande.centrado("Amanece", ANCHO / 2, ALTO / 2 - 40, (1, 0.9, 0.6, a))
        self.chico.dibujar("Enter: saltar", ANCHO - 130, 20, (1, 1, 1, 0.35))

    @staticmethod
    def _partir(texto, n):
        lineas, act = [], ""
        for pal in texto.split():
            if len(act) + len(pal) + 1 > n:
                lineas.append(act)
                act = pal
            else:
                act = (act + " " + pal).strip()
        return lineas + [act]

    def lluvia(self, k, t):
        """Líneas de lluvia sobre toda la pantalla (k = intensidad 0..1)."""
        glDisable(GL_TEXTURE_2D)
        glColor4f(0.8, 0.9, 1.0, 0.55 * k)
        glBegin(GL_LINES)
        for n in range(int(170 * k)):
            x = (n * 97.0 + t * 90.0) % (ANCHO + 40) - 20
            y = (n * 53.0 + t * 900.0 * (0.8 + (n % 5) * 0.12)) % (ALTO + 40) - 20
            glVertex2f(x, y)
            glVertex2f(x - 7, y + 24)
        glEnd()

    def tecla(self, letra, x, y, activa=True, w=34):
        """Tecla de contorno fino (minimalista)."""
        rect(x, y, w, 30, (0, 0, 0, 0.35 if activa else 0.15))
        c = (1, 1, 1, 0.9 if activa else 0.25)
        rect(x, y, w, 1, c)
        rect(x, y + 29, w, 1, c)
        rect(x, y, 1, 30, c)
        rect(x + w - 1, y, 1, 30, c)
        self.chico.centrado(letra, x + w / 2, y + 5, (1, 1, 1, 1) if activa else (0.6, 0.6, 0.6, 0.6))

    def hud(self, partida, camaras, fps):
        mer = partida.rol == "comerciante"
        # primero lo que va pegado al mundo (queda debajo de los paneles)
        if not partida.venta:
            self.etiquetas_aldeanos(partida, camaras)
            self.marca_objetivo(partida)
        if mer:
            self._ronda(partida)
        self._flotantes(partida)
        # tarjeta izquierda: tu objetivo grande
        acento = (1, 0.82, 0.4) if mer else (0.5, 0.85, 1.0)
        tarjeta(16, 12, 290, 96 if mer else 90)
        self.mini.dibujar("COMERCIANTE" if mer else "DETECTIVE", 32, 21, (*acento, 1))
        if mer:
            self.mini.dibujar(f"FALTA ${max(0, reglas.DEUDA - partida.dinero)}", 32, 84, (1, 1, 1, 0.4))
            self.cifra.dibujar(f"${partida.dinero}", 32, 36, (1, 1, 1, 1))
            self.chico.dibujar(f"de ${reglas.DEUDA} de deuda", 40 + self.cifra.ancho(f"${partida.dinero}"), 47, (1, 1, 1, 0.5))
            rrect(32, 70, 214, 6, 3, (1, 1, 1, 0.1))
            rrect(32, 70, max(6.0, 214 * min(1.0, partida.dinero / reglas.DEUDA)), 6, 3, (*acento, 1))
            self._credibilidad(partida)
        else:
            self.cifra.dibujar(f"{partida.desmentidas}/3", 32, 36, (1, 1, 1, 1))
            self.chico.dibujar("pistas desmentidas", 40 + self.cifra.ancho(f"{partida.desmentidas}/3"), 47, (1, 1, 1, 0.5))
            for i in range(3):
                rrect(32 + i * 88, 78, 82, 6, 3, (*acento, 1) if i < partida.desmentidas else (1, 1, 1, 0.1))
            # credibilidad: tres marcas que se apagan al fallar
            self.mini.dibujar("CREDIBILIDAD", 196, 21, (1, 1, 1, 0.45))
            self._velas_detective(partida)
        # tarjeta derecha: cuánto se ha extendido el rumor
        x0, w = ANCHO - 306, 290
        colectiva = partida.colectiva()
        tarjeta(x0, 12, w, 96, borde=(1, 0.35, 0.3, 0.6) if colectiva else None)
        self.mini.dibujar("EL RUMOR", x0 + 16, 21, (1, 0.55, 0.45, 1))
        nc, total = partida.n_convencidos(), len(partida.aldeanos)
        txt = "¡la aldea entera cree!" if colectiva else f"{nc} de {total} creen"
        self.mini.dibujar(txt.upper(), x0 + w - 16 - self.mini.ancho(txt.upper()), 21,
                          (1, 0.5, 0.4, 0.6 + 0.4 * math.sin(self.tick * 4)) if colectiva else (1, 1, 1, 0.5))
        gente = sorted(partida.aldeanos, key=lambda q: not q.convencido)   # primero los que creen
        for i, q in enumerate(gente):                 # cada aldeano en miniatura: a color si cree, apagado si no
            cx = x0 + 22 + i * ((w - 44) / max(1, total - 1))
            if q.convencido:
                circulo(cx, 52, 12, (1, 0.35, 0.28, 0.35), 16)
            if not self.modelo_icono(None, cx, 50, 30, apagado=not q.convencido, giro=False, persona=q):
                circulo(cx, 50, 5, (1, 0.42, 0.32, 1) if q.convencido else (1, 1, 1, 0.16), 12)
        vistos = partida.tipos_vistos()
        for i, t in enumerate(reglas.TIPOS):
            px = x0 + 16 + i * 89
            on = t in vistos
            rrect(px, 70, 84, 26, 13, (1, 0.42, 0.32, 0.85) if on else (1, 1, 1, 0.06))
            self.chico.centrado(t, px + 42, 73, (0.08, 0.05, 0.05, 1) if on else (1, 1, 1, 0.4))
        self.lateral(partida)
        # teclas de fabricación (comerciante): se apagan si faltan insumos
        if mer:
            x = 18                   # las trampas (Z X V) ya están en el panel lateral
            ok = partida.dinero >= 40 and not partida.botas
            self.tecla("B", x, ALTO - 78, ok)
            self.chico.dibujar("botas $40" if not partida.botas else "botas ✓", x + 40, ALTO - 70,
                               (1, 1, 1, 1) if ok else (0.55, 0.55, 0.55, 1))
            if partida.fase_dia() == "noche":
                self._indicador_mascara(partida, x + 68 + self.chico.ancho("botas $40"), ALTO - 78)
        # indicación contextual: la tecla que toca ahora
        sug = None if partida.venta else self._sugerencia(partida)
        if sug:
            letra, texto = sug[:2]
            ancho = self.medio.ancho(texto) + 70
            x = ANCHO / 2 - ancho / 2
            panel(x - 8, ALTO - 126, ancho + 16, 50, (1, 1, 1), 0.7)
            if len(sug) > 2 and letra:       # tecla flotando sobre lo que se puede usar
                pp = self.proyectar(*sug[2])
                if pp:
                    bob = 4 * math.sin(self.tick * 5)
                    self.tecla(letra, pp[0] - 17, pp[1] - 44 + bob, True)
            if letra:
                self.tecla(letra, x, ALTO - 118, True, 34 if len(letra) == 1 else 90)
                self.medio.dibujar(texto, x + (46 if len(letra) == 1 else 102), ALTO - 114, (1, 1, 1, 1))
            else:
                self.medio.centrado(texto, ANCHO / 2, ALTO - 114, (1, 1, 1, 1))
        # avisos
        y = ALTO - 172
        for texto, seg, col in reversed(partida.avisos):
            a = min(1.0, seg)
            w_ = self.chico.ancho(texto) + 40
            rrect(ANCHO / 2 - w_ / 2, y - 4, w_, 28, 14, (0.07, 0.08, 0.11, 0.8 * a))
            circulo(ANCHO / 2 - w_ / 2 + 14, y + 10, 4, (*col[:3], a), 10)
            self.chico.centrado(texto, ANCHO / 2, y, (1, 1, 1, a))
            y -= 29
        self.chico.dibujar(f"{NOMBRES[camaras.modo]}  [F1 F3 / C]   ·   {fps:.0f} FPS", 14, ALTO - 26,
                           (1, 1, 1, 0.55))
        self.minimapa(partida, camaras.yaw)
        if partida.tormenta_t > 0:
            self.lluvia(partida.intensidad_tormenta(), self.tick)
        self.objetivo(partida, camaras)
        if camaras.modo == 1 and not partida.venta:      # mira
            rect(ANCHO / 2 - 1, ALTO / 2 - 8, 2, 16, (1, 1, 1, 0.5))
            rect(ANCHO / 2 - 8, ALTO / 2 - 1, 16, 2, (1, 1, 1, 0.5))

    # ------------------------------------------------------------------ panel lateral (comerciante)
    def lateral(self, partida):
        """De noche, qué trampas puedes armar con lo que llevas; de día, cuántos amuletos te faltan vender."""
        if partida.rol != "comerciante":
            return
        if partida.fase_dia() == "noche":
            self._lateral_noche(partida, 16, 122)
        else:
            self._lateral_dia(partida, 16, 122)

    @staticmethod
    def _trazo(x0, y0, x1, y1, grosor, color):
        """Línea gruesa (un cuadrilátero)."""
        dx, dy = x1 - x0, y1 - y0
        n = math.hypot(dx, dy) or 1.0
        ox, oy = -dy / n * grosor / 2, dx / n * grosor / 2
        glDisable(GL_TEXTURE_2D)
        glColor4f(*color)
        glBegin(GL_QUADS)
        glVertex2f(x0 + ox, y0 + oy)
        glVertex2f(x1 + ox, y1 + oy)
        glVertex2f(x1 - ox, y1 - oy)
        glVertex2f(x0 - ox, y0 - oy)
        glEnd()

    def _check(self, x, y, color):
        """Visto de "hecho" (x, y: esquina de arriba a la izquierda, unos 16 x 12)."""
        self._trazo(x, y + 6, x + 5, y + 11, 3, color)
        self._trazo(x + 5, y + 11, x + 15, y, 3, color)

    @staticmethod
    def _elipse(cx, cy, rx, ry, color, n=16):
        glDisable(GL_TEXTURE_2D)
        glColor4f(*color)
        glBegin(GL_TRIANGLE_FAN)
        glVertex2f(cx, cy)
        for i in range(n + 1):
            a = 6.2832 * i / n
            glVertex2f(cx + rx * math.cos(a), cy + ry * math.sin(a))
        glEnd()

    def modelo_icono(self, nombre, cx, cy, tam, apagado=False, giro=True, persona=None):
        """Dibuja un modelo 3D del juego en miniatura dentro de la interfaz (un icono vivo que gira despacio)."""
        if not getattr(self, "real", None) or not getattr(self, "tex", None):
            return False
        from OpenGL.GL import (glViewport, glScissor, glClear, glLightfv, glLightModelfv, glRotatef, glTranslatef,
                               glScalef, GL_SCISSOR_TEST, GL_DEPTH_BUFFER_BIT, GL_LIGHT0, GL_POSITION, GL_DIFFUSE,
                               GL_AMBIENT, GL_LIGHT_MODEL_AMBIENT, GL_LIGHT1, GL_LIGHT2, GL_LIGHT3, GL_LIGHT4,
                               GL_LIGHT5, GL_LIGHT6, GL_LIGHT7)
        from OpenGL.GLU import gluPerspective
        from . import modelo
        if persona is not None:
            m = None
            (x0, y0, z0), (x1, y1, z1) = (-0.45, 0.0, -0.3), (0.45, 2.0, 0.3)
        else:
            m = modelo.cargar(nombre, self.tex)
            (x0, y0, z0), (x1, y1, z1) = m.caja
        rw, rh = self.real
        sx, sy = rw / ANCHO, rh / ALTO
        px, py, ps = int((cx - tam / 2) * sx), int(rh - (cy + tam / 2) * sy), max(1, int(tam * sy))
        glViewport(px, py, ps, ps)
        glEnable(GL_SCISSOR_TEST)
        glScissor(px, py, ps, ps)
        glClear(GL_DEPTH_BUFFER_BIT)
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        gluPerspective(28.0, 1.0, 0.1, 100.0)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        r = max(x1 - x0, y1 - y0, z1 - z0) or 1.0
        glTranslatef(0, 0, -2.9)
        glRotatef(26, 1, 0, 0)
        glRotatef((self.tick * 40.0) % 360 if giro else 30.0, 0, 1, 0)
        glScalef(1.3 / r, 1.3 / r, 1.3 / r)
        glTranslatef(-(x0 + x1) / 2, -(y0 + y1) / 2, -(z0 + z1) / 2)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
        for l in (GL_LIGHT1, GL_LIGHT2, GL_LIGHT3, GL_LIGHT4, GL_LIGHT5, GL_LIGHT6, GL_LIGHT7):
            glDisable(l)
        k = 0.22 if apagado else 1.0
        glEnable(GL_LIGHT0)
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (0.45 * k, 0.45 * k, 0.5 * k, 1.0))
        glLightfv(GL_LIGHT0, GL_POSITION, (0.4, 0.8, 0.6, 0.0))
        glLightfv(GL_LIGHT0, GL_DIFFUSE, (0.9 * k, 0.88 * k, 0.8 * k, 1.0))
        glLightfv(GL_LIGHT0, GL_AMBIENT, (0, 0, 0, 1))
        glEnable(GL_TEXTURE_2D)
        if persona is not None:          # un aldeano en miniatura, de frente
            g = (persona.x, persona.y, persona.z, persona.yaw, persona.hs, persona.anim)
            persona.x = persona.y = persona.z = persona.hs = persona.anim = 0.0
            persona.yaw = 0.0
            persona.dibujar()
            persona.x, persona.y, persona.z, persona.yaw, persona.hs, persona.anim = g
        else:
            m.dibujar()
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_LIGHTING)
        glDisable(GL_DEPTH_TEST)
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
        glDisable(GL_SCISSOR_TEST)
        glViewport(0, 0, rw, rh)
        glEnable(GL_BLEND)
        return True

    # ------------------------------------------------------------------ la ronda de noche y la máscara
    VELA = (279, 97, 50)            # comerciante: su vela en la tarjeta (x, base, alto de la cera entera)
    VELAS_DETECTIVE = (242, 72, 20, 0.8)     # detective: tres velas (x de la primera, base, alto, tamaño)

    def _credibilidad(self, partida):
        """Comerciante: su credibilidad es una vela que se consume. Baja si un chismoso lo reconoce de noche o si
        el detective le desmiente una pista; con cada golpe la llama se aviva roja y la cera chorrea."""
        c = partida.credibilidad
        if self._cred is not None and c < self._cred:
            self._cred_golpe = self.tick
        self._cred = c
        golpe = max(0.0, 1.0 - (self.tick - self._cred_golpe) / 0.9)
        cx, base, alto = self.VELA
        etq = "CREDIBILIDAD"
        self.mini.dibujar(etq, cx - 20 - self.mini.ancho(etq), 84, (1, 1 - 0.55 * golpe, 1 - 0.6 * golpe, 0.45 + 0.55 * golpe))
        self._vela(cx, base, alto, c / 100.0, 1.0, (0.65 + 0.35 * c / 100.0) if c > 0 else 0.0, golpe)

    def _velas_detective(self, partida):
        """Detective: tres velas, una por cada error que puede cometer; al fallar un análisis se apaga una."""
        c = partida.credibilidad
        x0, base, alto, s = self.VELAS_DETECTIVE
        for i in range(3):
            if i < c:
                self._velas_out.pop(i, None)
                self._vela(x0 + i * 20, base, alto, 1.0, s, 1.0)
            else:
                apagada = self.tick - self._velas_out.setdefault(i, self.tick)
                self._vela(x0 + i * 20, base, alto, 0.25, s, 0.0, apagada=apagada)

    # ------------------------------------------------------------------ la vela (credibilidad)
    def _gota_llama(self, fx, fy, r, alto, sway, color):
        """Llama en forma de gota: redonda abajo y en punta arriba (la punta se ladea con `sway`)."""
        circulo(fx, fy - r, r, color, 14)
        glColor4f(*color)
        glBegin(GL_TRIANGLES)
        glVertex2f(fx - r, fy - r)
        glVertex2f(fx + r, fy - r)
        glVertex2f(fx + sway, fy - alto)
        glEnd()

    def _humo(self, cx, cy, s, edad, n=4):
        """Humo que sube de una mecha recién apagada (edad: segundos desde que se apagó; dura 3 s)."""
        if edad is None or edad > 3.0:
            return
        vida = 1.0 - edad / 3.0
        for k in range(n):
            u = (edad * 0.9 + k / n) % 1.0
            x = cx + math.sin(u * 5.0 + k * 1.7) * 3.0 * s
            circulo(x, cy - u * 28.0 * s, (1.5 + u * 4.5) * s, (0.75, 0.75, 0.78, 0.35 * (1 - u) * vida), 12)

    def _vela(self, cx, base, alto, frac, s=1.0, llama=1.0, golpe=0.0, apagada=None):
        """Una vela: la cera mide frac·alto (siempre queda un cabo), la llama (0 a 1) tiembla y se aviva roja con
        un golpe; apagada = segundos desde que se apagó (suelta humo un rato)."""
        t = self.tick
        w = 9.0 * s
        h = max(2.5 * s, alto * frac)
        top = base - h
        glDisable(GL_TEXTURE_2D)
        self._elipse(cx, base + 1.6 * s, 13.0 * s, 3.6 * s, (0.3, 0.2, 0.1, 1))           # platito
        self._elipse(cx, base, 12.0 * s, 3.0 * s, (0.66, 0.5, 0.26, 1))
        rect(cx - w / 2, top, w, h, (0.95, 0.9, 0.78, 1))                                 # cera
        rect(cx + w / 2 - 2.6 * s, top, 2.6 * s, h, (0.8, 0.72, 0.58, 1))
        rect(cx - w / 2 + 1.3 * s, top + 1.5 * s, 1.4 * s, max(0.0, h - 3.0 * s), (1, 1, 1, 0.35))
        gota = min(h - 1.0 * s, (3.0 + 7.0 * golpe) * s)                                  # chorrea con cada golpe
        if gota > 0:
            rect(cx - w / 2 - 0.3 * s, top + 0.8 * s, 1.9 * s, gota, (0.97, 0.93, 0.82, 1))
        self._elipse(cx, top, w / 2, 1.7 * s, (1.0, 0.97, 0.88, 1))                      # borde derretido
        rect(cx - 0.6 * s, top - 3.4 * s, 1.2 * s, 3.6 * s, (0.15, 0.1, 0.06, 1))         # mecha
        fx, fy = cx, top - 2.8 * s
        if llama > 0.01:
            k = llama * (1.0 + 0.12 * math.sin(t * 13.0) + 0.06 * math.sin(t * 23.0)) * (1.0 + 0.5 * golpe)
            sway = s * math.sin(t * 7.0)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE)
            for r in (12.0, 9.0, 6.5, 4.5):                                       # resplandor suave
                circulo(fx, fy - 5.0 * s * k, r * s * k, (1.0, 0.5 - 0.2 * golpe, 0.15, 0.055), 18)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            self._gota_llama(fx, fy, 3.4 * s * k, 13.0 * s * k, sway, (1.0, 0.58 - 0.3 * golpe, 0.16, 1))
            self._gota_llama(fx, fy - 0.5 * s, 1.9 * s * k, 7.5 * s * k, sway * 0.6, (1.0, 0.93, 0.62, 1))
        else:
            self._humo(fx, fy, s, apagada)

    # ------------------------------------------------------------------ el remate, antes del final
    def remate(self, partida, r, dur):
        """Antes de cada final, lo que decidió la partida viaja de su tarjeta al centro: la barra de dinero del
        comerciante o las pistas desmentidas del detective (llenas si ganó; si se acabó el tiempo, con lo que
        faltó), o la vela si se quedó sin credibilidad. Es rápido y termina en negro (el final abre desde negro)."""
        t = r["t"]
        rect(0, 0, ANCHO, ALTO, (0.02, 0.02, 0.04, 0.62 * _suave01(t / 0.35)))
        if r["tipo"] == "credibilidad":
            self._remate_vela(partida, t)
        else:
            self._remate_panel(partida, t, r["tipo"])
        negro = (t - (dur - 0.55)) / 0.55
        if negro > 0:
            rect(0, 0, ANCHO, ALTO, (0, 0, 0, _suave01(negro)))

    def _remate_panel(self, partida, t, tipo):
        """Deuda (comerciante) o pistas desmentidas (detective): la tarjeta viaja al centro con un pequeño rebote.
        Si ganó, la barra se llena, brilla y salta en monedas o chispas; si se acabó el tiempo, la tarjeta tiembla
        y lo que faltó parpadea en rojo."""
        mer = partida.rol == "comerciante"
        gano = tipo in ("deuda", "caso")
        k = _rebote(t / 0.45)                         # de la tarjeta de arriba a la izquierda al centro
        de, a = (16.0, 12.0, 290.0, 96.0 if mer else 90.0), (ANCHO / 2 - 300.0, ALTO / 2 - 40.0, 600.0, 128.0)
        x, y, w, h = (u + (v - u) * k for u, v in zip(de, a))
        llego = t >= 0.45
        u = t - 0.45
        if llego and not gano and u < 0.35:          # no alcanzó: la tarjeta tiembla
            x += 9.0 * math.sin(u * 60.0) * (1 - u / 0.35)
        rojo = (1.0, 0.4, 0.33)
        tema = ((1.0, 0.82, 0.4) if mer else (0.5, 0.85, 1.0)) if gano else rojo
        brillo = max(0.0, 1.0 - u / 0.6) if llego else 0.0
        tarjeta(x, y, w, h, 18, borde=(*tema, 0.35 + 0.6 * brillo))
        bx, by, bw, bh = x + 0.05 * w, y + 0.66 * h, 0.9 * w, max(6.0, 0.1 * h)
        parpadeo = 0.35 + 0.35 * abs(math.sin(u * 9.0)) if llego and not gano else 0.0
        if mer:
            frac = min(1.0, partida.dinero / reglas.DEUDA)
            rrect(bx, by, bw, bh, bh / 2, (*rojo, parpadeo) if parpadeo else (1, 1, 1, 0.1))
            if frac > 0:
                rrect(bx, by, max(bh, bw * frac), bh, bh / 2, (1.0, 0.82, 0.4, 1))
            etq, valor, total = "DEUDA", f"${partida.dinero}", f"/ ${reglas.DEUDA}"
        else:
            seg = (bw - 16) / 3
            for i in range(3):
                sx = bx + i * (seg + 8)
                if i < partida.desmentidas:
                    rrect(sx, by, seg, bh, bh / 2, (0.5, 0.85, 1.0, 1))
                else:
                    rrect(sx, by, seg, bh, bh / 2, (*rojo, parpadeo) if parpadeo else (1, 1, 1, 0.1))
            etq, valor, total = "PISTAS DESMENTIDAS", f"{partida.desmentidas}", "/ 3"
        if llego and gano and u < 0.5:               # un brillo recorre lo logrado
            sx = bx + bw * u / 0.5
            rect(max(bx, sx - 50), by, min(50.0, sx - bx), bh, (1, 1, 1, 0.6 * (1 - u / 0.5)))
        visible = _suave01((t - 0.3) / 0.25)
        if visible > 0:
            self.mini.dibujar(etq, x + 0.05 * w, y + 16, (*tema, visible))
            self.cifra.dibujar(valor, x + 0.05 * w, y + 34, (1, 1, 1, visible))
            self.medio.dibujar(total, x + 0.05 * w + self.cifra.ancho(valor) + 12, y + 39, (1, 1, 1, 0.6 * visible))
        if not llego:
            return
        if u < 0.35:                                  # destello del color del resultado
            rect(0, 0, ANCHO, ALTO, (*tema, (0.4 if gano else 0.3) * (1 - u / 0.35)))
        if gano:
            if mer:
                self._monedas(bx + bw, by + bh / 2, u)
            else:
                self._chispas(x + w / 2, by + bh / 2, u)
            titulo = "¡DEUDA PAGADA!" if mer else "¡CASO RESUELTO!"
        else:
            titulo = "SE ACABÓ EL TIEMPO"
            falta = (f"Faltaron ${max(0, reglas.DEUDA - partida.dinero)} para pagar la deuda" if mer else
                     f"Faltaron {max(0, 3 - partida.desmentidas)} pistas por desmentir: la aldea cree en la Bestia")
            self.chico.centrado(falta, ANCHO / 2, y + h + 18, (1, 0.85, 0.8, 0.9 * min(1.0, u / 0.3)))
        s = 1.0 + 0.5 * max(0.0, 1 - u / 0.22)
        self._texto_escalado(self.grande, titulo, ANCHO / 2, y - 46, s, (*tema, min(1.0, u / 0.15)))

    def _chispas(self, sx, sy, u):
        """Chispas celestes (rombos que giran) que salen de las pistas desmentidas."""
        if u > 1.5:
            return
        alfa = max(0.0, 1.0 - max(0.0, u - 0.8) / 0.7)
        glDisable(GL_TEXTURE_2D)
        for i in range(30):
            ang = 2 * math.pi * _azar(i, 5)
            v = 170.0 + 320.0 * _azar(i, 6)
            x = sx + math.cos(ang) * v * u
            y = sy + math.sin(ang) * v * u * 0.6 + 140.0 * u * u
            r = (4.0 + 5.0 * _azar(i, 7)) * (1 - 0.4 * u)
            giro = u * 6.0 + i
            glColor4f(0.75, 0.93, 1.0, alfa)
            glBegin(GL_TRIANGLE_FAN)
            for kk in range(4):
                a = giro + kk * math.pi / 2
                glVertex2f(x + math.cos(a) * r, y + math.sin(a) * r * 1.4)
            glEnd()

    def _monedas(self, sx, sy, u):
        """Monedas que saltan desde la punta de la barra y caen girando."""
        if u > 1.7:
            return
        alfa = max(0.0, 1.0 - max(0.0, u - 1.0) / 0.7)
        for i in range(34):
            ang = -math.pi / 2 + (_azar(i) - 0.5) * 2.6
            v = 280.0 + 380.0 * _azar(i, 1)
            x = sx + math.cos(ang) * v * u
            y = sy + math.sin(ang) * v * u + 490.0 * u * u
            r = 6.0 + 3.0 * _azar(i, 3)
            ancho = max(1.2, r * abs(math.cos(u * 9.0 + i)))
            self._elipse(x, y, ancho, r, (0.72, 0.52, 0.12, alfa))
            self._elipse(x, y, ancho * 0.7, r * 0.7, (1.0, 0.86, 0.36, alfa))

    def _remate_vela(self, partida, t):
        k = _suave01(t / 0.45)                       # la vela (o las tres del detective) viaja al centro y crece
        if partida.rol == "comerciante":
            cx0, base0, alto0 = self.VELA
            velas, s0 = [(cx0, base0)], 1.0
        else:
            x0, base0, alto0, s0 = self.VELAS_DETECTIVE
            velas = [(x0 + i * 20, base0) for i in range(3)]
        s1, n = 4.4, len(velas)
        s = s0 + (s1 - s0) * k
        for i, (cx0, b0) in enumerate(velas):
            cx = cx0 + (ANCHO / 2 + (i - (n - 1) / 2) * 110.0 - cx0) * k
            base = b0 + (ALTO / 2 + 70.0 - b0) * k
            alto = alto0 * s / s0
            if i < n - 1:                            # las que ya se habían apagado
                self._vela(cx, base, alto, 0.25, s, 0.0)
                continue
            muere = _suave01((t - 0.45) / 0.45)      # la última llama tiembla y se apaga
            llama = 0.0 if t >= 0.9 else (1.0 - muere) * (0.7 + 0.3 * math.sin(t * 41.0))
            self._vela(cx, base, alto, 0.16 * (1 - muere) + 0.06, s, llama, apagada=(t - 0.9) if t >= 0.9 else None)
        if t >= 0.9:
            u = t - 0.9
            if u < 0.4:
                rect(0, 0, ANCHO, ALTO, (0.6, 0.05, 0.03, 0.35 * (1 - u / 0.4)))
            s = 1.0 + 0.45 * max(0.0, 1 - u / 0.22)
            self._texto_escalado(self.grande, "SIN CREDIBILIDAD", ANCHO / 2, ALTO / 2 - 170, s,
                                 (1.0, 0.4, 0.33, min(1.0, u / 0.15)))
            self.chico.centrado(partida.razon, ANCHO / 2, ALTO / 2 - 126, (1, 0.85, 0.8, 0.85 * min(1.0, u / 0.3)))

    @staticmethod
    def _texto_escalado(fuente, texto, cx, cy, s, color):
        """Texto centrado en (cx, cy), agrandado s veces (para que aparezca de golpe y se asiente)."""
        tex, w, h = fuente._textura(texto)
        w, h = w * s, h * s
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, tex)
        for d, col in ((3, (0, 0, 0, 0.7 * color[3])), (0, color)):
            glColor4f(*col)
            glBegin(GL_QUADS)
            for (u, v), (px, py) in (((0, 1), (-w / 2, -h / 2)), ((1, 1), (w / 2, -h / 2)), ((1, 0), (w / 2, h / 2)),
                                     ((0, 0), (-w / 2, h / 2))):
                glTexCoord2f(u, v)
                glVertex2f(cx + px + d, cy + py + d)
            glEnd()
        glDisable(GL_TEXTURE_2D)

    def _indicador_mascara(self, partida, x, y):
        """Tecla F y cómo está la máscara: puesta (con lo que le queda), recargándose o lista."""
        puesta, espera = partida.mascara > 0, partida.mascara_espera > 0
        self.tecla("F", x, y, not espera)
        if puesta:
            texto, frac, col = "máscara puesta", partida.mascara / ronda.MASCARA_DUR, (1.0, 0.65, 0.3)
        elif espera:
            texto = f"máscara en {int(partida.mascara_espera) + 1} s"
            frac, col = 1.0 - partida.mascara_espera / ronda.MASCARA_ESPERA, (1, 1, 1)
        else:
            texto, frac, col = "máscara lista", 1.0, (1.0, 0.85, 0.5)
        self.chico.dibujar(texto, x + 40, y + 2, (1, 1, 1, 0.55 if espera else 1))
        w = max(80.0, self.chico.ancho(texto))
        rrect(x + 40, y + 24, w, 4, 2, (1, 1, 1, 0.1))
        rrect(x + 40, y + 24, max(4.0, w * frac), 4, 2, (*col, 0.4 if espera else 0.95))

    def _ronda(self, partida):
        """Sobre cada chismoso de ronda, un «?» que se llena mientras te mira («!» si ya te reconoció). Si alguno
        te está viendo, los bordes de la pantalla se ponen rojos."""
        for a in partida.aldeanos:
            if not ronda.afuera(a):
                continue
            reconocio = a.calma > ronda.CALMA - 1.6
            if a.sospecha <= 0.01 and not reconocio:
                continue
            p = self.proyectar(a.x, a.y + a.hs + 2.15 * a.escala, a.z)       # a la altura de su globo de texto
            if not p:
                continue
            cx, cy = p[0], p[1] - (52 if a.burbuja[1] > 0 else 26)
            if reconocio:
                circulo(cx, cy, 16, (1.0, 0.3, 0.25, 0.95), 20)
                self.medio.centrado("!", cx, cy - 14, (1, 1, 1, 1), sombra=False)
            else:
                s = min(1.0, a.sospecha)
                circulo(cx, cy, 16, (0.07, 0.08, 0.11, 0.85), 20)
                arco(cx, cy, 16, 4, s, (1.0, 0.78 - 0.48 * s, 0.3 - 0.15 * s, 1))
                self.medio.centrado("?", cx, cy - 14, (1, 0.9 - 0.45 * s, 0.45 - 0.2 * s, 1), sombra=False)
        peligro = ronda.peligro(partida)
        if peligro > 0.01 and partida.mascara <= 0:
            self.destello((1.0, 0.3, 0.25), min(1.0, 0.35 + peligro))

    def mascara(self, partida):
        """La vista desde dentro de la máscara (como la calabaza en la cabeza): madera oscura y solo los agujeros
        de los ojos. Entra y sale con un fundido corto y se mece un poco al caminar."""
        if self._tex_mascara is None:
            self._tex_mascara = self._crear_mascara()
        k = max(0.0, min(1.0, (ronda.MASCARA_DUR - partida.mascara) / 0.18, partida.mascara / 0.25))
        j = partida.jugador
        dx, dy = 3.0 * math.sin(j.fase) * j.anim, 4.0 * math.sin(j.fase * 2.0) * j.anim
        m = 24                       # un poco más grande que la pantalla: al mecerse no se ve el borde
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self._tex_mascara)
        glColor4f(1, 1, 1, k)
        glBegin(GL_QUADS)
        for (u, v), (x, y) in (((0, 0), (-m, -m)), ((1, 0), (ANCHO + m, -m)), ((1, 1), (ANCHO + m, ALTO + m)),
                               ((0, 1), (-m, ALTO + m))):
            glTexCoord2f(u, v)
            glVertex2f(x + dx, y + dy)
        glEnd()
        glDisable(GL_TEXTURE_2D)

    @staticmethod
    def _crear_mascara():
        """Textura del interior de la máscara: madera oscura con vetas, dos ojos almendrados de borde suave que se
        juntan en el centro (para ver hacia dónde caminas) y una ranura de boca abajo."""
        import numpy as np
        w, h = 640, 360
        v, u = np.mgrid[0:h, 0:w].astype(np.float32)
        u, v = u / w, v / h
        elipse = lambda cx, cy, rx, ry: ((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2      # menos de 1: adentro
        d = np.minimum(np.minimum(elipse(0.385, 0.46, 0.17, 0.2), elipse(0.615, 0.46, 0.17, 0.2)),
                       elipse(0.5, 0.86, 0.11, 0.03))
        alfa = np.clip((d - 0.78) / 0.42, 0.0, 1.0)
        alfa = alfa * alfa * (3 - 2 * alfa)
        vetas = 0.8 + 0.2 * np.sin(v * 70.0 + np.sin(u * 9.0) * 3.0) * np.sin(u * 3.0 + 1.0)
        canto = np.exp(-((d - 1.05) ** 2) * 10.0)            # el canto tallado de los agujeros recibe la luz
        vineta = 1.0 - 0.55 * np.clip(((u - 0.5) ** 2 + (v - 0.5) ** 2) * 2.2, 0.0, 1.0)
        img = np.stack([(52 * vetas + 70 * canto) * vineta, (33 * vetas + 44 * canto) * vineta,
                        (20 * vetas + 22 * canto) * vineta, alfa * 250], axis=-1)
        datos = np.clip(img, 0, 255).astype(np.uint8)
        tex = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, tex)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, w, h, 0, GL_RGBA, GL_UNSIGNED_BYTE, datos.tobytes())
        return tex

    def _icono_insumo(self, k, cx, cy, a=1.0):
        """Dibujito de cada insumo: un tronco, un hueso o un charco de barro."""
        if k == "troncos":
            rect(cx - 9, cy - 4, 13, 8, (0.55, 0.36, 0.2, a))
            circulo(cx + 4, cy, 4.4, (0.32, 0.2, 0.1, a), 12)
            circulo(cx + 4, cy, 3.0, (0.88, 0.68, 0.42, a), 12)
        elif k == "huesos":
            blanco = (0.96, 0.94, 0.86, a)
            rect(cx - 6, cy - 1.7, 12, 3.4, blanco)
            for dx in (-6, 6):
                for dy in (-2.3, 2.3):
                    circulo(cx + dx, cy + dy, 2.5, blanco, 8)
        else:
            self._elipse(cx, cy + 1, 9, 5.5, (0.4, 0.26, 0.13, a))
            self._elipse(cx - 2.5, cy - 0.5, 4, 1.8, (0.66, 0.48, 0.3, a))

    def _hueco(self, k, x, y, lleno, brillo=0.0):
        """Un insumo de la receta: su modelo 3D en miniatura; a color si lo llevas, apagado si te falta."""
        col = CLARO_RECURSO[k]
        if brillo > 0:
            rrect(x - 3, y - 3, 36, 36, 10, (*col, 0.55 * brillo))
        rrect(x, y, 30, 30, 8, (*col, 0.22) if lleno else (1, 1, 1, 0.05))
        if not self.modelo_icono(reglas.MODELO_RECURSO[k], x + 15, y + 15, 34, apagado=not lleno, giro=False):
            self._icono_insumo(k, x + 15, y + 15, 1.0 if lleno else 0.3)
        if lleno:
            circulo(x + 27, y + 4, 5, (0.45, 1, 0.6, 1), 10)

    def _lateral_noche(self, partida, x0, y0):
        """Una fila por trampa: su tecla, su nombre y sus insumos. Dorada si ya la puedes poner; visto si está puesta."""
        faltan = partida.plan_noche()[0]
        huecos = partida.huecos_noche()
        acento = (0.6, 0.72, 1.0)
        w = 236
        panel(x0, y0, w, 34 + 3 * 40, acento, 0.9)
        icono_fase("noche", x0 + 14, y0 + 13, 6)
        self.chico.dibujar("TRAMPAS" if partida.tanda() == 1 else "TRAMPAS · 2.ª TANDA", x0 + 28, y0 + 4, (*acento, 1))
        y = y0 + 30
        for letra, tipo in TECLA_PISTA:
            puesta = tipo not in faltan
            fila = huecos.get(tipo, [])
            lista = not puesta and all(ok for _, ok in fila)
            if lista:
                rrect(x0 + 6, y - 6, w - 12, 36, 10, (1, 0.8, 0.3, 0.16 + 0.1 * math.sin(self.tick * 5)))
            rect(x0 + 10, y, 24, 24, (1, 0.82, 0.35, 1) if lista else (0, 0, 0, 0.5))
            self.chico.dibujar(letra, x0 + 22 - self.chico.ancho(letra) / 2, y + 3, (0.12, 0.08, 0.02, 1) if lista
                               else (1, 1, 1, 0.35 if puesta else 0.85), sombra=not lista)
            nombre = (0.55, 1, 0.65, 1) if puesta else ((1, 0.88, 0.45, 1) if lista else (1, 1, 1, 0.9))
            self.modelo_icono(reglas.MODELO_PISTA[tipo], x0 + 56, y + 12, 36, apagado=not (lista or puesta))
            self.chico.dibujar(tipo, x0 + 78, y + 3, nombre)
            if puesta:
                self._check(x0 + 172, y + 6, (0.5, 1, 0.6, 1))
            else:
                for n, (k, ok) in enumerate(fila):
                    brillo = max(0.0, 1.0 - (self.tick - self._destello.get(k, -9)) / 0.8) if ok else 0.0
                    self._hueco(k, x0 + 152 + n * 38, y - 3, ok, brillo)
            y += 40

    @staticmethod
    def _icono_amuleto(cx, cy, lleno):
        """Amuleto chiquito: aro de paja con el rombo dorado al centro (apagado si falta venderlo)."""
        circulo(cx, cy, 7, (0.8, 0.58, 0.3, 1) if lleno else (1, 1, 1, 0.16), 14)
        circulo(cx, cy, 4.3, (0.05, 0.05, 0.08, 0.9), 12)
        if lleno:
            glDisable(GL_TEXTURE_2D)
            glColor4f(1.0, 0.84, 0.3, 1)
            glBegin(GL_TRIANGLE_FAN)
            for dx, dy in ((0, -3), (3, 0), (0, 3), (-3, 0)):
                glVertex2f(cx + dx, cy + dy)
            glEnd()

    def _lateral_dia(self, partida, x0, y0):
        """Los amuletos que llevas vendidos (dorados) y los que faltan para la deuda (apagados), y a quién ir."""
        falta = max(0, reglas.DEUDA - partida.dinero)
        total = min(22, partida.vendidas + -(-falta // max(1, partida.precio_estimado())))
        listos = len(partida.clientes_listos())
        chisme = len(partida.sin_chisme())
        filas = (total + 10) // 11
        acento = (1.0, 0.82, 0.35)
        w = 230
        h = 34 + 19 * filas + (30 if listos or chisme else 4)
        panel(x0, y0, w, h, acento, 0.9)
        icono_fase("manana", x0 + 14, y0 + 13, 5)
        self.chico.dibujar("AMULETOS", x0 + 28, y0 + 4, (*acento, 1))
        cuenta = f"{partida.vendidas} / {total}"
        self.chico.dibujar(cuenta, x0 + w - 12 - self.chico.ancho(cuenta), y0 + 4, (1, 1, 1, 0.9))
        for i in range(total):
            cx_, cy_ = x0 + 18 + (i % 11) * 19, y0 + 40 + (i // 11) * 19
            if not self.modelo_icono("amuleto", cx_, cy_, 22, apagado=i >= partida.vendidas, giro=False):
                self._icono_amuleto(cx_, cy_, i < partida.vendidas)
        y = y0 + 34 + 19 * filas
        if listos:
            self._icono_aldeano(x0 + 22, y + 12, "compra")
            self.chico.dibujar(f"{listos} {'quiere' if listos == 1 else 'quieren'} comprar", x0 + 40, y + 2,
                               (1, 0.88, 0.45, 1))
        elif chisme:
            self._icono_aldeano(x0 + 22, y + 12, "chisme")
            self.chico.dibujar("cuéntales el chisme", x0 + 40, y + 2, (1, 1, 1, 0.85))

    # ------------------------------------------------------------------ guías sobre el mundo
    def flotar(self, texto, x, y, z, color):
        self.flotantes.append([texto, x, y, z, self.tick, color])
        self.flotantes = self.flotantes[-8:]

    def _flotantes(self, partida):
        """Textos que suben y se desvanecen (+1 tronco al recoger). Lo cobrado va en «¡VENDIDO! +$N» (juego._momentos)."""
        j = partida.jugador
        if self._inv is not None:
            for k, n in partida.inv.items():
                if n > self._inv.get(k, n):
                    self._destello[k] = self.tick
                    self.flotar(f"+{unidades(k, n - self._inv[k])}", j.x, j.y + 2.1, j.z, CLARO_RECURSO[k])
        self._inv = dict(partida.inv)
        vivos = []
        for f in self.flotantes:
            texto, x, y, z, nacido, col = f
            u = (self.tick - nacido) / 1.4
            if u >= 1:
                continue
            vivos.append(f)
            pos = self.proyectar(x, y + 0.9 * u, z)
            if pos:
                self.medio.centrado(texto, pos[0], pos[1] - 12, (*col[:3], min(1.0, (1 - u) * 2.2)))
        self.flotantes = vivos

    def marca_objetivo(self, partida):
        """Rombo celeste sobre el objetivo, con la distancia (si se ve en pantalla)."""
        texto, destino = partida.objetivo()
        if not destino:
            return
        j = partida.jugador
        x, z = destino
        d = math.hypot(x - j.x, z - j.z)
        aldeano = any((a.x - x) ** 2 + (a.z - z) ** 2 < 0.36 for a in partida.visibles())
        if d < 3.0 or (aldeano and d < 20):       # de cerca, a un aldeano ya lo marcan su nombre y su icono
            return
        pos = self.proyectar(x, altura(x, z) + (3.9 if aldeano else 3.1), z)
        if not pos or not (40 < pos[0] < ANCHO - 40 and 110 < pos[1] < ALTO - 40):
            self._flecha_borde(self._direccion(x, altura(x, z) + 1.5, z), d)
            return
        cx, cy = pos[0], pos[1] + 3 * math.sin(self.tick * 4)
        glDisable(GL_TEXTURE_2D)
        for r, col in ((12, (0.02, 0.1, 0.14, 0.85)), (9, (0.3, 0.95, 1.0, 1))):
            glColor4f(*col)
            glBegin(GL_TRIANGLE_FAN)
            for dx, dy in ((0, -r * 1.25), (r, 0), (0, r * 1.25), (-r, 0)):
                glVertex2f(cx + dx, cy + dy)
            glEnd()
        self.chico.centrado(f"{d:.0f} m", cx, cy + 15, (0.75, 1, 1, 1))

    def _direccion(self, x, y, z):
        """Hacia dónde queda un punto en pantalla aunque esté detrás de la cámara (para la flecha del borde)."""
        if self.matrices is None:
            return None
        mv = self.matrices[0]
        ex = x * mv[0][0] + y * mv[1][0] + z * mv[2][0] + mv[3][0]      # el punto visto desde la cámara
        ey = x * mv[0][1] + y * mv[1][1] + z * mv[2][1] + mv[3][1]
        ez = x * mv[0][2] + y * mv[1][2] + z * mv[2][2] + mv[3][2]
        if ez > -0.1:                                                     # detrás: se proyecta al revés
            return ANCHO / 2 + ex * 1000, ALTO / 2 + 40 + max(0.2, abs(ey)) * 1000
        return ANCHO / 2 + ex / -ez * 1000, ALTO / 2 + 40 - ey / -ez * 1000

    def _flecha_borde(self, pos, d):
        """El objetivo no se ve: una flecha pegada al borde de la pantalla, del lado donde está."""
        cx, cy = ANCHO / 2, ALTO / 2 + 40
        if pos is None:
            dx, dy = 0.0, 1.0
        else:
            dx, dy = pos[0] - cx, pos[1] - cy
        n = math.hypot(dx, dy) or 1.0
        dx, dy = dx / n, dy / n
        k = min((ANCHO / 2 - 60) / max(abs(dx), 1e-3), (ALTO / 2 - 110) / max(abs(dy), 1e-3))
        px, py = cx + dx * k, cy + dy * k
        pulso = 4 * math.sin(self.tick * 5)
        px, py = px + dx * pulso, py + dy * pulso
        circulo(px, py, 20, (0.07, 0.08, 0.11, 0.8), 20)
        glDisable(GL_TEXTURE_2D)
        glColor4f(0.45, 0.95, 1.0, 1)
        # punta larga y base angosta con una muesca honda (como la flecha de la tarjeta de arriba): si fuera casi
        # un triángulo equilátero, cualquiera de sus esquinas parecería la punta
        glBegin(GL_TRIANGLE_FAN)
        ox, oy = -dy, dx
        glVertex2f(px + dx * 12, py + dy * 12)
        glVertex2f(px - dx * 9 + ox * 6.5, py - dy * 9 + oy * 6.5)
        glVertex2f(px - dx * 3, py - dy * 3)
        glVertex2f(px - dx * 9 - ox * 6.5, py - dy * 9 - oy * 6.5)
        glEnd()
        self.mini.centrado(f"{d:.0f} m", px, py + 22, (0.7, 1, 1, 0.9))

    def _icono_aldeano(self, cx, cy, tipo):
        """Icono sobre la cabeza: moneda (quiere comprar), globo (falta contarle el chisme), ? (sin interrogar)."""
        if tipo == "compra":
            circulo(cx, cy, 11, (0.25, 0.15, 0.0, 0.9), 16)
            circulo(cx, cy, 9, (1.0, 0.8, 0.25, 1), 16)
            self.chico.centrado("$", cx, cy - 10, (0.35, 0.2, 0.0, 1))
        elif tipo == "chisme":
            rect(cx - 13, cy - 9, 26, 17, (1, 1, 1, 0.92))
            glDisable(GL_TEXTURE_2D)
            glColor4f(1, 1, 1, 0.92)
            glBegin(GL_TRIANGLE_FAN)
            glVertex2f(cx - 6, cy + 8)
            glVertex2f(cx + 1, cy + 8)
            glVertex2f(cx - 7, cy + 14)
            glEnd()
            for k in (-1, 0, 1):
                circulo(cx + k * 6, cy, 2, (0.15, 0.15, 0.2, 1), 6)
        else:
            circulo(cx, cy, 10, (0.05, 0.12, 0.2, 0.9), 16)
            self.chico.centrado("?", cx, cy - 10, (0.55, 0.9, 1, 1))

    def _sugerencia(self, partida):
        """(tecla, texto) de lo que se puede hacer justo aquí, o None."""
        if partida.rol == "comerciante":
            if partida.mascara <= 0 and ronda.peligro(partida) > 0.02:      # un chismoso te está mirando
                if partida.mascara_espera <= 0:
                    return "F", "ponte la máscara: ¡te están mirando!"
                return None, f"¡Te están mirando! Escóndete (máscara en {int(partida.mascara_espera) + 1} s)"
            r = partida.recurso_cercano()
            if r:
                return "E", f"recoger {r.tipo}", (r.x, partida.jugador.y + 1.2, r.z)
            if partida.pista_cercana() and any(q.progreso > 0 for q in partida.activas()):
                return "E", "reforzar la pista (1 tronco)"
            a = partida.cliente_cercano()
            if a:
                if a in partida.clientes_listos():
                    return "E", f"vender amuleto a {a.nombre} (${partida.precio(a)})", (a.x, a.y + a.hs + 2.1 * a.escala, a.z)
                if not a.convencido:
                    return "E", f"contarle el chisme a {a.nombre}", (a.x, a.y + a.hs + 2.1 * a.escala, a.z)
                # cree, pero ahora no compra (mismas reglas que vender): se dice por qué en vez de ofrecer la E
                if not reglas.PERSONALIDADES[a.personalidad]["compra"]:
                    return None, f"{a.nombre} no compra amuletos"
                if a.compras >= 3:
                    return None, f"{a.nombre} ya tiene sus amuletos"
                if a.compra_ronda == partida.ronda:
                    return None, f"{a.nombre} ya compró hoy"
                if partida.fase_dia() in ("noche", "manana"):
                    return None, f"{a.nombre} compra por la tarde"
                return None, f"{a.nombre} ({reglas.PERSONALIDADES[a.personalidad]['texto']})"
            if partida.fase_dia() == "noche":
                faltan = partida.plan_noche()[0]
                puede = lambda t: all(partida.inv[k] >= v for k, v in reglas.RECETAS[t].items())
                t = partida.tramo_cercano()
                if t and "destrozo" in faltan:
                    if puede("destrozo"):
                        return "V", "romper la valla: tu destrozo", (t["x"], altura(t["x"], t["z"]) + 1.7, t["z"])
                    return None, "Aquí puedes romper la valla (V) cuando tengas 2 troncos"
                ex, ez = partida.entrada_cercana()
                j = partida.jugador
                if (ex - j.x) ** 2 + (ez - j.z) ** 2 < 9:
                    for letra, tipo in (("Z", "huella"), ("X", "ofrenda")):
                        if tipo in faltan and puede(tipo):
                            return letra, f"dejar {reglas.UNA[tipo]} aquí", (ex, altura(ex, ez) + 1.7, ez)
        else:
            p = partida.pista_cercana()
            if p:
                return "E", f"pulsa para analizar la pista ({p.tipo})", (p.x, partida.jugador.y + 1.0, p.z)
            a = partida.cliente_cercano()
            if a:
                return "E", f"interrogar a {a.nombre}", (a.x, a.y + a.hs + 2.1 * a.escala, a.z)
        return None

    # ------------------------------------------------------------------ menú
    TARJETAS = (
        dict(rol="comerciante", titulo="COMERCIANTE", gancho="Inventa un monstruo. Véndeles el miedo.",
             color=(1.0, 0.8, 0.3), tecla="1",
             puntos=("De noche, deja pistas falsas mientras duermen", "De día, cuéntales el chisme a los aldeanos",
                     "Véndeles amuletos y paga tu deuda")),
        dict(rol="detective", titulo="DETECTIVE", gancho="Todos creen en la Bestia. Tú no.",
             color=(0.5, 0.85, 1.0), tecla="2",
             puntos=("Recorre los caminos y encuentra las pistas", "Interroga a los aldeanos",
                     "Desmiéntelas antes de la noche final")),
    )

    DIF_TEXTO = {"facil": "Más materiales, aldeanos crédulos y más tiempo para responder.",
                 "normal": "La experiencia pensada: ni regalado ni imposible.",
                 "dificil": "Pocos materiales, rivales rápidos y poco tiempo para pensar."}
    DIF_COLOR = {"facil": (0.5, 1.0, 0.6), "normal": (1.0, 0.85, 0.45), "dificil": (1.0, 0.45, 0.4)}

    @staticmethod
    def rect_tarjeta(i):
        return ANCHO / 2 - 450 + i * 470, 262, 430, 250

    @staticmethod
    def _dentro(raton, x, y, w, h):
        return raton is not None and x <= raton[0] <= x + w and y <= raton[1] <= y + h

    def _chip(self, raton, x, y, tecla, nombre, valor, w=None):
        """Botón pequeño de ajuste: tecla, nombre y valor. Devuelve (ancho, encima)."""
        txt = f"{nombre}  {valor}" if valor else nombre
        w = w or self.chico.ancho(txt) + 64
        sobre = self._dentro(raton, x, y, w, 34)
        rect(x, y, w, 34, (1, 1, 1, 0.14 if sobre else 0.06))
        rect(x, y + 33, w, 1, (1, 0.85, 0.5, 0.8 if sobre else 0.25))
        self.chico.dibujar(tecla, x + 10, y + 8, (1, 0.85, 0.5, 1))
        self.chico.dibujar(txt, x + 14 + self.chico.ancho(tecla) + 10, y + 8, (1, 1, 1, 1 if sobre else 0.85))
        return w, sobre

    def menu(self, t, raton=None):
        """Menú principal. Devuelve lo que está bajo el ratón: ('rol', i), ('dif', clave), ('tecla', código) o None."""
        sobre = None
        rect(0, 0, ANCHO, ALTO, (0, 0, 0, 0.35))
        rect(0, 0, ANCHO, 250, (0, 0, 0, 0.35))
        self.grande.centrado("La Aldea Que Creyó", ANCHO / 2, 34, (1, 0.9, 0.6, 1))
        self.medio.centrado("El precio de una mentira", ANCHO / 2, 104, (1, 1, 1, 0.85))
        # selector de dificultad (control segmentado)
        self.chico.centrado("DIFICULTAD", ANCHO / 2, 146, (1, 1, 1, 0.5))
        ws, x0 = 150, ANCHO / 2 - 225
        for i, clave in enumerate(("facil", "normal", "dificil")):
            x = x0 + i * ws
            col = self.DIF_COLOR[clave]
            act = A.dificultad == clave
            enc = self._dentro(raton, x, 170, ws - 6, 40)
            if enc:
                sobre = ("dif", clave)
            rect(x, 170, ws - 6, 40, (*col, 0.85) if act else (1, 1, 1, 0.14 if enc else 0.06))
            if not act:
                rect(x, 209, ws - 6, 1, (*col, 0.6))
            self.medio.centrado(reglas.DIFICULTADES[clave]["nombre"], x + (ws - 6) / 2, 176,
                                (0.06, 0.06, 0.08, 1) if act else (*col, 1))
        self.chico.centrado(self.DIF_TEXTO[A.dificultad] + "   (F4)", ANCHO / 2, 220, (1, 1, 1, 0.7))
        # roles
        for i, c in enumerate(self.TARJETAS):
            x, y, w, h = self.rect_tarjeta(i)
            hover = self._dentro(raton, x, y, w, h)
            if hover:
                sobre = ("rol", i)
            col = c["color"]
            y += -6 if hover else 0
            rect(x - 2, y - 2, w + 4, h + 4, (*col, 0.85 if hover else 0.25))
            rect(x, y, w, h, (0.05, 0.05, 0.08, 0.94))
            rect(x, y, 6, h, (*col, 1))
            self.chico.dibujar(f"{c['tecla']}", x + w - 34, y + 18, (*col, 0.8))
            self.medio.dibujar(c["titulo"], x + 30, y + 16, (*col, 1))
            self.chico.dibujar(c["gancho"], x + 30, y + 52, (1, 1, 1, 0.95))
            rect(x + 30, y + 84, w - 60, 1, (1, 1, 1, 0.1))
            for k, p in enumerate(c["puntos"]):
                circulo(x + 36, y + 110 + k * 30, 3, (*col, 0.9))
                self.chico.dibujar(p, x + 50, y + 100 + k * 30, (0.85, 0.88, 0.92, 1))
            bx, by, bw = x + 30, y + h - 56, w - 60
            rect(bx, by, bw, 38, (*col, 0.95 if hover else 0.18))
            self.medio.centrado("JUGAR", bx + bw / 2, by + 5, (0.06, 0.06, 0.08, 1) if hover else (*col, 1))
        # ajustes: una fila de botones (clic o su tecla)
        import pygame
        pct = lambda v: f"{round(v * 100)}%"
        w_, h_ = A.tamano
        chips = [(pygame.K_F5, "F5", "Calidad", A.calidad), (pygame.K_F10, "F10", "Visión", f"{A.fov}°"),
                 (pygame.K_F6, "F6", "Resolución", f"{w_}x{h_}"),
                 (pygame.K_F11, "F11", "Pantalla completa", "sí" if A.pantalla_completa else "no")]
        chips2 = [(pygame.K_F7, "F7", "Música", pct(A.vol_musica)), (pygame.K_F8, "F8", "Efectos", pct(A.vol_efectos)),
                  (pygame.K_F9, "F9", "Voces", pct(A.vol_voces)), (pygame.K_c, "C", "Créditos", ""),
                  (pygame.K_q, "Q", "Salir", "")]
        for fila, y in ((chips, ALTO - 150), (chips2, ALTO - 104)):
            anchos = [self.chico.ancho(f"{n}  {v}" if v else n) + self.chico.ancho(tk) + 44 for _, tk, n, v in fila]
            x = ANCHO / 2 - (sum(anchos) + 12 * (len(fila) - 1)) / 2
            for (cod, tk, n, v), wch in zip(fila, anchos):
                _, enc = self._chip(raton, x, y, tk, n, v, wch)
                if enc:
                    sobre = ("tecla", cod)
                x += wch + 12
        self.chico.centrado("F6 y F11 reinician el juego para aplicarse", ANCHO / 2, ALTO - 52, (1, 1, 1, 0.4))
        return sobre

    def destello(self, col, a):
        """Brillo de colores en los bordes de la pantalla (momento clave)."""
        k = 0.22 * a
        for i in range(6):
            g = 8 + i * 10
            c = (*col[:3], k * (1 - i / 6))
            rect(0, 0, ANCHO, g, c)
            rect(0, ALTO - g, ANCHO, g, c)
            rect(0, 0, g, ALTO, c)
            rect(ANCHO - g, 0, g, ALTO, c)

    COMO = {
        "comerciante": ("Cómo se juega: el comerciante", (1, 0.82, 0.4), [
            ("NOCHE", "Junta materiales (E) y deja trampas (Z X V). Si un chismoso con antorcha te va a ver, "
             "ponte la máscara (F)", "pista_huella"),
            ("MAÑANA", "Los aldeanos encuentran tus pistas. Cuéntales el chisme (E) para que corra el rumor", None),
            ("TARDE", "Quien cree en la Bestia te compra un amuleto (E). Junta $280 antes de la noche final",
             "amuleto")]),
        "detective": ("Cómo se juega: el detective", (0.5, 0.85, 1.0), [
            ("NOCHE", "Duermes. Mientras tanto, el comerciante deja pistas falsas en los caminos", "pista_aullido"),
            ("DÍA", "Sigue la flecha, encuentra cada pista y analízala (E): responde con 1, 2, 3 o clic", "acc_lupa"),
            ("META", "Desmiente 3 pistas antes de la noche final. Si te equivocas 3 veces, pierdes", "pista_destrozo")]),
    }

    def como_jugar(self, rol, t):
        """Tarjeta de tres pasos antes de empezar: qué pasa de noche, de día y cómo se gana."""
        titulo, col, pasos = self.COMO[rol]
        rect(0, 0, ANCHO, ALTO, (0.02, 0.02, 0.04, 0.6))
        w, h = 900, 400
        x0, y0 = ANCHO / 2 - w / 2, ALTO / 2 - h / 2
        tarjeta(x0, y0, w, h, 22, (0.08, 0.09, 0.12, 0.97))
        self.medio.centrado(titulo, ANCHO / 2, y0 + 26, (*col, 1))
        cw = (w - 80) / 3
        for i, (fase, texto, icono) in enumerate(pasos):
            cx = x0 + 40 + i * cw
            rrect(cx + 6, y0 + 76, cw - 12, 250, 16, (1, 1, 1, 0.04))
            circulo(cx + 36, y0 + 106, 15, (*col, 1), 20)
            self.chico.centrado(str(i + 1), cx + 36, y0 + 95, (0.06, 0.06, 0.08, 1), sombra=False)
            self.mini.dibujar(fase, cx + 60, y0 + 98, (*col, 1))
            if icono:
                self.modelo_icono(icono, cx + cw / 2, y0 + 172, 80)
            else:
                circulo(cx + cw / 2, y0 + 172, 30, (1, 1, 1, 0.06), 24)
                self.grande.centrado("!", cx + cw / 2, y0 + 136, (*col, 1))
            for k, ln in enumerate(self._partir(texto, 30)):
                self.chico.centrado(ln, cx + cw / 2, y0 + 226 + k * 22, (1, 1, 1, 0.9))
        self.chico.centrado("Pulsa cualquier tecla o haz clic para empezar", ANCHO / 2, y0 + h - 46,
                            (1, 1, 1, 0.5 + 0.35 * math.sin(t * 3)))

    def pausa(self, t):
        """Pausa: controles a la izquierda, opciones a la derecha, en tarjetas."""
        rect(0, 0, ANCHO, ALTO, (0.02, 0.02, 0.04, 0.62))
        self.grande.centrado("Pausa", ANCHO / 2, 50, (1, 0.93, 0.75, 1))
        x0, y0, w, h = ANCHO / 2 - 450, 150, 520, 420
        tarjeta(x0, y0, w, h, 20, (0.08, 0.09, 0.12, 0.95))
        self.mini.dibujar("CONTROLES", x0 + 28, y0 + 22, (1, 0.85, 0.5, 1))
        filas = [("W A S D", "mover"), ("Shift", "correr"), ("Espacio", "saltar"), ("Ratón", "mirar"),
                 ("E", "recoger · chisme · vender · interrogar · analizar"), ("Z X V · F", "trampas y máscara (de noche)"),
                 ("B", "botas veloces"), ("1  2  3", "responder el análisis"), ("F1  F3", "cámara: primera o tercera persona")]
        y = y0 + 54
        for tecla, texto in filas:
            ancho = self.chico.ancho(tecla) + 18
            rrect(x0 + 28, y - 2, ancho, 26, 7, (1, 1, 1, 0.08))
            self.chico.dibujar(tecla, x0 + 37, y, (1, 0.88, 0.6, 1))
            self.chico.dibujar(texto, x0 + 160, y, (1, 1, 1, 0.85))
            y += 38
        x1, w1 = x0 + w + 20, 360
        tarjeta(x1, y0, w1, h, 20, (0.08, 0.09, 0.12, 0.95))
        self.mini.dibujar("OPCIONES", x1 + 28, y0 + 22, (1, 0.85, 0.5, 1))
        pct = lambda v: f"{round(v * 100)} %"
        ops = [("F7", "Música", pct(A.vol_musica)), ("F8", "Efectos", pct(A.vol_efectos)),
               ("F9", "Voces", pct(A.vol_voces)), ("F10", "Visión", f"{A.fov}°")]
        y = y0 + 54
        for tecla, nombre, valor in ops:
            rrect(x1 + 28, y - 2, 44, 26, 7, (1, 1, 1, 0.08))
            self.chico.centrado(tecla, x1 + 50, y, (1, 0.88, 0.6, 1))
            self.chico.dibujar(nombre, x1 + 88, y, (1, 1, 1, 0.85))
            self.chico.dibujar(valor, x1 + w1 - 28 - self.chico.ancho(valor), y, (1, 1, 1, 1))
            y += 38
        y += 20
        for tecla, texto, c in (("Esc", "seguir jugando", (0.5, 1, 0.65)), ("M", "menú principal", (1, 1, 1)),
                                ("Q", "salir del juego", (1, 0.6, 0.55))):
            rrect(x1 + 28, y - 6, w1 - 56, 40, 12, (*c, 0.1))
            self.chico.dibujar(tecla, x1 + 44, y + 3, (*c, 1))
            self.chico.dibujar(texto, x1 + 100, y + 3, (1, 1, 1, 0.9))
            y += 50

    def resumen(self, partida, a=1.0):
        """Estadísticas de la partida, debajo del título del final."""
        mm, ss = divmod(int(partida.jugado), 60)
        if partida.rol == "comerciante":
            filas = [("Dinero", f"${partida.dinero} / ${reglas.DEUDA}"), ("Amuletos vendidos", str(partida.vendidas)),
                     ("Pistas colocadas", str(partida.fabricadas)), ("Pistas desmentidas", str(partida.desmentidas)),
                     ("Te reconocieron de noche", str(partida.reconocido)),
                     ("Aldeanos convencidos", f"{partida.n_convencidos()} / {len(partida.aldeanos)}"),
                     ("Tiempo", f"{mm}:{ss:02d}")]
        else:
            filas = [("Pistas desmentidas", f"{partida.desmentidas} / 3"),
                     ("Aldeanos interrogados", str(sum(1 for q in partida.aldeanos if q.interrogado))),
                     ("Aldeanos convencidos", f"{partida.n_convencidos()} / {len(partida.aldeanos)}"),
                     ("Pistas del comerciante", str(len(partida.pistas))), ("Tiempo", f"{mm}:{ss:02d}")]
        x0, y0 = ANCHO / 2 - 230, ALTO * 0.40 + 150
        rect(x0 - 20, y0 - 14, 480, 38 + 28 * len(filas), (0, 0, 0, 0.35 * a))
        self.chico.centrado("RESUMEN DE LA PARTIDA", ANCHO / 2, y0, (1, 0.85, 0.5, a))
        for n, (k, v) in enumerate(filas):
            y = y0 + 34 + n * 28
            self.chico.dibujar(k, x0, y, (0.85, 0.88, 0.95, a))
            self.chico.dibujar(v, x0 + 440 - self.chico.ancho(v), y, (1, 1, 1, a))

    def creditos(self, t):
        rect(0, 0, ANCHO, ALTO, (0.02, 0.02, 0.04, 0.985))
        self.grande.centrado("La Aldea Que Creyó", ANCHO / 2, 70, (1, 0.9, 0.6, 1))
        self.medio.centrado("El precio de una mentira", ANCHO / 2, 140, (1, 1, 1, 0.9))
        rect(ANCHO / 2 - 40, 190, 80, 1, (1, 0.85, 0.5, 0.7))
        filas = [("Equipo", "Sebastián Huaypar  ·  Darcy Ortega"),
                 ("Curso", "Computación Gráfica"),
                 ("Motor", "Python · PyGame · PyOpenGL (OpenGL clásico, sin shaders)"),
                 ("Modelado 3D", "Blender, controlado con scripts de Python"),
                 ("Texturas", "Pixel art generado por código"),
                 ("Intros y finales", "Animados por código en Python/OpenGL, sin video"),
                 ("Música", "Suno"), ("Voces", "ElevenLabs"), ("Guion", "Escrito por el equipo")]
        y = 235
        for k, v in filas:
            self.chico.dibujar(k, ANCHO / 2 - 260, y, (1, 0.85, 0.5, 1))
            self.chico.dibujar(v, ANCHO / 2 - 90, y, (0.9, 0.92, 0.97, 1))
            y += 34
        self.chico.centrado("Pulsa cualquier tecla para volver", ANCHO / 2, ALTO - 70,
                            (1, 1, 1, 0.5 + 0.4 * math.sin(t * 3)))

    # ------------------------------------------------------------------ finales
    def final(self, partida):
        t = partida.tiempo_final
        final = guion.FINALES[guion.clave_final(partida)]
        titulo, col = final["titulo"], final["color"]
        pasos = [(paso[0], paso[1].format(razon=partida.razon)) for paso in final["pasos"]]
        k = min(1.0, t / 1.5)
        self.grande.centrado(titulo, ANCHO / 2, 40, (*col[:3], k))
        rect(ANCHO / 2 - 450, 120, 900, 250, (0, 0, 0, 0.0))
        y = 125
        for (cuando, texto) in pasos:
            if t >= cuando:
                a = min(1.0, (t - cuando) / 1.2)
                self.medio.centrado(texto, ANCHO / 2, y, (1, 1, 1, a))
                y += 36
        if t > pasos[-1][0] + 4:
            self.chico.centrado("R: jugar con el otro rol    ·    Enter: menú    ·    Q: salir", ANCHO / 2, ALTO - 40, (1, 1, 1, 0.9))
