"""La ronda de noche (solo jugando de comerciante). Al caer la noche, los chismosos salen con una antorcha a
recorrer la plaza y los caminos de entrada, justo donde se dejan las trampas. Si uno te mira un momento sin la
máscara, te reconoce: mañana lo cuenta y pierdes credibilidad (Partida.perder_credibilidad). Las casas y la
muralla les tapan la vista; las vallas no, porque son bajas.

Cada chismoso tiene una sospecha de 0 a 1: sube mientras te ve (TIEMPO_VER segundos hasta reconocerte, el margen
para ponerte la máscara o esconderte) y baja si te pierde de vista. En pantalla es un «?» que se llena sobre su
cabeza, y su cono de luz en el suelo se pone rojo. Con la máscara (tecla F) no te reconoce, pero dura poco y
después hay que esperar para volver a ponérsela.
"""
import math

import numpy as np
from OpenGL.GL import (
    glBegin, glEnd, glVertex3f, glColor3f, glColor4f, glEnable, glDisable, glBlendFunc, glDepthMask,
    glPolygonOffset, glLineWidth, GL_TRIANGLE_STRIP, GL_LINE_STRIP, GL_BLEND, GL_SRC_ALPHA, GL_ONE,
    GL_ONE_MINUS_SRC_ALPHA, GL_LIGHTING, GL_TEXTURE_2D, GL_FALSE, GL_TRUE, GL_POLYGON_OFFSET_FILL,
)

from . import malla, venta
from .guia import MURALLA
from .mundo import altura

VISION = 11.0           # metros que alcanza a ver con su antorcha
ANGULO = 55.0           # medio ángulo de su cono de visión (grados)
OIDO = 2.2              # tan cerca te nota aunque mire hacia otro lado
TIEMPO_VER = 1.3        # segundos viéndote hasta reconocerte
OLVIDO = 0.7            # lo que baja la sospecha por segundo cuando ya no te ve
CALMA = 7.0             # después de reconocerte, segundos sin volver a sospechar (para que te alejes)
PASO = 0.5              # vigilando caminan despacio, mirando (factor de la velocidad normal)
LLEGAR = 0.85           # hasta su zona van más rápido
BRAZO = -125.0          # el brazo derecho sostiene la antorcha en alto
RAYOS = 18              # rayos del cono de luz que se dibuja en el suelo
MASCARA_DUR = 5.0       # segundos que se puede llevar puesta la máscara
MASCARA_ESPERA = 8.0    # segundos hasta poder volver a ponérsela


# ---------------------------------------------------------------------- quién hace la ronda
def salir(a, puntos, demora):
    """Esta noche `a` hace la ronda: sigue en su casa `demora` s y luego recorre `puntos` una y otra vez."""
    a.modo, a.destino = "ronda", None
    a.ronda = dict(puntos=puntos, i=0, demora=demora, espera=0.0, mira=0.0, base=a.yaw, hacia=a.yaw,
                   paso=None, paso_t=0.0, en_punto=0.0, dijo=0.0, mascara=False, llegando=True)
    a.sospecha, a.calma = 0.0, 0.0


def asomarse(a, mundo):
    """Sale de su casa con la antorcha encendida."""
    a.dormido = False
    a.x, a.z = mundo.resolver(a.casa[0], a.casa[1], 0.5)
    a.vx = a.vz = 0.0
    a.brazos = (0.0, BRAZO)


def en_ronda(a):
    return a.ronda is not None


def afuera(a):
    """Está haciendo la ronda y ya salió de su casa (puede verte)."""
    return a.ronda is not None and not a.dormido


def volver(a, mundo, caminando=True):
    """Amanece: deja la ronda, camina a su casa (rodeando lo que haya) y desde la puerta sale a trabajar como los
    demás. Si ni llegó a salir, o si se acabó la partida (caminando=False), aparece en su puerta."""
    afuera_ = not a.dormido
    a.ronda, a.brazos, a.sospecha, a.calma = None, None, 0.0, 0.0
    if afuera_ and caminando:
        a.modo, a.destino = "a_casa", None
        a.regreso = dict(t=0.0, paso=None, paso_t=0.0)
    else:
        a.regreso = None
        a.despertar(mundo)


def a_casa(a, dt, mundo):
    """Un paso hacia la puerta de su casa. True cuando llegó (o si tarda demasiado: entonces aparece ahí)."""
    r = a.regreso
    r["t"] += dt
    if math.hypot(a.casa[0] - a.x, a.casa[1] - a.z) < 1.5 or r["t"] > 15.0:
        return True
    andar(a, r, a.casa, dt, mundo, LLEGAR)
    return False


