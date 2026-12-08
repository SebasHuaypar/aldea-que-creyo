"""Ventana, ciclo principal, cámara, entrada y dibujo de cada cuadro."""
import math
import random
import sys
import pygame
from OpenGL.GL import (
    glViewport, glClear, glClearColor, glEnable, glDisable, glMatrixMode,
    glLoadIdentity, glShadeModel, glColorMaterial, glBlendFunc, glReadPixels,
    glBindTexture, glGenTextures, glTexParameteri, glTexImage2D, glColor4f,
    glColor3f, glBegin, glEnd, glVertex2f, glTexCoord2f, glOrtho, glPushMatrix,
    glPopMatrix, glDepthMask,
    GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT, GL_DEPTH_TEST, GL_LIGHTING,
    GL_COLOR_MATERIAL, GL_NORMALIZE, GL_TEXTURE_2D, GL_PROJECTION, GL_MODELVIEW,
    GL_SMOOTH, GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE, GL_BLEND, GL_SRC_ALPHA,
    GL_ONE_MINUS_SRC_ALPHA, GL_ONE, GL_RGB, GL_RGBA, GL_UNSIGNED_BYTE, GL_QUADS,
    GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER, GL_LINEAR, GL_FALSE, GL_TRUE,
    GL_FOG, GL_MULTISAMPLE,
)
from OpenGL.GLU import gluPerspective, gluLookAt

from . import malla
from .config import ANCHO, ALTO, FPS, VELOCIDAD_HORA
from .luces import Ambiente, COLOR_FUEGO
from .mundo import Mundo, altura
from .personaje import Personaje
from .texturas import Texturas


class Camara:
    """Cámara orbital que sigue a un objetivo (estilo 3/4 de arriba, como la referencia)."""

    def __init__(self):
        self.yaw = 28.0
        self.pitch = 40.0
        self.dist = 30.0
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

    def aplicar(self):
        yaw, pitch = math.radians(self.yaw), math.radians(self.pitch)
        ox = self.dist * math.cos(pitch) * math.sin(yaw)
        oy = self.dist * math.sin(pitch)
        oz = self.dist * math.cos(pitch) * math.cos(yaw)
        cx, cy, cz = self.objetivo[0] + ox, self.objetivo[1] + oy, self.objetivo[2] + oz
        cy = max(cy, altura(cx, cz) + 1.8)       # que la cámara no se hunda en una colina
        self.pos = [cx, cy, cz]
        gluLookAt(cx, cy, cz, *self.objetivo, 0, 1, 0)

    def direccion_adelante(self):
        """Vector (x, z) hacia donde mira la cámara en el plano del suelo."""
        yaw = math.radians(self.yaw)
        return -math.sin(yaw), -math.cos(yaw)


class Texto:
    """Texto de pantalla: se renderiza con pygame.font y se sube como textura."""

    def __init__(self, fuente):
        self.fuente = fuente
        self.cache = {}

    def _textura(self, texto):
        if texto in self.cache:
            return self.cache[texto]
        sup = self.fuente.render(texto, True, (255, 255, 255))
        datos = pygame.image.tostring(sup, "RGBA", True)
        tex = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, tex)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, sup.get_width(), sup.get_height(), 0,
                     GL_RGBA, GL_UNSIGNED_BYTE, datos)
        self.cache[texto] = (tex, sup.get_width(), sup.get_height())
        return self.cache[texto]

    def dibujar(self, texto, x, y, color=(1, 1, 1, 1)):
        tex, w, h = self._textura(texto)
        glBindTexture(GL_TEXTURE_2D, tex)
        for (dx, dy, col) in ((2, 2, (0, 0, 0, 0.7)), (0, 0, color)):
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


