"""Los cuatro finales, contados como escenas de cine (con la misma base que las intros: cámara,
luz natural, fundidos y subtítulos de película).

Cada final sigue el guion de guion.FINALES: las voces del narrador (y del acreedor o del detective)
suenan en sus segundos, pero si una línea grabada dura más que el hueco hasta la siguiente, la
siguiente espera; los planos se cortan en el comienzo de cada línea. Al terminar queda el título del
final y las opciones (R, Enter, Q). Nada de lo que pasa aquí toca la partida: los actores son copias.
"""
import math
import os

import pygame
from OpenGL.GL import (
    glPushMatrix, glPopMatrix, glTranslatef, glRotatef, glScalef, glColor3f, glColor4f, glEnable, glDisable,
    glBlendFunc, glDepthMask, glBindTexture, glBegin, glEnd, glVertex2f, glTexCoord2f,
    GL_TEXTURE_2D, GL_LIGHTING, GL_BLEND, GL_SRC_ALPHA, GL_ONE, GL_ONE_MINUS_SRC_ALPHA, GL_FALSE, GL_TRUE, GL_QUADS,
)

from . import audio, guion, malla, modelo
from .config import ANCHO, ALTO
from .interfaz import Texto, rect
from .intro import Intro, Ruta, BESTIA_EN, _clamp, _suave, _mezcla, _angulo_a, _girar_hacia, _mano, _spline
from .mundo import altura
from .personaje import Personaje

MOSTRADOR = 1.07         # altura del mostrador del puesto del comerciante


def _dur_voz(clave, texto):
    """Lo que dura la voz grabada (o una estimación si falta el archivo)."""
    base = os.path.join(audio.RAIZ, "voces", "narrador", clave)
    for ext in audio.EXTENSIONES:
        if os.path.isfile(base + ext):
            try:
                return pygame.mixer.Sound(base + ext).get_length()
            except pygame.error:
                break
    return 0.068 * len(texto) + 0.6


def _partir(texto, maximo=44):
    """Una o dos líneas de subtítulo, cortadas entre palabras y lo más parejas posible."""
    if len(texto) <= maximo:
        return [texto]
    palabras = texto.split()
    mejor = None
    for i in range(1, len(palabras)):
        a, b = " ".join(palabras[:i]), " ".join(palabras[i:])
        if mejor is None or max(len(a), len(b)) < mejor[0]:
            mejor = (max(len(a), len(b)), a, b)
    return [mejor[1], mejor[2]]


def _a_mundo(p, local):
    """Punto del espacio de un personaje -> mundo."""
    a = math.radians(p.yaw)
    x, y, z = (c * p.escala for c in local)
    return p.x + math.cos(a) * x + math.sin(a) * z, p.y + p.hs + y, p.z - math.sin(a) * x + math.cos(a) * z


def _sin_credibilidad(partida):
    return getattr(partida, "razon_clave", None) in ("credibilidad", "credibilidad_comerciante")