# ---------------------------------------------------------------------- caminar y mirar
def caminar(a, dt, mundo):
    """Un paso de la ronda: ir al siguiente punto rodeando muros, pararse a mirar a los lados, y si algo le
    llama la atención, quedarse quieto mirando hacia allí."""
    r = a.ronda
    a.brazos = (-math.sin(a.fase) * 25.0 * a.anim, BRAZO)
    if a.sospecha > 0.12:
        a.mover(0, 0, dt, mundo)
        diff = (r["hacia"] - a.yaw + 180) % 360 - 180
        a.yaw += diff * min(1.0, dt * 4.0)
        return
    if r["espera"] > 0:
        r["espera"] -= dt
        r["mira"] += dt
        a.mover(0, 0, dt, mundo)
        a.yaw = r["base"] + 60.0 * math.sin(r["mira"] * 1.5)
        return
    px, pz = r["puntos"][r["i"]]
    r["en_punto"] += dt
    if math.hypot(px - a.x, pz - a.z) < 1.4 or r["en_punto"] > 20.0:       # llegó (o no hay forma): mira y sigue
        r["i"] = (r["i"] + 1) % len(r["puntos"])
        r["llegando"] = False
        r["espera"], r["mira"], r["base"], r["paso"], r["en_punto"] = a.rng.uniform(1.6, 3.0), 0.0, a.yaw, None, 0.0
        r["av"] = None
        a.mover(0, 0, dt, mundo)
        return
    andar(a, r, (px, pz), dt, mundo, LLEGAR if r["llegando"] else PASO)


# ---------------------------------------------------------------------- caminar sin atascarse
RADIO_PASO = 0.5        # el radio de un personaje (0,45) y un poco de margen
GIROS = (0, 25, -25, 50, -50, 75, -75, 100, -100, 130, -130)
_obst_de = {}


def _obstaculos(mundo):
    """Los obstáculos del mundo en arreglos: círculos (x, z, r) —árboles, arbustos, barriles— y rectángulos
    (x0, z0, x1, z1) —casas y puestos—, para quedarse rápido con los que están cerca."""
    if id(mundo) not in _obst_de:
        circ = np.array([o[1:4] for o in mundo.colisiones if o[0] == "c"], dtype=float).reshape(-1, 3)
        rect = np.array([o[1:5] for o in mundo.colisiones if o[0] != "c"], dtype=float).reshape(-1, 4)
        _obst_de[id(mundo)] = (circ, rect)
    return _obst_de[id(mundo)]


def _libre(x, z, circ, rect):
    """¿Cabe un personaje en (x, z) sin tocar ninguno de esos obstáculos?"""
    for cx, cz, cr in circ:
        if (x - cx) ** 2 + (z - cz) ** 2 < (RADIO_PASO + cr) ** 2:
            return False
    for x0, z0, x1, z1 in rect:
        dx, dz = max(x0 - x, 0.0, x - x1), max(z0 - z, 0.0, z - z1)
        if dx * dx + dz * dz < RADIO_PASO * RADIO_PASO:
            return False
    return True


def _rumbo(a, tx, tz, mundo, r):
    """Hacia dónde dar los próximos pasos para ir a (tx, tz): derecho si está libre; si no, la dirección libre más
    parecida, girando primero hacia el lado de la última vez (así rodea un arbusto sin ir y venir)."""
    dx, dz = tx - a.x, tz - a.z
    d = math.hypot(dx, dz) or 1.0
    dx, dz = dx / d, dz / d
    circ, rect = _obstaculos(mundo)
    circ = circ[(np.abs(circ[:, 0] - a.x) < 4.0) & (np.abs(circ[:, 1] - a.z) < 4.0)]
    rect = rect[(rect[:, 0] - 4.0 < a.x) & (a.x < rect[:, 2] + 4.0) & (rect[:, 1] - 4.0 < a.z) & (a.z < rect[:, 3] + 4.0)]
    lado = r.get("lado", 1)
    largo = max(0.6, min(1.6, d))
    for g in GIROS:
        ang = math.radians(g * lado)
        ex, ez = dx * math.cos(ang) - dz * math.sin(ang), dx * math.sin(ang) + dz * math.cos(ang)
        if all(_libre(a.x + ex * s, a.z + ez * s, circ, rect) for s in (0.45, 0.9, largo)):
            if g:
                r["lado"] = 1 if g * lado > 0 else -1
            return ex, ez
    return dx, dz                               # nada libre: insiste (si no avanza, se prueba por el otro lado)


