"""La venta de un amuleto, animada: el comerciante se acerca al aldeano y le pone el amuleto en la mano;
el aldeano lo levanta, se lo cuelga al cuello y le paga con monedas que vuelan a la mano del comerciante.
Mientras dura (DURACION segundos) el jugador no se mueve, el reloj del día no avanza y la cámara se acerca
a los dos. Quien ya compró lleva el amuleto colgado el resto de la partida.

animar() mueve a los personajes (lógica); dibujar(), colgantes() y plano() son solo dibujo.
"""
import math
from OpenGL.GL import (
    glPushMatrix, glPopMatrix, glTranslatef, glRotatef, glScalef, glColor3f, glColor4f, glEnable, glDisable,
    glBlendFunc, glDepthMask, glBegin, glEnd, glVertex3f, glPointSize,
    GL_LIGHTING, GL_TEXTURE_2D, GL_BLEND, GL_SRC_ALPHA, GL_ONE, GL_FALSE, GL_TRUE, GL_POINTS, GL_POINT_SMOOTH,
)
from . import malla, modelo
from .mundo import altura

# tiempos (segundos desde que empieza la venta)
PASO = (0.0, 0.35)         # el comerciante se acerca y los dos se miran
OFRECE = (0.05, 0.4)       # saca el amuleto y lo ofrece
ALCANZA = (0.3, 0.6)       # el aldeano estira la mano
PASA = (0.6, 0.95)         # el amuleto pasa de una mano a la otra
SUBE = (0.95, 1.15)        # el aldeano lo levanta sobre la cabeza...
CUELGA = (1.15, 1.4)       # ...y se lo cuelga al cuello
PAGA = (1.3, 1.45)         # estira la otra mano con las monedas
VUELO = 0.3                # lo que tarda cada moneda en llegar
MONEDAS = 5
COBRO = 1.85               # llega la última moneda: se suma el dinero y suena la venta
BAJA = (1.9, 2.3)          # bajan los brazos
DURACION = 2.3
CAMARA = (0.45, 0.45)      # lo que tarda la cámara en acercarse y en volver
DISTANCIA = 1.45           # entre los dos al entregarlo
ESC_MANO, ESC_CUELLO = 0.6, 0.42
ORO = (1.0, 0.8, 0.28)