class Final(Intro):
    """Lo común a los cuatro finales: guion con voces, cartel del final y utilería (antorchas, lupa)."""
    CLAVE_FINAL = ""
    COLA = 2.4                # segundos de imagen después de la última línea, antes del título

    def __init__(self, mundo, vendedores, aldeanos, looks, tex, partida):
        self.partida = partida
        cfg = guion.FINALES[self.CLAVE_FINAL]
        self.titulo, self.color_titulo = cfg["titulo"], cfg["color"]
        if _sin_credibilidad(partida):     # el detective falló 3 análisis, o al comerciante lo descubrieron
            self.titulo = "SIN CREDIBILIDAD"
        self.lineas = []      # (desde, hasta, texto, voz)
        anterior = 0.0
        for i, paso in enumerate(cfg["pasos"]):
            cuando, texto = paso[0], paso[1]
            if "{razon}" in texto:
                voz = f"razon_{partida.razon_clave}"
                texto = texto.format(razon=partida.razon)
            else:
                voz = f"final_{self.CLAVE_FINAL}_{i + 1}"
            desde = max(float(cuando), anterior + 0.3)
            anterior = desde + _dur_voz(voz, texto)
            self.lineas.append((desde, anterior, texto, voz))
        self.fin_video = anterior + self.COLA
        self._voces = 0
        self.antorchas_mano = []            # personajes que llevan una antorcha encendida
        self.llamas_fijas = []              # antorchas clavadas en el suelo que están encendidas
        super().__init__(mundo, vendedores, aldeanos, looks, tex)
        self.duracion = self.fin_video
        self.k = 1.0
        self.SUBTITULOS = [(a, b, *_partir(texto)) for a, b, texto, _ in self.lineas]
        self.cartel = Texto(pygame.font.SysFont("helveticaneue,helvetica,arial", 58, bold=True))
        self.opciones = Texto(pygame.font.SysFont("helveticaneue,helvetica,arial", 19))

    def ini(self, i):
        return self.lineas[i][0]

    def fin(self, i):
        return self.lineas[i][1]

    # ------------------------------------------------------------------ tiempo y voces
    def terminada(self):
        """El video terminó: queda el título y se puede elegir qué hacer."""
        return self.t >= self.fin_video

    def actualizar(self, dt):
        super().actualizar(dt)
        while not self.silencio and self._voces < len(self.lineas) and self.t >= self.lineas[self._voces][0]:
            audio.narrar(self.lineas[self._voces][3])
            self._voces += 1

    def adelantar(self, hasta):
        super().adelantar(hasta)
        self._voces = sum(1 for linea in self.lineas if linea[0] <= self.t)

    def saltar(self):
        """Salta al título del final."""
        if self.t < self.fin_video:
            audio.callar_narrador()
            self.t = self.fin_video
            self._cam = None
            self._voces = len(self.lineas)
            self._sonados = len(self.SONIDOS)
            self.animar(0.0)

    # ------------------------------------------------------------------ utilería
    def luces_extra(self):
        llamas = [self._llama_de(p) for p in self.antorchas_mano]
        return llamas + [(x, altura(x, z) + 2.15, z) for x, z in self.llamas_fijas]

    @staticmethod
    def _llama_de(p):
        x, y, z = _a_mundo(p, _mano(p.brazos[1]))
        return x, y + 0.6, z

    def _antorchas(self, tiempo):
        """Las antorchas que llevan en la mano (palo y llama) y las llamas de las clavadas en el suelo."""
        glDisable(GL_TEXTURE_2D)
        for p in self.antorchas_mano:
            x, y, z = _a_mundo(p, _mano(p.brazos[1]))
            glColor3f(0.32, 0.2, 0.1)
            malla.cilindro(x, y - 0.12, z, 0.035, 0.62, 6)
        glEnable(GL_TEXTURE_2D)
        glDisable(GL_LIGHTING)
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glDepthMask(GL_FALSE)
        for i, (x, y, z) in enumerate(self.luces_extra()):
            f = 0.85 + 0.15 * math.sin(tiempo * 11 + i * 1.7)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE)
            glColor4f(1.0, 0.45, 0.1, 0.18 * f)
            malla.esfera(x, y + 0.05, z, 0.42 * f, cortes=8, bandas=5)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glColor4f(1.0, 0.68 + 0.12 * f, 0.18, 1.0)
            malla.esfera(x, y, z, 0.17 * f, achatada=1.5, cortes=6, bandas=4)
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)
        glEnable(GL_TEXTURE_2D)
        glColor3f(1, 1, 1)

    def _lupa(self, d, angulo, inclina):
        """La lupa en la mano del detective."""
        glPushMatrix()
        glTranslatef(d.x, d.y + d.hs, d.z)
        glRotatef(d.yaw, 0, 1, 0)
        glScalef(d.escala, d.escala, d.escala)
        glTranslatef(*_mano(angulo))
        glRotatef(inclina, 1, 0, 0)
        modelo.cargar("acc_lupa", self.tex).dibujar(d.tintes)
        glPopMatrix()

    def _en_el_mostrador(self, nombre, al_lado, caida, yaw=0.0):
        """Algo sobre el mostrador del puesto; con caida > 0 se va cayendo al suelo (0 a 1)."""
        x, z = self.junto(1.2 + 0.9 * caida, al_lado)
        base = {"amuleto": -0.25, "bolsa_monedas": 0.05}.get(nombre, 0.0)
        y = altura(*self.V) + MOSTRADOR * (1 - caida * caida) + base * (1 - caida)
        glPushMatrix()
        glTranslatef(x, y, z)
        glRotatef(yaw + 90 * caida, 0, 1, 0)
        glRotatef(85 * caida, 1, 0, 0)
        modelo.cargar(nombre, self.tex).dibujar()
        glPopMatrix()

    def _detective(self, looks, x, z):
        look = dict(looks["detective"])
        look["accesorios"] = [a for a in look["accesorios"] if a != "acc_lupa"]   # la lupa la lleva en la mano
        d = Personaje(x, z, **look)
        return d

    # ------------------------------------------------------------------ cartel del final
    def _cierre_2d(self, ui):
        t = self.t
        velo = _suave((t - (self.fin_video - 1.2)) / 1.6)
        if velo > 0:
            rect(0, 0, ANCHO, ALTO, (0, 0, 0, 0.62 * velo))
        a = _suave((t - (self.fin_video - 0.4)) / 0.9)
        if a > 0:
            y = ALTO * 0.40
            self._texto(self.cartel, self.titulo, ANCHO / 2, y, (*self.color_titulo[:3], a))
            rect(ANCHO / 2 - 60, y + 52, 120, 1, (*self.color_titulo[:3], 0.7 * a))
            if _sin_credibilidad(self.partida):
                self._texto(self.opciones, self.partida.razon, ANCHO / 2, y + 62, (1, 0.85, 0.8, 0.85 * a))
        b = _suave((t - (self.fin_video + 0.5)) / 0.6)
        if b > 0:
            self._texto(self.opciones, "R   jugar con el otro rol      Enter   menú      C   créditos      Q   salir",
                        ANCHO / 2, ALTO * 0.40 + (112 if _sin_credibilidad(self.partida) else 82),
                        (1, 1, 1, 0.8 * b))
            ui.resumen(self.partida, _suave((t - (self.fin_video + 1.0)) / 0.8))

    @staticmethod
    def _texto(fuente, texto, cx, y, color):
        tex, w, h = fuente._textura(texto)
        x = round(cx - w / 2)
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, tex)
        for dx, dy, col in ((0, 3, (0, 0, 0, 0.6 * color[3])), (0, 0, color)):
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