VENDEDORES = {   # puesto: ropa, pantalón, piel, pelo, tela, accesorios, escala
    "puesto_fruta": ((0.35, 0.62, 0.32), (0.4, 0.3, 0.2), (0.90, 0.70, 0.52), (0.30, 0.18, 0.08),
                     (0.9, 0.9, 0.85), ["acc_paja", "acc_delantal"], 1.0),
    "puesto_pan": ((0.92, 0.88, 0.80), (0.4, 0.3, 0.25), (0.98, 0.80, 0.68), (0.55, 0.30, 0.12),
                   (0.95, 0.95, 0.9), ["acc_gorro", "acc_delantal"], 1.05),
    "puesto_telas": ((0.30, 0.45, 0.75), (0.25, 0.22, 0.35), (0.96, 0.78, 0.62), (0.15, 0.08, 0.05),
                     (0.30, 0.45, 0.75), ["acc_pelo_largo", "acc_falda"], 0.98),
    "puesto_herramientas": ((0.45, 0.32, 0.24), (0.2, 0.18, 0.18), (0.84, 0.64, 0.48), (0.1, 0.08, 0.07),
                            (0.35, 0.25, 0.18), ["acc_barba", "acc_delantal"], 1.1),
    "puesto_pescado": ((0.40, 0.58, 0.68), (0.25, 0.30, 0.40), (0.88, 0.68, 0.52), (0.5, 0.5, 0.52),
                       (0.30, 0.50, 0.70), ["acc_gorro", "acc_barba"], 1.0),
    "puesto_ceramica": ((0.72, 0.40, 0.22), (0.35, 0.25, 0.2), (0.90, 0.72, 0.58), (0.25, 0.15, 0.08),
                        (0.72, 0.36, 0.20), ["acc_panuelo", "acc_falda"], 0.95),
}


class Aldeano(Personaje):
    """Aldeano que deambula por los caminos de la aldea (IA mínima por ahora)."""

    def __init__(self, *args, rng, **kw):
        super().__init__(*args, **kw)
        self.rng = rng
        self.destino = None
        self.espera = rng.uniform(0.0, 3.0)
        self.en_camino = 0.0

    def pensar(self, dt, mundo):
        if self.espera > 0:
            self.espera -= dt
            self.mover(0, 0, dt, mundo)
            return
        if self.destino is None:
            px, pz = self.rng.choice(mundo.puntos_camino)
            self.destino = (px + self.rng.uniform(-1, 1), pz + self.rng.uniform(-1, 1))
            self.en_camino = 0.0
        dx, dz = self.destino[0] - self.x, self.destino[1] - self.z
        d = math.hypot(dx, dz)
        self.en_camino += dt
        if d < 0.7 or self.en_camino > 14.0:
            self.destino = None
            self.espera = self.rng.uniform(1.0, 4.5)
            self.mover(0, 0, dt, mundo)
        else:
            self.mover(dx / d, dz / d, dt, mundo, factor=0.55)