def _suave(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def _en(t, tramo):
    return _suave((t - tramo[0]) / (tramo[1] - tramo[0]))


def _mezcla(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def _girar(actual, objetivo, k):
    return actual + ((objetivo - actual + 180) % 360 - 180) * k


def _rumbo(desde, hacia):
    return math.degrees(math.atan2(hacia[0] - desde[0], hacia[1] - desde[1]))


def _local(pj, lx, ly, lz):
    """Punto del espacio del personaje (antes de girarlo y escalarlo) llevado al mundo."""
    s, y = pj.escala, math.radians(pj.yaw)
    bob = 0.012 * math.sin(pj.tiempo * 2.4)          # el mismo vaivén de Personaje.dibujar
    return (pj.x + s * (lx * math.cos(y) + lz * math.sin(y)),
            pj.y + pj.hs + s * (ly + bob),
            pj.z + s * (-lx * math.sin(y) + lz * math.cos(y)))


def mano(pj, angulo, lado):
    """La mano del brazo `lado` (+1 o -1) girado `angulo` grados, con la misma cuenta que Personaje.dibujar."""
    a = math.radians(angulo)
    return _local(pj, lado * 0.38, 1.28 - 0.59 * math.cos(a), -0.59 * math.sin(a))


def cuello(pj):
    """De dónde cuelga el amuleto puesto (delante del cuello)."""
    return _local(pj, 0.0, 1.36, 0.16)


# ---------------------------------------------------------------------- lógica
def empezar(partida, a):
    """El comerciante se quedará a DISTANCIA del aldeano, del lado en que ya estaba."""
    j = partida.jugador
    dx, dz = j.x - a.x, j.z - a.z
    d = math.hypot(dx, dz) or 1.0
    destino = partida.mundo.resolver(a.x + dx / d * DISTANCIA, a.z + dz / d * DISTANCIA, j.RADIO)
    return dict(a=a, t=0.0, desde=(j.x, j.z), destino=destino, cobrado=False, lado=None)


def _brazos(t):
    """Ángulos de los brazos: comerciante (izq. recibe monedas, der. ofrece) y aldeano (izq. recibe el
    amuleto, der. paga). Negativo = hacia adelante."""
    baja = 1 - _en(t, BAJA)
    ofrece = _en(t, OFRECE) * (1 - _en(t, (PASA[1], PASA[1] + 0.3)))
    recibe = _en(t, (PAGA[0] + 0.05, PAGA[1] + 0.1)) * baja
    alcanza = _en(t, ALCANZA)
    sube = _en(t, SUBE)
    cuelga = _en(t, CUELGA)
    izq_aldeano = -72.0 * alcanza + (-150.0 + 72.0) * sube + 150.0 * cuelga      # -72 → -150 → 0
    der_aldeano = (-150.0 * sube * (1 - cuelga)) + (-70.0 * _en(t, PAGA) * baja)
    return (-66.0 * recibe, -78.0 * ofrece), (izq_aldeano, der_aldeano)


def animar(partida, v, dt):
    j, a, t = partida.jugador, v["a"], v["t"]
    j.mover(0, 0, dt, partida.mundo)
    a.mover(0, 0, dt, partida.mundo)
    # se acerca caminando hasta quedar a la distancia de la entrega
    u = _en(t, PASO)
    x = v["desde"][0] + (v["destino"][0] - v["desde"][0]) * u
    z = v["desde"][1] + (v["destino"][1] - v["desde"][1]) * u
    paso = math.hypot(x - j.x, z - j.z)
    j.x, j.z = x, z
    j.fase += paso * 2.1
    j.anim = min(1.0, paso / max(dt, 1e-3) / 2.0)
    # se miran
    k = min(1.0, dt * 12.0)
    j.yaw = _girar(j.yaw, _rumbo((j.x, j.z), (a.x, a.z)), k)
    a.yaw = _girar(a.yaw, _rumbo((a.x, a.z), (j.x, j.z)), k * 0.8)
    j.brazos, a.brazos = _brazos(t)


def terminar(partida, v):
    partida.jugador.brazos = None
    v["a"].brazos = None
    v["a"].espera = max(v["a"].espera, 1.0)


# ---------------------------------------------------------------------- dibujo
def _amuleto(tex, arriba, yaw, esc, inclina=0.0, giro=0.0):
    """El amuleto colgando del punto `arriba` (la punta del cordón)."""
    glPushMatrix()
    glTranslatef(*arriba)
    glRotatef(yaw + giro, 0, 1, 0)
    glRotatef(inclina, 1, 0, 0)
    glScalef(esc, esc, esc)
    glTranslatef(0, -1.27, 0)
    modelo.cargar("amuleto", tex).dibujar()
    glPopMatrix()


def _brillos(puntos):
    """Chispas doradas (puntos con mezcla aditiva): [(x, y, z, alfa, tamaño)]."""
    if not puntos:
        return
    glDisable(GL_LIGHTING)
    glDisable(GL_TEXTURE_2D)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    glDepthMask(GL_FALSE)
    glEnable(GL_POINT_SMOOTH)
    for tam in sorted({p[4] for p in puntos}):
        glPointSize(tam)
        glBegin(GL_POINTS)
        for x, y, z, alfa, t_ in puntos:
            if t_ == tam:
                glColor4f(1.0, 0.85, 0.35, alfa)
                glVertex3f(x, y, z)
        glEnd()
    glDepthMask(GL_TRUE)
    glDisable(GL_BLEND)
    glEnable(GL_LIGHTING)
    glEnable(GL_TEXTURE_2D)
    glColor3f(1, 1, 1)


def _chispas(centro, t, n, radio, alfa, semilla):
    """Chispas que giran alrededor de un punto."""
    cx, cy, cz = centro
    out = []
    for i in range(n):
        a = t * 5.0 + i * 2.39996 + semilla
        r = radio * (0.6 + 0.4 * math.sin(t * 7 + i))
        out.append((cx + math.cos(a) * r, cy + math.sin(t * 6 + i * 1.7) * radio * 0.7, cz + math.sin(a) * r,
                    alfa * (0.55 + 0.45 * math.sin(t * 11 + i * 3)), 5.0 if i % 3 else 8.0))
    return out


def dibujar(partida, tex, tiempo):
    """El amuleto en el aire, las monedas y los brillos de la venta en curso."""
    v = partida.venta
    if not v:
        return
    j, a, t = partida.jugador, v["a"], v["t"]
    (_, ofrece), (izq_a, der_a) = _brazos(t)
    brillos = []
    # --- el amuleto
    if t < CUELGA[1]:
        vaiven = 9.0 * math.sin(tiempo * 7.0)
        if t < PASA[0]:                                   # en la mano del comerciante
            arriba, yaw = mano(j, ofrece, +1), j.yaw
            esc = ESC_MANO * _en(t, (OFRECE[0], OFRECE[0] + 0.2))
            if t < OFRECE[0] + 0.3:                       # lo saca con un destello
                brillos += _chispas((arriba[0], arriba[1] - 0.3, arriba[2]), t, 8, 0.25, 0.9, 0.0)
            _amuleto(tex, arriba, yaw, esc, vaiven)
        elif t < SUBE[0]:                                 # pasa de una mano a la otra
            u = _en(t, PASA)
            arriba = _mezcla(mano(j, ofrece, +1), mano(a, izq_a, -1), u)
            arriba = (arriba[0], arriba[1] + 0.18 * math.sin(math.pi * u), arriba[2])
            yaw = j.yaw + ((a.yaw - j.yaw + 180) % 360 - 180) * u
            brillos += _chispas((arriba[0], arriba[1] - 0.3, arriba[2]), t, 10, 0.3, 0.8, 1.0)
            _amuleto(tex, arriba, yaw, ESC_MANO, vaiven * (1 - u) + 20 * math.sin(math.pi * u))
        elif t < CUELGA[0]:                               # lo levanta sobre la cabeza
            _amuleto(tex, mano(a, izq_a, -1), a.yaw, ESC_MANO, vaiven * 0.5)
        else:                                             # y se lo cuelga al cuello
            u = _en(t, CUELGA)
            arriba = _mezcla(mano(a, izq_a, -1), cuello(a), u)
            _amuleto(tex, arriba, a.yaw, ESC_MANO + (ESC_CUELLO * a.escala - ESC_MANO) * u, -14.0 * u)
    # destello cuando queda puesto
    if CUELGA[1] - 0.05 <= t < CUELGA[1] + 0.5:
        u = (t - CUELGA[1] + 0.05) / 0.55
        c = cuello(a)
        brillos += _chispas((c[0], c[1] - 0.2, c[2]), t, 14, 0.25 + 0.5 * u, 1.0 - u, 2.0)
    # --- las monedas
    desde = mano(a, der_a, +1)
    hacia = mano(j, _brazos(t)[0][0], -1)
    if PAGA[0] <= t < COBRO + 0.1:
        for k in range(MONEDAS):
            t0 = PAGA[1] + k * 0.06
            u = (t - t0) / VUELO
            if u < 0:
                if t >= PAGA[1] - 0.1:                    # todavía en su mano
                    p = (desde[0], desde[1] - 0.04 + 0.03 * k, desde[2])
                    _moneda(p, k * 40.0, 0.0)
                continue
            if u > 1:
                continue
            p = _mezcla(desde, hacia, u)
            p = (p[0], p[1] + 0.38 * math.sin(math.pi * u), p[2])
            _moneda(p, k * 40.0 + 900.0 * u, 70.0 * u)
            brillos.append((p[0], p[1], p[2], 0.7, 7.0))
    if COBRO <= t < COBRO + 0.45:                          # llegan: brillo en la mano del comerciante
        u = (t - COBRO) / 0.45
        brillos += _chispas(hacia, t, 12, 0.15 + 0.35 * u, 1.0 - u, 3.0)
    _brillos(brillos)


def _moneda(p, giro, vuelta):
    glPushMatrix()
    glTranslatef(*p)
    glRotatef(giro, 0, 1, 0)
    glRotatef(80.0 + vuelta, 1, 0, 0)
    glDisable(GL_TEXTURE_2D)
    glColor3f(*ORO)
    malla.cilindro(0, -0.008, 0, 0.055, 0.016, 10, tapa=True)
    glEnable(GL_TEXTURE_2D)
    glColor3f(1, 1, 1)
    glPopMatrix()


def colgantes(partida, tex):
    """El amuleto colgado al cuello de quien ya compró."""
    v = partida.venta
    for a in partida.visibles():
        if a.compras <= 0 or (v and v["a"] is a and v["t"] < CUELGA[1]):
            continue
        _amuleto(tex, cuello(a), a.yaw, ESC_CUELLO * a.escala, -14.0)


def plano(partida, cam_pos):
    """(peso, ojo, mira) del plano de la venta: de costado a los dos, un poco del lado del comerciante para
    verle la cara al aldeano. El peso sube y baja al empezar y al terminar."""
    v = partida.venta
    a, t = v["a"], v["t"]
    k = _suave(t / CAMARA[0]) * (1 - _suave((t - (DURACION - CAMARA[1])) / CAMARA[1]))
    jx, jz = v["destino"]
    mx, mz = (jx + a.x) / 2, (jz + a.z) / 2
    dx, dz = a.x - jx, a.z - jz
    d = math.hypot(dx, dz) or 1.0
    dx, dz = dx / d, dz / d
    nx, nz = -dz, dx
    if v["lado"] is None:                    # se elige una vez: el lado más cerca de la cámara, si está libre
        s = 1 if (cam_pos[0] - mx) * nx + (cam_pos[2] - mz) * nz >= 0 else -1
        v["lado"] = 0
        for lado in (s, -s):
            ex, ez = mx + nx * lado * 3.3 - dx * 0.7, mz + nz * lado * 3.3 - dz * 0.7
            if partida.mundo.resolver(ex, ez, 0.4) == (ex, ez):
                v["lado"] = lado
                break
    hy = (partida.jugador.y + a.y) / 2
    if v["lado"]:
        ex, ez = mx + nx * v["lado"] * 3.3 - dx * 0.7, mz + nz * v["lado"] * 3.3 - dz * 0.7
        ojo = (ex, max(hy + 1.75, altura(ex, ez) + 1.2), ez)
    else:                                    # sin sitio a los lados: desde arriba, detrás del comerciante
        ojo = (mx - dx * 2.6, hy + 3.8, mz - dz * 2.6)
    return k, ojo, (mx + dx * 0.15, hy + 1.15, mz + dz * 0.15)