# ====================================================================== el comerciante gana
class FinalComercianteGana(Final):
    """La Bestia sobre la muralla; los aldeanos suben con antorchas y solo encuentran ramas, las antorchas
    del comerciante y sus pistas falsas; le exigen el dinero y su negocio se derrumba."""
    CLAVE_FINAL = "comerciante_gana"
    ARBOL = (-1.2, -37.0)                                     # las "astas" de la Bestia: ramas secas
    TRUCO = ((-3.4, -35.4), (1.4, -35.0), (0.2, -38.8))       # las antorchas que puso detrás de la muralla
    PISTAS = (("pista_huella", (-1.2, -33.6), 30.0), ("pista_aullido", (1.0, -34.2), -150.0),
              ("pista_destrozo", (3.0, -36.0), 75.0))
    CENTRO = (-0.6, -35.6)

    def preparar(self, looks):
        L = self.ini
        self.CORTES = [(0.0, "silueta", "corte"), (L(1), "miedo", "corte"), (L(1) + 2.8, "bestia", "corte"),
                       (L(2), "antorchas", "fundido"), (L(3), "ramas", "corte"), (L(4), "pistas", "corte"),
                       (L(5), "reclamo", "fundido"), (L(6), "solo", "fundido"), (L(7), "muralla", "fundido")]
        self.SONIDOS = [(L(1), "rugido", 0.6), (L(2) + 0.3, "campanas", 0.45), (L(5) + 2.4, "fabricar_destrozo", 0.55)]
        self.gente = self.copias[:6]
        self.circulo = [(self.CENTRO[0] + 3.4 * math.sin(math.radians(a)), self.CENTRO[1] + 3.4 * math.cos(math.radians(a)))
                        for a in (-58, -32, -9, 14, 37, 62)]
        self.r_llegan = [Ruta([(-0.6 + (i % 2) * 1.2, -28.5 - (i // 2) * 1.3), p], L(3) - 0.3 + 0.25 * i, L(3) + 2.8 + 0.25 * i)
                         for i, p in enumerate(self.circulo)]
        self.bestia_k = 0.0
        self.caida = 0.0

    def hora(self):
        return 1.0

    def animar(self, dt):
        t = self.t
        nombre = self.plano()[0]
        L = self.ini
        self.antorchas_mano = []
        for i, p in enumerate(self.gente):
            p.tiempo += dt
            p.hs = 0.0
            if nombre == "antorchas":
                lider = -7.0 - 2.4 * (t - L(2))
                fila, col = divmod(i, 2)
                s = 2.4 * (t - L(2)) + i * 0.7
                self._poner(p, 1.1 + col * 1.7 + 0.25 * math.sin(i * 2.3), lider + fila * 1.8 + 0.3 * math.cos(i * 1.7),
                            s, 180.0, 1.0)
                p.brazos = (-math.sin(p.fase) * 30.0, -125.0)
            elif nombre in ("ramas", "pistas"):
                x, z, s, rumbo, camina = self.r_llegan[i].en(t)
                self._poner(p, x, z, s, rumbo if camina > 0.05 else _angulo_a((x, z), self.CENTRO), camina)
                p.brazos = (-math.sin(p.fase) * 30.0 * camina, -125.0)
            elif nombre == "reclamo":
                x, z = self.junto(2.7 + 0.5 * (i % 2), -2.5 + i * 1.0)
                self._poner(p, x, z, 0.0, _angulo_a((x, z), self.V), 0.0)
                p.brazos = (-150.0 + 18.0 * math.sin(t * 7.0 + i * 1.9), -125.0)
                p.hs = 0.06 * abs(math.sin(t * 5.5 + i * 1.3))
            else:
                continue
            self.antorchas_mano.append(p)
        # el comerciante: mira la silueta; luego retrocede ante la gente que le reclama
        m = self.comerciante
        m.tiempo += dt
        objetivo = _angulo_a(self.V, BESTIA_EN) if nombre in ("silueta", "miedo", "bestia") else self.Y
        m.yaw = _girar_hacia(m.yaw, objetivo, min(1.0, dt * 4.0))
        atras = 0.35 * _suave((t - L(5) - 1.0) / 1.0) if nombre == "reclamo" else 0.0
        m.x, m.z = self.junto(-atras, 0.0)
        m.y = altura(m.x, m.z)
        m.anim = 0.0
        manos = _suave((t - L(5) - 0.6) / 0.5) if nombre == "reclamo" else 0.0
        m.brazos = (-75.0 * manos, -75.0 * manos) if manos > 0 else None
        self.caida = _clamp((t - L(5) - 2.4) / 0.55) if nombre == "reclamo" else (1.0 if nombre == "solo" else 0.0)
        # la silueta se alza al empezar el final y desaparece cuando suben a buscarla
        if nombre == "silueta":
            self.bestia_k = _suave((t - L(0)) / 2.2)
        else:
            self.bestia_k = 1.0 if nombre in ("miedo", "bestia", "antorchas") else 0.0
        self.llamas_fijas = list(self.TRUCO) if t < L(5) else []

    def actores(self):
        nombre = self.plano()[0]
        gente = [self.comerciante]
        if nombre in ("antorchas", "ramas", "pistas", "reclamo"):
            gente += self.gente
        return gente

    def encuadre(self, nombre, u, lineal):
        V = self.V
        hv, hb = altura(*V), altura(*BESTIA_EN)
        t, L = self.t, self.ini
        if nombre == "silueta":
            # grúa desde la plaza dormida hasta la muralla, donde algo enorme observa
            ojo = _spline([(2.5, 2.2, 8.0), (2.4, 4.5, 0.0), (2.2, 6.5, -6.0)], u)
            mira = _mezcla((1.5, 2.5, -16.0), (0.3, hb + 7.0, BESTIA_EN[1]), _suave(u * 1.3))
            return ojo, mira, 0.95
        if nombre == "miedo":
            a, b = self.junto(3.4, -0.5), self.junto(2.8, -0.35)
            p = _mezcla(a, b, u)
            return (p[0], hv + 1.6, p[1]), (V[0], hv + 1.6, V[1]), 0.8
        if nombre == "bestia":
            ojo = _mezcla((1.8, hv + 1.4, -16.8), (1.6, hv + 1.5, -18.4), u)
            return ojo, (0.0, hb + 9.5, BESTIA_EN[1]), 0.8
        if nombre == "antorchas":
            lider = -7.0 - 2.4 * (t - L(2))
            return (3.9, hv + 1.9, lider - 5.6), (1.9, hv + 1.6, lider + 0.5), 0.9
        if nombre == "ramas":
            ojo = _mezcla((-5.0, hb + 2.1, -41.2), (-4.2, hb + 1.9, -40.2), u)
            return ojo, (0.3, hb + 1.3, -32.5), 0.9
        if nombre == "pistas":
            # desde detrás de las pistas: las tres en el suelo y los aldeanos con sus antorchas alrededor
            ojo = _mezcla((2.6, hb + 1.9, -38.8), (1.7, hb + 1.7, -38.2), u)
            return ojo, (0.2, hb + 0.4, -34.2), 0.9
        if nombre == "reclamo":
            # de costado: la gente con antorchas frente al mostrador y él, dentro, retrocediendo
            a, b = self.junto(1.8, 5.4), self.junto(1.8, 4.5)
            p = _mezcla(a, b, u)
            m = self.junto(1.3, 0.0)
            return (p[0], hv + 1.85, p[1]), (m[0], hv + 1.45, m[1]), 0.9
        if nombre == "solo":
            a, b = self.junto(3.6, -1.2), self.junto(6.0, -2.0)
            p = _mezcla(a, b, u)
            return (p[0], hv + 1.55 + 0.85 * u, p[1]), (V[0], hv + 1.35, V[1]), 0.85
        # "muralla": la puerta norte, vacía, bajo la luna; tras ella, solo unas ramas
        ojo = _mezcla((2.4, hv + 1.6, -9.0), (2.1, hv + 2.0, -10.6), u)
        return ojo, (0.3, hb + 6.5, BESTIA_EN[1]), 0.9

    def escena_3d(self, tiempo):
        self._objeto("arbol_seco", *self.ARBOL, 20.0)
        for x, z in self.TRUCO:
            self._objeto("antorcha", x, z)
        for nombre, (x, z), yaw in self.PISTAS:
            self._objeto(nombre, x, z, yaw)
        for i, (nombre, lado) in enumerate((("amuleto", -1.25), ("bolsa_monedas", 1.2))):
            caida = _clamp(self.caida * 1.25 - 0.12 * i)
            self._en_el_mostrador(nombre, lado, caida, yaw=40.0 * i)
        if self.bestia_k > 0:
            self._bestia(self.bestia_k, tiempo)
        self._antorchas(tiempo)


# ====================================================================== el comerciante pierde
class FinalComerciantePierde(Final):
    """Nadie le compra; el acreedor cruza el portón, le cobra y se lleva sus cajas y su sombrero."""
    CLAVE_FINAL = "comerciante_pierde"
    ACREEDOR_ESCALA = 1.15

    def preparar(self, looks):
        L = self.ini
        self.CORTES = [(0.0, "nadie", "corte"), (L(1), "porton", "corte"), (L(2), "cobro", "corte"),
                       (L(3), "despojo", "corte"), (L(4), "solo", "fundido"), (L(5), "aldea", "fundido")]
        self.SONIDOS = [(L(1) + 0.3, "pasos_acreedor", 0.8)]
        self.paseantes = self.copias[:2]
        self.r_paseantes = [Ruta([(3.4, -24.0), (3.3, -4.0)], -1.0, L(1)), Ruta([(1.4, -2.0), (1.2, -24.0)], 0.6, L(1) + 2.0)]
        self.r_entra = Ruta([(0.2, -36.0), (0.3, -29.5), (1.4, -20.0)], L(1) - 0.6, L(1) + 5.6)
        self.r_sale = Ruta([self.C, (1.6, -17.0), (0.4, -29.0), (0.3, -36.0)], L(3), L(3) + 8.0)
        self.acreedor = None
        self.copa = list(self.comerciante.accesorios)

    def hora(self):
        nombre, inicio, fin = self.plano()
        u = _clamp((self.t - inicio) / max(0.01, fin - inicio))
        return {"nadie": 0.48 + 0.04 * u, "porton": 0.53 + 0.03 * u, "cobro": 0.57, "despojo": 0.6 + 0.06 * u,
                "solo": 0.95}.get(nombre, 1.0)

    def animar(self, dt):
        t = self.t
        nombre = self.plano()[0]
        L = self.ini
        for p, r in zip(self.paseantes, self.r_paseantes):
            p.tiempo += dt
            x, z, s, rumbo, camina = r.en(t)
            self._poner(p, x, z, s, rumbo, camina)
        if nombre == "porton":
            x, z, s, rumbo, camina = self.r_entra.en(t)
            self.acreedor = [x, z, rumbo, 0.0, camina, s]
        elif nombre == "cobro":
            inclina = 9.0 * _suave((t - L(2) - 0.3) / 0.5)
            self.acreedor = [*self.C, _angulo_a(self.C, self.V), inclina, 0.0, 0.0]
        elif nombre == "despojo":
            x, z, s, rumbo, camina = self.r_sale.en(t)
            self.acreedor = [x, z, rumbo, 0.0, camina, s]
        else:
            self.acreedor = None
        m = self.comerciante
        m.tiempo += dt
        m.accesorios = [a for a in self.copa if a != "acc_copa"] if t >= L(3) else list(self.copa)
        if nombre == "solo":                  # solo en la calle vacía
            self._poner(m, 2.2, -13.4, 0.0, 0.0, 0.0)
        else:
            m.x, m.z = self.V
            m.y = altura(*self.V)
            objetivo = self.Y
            if nombre == "nadie" and self.paseantes:
                objetivo = _angulo_a(self.V, (self.paseantes[0].x, self.paseantes[0].z))
            elif self.acreedor:
                objetivo = _angulo_a(self.V, self.acreedor[:2])
            m.yaw = _girar_hacia(m.yaw, objetivo, min(1.0, dt * 4.0))
            m.anim = 0.0

    def actores(self):
        nombre = self.plano()[0]
        gente = [self.comerciante]
        if nombre == "nadie":
            gente += self.paseantes
        return gente

    def encuadre(self, nombre, u, lineal):
        V, C, f, lado = self.V, self.C, self.f, self.lado
        hv = altura(*V)
        if nombre == "nadie":
            a, b = self.junto(5.6, -0.6), self.junto(4.4, -0.4)
            p = _mezcla(a, b, u)
            return (p[0], hv + 1.55, p[1]), (V[0], hv + 1.45, V[1]), 0.9
        if nombre == "porton":
            # desde la calle, a ras de suelo: la figura encapuchada cruza la puerta norte
            ojo = _mezcla((1.6, hv + 0.9, -18.5), (1.5, hv + 0.95, -19.4), u)
            x, z = self.acreedor[:2] if self.acreedor else (0.3, -30.0)
            return ojo, (x, altura(x, z) + 1.9, z), 0.85
        if nombre == "cobro":
            # junto al hombro del acreedor: la cara del comerciante
            p = (C[0] + f[0] * 1.3 + lado[0] * 1.6, C[1] + f[1] * 1.3 + lado[1] * 1.6)
            return (p[0], hv + 2.0, p[1]), (V[0], hv + 1.6, V[1]), 0.8
        if nombre == "despojo":
            # por delante del acreedor que se va: la caja, el sombrero encima y, al fondo, el comerciante
            x, z = self.acreedor[:2] if self.acreedor else C
            dx, dz = 0.4 - x, -29.0 - z
            largo = math.hypot(dx, dz) or 1.0
            dx, dz = dx / largo, dz / largo
            return (x + dx * 3.8 - dz * 0.9, altura(x, z) + 1.7, z + dz * 3.8 + dx * 0.9), \
                (x, altura(x, z) + 1.6, z), 0.9
        if nombre == "solo":
            ojo = _mezcla((2.4, hv + 1.7, -9.6), (2.7, hv + 5.5, -5.2), u)
            return ojo, (2.2, hv + 1.0, -13.4), 0.9
        # "aldea": la aldea de noche, desde lo alto
        return _mezcla((6.0, 9.0, 18.0), (10.0, 16.0, 30.0), u), (0.0, 1.0, -6.0), 1.0

    def escena_3d(self, tiempo):
        if self.acreedor:
            x, z, yaw, inclina, camina, s = self.acreedor
            y = altura(x, z)
            self._sombra(x, z, 0.8)
            paso = s * 2.1
            glPushMatrix()
            glTranslatef(x, y + abs(math.sin(paso)) * 0.05 * camina, z)
            glRotatef(yaw, 0, 1, 0)
            glRotatef(math.sin(paso) * 2.0 * camina, 0, 0, 1)
            glRotatef(inclina, 1, 0, 0)
            glScalef(self.ACREEDOR_ESCALA, self.ACREEDOR_ESCALA, self.ACREEDOR_ESCALA)
            modelo.cargar("encapuchado", self.tex).dibujar()
            glPopMatrix()
            if self.plano()[0] == "despojo":
                # se lleva una caja y, encima, el sombrero del comerciante (a su tamaño de siempre)
                a = math.radians(yaw)
                bx, bz = x + math.sin(a) * 0.95, z + math.cos(a) * 0.95
                by = y + 0.95 + abs(math.sin(paso)) * 0.05 * camina
                glPushMatrix()
                glTranslatef(bx, by, bz)
                glRotatef(yaw, 0, 1, 0)
                modelo.cargar("caja", self.tex).dibujar()
                glTranslatef(0, 0.92 - 1.83, 0)
                modelo.cargar("acc_copa", self.tex).dibujar(self.comerciante.tintes)
                glPopMatrix()
        glColor3f(1, 1, 1)


# ====================================================================== el detective gana
class FinalDetectiveGana(Final):
    """La última pista cae; la aldea ve que todo era falso; el detective lo dice; la Bestia nunca llega."""
    CLAVE_FINAL = "detective_gana"
    HUELLA = (-23.2, 0.3)
    PISTAS = (("pista_huella", (-3.0, 5.4), 0.0), ("pista_aullido", (0.4, 6.8), 180.0),
              ("pista_destrozo", (3.9, 5.2), 15.0))
    CENTRO = (0.4, 5.8)

    def preparar(self, looks):
        L = self.ini
        self.CORTES = [(0.0, "lupa", "corte"), (L(1), "plaza", "corte"), (L(2), "habla", "corte"),
                       (L(3), "noche", "fundido"), (L(4), "amanecer", "fundido")]
        self.SONIDOS = [(L(0) + 1.5, "desmentida", 0.5)]
        self.detective = self._detective(looks, *self.HUELLA)
        self.gente = self.copias[:7]
        self.circulo = [(self.CENTRO[0] + 4.4 * math.sin(math.radians(a)), self.CENTRO[1] + 4.4 * math.cos(math.radians(a)))
                        for a in (-172, -140, -108, -78, -48, -18, 12)]     # del lado contrario a la cámara
        self.lupa = (0.0, 0.0)

    def hora(self):
        return {"lupa": 0.12, "plaza": 0.15, "habla": 0.18, "noche": 1.0, "amanecer": 0.4}[self.plano()[0]]

    def animar(self, dt):
        t = self.t
        nombre = self.plano()[0]
        for i, (p, sitio) in enumerate(zip(self.gente, self.circulo)):
            p.tiempo += dt
            self._poner(p, *sitio, 0.0, _angulo_a(sitio, self.CENTRO if nombre == "plaza" else (0.4, 10.2)), 0.0)
        d = self.detective
        d.tiempo += dt
        if nombre == "lupa":
            self._poner(d, self.HUELLA[0] + 1.2, self.HUELLA[1] + 0.05, 0.0, -90.0, 0.0)
            self.lupa = (-55.0, 40.0)
        else:
            self._poner(d, 0.4, 10.2, 0.0, 180.0, 0.0)
            self.lupa = (-95.0 * _suave((t - self.ini(2) - 0.4) / 0.6), 0.0) if nombre == "habla" else (0.0, 0.0)
        d.brazos = (0.0, self.lupa[0]) if self.lupa[0] < -1 else None

    def actores(self):
        nombre = self.plano()[0]
        if nombre in ("plaza", "habla"):
            return [self.detective] + self.gente
        return [self.detective] if nombre == "lupa" else []

    def encuadre(self, nombre, u, lineal):
        if nombre == "lupa":
            x, z = self.HUELLA
            h = altura(x, z)
            ojo = _mezcla((x + 0.3, h + 1.75, z + 4.2), (x + 0.4, h + 1.65, z + 3.6), u)
            return ojo, (x + 0.6, h + 0.95, z), 0.9
        if nombre == "plaza":
            cx, cz = self.CENTRO
            h = altura(cx, cz)
            ojo = _mezcla((6.8, h + 1.7, 2.2), (7.6, h + 7.2, 1.2), u)
            return ojo, (cx, h + 0.6, cz), 0.9
        if nombre == "habla":
            h = altura(0.4, 10.2)
            ojo = _mezcla((0.9, h + 1.55, 6.9), (0.8, h + 1.6, 7.6), u)
            return ojo, (0.4, h + 1.6, 10.2), 0.8
        if nombre == "noche":
            hv, hb = altura(*self.V), altura(*BESTIA_EN)
            ojo = _mezcla((2.4, hv + 1.6, -8.6), (2.25, hv + 1.8, -9.8), u)
            return ojo, (0.4, hb + 6.0, BESTIA_EN[1]), 0.9
        # "amanecer": la aldea desde lo alto, con el sol bajo
        return _mezcla((26.0, 11.0, -18.0), (22.0, 15.0, -11.0), u), (-12.0, 4.0, 6.0), 1.0

    def escena_3d(self, tiempo):
        nombre = self.plano()[0]
        if nombre == "lupa":
            self._objeto("pista_huella", *self.HUELLA, 90.0)
            if self.t >= self.ini(0) + 1.5:
                self._objeto("marca_falsa", *self.HUELLA, 0.0, 0.2 + 0.3 * math.sin(tiempo * 3))
        if nombre in ("plaza", "habla"):
            for modelo_pista, (x, z), yaw in self.PISTAS:
                self._objeto(modelo_pista, x, z, yaw)
                self._objeto("marca_falsa", x, z, 0.0, 0.6 + 0.3 * math.sin(tiempo * 3 + x))
        if self.lupa[0] < -1:
            self._lupa(self.detective, *self.lupa)


# ====================================================================== el detective pierde
class FinalDetectivePierde(Final):
    """El sol se pone sin que lo logre; de noche toda la aldea cree y la Bestia aparece sobre la muralla."""
    CLAVE_FINAL = "detective_pierde"

    def preparar(self, looks):
        L = self.ini
        self.CORTES = [(0.0, "tarde", "corte"), (L(1), "creen", "fundido"), (L(2), "real", "corte"),
                       (L(3), "precio", "corte")]
        self.SONIDOS = [(L(1) + 2.6, "rugido", 0.6)]
        self.detective = self._detective(looks, -8.0, 0.6)
        self.gente = self.copias[:6]
        self.bestia_k = 0.0
        self.inclina = 0.0

    def hora(self):
        nombre, inicio, fin = self.plano()
        u = _clamp((self.t - inicio) / max(0.01, fin - inicio))
        return 0.5 + 0.12 * u if nombre == "tarde" else 1.0

    def animar(self, dt):
        t = self.t
        nombre = self.plano()[0]
        L = self.ini
        for i, p in enumerate(self.gente):
            p.tiempo += dt
            fila, col = divmod(i, 3)
            self._poner(p, 0.6 + col * 1.5 + 0.3 * fila, -15.0 - fila * 1.4 + 0.2 * math.sin(i), 0.0, 180.0, 0.0)
            miedo = _suave((t - L(1) - 2.8 - 0.15 * i) / 0.4) if nombre == "creen" else 0.0
            p.brazos = (-150.0 * miedo, -150.0 * miedo) if miedo > 0 else None
        d = self.detective
        d.tiempo += dt
        self._poner(d, -8.0, 0.6, 0.0, -90.0, 0.0)
        m = self.comerciante
        m.tiempo += dt
        m.yaw = _girar_hacia(m.yaw, _angulo_a(self.V, BESTIA_EN), min(1.0, dt * 3.0)) if nombre == "precio" else self.Y
        if nombre == "creen":
            self.bestia_k = _suave((t - L(1) - 2.2) / 1.6)
        else:
            self.bestia_k = 1.0 if nombre in ("real", "precio") else 0.0
        self.inclina = 7.0 * _suave((t - L(2)) / 2.0) if nombre in ("real", "precio") else 0.0

    def actores(self):
        nombre = self.plano()[0]
        if nombre == "tarde":
            return [self.detective]
        if nombre == "creen":
            return self.gente
        return [self.comerciante]

    def encuadre(self, nombre, u, lineal):
        hv, hb = altura(*self.V), altura(*BESTIA_EN)
        if nombre == "tarde":
            # de espaldas, mirando cómo se pone el sol: llegó tarde
            h = altura(-8.0, 0.6)
            ojo = _mezcla((-4.0, h + 1.5, 2.4), (-4.7, h + 1.45, 2.2), u)
            return ojo, (-20.0, h + 2.2, -3.0), 0.9
        if nombre == "creen":
            ojo = _mezcla((2.6, hv + 0.9, -10.5), (2.4, hv + 0.95, -11.4), u)
            return ojo, (0.3, hb + 7.5, BESTIA_EN[1]), 0.9
        if nombre == "real":
            ojo = _mezcla((1.6, hv + 1.4, -16.8), (1.4, hv + 1.5, -18.4), u)
            return ojo, (0.0, hb + 10.0, BESTIA_EN[1]), 0.75
        # "precio": el comerciante en su puesto, con su bolsa de monedas
        a, b = self.junto(3.2, -0.6), self.junto(5.2, -1.2)
        p = _mezcla(a, b, u)
        return (p[0], hv + 1.5 + 0.5 * u, p[1]), (self.V[0], hv + 1.45, self.V[1]), 0.85

    def escena_3d(self, tiempo):
        if self.plano()[0] == "precio":
            self._en_el_mostrador("bolsa_monedas", 1.15, 0.0)
        if self.bestia_k > 0:
            glPushMatrix()
            glTranslatef(BESTIA_EN[0], self._bestia_y(self.bestia_k, tiempo), BESTIA_EN[1])
            glRotatef(self.inclina, 1, 0, 0)          # se inclina hacia la aldea
            glScalef(1.5, 1.5, 1.5)
            modelo.cargar("bestia", self.tex).dibujar()
            glPopMatrix()


FINALES = {"comerciante_gana": FinalComercianteGana, "comerciante_pierde": FinalComerciantePierde,
           "detective_gana": FinalDetectiveGana, "detective_pierde": FinalDetectivePierde}
