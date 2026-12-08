"""Interfaz 2D: menú, HUD, minimapa, burbujas de los aldeanos y pantallas finales."""
import math
import pygame
from OpenGL.GL import (
    glBindTexture, glGenTextures, glTexParameteri, glTexImage2D, glColor4f, glColor3f, glBegin, glEnd,
    glVertex2f, glTexCoord2f, glOrtho, glPushMatrix, glPopMatrix, glMatrixMode, glLoadIdentity,
    glEnable, glDisable, glBlendFunc, glGetDoublev, glGetIntegerv,
    GL_TEXTURE_2D, GL_PROJECTION, GL_MODELVIEW, GL_DEPTH_TEST, GL_LIGHTING, GL_FOG, GL_BLEND,
    GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_QUADS, GL_TRIANGLE_FAN, GL_LINE_LOOP,
    GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER, GL_LINEAR, GL_RGBA, GL_UNSIGNED_BYTE,
    GL_MODELVIEW_MATRIX, GL_PROJECTION_MATRIX, GL_VIEWPORT,
)
from OpenGL.GLU import gluProject
from .config import ANCHO, ALTO
from . import reglas
from .camaras import NOMBRES

COLOR_PISTA = {"huella": (0.65, 0.45, 0.25), "aullido": (0.9, 0.8, 0.3), "destrozo": (0.8, 0.5, 0.5)}
COLOR_RECURSO = {"troncos": (0.6, 0.4, 0.2), "huesos": (0.95, 0.95, 0.85), "barro": (0.45, 0.3, 0.15)}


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

    def centrado(self, texto, cx, y, color=(1, 1, 1, 1)):
        self.dibujar(texto, cx - self.ancho(texto) / 2, y, color)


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


def circulo(cx, cy, r, color, n=18):
    glDisable(GL_TEXTURE_2D)
    glColor4f(*(color if len(color) == 4 else (*color, 1)))
    glBegin(GL_TRIANGLE_FAN)
    glVertex2f(cx, cy)
    for i in range(n + 1):
        a = 6.2832 * i / n
        glVertex2f(cx + r * math.cos(a), cy + r * math.sin(a))
    glEnd()