class Juego:
    def __init__(self, args=None):
        args = args or {}
        pygame.init()
        self.captura = args.get('captura')
        self._abrir_ventana()
        pygame.display.set_caption("La Aldea Que Creyó")
        self.reloj = pygame.time.Clock()
        self.texto = Texto(pygame.font.SysFont("segoeui,arial", 18))
        self._configurar_gl()

        self.tex = Texturas()
        self.mundo = Mundo(self.tex)
        self.ambiente = Ambiente(args.get('hora', 0.0))
        self.camara = Camara()
        self.camara.yaw = args.get('yaw', self.camara.yaw)
        self.camara.dist = args.get('dist', self.camara.dist)
        self.camara.pitch = args.get('pitch', self.camara.pitch)

        Personaje.texturas = self.tex
        self.jugador = Personaje(args.get('x', 2.0), args.get('z', 7.0), ropa=(0.88, 0.5, 0.16),
                                 pantalon=(0.20, 0.22, 0.38), pelo=(0.30, 0.18, 0.08),
                                 accesorios=["acc_copa"])
        self.camara.objetivo = [self.jugador.x, self.jugador.y + 1.2, self.jugador.z]
        # Aldeanos que pasean (personalidades: miedoso, bromista, valiente, chismoso...)
        rng = random.Random(3)
        trajes = [
            dict(ropa=(0.35, 0.40, 0.55), pantalon=(0.25, 0.25, 0.30), pelo=(0.08, 0.07, 0.07),
                 tela=(0.45, 0.33, 0.22), accesorios=["acc_gorra", "acc_abrigo", "acc_lupa"]),   # detective
            dict(ropa=(0.45, 0.72, 0.45), pantalon=(0.30, 0.30, 0.45), pelo=(0.85, 0.70, 0.30),
                 tela=(0.30, 0.60, 0.90), accesorios=["acc_gorro", "acc_bufanda"], escala=0.97),   # miedoso
            dict(ropa=(0.85, 0.25, 0.25), pantalon=(0.25, 0.40, 0.60), pelo=(0.35, 0.20, 0.10),
                 tela=(0.95, 0.60, 0.15), accesorios=["acc_gorro"], escala=0.75),                  # bromista
            dict(ropa=(0.50, 0.35, 0.25), pantalon=(0.20, 0.18, 0.18), pelo=(0.10, 0.08, 0.07),
                 tela=(0.35, 0.25, 0.18), accesorios=["acc_barba", "acc_delantal"], escala=1.12),  # valiente
            dict(ropa=(0.62, 0.35, 0.70), pantalon=(0.40, 0.20, 0.50), pelo=(0.20, 0.10, 0.06),
                 tela=(0.95, 0.93, 0.88), accesorios=["acc_pelo_largo", "acc_falda", "acc_delantal"]),  # chismosa
            dict(ropa=(0.55, 0.55, 0.60), pantalon=(0.35, 0.33, 0.40), pelo=(0.82, 0.82, 0.84),
                 tela=(0.60, 0.30, 0.35), accesorios=["acc_panuelo", "acc_falda", "acc_baston"], escala=0.93),
            dict(ropa=(0.80, 0.75, 0.55), pantalon=(0.25, 0.35, 0.60), pelo=(0.40, 0.25, 0.10),
                 tela=(0.5, 0.4, 0.2), accesorios=["acc_paja", "acc_barba"], escala=1.05),         # granjero
        ]
        self.aldeanos = []
        for i, traje in enumerate(trajes):
            px, pz = rng.choice(self.mundo.puntos_camino)
            self.aldeanos.append(Aldeano(px, pz, rng=random.Random(100 + i), **traje))
        # Mercaderes: venden en sus puestos (el del Comerciante está vacío: por eso hace las mentiras)
        self.vendedores = []
        for m in self.mundo.mercaderes:
            if m['jugador']:
                continue
            ropa, pant, piel, pelo, tela, acc, esc = VENDEDORES[m['puesto']]
            v = Personaje(m['x'], m['z'], ropa=ropa, pantalon=pant, piel=piel, pelo=pelo, tela=tela,
                          accesorios=acc, escala=esc)
            v.yaw = m['yaw']
            self.vendedores.append(v)
        self.tiempo = 0.0
        self.arrastrando = False
        self.corriendo = True

    # ------------------------------------------------------------------ inicio
    def _abrir_ventana(self):
        flags = pygame.OPENGL | pygame.DOUBLEBUF
        for muestras in (4, 0):
            try:
                pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLEBUFFERS, 1 if muestras else 0)
                pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLESAMPLES, muestras)
                pygame.display.gl_set_attribute(pygame.GL_DEPTH_SIZE, 24)
                pygame.display.set_mode((ANCHO, ALTO), flags, vsync=1)
                self.msaa = muestras > 0
                return
            except pygame.error:
                continue
        raise RuntimeError("No se pudo crear una ventana OpenGL")

    def _configurar_gl(self):
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glEnable(GL_NORMALIZE)
        glEnable(GL_TEXTURE_2D)
        glShadeModel(GL_SMOOTH)
        if self.msaa:
            glEnable(GL_MULTISAMPLE)

    # ------------------------------------------------------------------ bucle
    def ejecutar(self):
        cuadros = 0
        while self.corriendo:
            dt = min(self.reloj.tick(FPS) / 1000.0, 0.05)
            self._eventos()
            self._actualizar(dt)
            self._dibujar()
            pygame.display.flip()
            cuadros += 1
            if self.captura and cuadros >= 6:
                self._guardar_captura(self.captura)
                break
        pygame.quit()

    def _eventos(self):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.corriendo = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    self.corriendo = False
                elif e.key == pygame.K_t:
                    self.ambiente.siguiente_hora()
                elif e.key == pygame.K_F12:
                    self._guardar_captura("captura.png")
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 3:
                self.arrastrando = True
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 3:
                self.arrastrando = False
            elif e.type == pygame.MOUSEMOTION and self.arrastrando:
                self.camara.girar(-e.rel[0] * 0.35, e.rel[1] * 0.25)
            elif e.type == pygame.MOUSEWHEEL:
                self.camara.acercar(e.y * 1.6)

    def _actualizar(self, dt):
        self.tiempo += dt
        teclas = pygame.key.get_pressed()
        if teclas[pygame.K_q]:
            self.camara.girar(-70 * dt, 0)
        if teclas[pygame.K_e]:
            self.camara.girar(70 * dt, 0)
        adelante = (teclas[pygame.K_w] or teclas[pygame.K_UP]) - (teclas[pygame.K_s] or teclas[pygame.K_DOWN])
        lado = (teclas[pygame.K_d] or teclas[pygame.K_RIGHT]) - (teclas[pygame.K_a] or teclas[pygame.K_LEFT])
        fx, fz = self.camara.direccion_adelante()
        rx, rz = -fz, fx
        dx, dz = fx * adelante + rx * lado, fz * adelante + rz * lado
        largo = math.hypot(dx, dz)
        if largo > 0:
            dx, dz = dx / largo, dz / largo
        self.jugador.mover(dx, dz, dt, self.mundo)
        for a in self.aldeanos:
            a.pensar(dt, self.mundo)
        self.camara.seguir(self.jugador.x, self.jugador.y, self.jugador.z, dt)
        self.ambiente.actualizar(dt, VELOCIDAD_HORA)

    # ------------------------------------------------------------------ dibujo
    def _dibujar(self):
        glViewport(0, 0, ANCHO, ALTO)
        glClearColor(*self.ambiente.color_niebla(), 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        self.ambiente.fondo()

        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(45.0, ANCHO / ALTO, 0.5, 300.0)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        self.camara.aplicar()
        self.ambiente.aplicar(self.mundo.antorchas, self.camara.objetivo, self.tiempo)

        self.mundo.dibujar()
        for p in [self.jugador] + self.aldeanos + self.vendedores:
            p.sombra()
        glEnable(GL_TEXTURE_2D)
        for p in [self.jugador] + self.aldeanos + self.vendedores:
            p.dibujar()
        self._llamas()
        self._interfaz()

    def _llamas(self):
        """Llamas de las antorchas (brillan sin recibir luz)."""
        k = self.ambiente.factor_noche()
        if k <= 0.01:
            return
        glDisable(GL_LIGHTING)
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glDepthMask(GL_FALSE)
        for i, (x, y, z) in enumerate(self.mundo.antorchas):
            if abs(x - self.camara.objetivo[0]) > 45 or abs(z - self.camara.objetivo[2]) > 45:
                continue
            f = 0.85 + 0.15 * math.sin(self.tiempo * 11 + i * 1.7)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE)
            glColor4f(1.0, 0.45, 0.1, 0.22 * k * f)
            malla.esfera(x, y + 0.05, z, 0.62 * f, cortes=8, bandas=5)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glColor4f(1.0, 0.68 + 0.12 * f, 0.18, 1.0)
            malla.esfera(x, y, z, 0.2 * f, achatada=1.5, cortes=6, bandas=4)
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)
        glEnable(GL_TEXTURE_2D)
        glColor3f(1, 1, 1)

    def _interfaz(self):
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
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        self.texto.dibujar("WASD mover  |  Q/E o clic derecho: girar cámara  |  rueda: zoom  |  T: hora  |  Esc: salir",
                           14, 12, (1, 1, 1, 0.92))
        glDisable(GL_BLEND)
        glEnable(GL_FOG)
        glEnable(GL_LIGHTING)
        glEnable(GL_DEPTH_TEST)
        glColor3f(1, 1, 1)
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)

    def _guardar_captura(self, ruta):
        from PIL import Image
        datos = glReadPixels(0, 0, ANCHO, ALTO, GL_RGB, GL_UNSIGNED_BYTE)
        Image.frombytes("RGB", (ANCHO, ALTO), bytes(datos)).transpose(
            Image.FLIP_TOP_BOTTOM).save(ruta)
        print("captura guardada en", ruta)


def leer_argumentos(argv):
    """--captura archivo.png [--hora 0..1] [--yaw g] [--dist m] [--pitch g] [--x m] [--z m] (para pruebas)."""
    args, i = {}, 0
    while i < len(argv):
        clave = argv[i]
        if clave == '--captura':
            args['captura'] = argv[i + 1]
        elif clave in ('--hora', '--yaw', '--dist', '--pitch', '--x', '--z'):
            args[clave[2:]] = float(argv[i + 1])
        else:
            i += 1
            continue
        i += 2
    return args


def main():
    Juego(leer_argumentos(sys.argv[1:])).ejecutar()