def andar(a, r, destino, dt, mundo, factor):
    """Caminar hacia destino sin atascarse (la usan los chismosos de ronda y el detective rival; r es un dict
    donde se guarda el camino de cada uno). El rodeo grande lo da la guía (muralla, vallas, casas); el chico,
    _rumbo (arbustos, árboles, esquinas). Si aun así lleva un segundo sin avanzar, da unos pasos de costado."""
    r["paso_t"] = r.get("paso_t", 0.0) - dt
    if r["paso_t"] <= 0:                    # el rodeo grande se vuelve a pedir cada medio segundo
        g = mundo.guia.paso((a.x, a.z), destino)
        r["paso"], r["paso_t"] = (g[:2] if g else None), 0.5
    tx, tz = r.get("paso") or destino
    av = r.get("av")
    if av is None:
        r["av"] = [a.x, a.z, 0.0]
    else:
        av[2] += dt
        if av[2] >= 1.0:
            if math.hypot(a.x - av[0], a.z - av[1]) < 0.25:          # no avanza: de costado, por el otro lado
                r["lado"] = -r.get("lado", 1)
                dx, dz = tx - a.x, tz - a.z
                n = math.hypot(dx, dz) or 1.0
                r["rumbo"], r["rumbo_t"] = (-dz / n * r["lado"], dx / n * r["lado"]), 0.6
            av[:] = [a.x, a.z, 0.0]
    r["rumbo_t"] = r.get("rumbo_t", 0.0) - dt
    if r["rumbo_t"] <= 0 or r.get("rumbo") is None:
        r["rumbo"], r["rumbo_t"] = _rumbo(a, tx, tz, mundo, r), 0.25
    a.mover(*r["rumbo"], dt, mundo, factor=factor)


# ---------------------------------------------------------------------- qué ve
_muros_de = {}


def _muros(mundo):
    """Lo que tapa la vista, como segmentos (inicio, inicio→fin): la muralla y las paredes de las casas."""
    if id(mundo) not in _muros_de:
        segs = list(MURALLA)
        for r in mundo.colisiones:
            if r[0] != "r":
                continue
            w, h = r[3] - r[1], r[4] - r[2]
            if not (1.2 < w < 12 and 1.2 < h < 12) or w * h <= 20:          # solo casas (los puestos dejan ver)
                continue
            if abs(r[1] + r[3]) / 2 > 45 or abs(r[2] + r[4]) / 2 > 45:
                continue
            e = [(r[1], r[2]), (r[3], r[2]), (r[3], r[4]), (r[1], r[4])]
            segs += [(e[k], e[(k + 1) % 4]) for k in range(4)]
        a = np.array([s[0] for s in segs], dtype=float)
        b = np.array([s[1] for s in segs], dtype=float)
        _muros_de[id(mundo)] = (a, b - a)
    return _muros_de[id(mundo)]


def alcance(mundo, x, z, dirs, largo):
    """Hasta dónde llega cada rayo (x, z) + t·dir (dirs: n×2, unitarios) antes de chocar con un muro (máx. largo)."""
    a, e = _muros(mundo)
    ax, az = a[:, 0] - x, a[:, 1] - z
    dx, dz = dirs[:, 0:1], dirs[:, 1:2]
    den = dx * e[:, 1] - dz * e[:, 0]
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (ax * e[:, 1] - az * e[:, 0]) / den
        u = (ax * dz - az * dx) / den
    choca = (np.abs(den) > 1e-9) & (t > 0.05) & (u >= 0.0) & (u <= 1.0)
    return np.minimum(np.where(choca, t, largo), largo).min(axis=1)


def vigilar(partida, dt, mascara):
    """Sube o baja la sospecha de cada chismoso de ronda. Devuelve los que te acaban de reconocer."""
    j = partida.jugador
    cono = math.cos(math.radians(ANGULO))
    reconocen = []
    for a in partida.aldeanos:
        if not afuera(a):
            continue
        r = a.ronda
        a.calma = max(0.0, a.calma - dt)
        r["dijo"] = max(0.0, r["dijo"] - dt)
        dx, dz = j.x - a.x, j.z - a.z
        d = math.hypot(dx, dz) or 0.01
        r["hacia"] = math.degrees(math.atan2(dx, dz))
        fx, fz = math.sin(math.radians(a.yaw)), math.cos(math.radians(a.yaw))
        ve = d < OIDO or (d < VISION and (fx * dx + fz * dz) / d >= cono
                          and alcance(partida.mundo, a.x, a.z, np.array([[dx / d, dz / d]]), d)[0] >= d - 0.05)
        if ve and mascara:                      # ve a alguien con máscara: se asusta, pero no sabe quién es
            a.sospecha = max(0.0, a.sospecha - dt * OLVIDO)
            if d < 7.0 and not r["mascara"]:
                r["mascara"] = True
                a.decir("que_es_eso", 2.5)
        elif ve and a.calma <= 0:
            if a.sospecha <= 0 and r["dijo"] <= 0:
                r["dijo"] = 6.0
                a.decir("eso_es_raro", 1.6)
            a.sospecha += dt / TIEMPO_VER * (1.6 if d < VISION * 0.4 else 1.0)
            if a.sospecha >= 1.0:
                a.sospecha, a.calma = 0.0, CALMA
                reconocen.append(a)
        else:
            a.sospecha = max(0.0, a.sospecha - dt * OLVIDO)
    return reconocen