class Interfaz:
    def __init__(self):
        self.chico = Texto(pygame.font.SysFont("segoeui,arial", 16))
        self.medio = Texto(pygame.font.SysFont("segoeui,arial", 22, bold=True))
        self.grande = Texto(pygame.font.SysFont("segoeui,arial", 54, bold=True))
        self.matrices = None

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
        return sx, ALTO - sy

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
        escala = r / 46.0
        circulo(cx, cy, r + 3, (0, 0, 0, 0.55), 40)
        circulo(cx, cy, r, (0.15, 0.30, 0.15, 0.75), 40)

        def pt(x, z):
            return cx + x * escala, cy + z * escala

        def dentro(sx, sy):
            return (sx - cx) ** 2 + (sy - cy) ** 2 < (r - 3) ** 2
        # muralla y plaza
        glDisable(GL_TEXTURE_2D)
        glColor4f(0.7, 0.7, 0.7, 0.9)
        glBegin(GL_QUADS)
        for (x0, z0, x1, z1) in ((-36, -30.5, 36, -29.5),):
            for a, b in ((x0, z0), (x1, z0), (x1, z1), (x0, z1)):
                glVertex2f(*pt(a, b))
        glEnd()
        for c in partida.mundo.casas:
            sx, sy = pt(c["x"], c["z"])
            if dentro(sx, sy):
                rect(sx - 3, sy - 3, 6, 6, (0.55, 0.38, 0.2, 0.95))
        if partida.rol == "detective":
            for p in partida.activas():
                if (p.x - partida.jugador.x) ** 2 + (p.z - partida.jugador.z) ** 2 < 26 ** 2:
                    sx, sy = pt(p.x, p.z)
                    if dentro(sx, sy):
                        circulo(sx, sy, 4, (1, 0.25, 0.25, 0.9))
        else:
            for rc in partida.recursos:
                if rc.activo:
                    sx, sy = pt(rc.x, rc.z)
                    if dentro(sx, sy):
                        circulo(sx, sy, 3, (*COLOR_RECURSO[rc.tipo], 1), 8)
            for p in partida.activas():
                sx, sy = pt(p.x, p.z)
                if dentro(sx, sy):
                    circulo(sx, sy, 3.5, (*COLOR_PISTA[p.tipo], 1), 8)
        for a in partida.aldeanos:
            sx, sy = pt(a.x, a.z)
            if dentro(sx, sy):
                col = (1.0, 0.3, 0.25, 1) if a.convencido else ((1, 0.85, 0.3, 1) if a.vistas_ids else (0.8, 0.8, 0.8, 1))
                circulo(sx, sy, 3, col, 8)
        sx, sy = pt(partida.ia.x, partida.ia.z)
        if dentro(sx, sy):
            circulo(sx, sy, 4, (0.3, 0.55, 1.0, 1), 10)
        j = partida.jugador
        sx, sy = pt(j.x, j.z)
        circulo(sx, sy, 4.5, (1, 1, 1, 1), 10)
        a = math.radians(j.yaw)
        glColor4f(1, 1, 1, 1)
        glBegin(GL_LINE_LOOP)
        glVertex2f(sx + math.sin(a) * 9, sy + math.cos(a) * 9)
        glVertex2f(sx + math.sin(a + 2.5) * 4, sy + math.cos(a + 2.5) * 4)
        glVertex2f(sx + math.sin(a - 2.5) * 4, sy + math.cos(a - 2.5) * 4)
        glEnd()

    # ------------------------------------------------------------------ HUD
    def hud(self, partida, camaras, fps):
        j = partida.jugador
        # panel superior izquierdo
        rect(12, 10, 330, 138, (0, 0, 0, 0.5))
        rol = "COMERCIANTE" if partida.rol == "comerciante" else "DETECTIVE"
        self.medio.dibujar(f"{rol}  ·  Noche {partida.ronda}/{reglas.RONDAS}", 22, 14, (1, 0.9, 0.55, 1))
        barra(22, 46, 310, 10, partida.t / reglas.RONDA_SEG, (0.55, 0.65, 1.0) if partida.t < 70 else (1.0, 0.5, 0.3))
        if partida.rol == "comerciante":
            self.chico.dibujar(f"Dinero: ${partida.dinero}  /  Deuda: ${reglas.DEUDA}", 22, 62, (1, 0.95, 0.6, 1))
            barra(22, 84, 310, 10, partida.dinero / reglas.DEUDA, (1.0, 0.8, 0.2))
            inv = partida.inv
            self.chico.dibujar(f"Troncos {inv['troncos']}   Huesos {inv['huesos']}   Barro {inv['barro']}",
                               22, 100, (0.9, 1, 0.9, 1))
            self.chico.dibujar("Z huella · X aullido · V destrozo · B botas ($40)", 22, 122, (0.8, 0.85, 1, 1))
        else:
            self.chico.dibujar(f"Pistas desmentidas: {partida.desmentidas}/3", 22, 62, (0.6, 1, 0.7, 1))
            barra(22, 84, 310, 10, partida.desmentidas / 3, (0.4, 0.9, 0.5))
            self.chico.dibujar("Mantén E junto a una pista para analizarla", 22, 100, (0.9, 1, 0.9, 1))
            self.chico.dibujar("Puntos rojos del mapa = pistas cercanas", 22, 122, (0.8, 0.85, 1, 1))
        # creencia colectiva (regla de tres)
        vistos = partida.tipos_vistos()
        x0 = ANCHO - 330
        rect(x0 - 10, 10, 320, 104, (0, 0, 0, 0.5))
        self.medio.dibujar("Creencia en la Bestia", x0, 14, (1, 0.6, 0.5, 1))
        for i, t in enumerate(reglas.TIPOS):
            col = (1.0, 0.45, 0.3, 1) if t in vistos else (0.3, 0.3, 0.3, 0.9)
            rect(x0 + i * 100, 46, 90, 22, col)
            self.chico.centrado(t, x0 + i * 100 + 45, 48, (1, 1, 1, 1))
        nc = partida.n_convencidos()
        self.chico.dibujar(f"Aldeanos convencidos: {nc}/{len(partida.aldeanos)}  (3 = aldea entera)", x0, 76,
                           (1, 0.9, 0.8, 1))
        if partida.colectiva():
            self.chico.dibujar("¡LA ALDEA CREE EN LA BESTIA!", x0, 94, (1.0, 0.35, 0.25, 1))
        # indicaciones contextuales
        sugerencia = self._sugerencia(partida)
        if sugerencia:
            self.medio.centrado(sugerencia, ANCHO / 2, ALTO - 90, (1, 1, 1, 1))
        # avisos
        y = ALTO - 160
        for texto, seg, col in reversed(partida.avisos):
            self.chico.centrado(texto, ANCHO / 2, y, (*col, min(1.0, seg)))
            y -= 22
        self.chico.dibujar(f"{NOMBRES[camaras.modo]}  [F1 F2 F3 / C]   ·   {fps:.0f} FPS", 14, ALTO - 26,
                           (1, 1, 1, 0.8))
        self.minimapa(partida, camaras.yaw)
        if camaras.modo == 1:      # mira
            rect(ANCHO / 2 - 1, ALTO / 2 - 8, 2, 16, (1, 1, 1, 0.5))
            rect(ANCHO / 2 - 8, ALTO / 2 - 1, 16, 2, (1, 1, 1, 0.5))

    def _sugerencia(self, partida):
        if partida.rol == "comerciante":
            r = partida.recurso_cercano()
            if r:
                return f"E: recoger {r.tipo}"
            a = partida.cliente_cercano()
            if a:
                if a.convencido and a.compras < 3:
                    return f"E: vender amuleto a {a.nombre} (${partida.precio(a)})"
                return f"{a.nombre} ({reglas.PERSONALIDADES[a.personalidad]['texto']})"
        else:
            p = partida.pista_cercana()
            if p:
                return f"Mantén E: analizar la pista ({p.tipo})"
        return ""

    # ------------------------------------------------------------------ menú
    def menu(self, t):
        rect(0, 0, ANCHO, ALTO, (0, 0, 0, 0.45))
        self.grande.centrado("La Aldea Que Creyó", ANCHO / 2, 70, (1, 0.9, 0.6, 1))
        self.medio.centrado("Tres personas hacen un tigre", ANCHO / 2, 140, (1, 1, 1, 0.9))
        rect(ANCHO / 2 - 330, 200, 660, 330, (0, 0, 0, 0.62))
        lineas = [
            ("Un rumor repetido por tres personas se vuelve verdad.", (1, 1, 1, 1)),
            ("La Bestia no existe. Tú decides si hacerla creer... o desenmascararla.", (1, 1, 1, 1)),
            ("", None),
            ("1  ·  COMERCIANTE: eres el único sin clientes y debes $260.", (1, 0.85, 0.4, 1)),
            ("      Recoge recursos, fabrica pistas falsas y véndeles protección.", (0.9, 0.9, 0.9, 1)),
            ("2  ·  DETECTIVE: desmiente 3 pistas falsas antes de la noche final.", (0.55, 0.9, 1, 1)),
            ("      Si la noche llega primero, la Bestia 'aparecerá'.", (0.9, 0.9, 0.9, 1)),
            ("", None),
            ("Cámaras: F1 primera persona · F2 segunda (retrovisor) · F3 tercera (dron) · C cambia", (0.8, 0.9, 1, 1)),
            ("Mover: WASD · Mirar: ratón (1ª y 2ª) o clic derecho o Q/R (3ª) · E: acción", (0.8, 0.9, 1, 1)),
        ]
        y = 216
        for texto, col in lineas:
            if col:
                self.chico.centrado(texto, ANCHO / 2, y, col)
            y += 26
        k = 0.6 + 0.4 * math.sin(t * 3)
        self.medio.centrado("Pulsa 1 (Comerciante) o 2 (Detective)", ANCHO / 2, 556, (1, 1, 1, k))

    # ------------------------------------------------------------------ finales
    def final(self, partida):
        t = partida.tiempo_final
        gano = partida.fase == "gano"
        mercader = partida.rol == "comerciante"
        if mercader and gano:
            titulo, col = "¡DEUDA PAGADA!", (1.0, 0.85, 0.3, 1)
            pasos = [
                (2, "Sobre la muralla, una silueta enorme observa la aldea..."),
                (7, "Es la Bestia. Incluso tú empiezas a creer que es real."),
                (13, "Los aldeanos se arman de valor e investigan con antorchas..."),
                (19, "Era una ilusión: ramas, sombras y las antorchas que tú mismo colocaste."),
                (25, "Hallan tus huellas de madera, el cuerno y la valla serrada."),
                (31, "Todos exigen que les devuelvas el dinero. El negocio se desploma."),
                (38, "El comerciante logró que toda una aldea creyera en algo inexistente,"),
                (42, "hasta terminar creyéndolo él mismo. La Bestia nunca existió."),
            ]
        elif mercader:
            titulo, col = "TE QUEDASTE SIN NADA", (1.0, 0.4, 0.35, 1)
            pasos = [
                (2, partida.razon),
                (6, "No puedes pagar tu deuda. Una figura encapuchada cruza el portón."),
                (12, "El acreedor se lleva tu tienda, tus cajas y hasta tu sombrero."),
                (18, "Quedas solo y abandonado. Nadie volverá a creerte."),
                (24, "Una mentira sin pruebas suficientes no basta para hacer un tigre."),
            ]
        elif gano:
            titulo, col = "¡CASO RESUELTO!", (0.5, 1.0, 0.65, 1)
            pasos = [
                (2, partida.razon),
                (7, "La aldea descubre que las huellas, el cuerno y la valla eran falsos."),
                (13, "La Bestia nunca apareció. El rumor se deshace antes de volverse verdad."),
                (19, "Tres personas pueden hacer un tigre... pero la verdad puede deshacerlo."),
            ]
        else:
            titulo, col = "LLEGASTE TARDE", (1.0, 0.4, 0.35, 1)
            pasos = [
                (2, partida.razon),
                (6, "La noche cayó y toda la aldea cree. Sobre la muralla aparece la Bestia."),
                (12, "No existe, pero ya no importa: el rumor la hizo real."),
                (18, "Tres personas hacen un tigre."),
            ]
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
            self.chico.centrado("Enter: volver al menú    ·    Esc: salir", ANCHO / 2, ALTO - 40, (1, 1, 1, 0.9))