def peligro(partida):
    """La sospecha más alta de los chismosos de ronda (0 si nadie te está viendo)."""
    return max((a.sospecha for a in partida.aldeanos if afuera(a)), default=0.0)


# ---------------------------------------------------------------------- dibujo
def llama(a):
    """Dónde arde su antorcha (también es una luz de la escena)."""
    x, y, z = venta.mano(a, a.brazos[1] if a.brazos else BRAZO, 1)
    return x, y + 0.6, z


def luces(partida):
    return [llama(a) for a in partida.aldeanos if afuera(a)]


def dibujar(partida, tiempo):
    """Las antorchas de la ronda y su cono de luz en el suelo (rojo cuando el chismoso empieza a sospechar)."""
    gente = [a for a in partida.aldeanos if afuera(a)]
    if not gente:
        return
    glDisable(GL_TEXTURE_2D)
    glColor3f(0.32, 0.2, 0.1)
    for a in gente:
        x, y, z = venta.mano(a, a.brazos[1] if a.brazos else BRAZO, 1)
        malla.cilindro(x, y - 0.12, z, 0.035, 0.62, 6)
    glDisable(GL_LIGHTING)
    glEnable(GL_BLEND)
    glDepthMask(GL_FALSE)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    glEnable(GL_POLYGON_OFFSET_FILL)
    glPolygonOffset(-2.0, -2.0)
    for a in gente:
        _cono(partida.mundo, a)
    glDisable(GL_POLYGON_OFFSET_FILL)
    for i, a in enumerate(gente):
        x, y, z = llama(a)
        f = 0.85 + 0.15 * math.sin(tiempo * 11 + i * 1.7)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glColor4f(1.0, 0.45, 0.1, 0.22 * f)
        malla.esfera(x, y + 0.05, z, 0.5 * f, cortes=8, bandas=5)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glColor4f(1.0, 0.68 + 0.12 * f, 0.18, 1.0)
        malla.esfera(x, y, z, 0.17 * f, achatada=1.5, cortes=6, bandas=4)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDepthMask(GL_TRUE)
    glDisable(GL_BLEND)
    glEnable(GL_LIGHTING)
    glEnable(GL_TEXTURE_2D)
    glColor3f(1, 1, 1)


ANILLOS = (0.0, 0.3, 0.65, 1.0)


def _cono(mundo, a):
    """Abanico en el suelo hasta donde llega su vista (las paredes lo cortan), más tenue hacia afuera."""
    yaw, abre = math.radians(a.yaw), math.radians(ANGULO)
    angs = np.linspace(yaw - abre, yaw + abre, RAYOS)
    dirs = np.stack([np.sin(angs), np.cos(angs)], axis=1)
    largos = alcance(mundo, a.x, a.z, dirs, VISION)
    s = min(1.0, a.sospecha)
    col = (1.0, 0.8 - 0.55 * s, 0.38 - 0.3 * s)
    fuerza = 0.32 + 0.3 * s
    puntos = []                                          # anillo por anillo: (x, y, z) de cada rayo
    for f in ANILLOS:
        fila = []
        for (dx, dz), largo in zip(dirs, largos):
            px, pz = a.x + dx * largo * f, a.z + dz * largo * f
            fila.append((px, altura(px, pz) + 0.07, pz))
        puntos.append(fila)
    for k in range(len(ANILLOS) - 1):
        a0, a1 = fuerza * (1 - 0.7 * ANILLOS[k]), fuerza * (1 - 0.7 * ANILLOS[k + 1])
        glBegin(GL_TRIANGLE_STRIP)
        for p0, p1 in zip(puntos[k], puntos[k + 1]):
            glColor4f(*col, a0)
            glVertex3f(*p0)
            glColor4f(*col, a1)
            glVertex3f(*p1)
        glEnd()
    # el borde, para que se vea bien hasta dónde mira
    glLineWidth(2.0)
    glColor4f(*col, 0.35 + 0.4 * s)
    glBegin(GL_LINE_STRIP)
    for x, y, z in [puntos[0][0]] + puntos[-1] + [puntos[0][-1]]:
        glVertex3f(x, y + 0.03, z)
    glEnd()
    glLineWidth(1.0)
