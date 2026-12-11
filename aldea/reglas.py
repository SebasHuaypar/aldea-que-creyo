"""Reglas del juego (sin dibujo): creencia, pistas, aldeanos, comercio y condiciones de victoria.

Regla de tres: 3 pistas distintas (huella, ofrenda, destrozo) o 3 aldeanos convencidos
hacen que toda la aldea crea en la Bestia, aunque no exista.
"""
import itertools
import math
import random
from . import audio, guion, ronda, venta
from .guia import Guia
from .mundo import altura
from .personaje import Personaje

TIPOS = ("huella", "ofrenda", "destrozo")
MODELO_PISTA = {"huella": "pista_huella", "ofrenda": "pista_aullido", "destrozo": "pista_destrozo"}
MODELO_RECURSO = {"troncos": "recurso_troncos", "huesos": "recurso_huesos", "barro": "recurso_barro"}
RECETAS = {"huella": {"barro": 1, "troncos": 1}, "ofrenda": {"huesos": 1, "troncos": 1},
           "destrozo": {"troncos": 2}}
UNA = {"huella": "una huella", "ofrenda": "una ofrenda de huesos", "destrozo": "un destrozo"}
OTRA = {"huella": "otra huella", "ofrenda": "otra ofrenda de huesos", "destrozo": "otro destrozo"}
TANDAS = 2      # de noche la guía pide las 3 trampas distintas y, cuando están, otras 3 (una 2.ª tanda)
INSUMOS = ("troncos", "huesos", "barro")
# Dónde sale cada insumo (los puntos exactos cambian cada partida): (nombre de la zona, x0, x1, z0, z1)
ZONAS_TRONCOS = (("el bosque del oeste", -54, -43, -18, 22), ("el bosque del este", 43, 54, -14, 26),
                 ("el bosque del sur", -24, 22, 41, 47), ("el bosque del norte, tras la muralla", -26, 26, -42, -35))
ZONA_HUESOS = ("el bosque viejo, al norte de la muralla", -20, 20, -60, -45)
LUGAR_INSUMO = {"troncos": "el bosque, fuera de la aldea", "huesos": "el bosque viejo, al norte de la muralla",
                "barro": "detrás de las casas o junto al pozo"}
PERSONALIDADES = {   # umbral = cuántas pistas distintas hacen falta para convencerse
    "miedoso": dict(umbral=1, contagia=0.9, compra=True, texto="Miedoso: se convence con 1 pista"),
    "chismoso": dict(umbral=2, contagia=1.0, compra=True, texto="Chismoso: cuenta todo lo que ve"),
    "valiente": dict(umbral=3, contagia=0.4, compra=True, texto="Valiente: necesita las 3 pistas"),
    "bromista": dict(umbral=99, contagia=1.0, compra=False, texto="Bromista: no cree, pero lo propaga"),
    "normal": dict(umbral=2, contagia=0.6, compra=True, texto="Aldeano: se convence con 2 pistas"),
}
# La partida completa dura 5 minutos: intro (~20 s) + 2 rondas de 110 s + remate y película del final (hasta ~55 s).
# Cada ronda empieza de noche: noche 40 s · mañana 22 s · tarde 22 s · anochecer 26 s (FASES va en fracciones).
# Antes eran 2 rondas de 150 s: 5 minutos solo de juego, sin contar la intro ni el final.
RONDA_SEG = 110.0
FASES = ((0.0, 0.36, "noche"), (0.36, 0.56, "manana"), (0.56, 0.76, "regreso"), (0.76, 1.01, "plaza"))
# Configuración anterior, por si acaso: 3 rondas de 100 s (noche 26 s · mañana 30 s · tarde 20 s · anochecer 24 s).
# Para volver basta con estas tres líneas (la luz del amanecer, el suceso y las narraciones se acomodan solos):
# RONDA_SEG = 100.0
# FASES = ((0.0, 0.26, "noche"), (0.26, 0.56, "manana"), (0.56, 0.76, "regreso"), (0.76, 1.01, "plaza"))
# RONDAS = 3
EVENTOS = ("tormenta", "duda")
DURACION_TORMENTA = 22.0
PLAZA_SPOTS = [(0, 3.5), (4.5, 5), (-4.5, 5), (7, -2), (-7, -2), (0, -9), (3.5, -14), (-3.5, -19),
               (2, -23), (-14, 5), (-11.5, 8), (11.5, 7), (8, 11), (-8, 11), (0, 13)]
RONDAS = 2                  # (antes 3: ver la configuración anterior junto a RONDA_SEG)
DEUDA = 280
# Credibilidad del comerciante (de 100 a 0): la pierde si un chismoso de ronda lo reconoce de noche o si el detective
# le desmiente una pista (tres desmentidas siguen bastando para perder). A 0, pierde la partida.
CRED_VISTO, CRED_DESMENTIDA = 15, 34
# Dificultad (F4 en el menú). La deuda no cambia: la dice el narrador. Cambian los insumos, el precio de los amuletos,
# lo rápido que actúa la IA rival, lo paciente que hay que ser al analizar una pista y cuántos chismosos hacen la
# ronda de noche (ver ronda.py).
DIFICULTADES = {
    "facil":   dict(nombre="Fácil",   troncos=9, barro=5, huesos=5, precio=1.2, ia_analisis=9.0, ia_espera=1.35,
                    ia_pistas=(7.0, 12.0), analisis=6.0, quiz_t=22.0, rondas=2),
    "normal":  dict(nombre="Normal",  troncos=7, barro=4, huesos=4, precio=1.0, ia_analisis=7.0, ia_espera=1.0,
                    ia_pistas=(5.0, 9.0), analisis=8.0, quiz_t=16.0, rondas=3),
    "dificil": dict(nombre="Difícil", troncos=5, barro=3, huesos=3, precio=0.75, ia_analisis=5.5, ia_espera=0.75,
                    ia_pistas=(3.5, 6.0), analisis=10.0, quiz_t=11.0, rondas=4),
}


def dif():
    from .ajustes import A
    return DIFICULTADES[A.dificultad]
VISION = 5.0
VISION_TIPO = {"destrozo": 8.0}     # una valla rota se ve de más lejos que una huella en el suelo
ALCANCE = 2.6


def _dist_tramo(t, x, z):
    """Distancia de (x, z) al tramo de valla t."""
    h = t["largo"] / 2
    u = max(-h, min(h, (x - t["x"]) * t["ux"] + (z - t["z"]) * t["uz"]))
    return math.hypot(x - t["x"] - t["ux"] * u, z - t["z"] - t["uz"] * u)


class Pista:
    _n = 0

    def __init__(self, tipo, x, z):
        Pista._n += 1
        self.id = Pista._n
        self.tipo, self.x, self.z = tipo, x, z
        self.y = altura(x, z)
        self.falsa = False          # desmentida por el detective
        self.progreso = 0.0         # análisis del detective (0..1)
        self.edad = 0.0
        self.bloqueada = 0.0        # el análisis falló: no se puede volver a intentar hasta este momento
        self.revelada = False       # (detective) ya fue descubierta en el mapa
        self.yaw = (self.id * 67) % 360     # giro del modelo (el destrozo toma el de su valla)
        self.valla = ()             # destrozo: piezas de valla que tapa
        self.ancho = 1.0            # destrozo: estiramiento del modelo a lo largo de la valla
        self.reparada = False       # destrozo desmentido: al caer la noche los aldeanos arreglan la valla


class Recurso:
    def __init__(self, tipo, x, z):
        self.tipo, self.x, self.z = tipo, x, z
        self.y = altura(x, z)
        self.activo = True
        self.respawn = 0.0
        self.zona = LUGAR_INSUMO[tipo]


class Aldeano(Personaje):
    """Aldeano con personalidad y rutina diaria: trabaja fuera, vuelve por el camino y se reúne en la plaza."""

    def __init__(self, *args, rng, nombre="Aldeano", personalidad="normal", **kw):
        super().__init__(*args, **kw)
        self.rng = rng
        self.nombre, self.personalidad = nombre, personalidad
        self.destino = None
        self.espera = rng.uniform(0.0, 3.0)
        self.en_camino = 0.0
        self.vistas_ids = set()     # pistas que ha visto u oído
        self.convencido = False
        self.compras = 0
        self.enfriamiento = 0.0
        self.oidas = set()          # pistas que solo conoce de oídas (chisme del comerciante)
        self.compra_ronda = 0       # ronda de su última compra: un amuleto por día
        self.burbuja = ("", 0.0)
        self.interrogado = False
        # rutina
        self.trabajo = None         # nombre del lugar de trabajo
        self.puestos = []           # sitios donde se queda trabajando
        self.ruta_vuelta = []       # camino de regreso a la aldea
        self.ruta_i = 0
        self.modo = "trabajo"       # dormir | ida | trabajo | vuelta | plaza
        self.sale_en = 0.0
        self.dormido = False        # dentro de su casa (no se ve ni se puede hablar con él)
        self.casa = (0.0, 0.0)      # puerta de su casa
        self.ruta_ida = []          # camino de la aldea a su trabajo
        self.atasco = 0.0
        self.duda_t = 0.0           # mientras dura, no se deja convencer (suceso de la duda)
        self.ronda = None           # de noche, si le toca hacer la ronda con antorcha (ver ronda.py)
        self.regreso = None         # al amanecer, el que hizo la ronda vuelve caminando a su casa
        self.sospecha = 0.0         # ronda: cuánto le falta para reconocer al comerciante (0 a 1)
        self.calma = 0.0

    def decir(self, clave, seg=2.5, retraso=0.0):
        """Burbuja con el texto guion.ALDEANOS[clave] y su voz (si está grabada)."""
        self.burbuja = (guion.ALDEANOS[clave][0] if clave in guion.ALDEANOS else clave, seg)
        audio.decir(self, clave, retraso)

    def pensar(self, dt, mundo):
        txt, t = self.burbuja
        if t > 0:
            self.burbuja = (txt, t - dt)
        self.enfriamiento = max(0.0, self.enfriamiento - dt)
        self.duda_t = max(0.0, self.duda_t - dt)
        if self.ronda is not None:
            ronda.caminar(self, dt, mundo)
            return
        if self.modo == "a_casa":
            if ronda.a_casa(self, dt, mundo):
                self.regreso = None
                self.despertar(mundo)
            return
        if self.modo == "dormir":
            self.mover(0, 0, dt, mundo)
            return
        if self.modo in ("vuelta", "ida"):
            ruta = self.ruta_vuelta if self.modo == "vuelta" else self.ruta_ida
            if self.espera > 0 and self.modo == "ida":
                self.espera -= dt
                self.mover(0, 0, dt, mundo)
                return
            if self.ruta_i >= len(ruta):
                if self.modo == "vuelta":
                    self.modo, self.destino, self.espera = "plaza", None, self.rng.uniform(0.5, 3.0)
                else:
                    self.modo, self.destino, self.espera = "trabajo", None, self.rng.uniform(0.5, 3.0)
                return
            px, pz = ruta[self.ruta_i]
            dx, dz = px - self.x, pz - self.z
            d = math.hypot(dx, dz)
            self.atasco += dt
            if d < 1.6 or self.atasco > 7.0:
                self.ruta_i += 1
                self.atasco = 0.0
            else:
                self.mover(dx / d, dz / d, dt, mundo, factor=0.85)
            return
        if self.espera > 0:
            self.espera -= dt
            self.mover(0, 0, dt, mundo)
            return
        if self.destino is None:
            if self.modo == "trabajo" and self.puestos:
                px, pz = self.rng.choice(self.puestos)
                self.destino = (px + self.rng.uniform(-1.5, 1.5), pz + self.rng.uniform(-1.5, 1.5))
            else:
                px, pz = self.rng.choice(PLAZA_SPOTS)
                self.destino = (px + self.rng.uniform(-1.5, 1.5), pz + self.rng.uniform(-1.5, 1.5))
            self.en_camino = 0.0
        self.ir_hacia(self.destino, dt, mundo, 0.6)

    def ir_hacia(self, destino, dt, mundo, factor):
        dx, dz = destino[0] - self.x, destino[1] - self.z
        d = math.hypot(dx, dz)
        self.en_camino += dt
        if d < 0.7 or self.en_camino > 14.0:
            self.destino = None
            self.espera = self.rng.uniform(1.5, 5.0)
            self.mover(0, 0, dt, mundo)
            return True
        self.mover(dx / d, dz / d, dt, mundo, factor=factor)
        return False

    def dormir(self, mundo):
        """Se mete en su casa: no se ve hasta el amanecer."""
        self.dormido, self.modo, self.destino = True, "dormir", None
        self.x, self.z = mundo.resolver(self.casa[0], self.casa[1], 0.5)
        self.vx = self.vz = 0.0

    def despertar(self, mundo):
        """Sale de su casa y camina por el camino hasta su trabajo."""
        self.dormido, self.modo, self.destino, self.ruta_i, self.atasco = False, "ida", None, 0, 0.0
        self.x, self.z = mundo.resolver(self.casa[0] + self.rng.uniform(-0.8, 0.8), self.casa[1] + self.rng.uniform(-0.8, 0.8), 0.5)
        self.vx = self.vz = 0.0
        self.espera = self.rng.uniform(0.0, 6.0)


class Partida:
    def __init__(self, rol, mundo, jugador, ia, aldeanos, rng=None):
        self.rol = rol                      # 'comerciante' | 'detective'
        self.mundo, self.jugador, self.ia, self.aldeanos = mundo, jugador, ia, aldeanos
        self.rng = rng or random.Random()
        self.dinero = 0
        self.inv = {"troncos": 1, "huesos": 0, "barro": 1}
        self.pistas, self.recursos = [], []
        self.ronda, self.t = 1, 0.0
        self.fase = "jugando"               # jugando | gano | perdio
        self.intro = False                  # (ya no hay pantalla de presentación: la historia va de subtítulos)
        self.narracion_saltada = False
        self.jugado = 0.0                   # segundos de partida (para el resumen final)
        # un suceso inesperado por partida: tormenta (borra una pista) o duda (un aldeano deja de creer)
        self.evento = dict(tipo=self.rng.choice(EVENTOS), ronda=self.rng.choice(range(2, RONDAS + 1)),
                           f=self.rng.uniform(FASES[0][1] + 0.06, 0.5), hecho=False)     # de mañana
        self.tormenta_t = 0.0
        # detective: errores que puede cometer antes de perder. Comerciante: de 100 a 0 (ver CRED_VISTO)
        self.credibilidad = 3 if rol == "detective" else 100
        self.mascara = 0.0                  # comerciante: segundos que le quedan con la máscara puesta (tecla F)
        self.mascara_espera = 0.0           # y cuánto falta para poder volver a ponérsela
        self.reconocido = 0                 # veces que un chismoso de ronda lo reconoció
        self.eventos = []                   # momentos clave para la interfaz: (tipo, x, z) — los consume juego.py
        self._guia_previa = None            # el destino que viene marcando la flecha (ver _elegir)
        self.sueno = None                   # escena de dormir del detective (ver iniciar_sueno)
        self.dormido_ronda = 0
        self.quiz = None                    # análisis de una pista en curso (ver iniciar_quiz)
        self.tutorial = {}                  # avisos de ayuda que ya se mostraron
        self.chismes = {}                   # id aldeano -> cuándo le contaste un chisme
        self.recorrido = 0.0                # metros caminados (para el tutorial)
        self._ult = None
        self.fabricadas = 0
        self.vendidas = 0
        self.razon = ""
        self.razon_clave = ""
        self.desmentidas = 0
        self.botas = False
        self.avisos = []                    # (texto, segundos, color)
        self.tiempo_final = 0.0
        self.analizando = None              # pista que el jugador está desmintiendo
        self.ia_espera = 34.0
        self.ia_objetivo = None
        self._ia_camino = {}                 # cómo va caminando el detective rival hacia su pista (ronda.andar)
        self.ia_dormido = rol == "comerciante"   # el detective rival duerme de noche (y la partida empieza de noche)
        self.ia_analisis = 0.0
        self.ia_pistas_t = 6.0
        self.pares = {}
        self.reloj = 0.0
        self.transicion = 2.4
        self.fase_prev = "noche"
        self.colectiva_prev = False          # para tocar las campanas cuando toda la aldea empieza a creer
        self.ia_alerta = None                # última pista a la que llegó el detective rival
        self.venta = None                    # la venta animada de un amuleto (ver venta.py)
        self.tramos = self._tramos_valla()
        if getattr(mundo, "guia", None) is None:          # el grafo de rodeos se arma una sola vez
            mundo.guia = Guia(mundo)
        self.guia = mundo.guia
        self._asignar_trabajos()
        self._crear_recursos()
        if rol == "detective":
            self.dinero = 0
        else:
            self._salir_ronda()                 # la primera noche ya empezó

    # ------------------------------------------------------------------ utilidades
    def aviso(self, texto, seg=3.0, color=(1, 1, 1)):
        self.avisos.append([texto, seg, color])
        self.avisos = self.avisos[-5:]

    def _protagonista(self, clave, espera=6.0):
        """Frase del comerciante o del detective: su voz y el texto como aviso (subtítulo)."""
        if audio.protagonista(clave, espera):
            self.aviso(f"«{guion.PERSONAJES[clave][0]}»", 3.0, (1.0, 1.0, 0.85))

    def _asignar_trabajos(self):
        """Cada aldeano tiene un trabajo fuera de la aldea (reparto al azar, todos los sitios con alguien)."""
        sitios = list(self.mundo.sitios.keys())
        n = len(self.aldeanos)
        orden = sitios + [self.rng.choice(sitios) for _ in range(max(0, n - len(sitios)))]
        self.rng.shuffle(orden)
        for a, nombre in zip(self.aldeanos, orden):
            a.trabajo = nombre
            a.puestos = [tuple(p) for p in self.mundo.sitios[nombre]["puestos"]]
            a.ruta_ida = [tuple(p) for p in self.mundo.rutas[nombre]]
            a.ruta_vuelta = [tuple(p) for p in reversed(self.mundo.rutas[nombre])]
        casas = [c for c in self.mundo.casas if c.get("puerta") and "tienda" not in c["rol"] and "detective" not in c["rol"]]
        self.rng.shuffle(casas)
        for i, a in enumerate(self.aldeanos):
            a.casa = tuple(casas[i % len(casas)]["puerta"])
            a.dormir(self.mundo)

    def _crear_recursos(self):
        """Cada insumo sale de su lugar, y los puntos exactos cambian cada partida: troncos en el bosque que
        rodea la aldea, huesos en el bosque viejo del norte (pasando la muralla) y barro detrás de las casas
        o junto al pozo, donde hay agua."""
        d = dif()
        separacion = {"troncos": 9.0, "huesos": 6.0, "barro": 4.0}
        for tipo in INSUMOS:
            elegidos = []
            for (x, z, zona) in self._sitios_insumo(tipo):
                if len(elegidos) < d[tipo] and all((x - a) ** 2 + (z - b) ** 2 >= separacion[tipo] ** 2
                                                   for a, b, _ in elegidos):
                    elegidos.append((x, z, zona))
            for x, z, zona in elegidos:
                r = Recurso(tipo, x, z)
                r.zona = zona
                self.recursos.append(r)

    def _libre(self, x, z, r=1.0):
        return self.mundo.resolver(x, z, r) == (x, z)

    def _puntos_en(self, zona, n):
        """Hasta n puntos libres al azar dentro de una zona (nombre, x0, x1, z0, z1)."""
        nombre, x0, x1, z0, z1 = zona
        out = []
        for _ in range(80):
            if len(out) >= n:
                break
            x, z = self.rng.uniform(x0, x1), self.rng.uniform(z0, z1)
            if self._libre(x, z) and all((x - a) ** 2 + (z - b) ** 2 > 36 for a, b, _ in out):
                out.append((x, z, nombre))
        return out

    def _sitios_insumo(self, tipo):
        """Lugares posibles de un insumo, en el orden en que se eligen."""
        if tipo == "troncos":                   # un poco de cada lado del bosque, alternando
            zonas = list(ZONAS_TRONCOS)
            self.rng.shuffle(zonas)
            listas = [self._puntos_en(z, 4) for z in zonas]
            return [p for fila in zip(*listas) for p in fila] + [p for l in listas for p in l]
        if tipo == "huesos":
            return self._puntos_en(ZONA_HUESOS, 8)
        # barro: junto al pozo (agua) y detrás de las casas (menos la tienda)
        sitios = []
        for _ in range(12):
            a = self.rng.uniform(0, 2 * math.pi)
            x, z = 3.2 * math.cos(a), 3.2 * math.sin(a)
            if self._libre(x, z, 0.9):
                sitios.append((x, z, "junto al pozo"))
                break
        casas = [c for c in self.mundo.casas if "tienda" not in c["rol"]]
        self.rng.shuffle(casas)
        dentro = lambda x, z: -35.0 < x < 37.0 and -28.8 < z < 30.0     # sin cruzar la muralla ni las vallas
        for c in casas:
            cx, cz = c["x"], c["z"]
            bx, bz = cx - c["puerta"][0], cz - c["puerta"][1]
            n = math.hypot(bx, bz) or 1.0
            bx, bz = bx / n, bz / n
            ancho, fondo = 3.5, 3.5                 # media casa de ancho y de fondo (de su colisión)
            for col in self.mundo.colisiones:
                if col[0] == "r" and col[1] <= cx <= col[3] and col[2] <= cz <= col[4]:
                    ex, ez = (col[3] - col[1]) / 2, (col[4] - col[2]) / 2
                    fondo, ancho = (ex, ez) if abs(bx) > abs(bz) else (ez, ex)
                    break
            # detrás de la casa (corrido a los lados si hace falta); si no hay sitio (muralla, valla), a un costado
            # y hacia atrás. (dirección, distancia, corrimiento, cuánto se corre, nombre)
            for (dx, dz), dist, (lx, lz), corre, nombre in (
                    ((bx, bz), fondo, (-bz, bx), (0.0, 1.8, -1.8), "detrás de una casa"),
                    ((-bz, bx), ancho, (bx, bz), (0.0, 1.5), "al lado de una casa"),
                    ((bz, -bx), ancho, (bx, bz), (0.0, 1.5), "al lado de una casa")):
                hecho = False
                for extra in (1.4, 2.3):
                    for c_ in corre:
                        x = cx + dx * (dist + extra) + lx * c_
                        z = cz + dz * (dist + extra) + lz * c_
                        if dentro(x, z) and self._libre(x, z, 0.9):
                            sitios.append((x, z, nombre))
                            hecho = True
                            break
                    if hecho:
                        break
                if hecho:
                    break
        return sitios

    # ------------------------------------------------------------------ vallas (el destrozo)
    def _tramos_valla(self):
        """Tramos de valla: dos piezas seguidas de una misma valla. 'junto' = pasa cerca un camino de trabajo o
        está junto a la puerta de una casa: los aldeanos lo verán. Solo esos se pueden romper (el destrozo)."""
        vallas = self.mundo.vallas
        camino = [tuple(p) for ruta in self.mundo.rutas.values() for p in ruta]
        camino += [tuple(c["puerta"]) for c in self.mundo.casas
                   if c.get("puerta") and "tienda" not in c["rol"] and "detective" not in c["rol"]]
        tramos = []
        for i in range(len(vallas) - 1):
            a, b = vallas[i], vallas[i + 1]
            if a[4] != b[4]:
                continue
            dx, dz = b[0] - a[0], b[2] - a[2]
            paso = math.hypot(dx, dz)
            ux, uz = dx / paso, dz / paso
            sigue = i + 2 < len(vallas) and vallas[i + 2][4] == a[4]
            largo = 2 * paso if sigue else paso + 1.4
            cx, cz = a[0] + ux * largo / 2, a[2] + uz * largo / 2
            cerca = min(math.hypot(px - cx, pz - cz) for px, pz in camino) if camino else 99.0
            tramos.append(dict(piezas=(i, i + 1), x=cx, z=cz, yaw=a[3], largo=largo, ux=ux, uz=uz, junto=cerca < 7.5))
        return tramos

    def rotas(self):
        """Piezas de valla rotas por destrozos que siguen ahí (si la tormenta borra uno, la valla vuelve)."""
        return {i for q in self.pistas for i in q.valla}

    def tramos_libres(self, solo_junto=False):
        rotas = self.rotas()
        return [t for t in self.tramos if not rotas & set(t["piezas"]) and (t["junto"] or not solo_junto)]

    def tramo_cercano(self, radio=ALCANCE + 0.6, solo_junto=True):
        """El tramo de valla sano (de los que se pueden romper) al alcance del jugador, o None."""
        j = self.jugador
        libres = [(t, _dist_tramo(t, j.x, j.z)) for t in self.tramos_libres(solo_junto)]
        libres = [(t, d) for t, d in libres if d < radio]
        return min(libres, key=lambda e: e[1])[0] if libres else None

    def tramo_sugerido(self):
        """El tramo que se puede romper más cercano al jugador (el que marca la guía), o None."""
        j = self.jugador
        libres = self.tramos_libres(solo_junto=True)
        return min(libres, key=lambda t: (t["x"] - j.x) ** 2 + (t["z"] - j.z) ** 2) if libres else None

    def _romper(self, t):
        """El destrozo: tapa las dos piezas del tramo y el modelo se estira a lo largo de la valla."""
        q = Pista("destrozo", t["x"], t["z"])
        q.valla, q.yaw, q.ancho = t["piezas"], t["yaw"], (t["largo"] - 0.1) / 2.2
        self.pistas.append(q)
        return q

    # ------------------------------------------------------------------ lo que se muestra en el panel lateral
    def _cuenta_tipos(self):
        cuenta = {t: 0 for t in TIPOS}
        for q in self.activas():
            cuenta[q.tipo] += 1
        return cuenta

    def tanda(self):
        """Qué tanda de trampas toca: la 1.ª hasta tener las 3 distintas puestas; después una 2.ª (otras 3), para que
        más aldeanos las vean y quede respaldo si el detective desmiente alguna."""
        return min(TANDAS, min(self._cuenta_tipos().values()) + 1)

    def plan_noche(self):
        """(trampas que faltan en esta tanda, [(insumo, tengo, necesito)]). Un destrozo de la 2.ª tanda solo se
        pide si queda alguna valla por romper junto a los caminos."""
        cuenta, tanda = self._cuenta_tipos(), self.tanda()
        faltan = [t for t in TIPOS if cuenta[t] < tanda and
                  not (t == "destrozo" and cuenta[t] >= 1 and not self.tramos_libres(solo_junto=True))]
        nec = {}
        for t in faltan:
            for k, v in RECETAS[t].items():
                nec[k] = nec.get(k, 0) + v
        return faltan, [(k, min(self.inv[k], nec[k]), nec[k]) for k in INSUMOS if nec.get(k)]

    def huecos_noche(self):
        """Para el panel: {trampa que falta: [(insumo, lo llevas)]}, un hueco por insumo de la receta. Lo que llevas
        se reparte para completar la mayor cantidad de trampas (un mismo tronco no cuenta para dos)."""
        mejor = None
        for orden in itertools.permutations(self.plan_noche()[0]):
            resto, huecos, completas, llenos = dict(self.inv), {}, 0, 0
            for t in orden:
                fila = []
                for k, v in RECETAS[t].items():
                    for _ in range(v):
                        fila.append((k, resto[k] > 0))
                        resto[k] = max(0, resto[k] - 1)
                huecos[t] = fila
                completas += all(ok for _, ok in fila)
                llenos += sum(ok for _, ok in fila)
            if mejor is None or (completas, llenos) > mejor[0]:
                mejor = ((completas, llenos), huecos)
        return mejor[1] if mejor else {}

    def sin_chisme(self):
        """Aldeanos a los que todavía sirve contarles el chisme (no creen y no saben de alguna pista)."""
        vivas = self.activas()
        return [a for a in self.visibles() if a.personalidad != "bromista" and not a.convencido and a.ronda is None
                and any(q.id not in a.vistas_ids for q in vivas) and self.reloj - self.chismes.get(id(a), -99.0) >= 10.0]

    def clientes_listos(self):
        return [a for a in self.visibles() if a.convencido and a.compras < 3 and a.enfriamiento <= 0 and a.compra_ronda != self.ronda
                and self.fase_dia() not in ("noche", "manana")
                and PERSONALIDADES[a.personalidad]["compra"]]

    def precio_estimado(self):
        """Lo que se cobra hoy por un amuleto a quien vio dos pistas (para calcular cuántos faltan)."""
        return round((12 + 6 * 2 + (10 if self.colectiva() else 0)) * dif()["precio"])

    def activas(self):
        return [p for p in self.pistas if not p.falsa]

    def tipos_vistos(self):
        vistos = set()
        ids = set()
        for a in self.aldeanos:
            ids |= a.vistas_ids
        for p in self.activas():
            if p.id in ids:
                vistos.add(p.tipo)
        return vistos

    def vistas_de(self, a):
        return {p.tipo for p in self.pistas if p.id in a.vistas_ids and not p.falsa}

    def n_convencidos(self):
        return sum(1 for a in self.aldeanos if a.convencido)

    def colectiva(self):
        return self.n_convencidos() >= 3 or len(self.tipos_vistos()) >= 3

    def _umbral(self, a):
        u = PERSONALIDADES[a.personalidad]["umbral"]
        return u if u >= 99 or not self.colectiva() else max(1, u - 1)

    def _revisar(self, a):
        if a.personalidad == "bromista":
            return
        antes = a.convencido
        if a.duda_t > 0:
            a.convencido = False
            return
        propias = {p.id for p in self.pistas if p.id in a.vistas_ids and p.id not in a.oidas and not p.falsa}
        # el chisme ayuda, pero nadie cree solo por lo que le contaron: tiene que haber visto al menos una pista
        a.convencido = len(self.vistas_de(a)) >= self._umbral(a) and (bool(propias) or self.colectiva())
        if a.convencido and not antes:
            self.eventos.append(("cree", a.x, a.z))
            a.decir("bestia_existe", 3.5)
            audio.efecto("convencido", pos=(a.x, a.z))
            self.aviso(f"{a.nombre} ya cree en la Bestia ({self.n_convencidos()}/{len(self.aldeanos)})",
                       3.5, (1.0, 0.8, 0.4))
        elif antes and not a.convencido:
            a.decir("era_falso", 3.0)

    # ------------------------------------------------------------------ acciones del jugador
    def cercano(self, lista, x, z, radio):
        mejor, md = None, radio * radio
        for o in lista:
            d = (o.x - x) ** 2 + (o.z - z) ** 2
            if d < md:
                mejor, md = o, d
        return mejor

    def recurso_cercano(self):
        return self.cercano([r for r in self.recursos if r.activo], self.jugador.x, self.jugador.z, ALCANCE)

    def visibles(self):
        return [a for a in self.aldeanos if not a.dormido]

    def cliente_cercano(self):
        """El aldeano con el que se puede hablar ahora (los de la ronda de noche no se paran a charlar)."""
        return self.cercano([a for a in self.visibles() if a.ronda is None], self.jugador.x, self.jugador.z,
                            ALCANCE + 0.4)

    def pista_cercana(self):
        return self.cercano(self.activas(), self.jugador.x, self.jugador.z, ALCANCE)

    def precio(self, a):
        return round((12 + 6 * len(self.vistas_de(a)) + (10 if self.colectiva() else 0)) * dif()["precio"])

    def interactuar(self):
        """Tecla E. Comerciante: recoger, reforzar pista o vender. Detective: interrogar."""
        if self.fase != "jugando" or self.venta:
            return
        if self.rol == "detective":
            p = self.pista_cercana()
            if p is not None:
                self.iniciar_quiz(p)
                return
            a = self.cliente_cercano()
            if a:
                self.interrogar(a)
            return
        p = self.cercano([q for q in self.activas() if q.progreso > 0], self.jugador.x, self.jugador.z, ALCANCE + 1)
        if p is not None:
            if self.inv["troncos"] >= 1:
                self.inv["troncos"] -= 1
                p.progreso = 0.0
                self.ia_analisis = 0.0
                self.ia_espera = max(self.ia_espera, 6.0)
                audio.efecto("reforzar")
                self.aviso("¡Reforzaste la pista! El detective tiene que empezar de nuevo.", 3.5, (0.7, 1, 0.7))
            else:
                self.aviso("Necesitas 1 tronco para reforzar la pista", 2.5, (1, 0.6, 0.6))
            return
        r = self.recurso_cercano()
        if r:
            r.activo, r.respawn = False, 20.0
            self.inv[r.tipo] += 1
            audio.efecto("recoger")
            self.aviso(f"+1 {r.tipo[:-1] if r.tipo.endswith('s') else r.tipo}", 1.6, (0.8, 1, 0.8))
            return
        a = self.cliente_cercano()
        if a:
            self.vender(a)

    def interrogar(self, a):
        """Detective: los aldeanos cuentan qué han visto y la pista queda marcada en el mapa."""
        a.interrogado = True
        a.espera = max(a.espera, 2.5)
        audio.efecto("interrogar")
        vistas = [p for p in self.activas() if p.id in a.vistas_ids]
        if not vistas:
            a.decir("nada_raro", 3.0)
            self.aviso(f"{a.nombre}: no ha visto nada. Prueba con otro aldeano.", 3.0, (1, 0.9, 0.7))
            return
        nuevas = [p for p in vistas if not p.revelada]
        for p in vistas:
            p.revelada = True
        a.decir("vi_algo", 3.0)
        if nuevas:
            self.aviso(f"{a.nombre} vio: {', '.join(p.tipo for p in nuevas)}. ¡Pista marcada en el mapa!", 4.0, (0.6, 1, 0.8))
        else:
            self.aviso(f"{a.nombre} confirma lo que ya sabes.", 2.5, (1, 0.9, 0.7))

    def chismear(self, a):
        """Comerciante: le cuenta a un aldeano el rumor de una pista que dejó. Cuenta como si la hubiera visto."""
        nuevas = [p for p in self.activas() if p.id not in a.vistas_ids]
        if not self.activas():
            self.aviso("No hay nada que contar todavía: deja pistas por la noche, cuando duermen.", 3.5, (1, 0.7, 0.6))
            return
        if not nuevas:
            a.decir("ya_lo_se" if "ya_lo_se" in guion.ALDEANOS else "dame_un_momento", 2.0)
            self.aviso(f"{a.nombre} ya conoce todas tus pistas. Habla con otros.", 3.0, (1, 0.8, 0.6))
            return
        if self.reloj - self.chismes.get(id(a), -99.0) < 10.0:
            a.decir("dame_un_momento", 2.0)
            return
        self.chismes[id(a)] = self.reloj
        p = self.rng.choice(nuevas)
        a.vistas_ids.add(p.id)
        a.oidas.add(p.id)
        a.espera = max(a.espera, 2.0)
        a.decir(guion.REACCION.get(a.personalidad, "no_lo_habia_visto"), 3.0)
        audio.efecto("rumor", pos=(a.x, a.z))
        self.aviso(f"Le contaste a {a.nombre} lo de la {p.tipo}: ¡que lo repita!", 3.5, (1.0, 0.85, 0.5))
        self._revisar(a)

    def vender(self, a):
        info = PERSONALIDADES[a.personalidad]
        if not a.convencido:
            self.chismear(a)
        elif not info["compra"] or a.compras >= 3:
            a.decir("ya_protegido", 2.5)
        elif a.compra_ronda == self.ronda:
            a.decir("ya_protegido", 2.5)
            self.aviso(f"{a.nombre} ya compró hoy. Vuelve a ofrecerle mañana.", 3.0, (1, 0.8, 0.6))
        elif self.fase_dia() in ("noche", "manana"):
            a.decir("dame_un_momento", 2.0)
            self.aviso("De mañana nadie compra: vende cuando vuelvan del trabajo (tarde) o en la plaza.", 3.5, (1, 0.8, 0.6))
        elif a.enfriamiento > 0:
            a.decir("dame_un_momento", 2.0)
        else:
            a.compra_ronda = self.ronda
            a.compras += 1
            self.vendidas += 1
            a.enfriamiento = 16.0
            a.decir("dame_amuleto", 2.5)
            self._protagonista("comerciante_vende")
            self.venta = venta.empezar(self, a)
            self.venta["precio"] = self.precio(a)

    def _venta(self, dt):
        """Mientras se entrega el amuleto el día no avanza: solo caminan los demás aldeanos."""
        v = self.venta
        v["t"] += dt
        venta.animar(self, v, dt)
        for a in self.aldeanos:
            if not a.dormido and a is not v["a"]:
                a.pensar(dt, self.mundo)
        self.ia.mover(0, 0, dt, self.mundo)
        if not v["cobrado"] and v["t"] >= venta.COBRO:
            v["cobrado"] = True
            self.dinero += v["precio"]
            j, a = self.jugador, v["a"]      # «¡VENDIDO! +$N» entre los dos cuando ya pagó (no al empezar la venta)
            self.eventos.append(("venta", (a.x + j.x) / 2, (a.z + j.z) / 2))
            audio.efecto("venta")
            self.aviso(f"Vendiste un amuleto a {v['a'].nombre}: +${v['precio']}", 3.0, (1.0, 0.85, 0.3))
        if v["t"] >= venta.DURACION:
            venta.terminar(self, v)
            self.venta = None
            if self.dinero >= DEUDA:
                self.terminar("gano", "deuda_pagada")

    def fabricar(self, tipo):
        if self.fase != "jugando" or self.rol != "comerciante" or self.venta:
            return
        if self.fase_dia() != "noche":
            self.aviso("Hay testigos: deja las pistas de noche, cuando los aldeanos duermen.", 3.0, (1, 0.7, 0.6))
            return
        if len(self.activas()) >= 8:
            self.aviso("Ya hay demasiadas pistas en la aldea", 2.5, (1, 0.6, 0.6))
            return
        receta = RECETAS[tipo]
        if any(self.inv[k] < v for k, v in receta.items()):
            falta = ", ".join(f"{v} {k}" for k, v in receta.items())
            self.aviso(f"Necesitas {falta} para fabricar: {tipo}", 2.8, (1, 0.6, 0.6))
            return
        tramo = None
        if tipo == "destrozo":
            tramo = self.tramo_cercano()
            if tramo is None:
                if self.tramo_cercano(solo_junto=False):
                    self.aviso("Por esta valla no pasa nadie: rompe una de las marcadas en rojo, junto a los caminos.",
                               3.5, (1, 0.6, 0.6))
                elif not self.tramos_libres(solo_junto=True):
                    self.aviso("Ya rompiste todas las vallas junto a los caminos: deja otro tipo de pista.", 3.5,
                               (1, 0.6, 0.6))
                else:
                    self.aviso("El destrozo se hace en una valla: acércate a una de las marcadas en rojo.", 3.5,
                               (1, 0.6, 0.6))
                return
        tanda_antes = self.tanda()
        for k, v in receta.items():
            self.inv[k] -= v
        if tramo:
            self._romper(tramo)
        else:
            j = self.jugador
            fx, fz = math.sin(math.radians(j.yaw)), math.cos(math.radians(j.yaw))
            self.pistas.append(Pista(tipo, j.x + fx * 1.4, j.z + fz * 1.4))
        self.fabricadas += 1
        audio.efecto("fabricar_aullido" if tipo == "ofrenda" else f"fabricar_{tipo}")
        self._protagonista("comerciante_coloca")
        self.aviso(f"Colocaste una pista falsa: {tipo}", 2.5, (0.9, 0.8, 1.0))
        if self.tanda() > tanda_antes:
            self.aviso("¡Las 3 trampas puestas! Ahora una 2.ª tanda: más aldeanos las verán y te cubre si el detective "
                       "desmiente una.", 5.0, (1.0, 0.85, 0.5))

    def comprar_botas(self):
        if self.rol == "comerciante" and not self.botas and self.dinero >= 40 and self.fase == "jugando":
            self.dinero -= 40
            self.botas = True
            self.jugador.velocidad *= 1.3
            audio.efecto("botas")
            self.aviso("Compraste botas veloces (-$40)", 3.0, (0.8, 0.9, 1))
        elif self.rol == "comerciante" and not self.botas:
            self.aviso("Botas veloces cuestan $40", 2.0, (1, 0.7, 0.7))

    def terminar(self, fase, razon):
        """razon: clave de guion.RAZONES (o un texto suelto)."""
        if self.fase == "jugando":
            self.fase, self.tiempo_final = fase, 0.0
            self.razon_clave, self.razon = razon, guion.RAZONES.get(razon, razon)
            self.mascara = 0.0
            for a in self.aldeanos:
                if ronda.en_ronda(a):
                    ronda.volver(a, self.mundo, caminando=False)

    def perder_credibilidad(self, n):
        """Comerciante: un chismoso lo reconoció de noche o el detective le desmintió una pista. A 0, pierde."""
        if self.fase != "jugando":
            return
        self.credibilidad = max(0, self.credibilidad - n)
        if self.credibilidad <= 0:
            self.terminar("perdio", "credibilidad_comerciante")

    # ------------------------------------------------------------------ la ronda de noche y la máscara
    def alternar_mascara(self):
        """Tecla F (comerciante, de noche): ponerse o quitarse la máscara. Dura poco y luego hay que esperar."""
        if self.rol != "comerciante" or self.fase != "jugando" or self.venta or self.intro:
            return
        if self.mascara > 0:
            self.mascara, self.mascara_espera = 0.0, ronda.MASCARA_ESPERA
            audio.efecto("mascara", vol=0.6)
        elif self.fase_dia() != "noche":
            self.aviso("La máscara es para la noche, cuando rondan los chismosos.", 2.5, (1, 0.8, 0.6))
        elif self.mascara_espera > 0:
            self.aviso(f"La máscara aún no está lista: {int(self.mascara_espera) + 1} s", 2.0, (1, 0.8, 0.6))
        else:
            self.mascara = ronda.MASCARA_DUR
            audio.efecto("mascara")

    def _salir_ronda(self):
        """Quiénes hacen la ronda esta noche (primero los chismosos) y dónde. El último vigila la plaza y el barro
        (el pozo y los charcos detrás de las casas); los demás, un camino de entrada distinto cada uno (el más
        cercano a su casa), yendo y viniendo entre el anillo dorado, un punto camino adentro y una valla que se
        puede romper. Así el comerciante elige: la entrada sin vigilar, esconderse o la máscara."""
        orden = sorted(self.aldeanos, key=lambda a: (a.personalidad != "chismoso", a.personalidad == "bromista",
                                                     self.rng.random()))
        entradas = [tuple(e) for e in self.mundo.entradas]
        self.rng.shuffle(entradas)
        n_ronda = min(dif()["rondas"], len(entradas) + 1)
        for k, a in enumerate(orden[:n_ronda]):
            if k == n_ronda - 1:
                plaza = [p for p in PLAZA_SPOTS if p[0] ** 2 + p[1] ** 2 < 12 ** 2]
                barro = sorted((r for r in self.recursos if r.tipo == "barro" and r.x ** 2 + r.z ** 2 < 18 ** 2),
                               key=lambda r: r.x ** 2 + r.z ** 2)[:2]
                puntos = [self.rng.choice(plaza)] + [(r.x, r.z) for r in barro] + [self.rng.choice(plaza)]
            else:
                ex, ez = min(entradas, key=lambda e: (e[0] - a.casa[0]) ** 2 + (e[1] - a.casa[1]) ** 2)
                entradas.remove((ex, ez))
                n = math.hypot(ex, ez) or 1.0
                adentro = (ex - ex / n * 9.0, ez - ez / n * 9.0)
                puntos = [(ex, ez), adentro]
            puntos = [(x + self.rng.uniform(-1.2, 1.2), z + self.rng.uniform(-1.2, 1.2)) for x, z in puntos]
            if k != n_ronda - 1:                     # y una valla rompible: a 1,6 m de ella, del lado de la plaza
                vallas = [t for t in self.tramos if t["junto"] and (t["x"] - ex) ** 2 + (t["z"] - ez) ** 2 < 20 ** 2]
                if vallas:
                    t = self.rng.choice(vallas)
                    nx, nz = -t["uz"], t["ux"]
                    if nx * t["x"] + nz * t["z"] > 0:
                        nx, nz = -nx, -nz
                    puntos.append((t["x"] + nx * 1.6, t["z"] + nz * 1.6))
            # ningún punto dentro de una valla, una casa o un árbol: si no, se queda empujando hasta rendirse
            puntos = [self.mundo.resolver(x, z, 0.7) for x, z in puntos]
            # la primera noche salen más tarde: antes hay que aprender a caminar
            ronda.salir(a, puntos, (6.0 if self.ronda == 1 else 1.5) + 2.0 * k + self.rng.uniform(0.0, 1.0))

    def _ronda(self, dt):
        """Máscara, chismosos que salen de su casa y lo que ven (comerciante)."""
        if self.mascara > 0:
            self.mascara -= dt
            if self.mascara <= 0:
                self.mascara, self.mascara_espera = 0.0, ronda.MASCARA_ESPERA
                self.aviso("Se acabó la máscara: ahora te pueden reconocer.", 2.5, (1, 0.8, 0.6))
        elif self.mascara_espera > 0:
            self.mascara_espera = max(0.0, self.mascara_espera - dt)
        if self.fase_dia() != "noche":
            return
        for a in self.aldeanos:
            if ronda.en_ronda(a) and a.dormido:
                a.ronda["demora"] -= dt
                if a.ronda["demora"] <= 0:
                    ronda.asomarse(a, self.mundo)
                    if not self.tutorial.get("ronda"):
                        self.tutorial["ronda"] = True
                        self.aviso("¡Cuidado! De noche rondan chismosos con antorcha. Si te reconocen, pierdes "
                                   "credibilidad: escóndete o ponte la máscara (F).", 7.0, (1, 0.75, 0.5))
        for a in ronda.vigilar(self, dt, self.mascara > 0):
            self.reconocido += 1
            self.eventos.append(("visto", self.jugador.x, self.jugador.z))     # «¡TE RECONOCIÓ!» sobre ti
            a.decir("tengo_que_contarlo", 3.0)
            audio.efecto("visto")
            self.aviso(f"¡{a.nombre} te reconoció! Mañana lo contará: -{CRED_VISTO} de credibilidad", 4.0,
                       (1, 0.5, 0.45))
            self.perder_credibilidad(CRED_VISTO)

    # ------------------------------------------------------------------ simulación
    def actualizar(self, dt, manteniendo_e):
        for av in self.avisos:
            av[1] -= dt
        if self.intro:
            return
        self.avisos = [a for a in self.avisos if a[1] > 0]
        if self.fase != "jugando":
            self.tiempo_final += dt
            for a in self.aldeanos:
                a.pensar(dt, self.mundo)
            return
        if self.sueno:
            self._sueno(dt)
            return
        if self.rol == "detective" and self.dormido_ronda != self.ronda and self.fase_dia() == "noche" and not self.quiz:
            self.iniciar_sueno()
            return
        if self.quiz:
            self._quiz(dt)
            return
        if self.venta:
            self._venta(dt)
            return
        self.t += dt
        self.reloj += dt
        self.jugado += dt
        if self._ult is not None:
            self.recorrido += math.hypot(self.jugador.x - self._ult[0], self.jugador.z - self._ult[1])
        self._ult = (self.jugador.x, self.jugador.z)
        if self.t >= RONDA_SEG:
            if self.ronda >= RONDAS:
                self.t = RONDA_SEG
                self.terminar("perdio", "tiempo")
                return
            self.ronda += 1
            self.t = 0.0
            self.ia_espera = max(8.0, self.ia_espera)
            self.transicion = 2.4
            audio.efecto("transicion_dia")
            self.aviso(f"Cae la noche {self.ronda}: los aldeanos duermen. Es el momento de dejar pistas sin testigos.", 6.0, (0.8, 0.85, 1.0))
        self.transicion = max(0.0, self.transicion - dt)
        for r in self.recursos:
            if not r.activo:
                r.respawn -= dt
                if r.respawn <= 0:
                    r.activo = True
        for p in self.pistas:
            p.edad += dt
        self._aldeanos(dt)
        if self.rol == "comerciante":
            self._ronda(dt)
        self._evento(dt)
        colectiva = self.colectiva()
        if colectiva and not self.colectiva_prev:
            audio.efecto("campanas")
        self.colectiva_prev = colectiva
        if self.rol == "comerciante":
            self._detective_ia(dt)
        else:
            self._comerciante_ia(dt)
            self._desmentir(dt, manteniendo_e)

    def noche_guion(self):
        """Qué textos y voces de guion.NOCHES y guion.PENSAMIENTOS tocan en esta ronda (hay para 3 noches): la
        primera ronda usa los primeros y la última siempre los de «la última noche»."""
        return 3 if self.ronda >= RONDAS else min(3, self.ronda)

    def fase_dia(self):
        f = self.t / RONDA_SEG
        for (a, b, nombre) in FASES:
            if a <= f < b:
                return nombre
        return "plaza"

    def intensidad_tormenta(self):
        if self.tormenta_t <= 0:
            return 0.0
        return max(0.0, min(1.0, self.tormenta_t / 3.0, (DURACION_TORMENTA - self.tormenta_t) / 3.0 + 0.05))

    def hora_ambiente(self):
        """0 = día, 0.5 = atardecer, 1 = noche. Cada ronda empieza de noche (los aldeanos duermen) y amanece
        alrededor del fin de la noche: desde un poco antes hasta un poco después."""
        f = self.t / RONDA_SEG
        amanece = FASES[0][1] - 0.06
        if f < amanece:
            h = 1.0
        elif f < amanece + 0.1:
            h = 1.0 - (f - amanece) / 0.1
        elif f < 0.56:
            h = 0.0
        elif f < 0.76:
            h = (f - 0.56) / 0.2 * 0.5
        else:
            h = 0.5 + (f - 0.76) / 0.24 * 0.5
        return max(h, 0.55 * self.intensidad_tormenta())

    def _evento(self, dt):
        """El suceso inesperado de la partida: ocurre una vez, en la ronda y el momento sorteados."""
        if self.tormenta_t > 0:
            self.tormenta_t = max(0.0, self.tormenta_t - dt)
        e = self.evento
        if e["hecho"] or self.ronda != e["ronda"] or self.t / RONDA_SEG < e["f"]:
            return
        if e["tipo"] == "tormenta":
            e["hecho"] = True
            self.tormenta_t = DURACION_TORMENTA
            audio.efecto("rugido", vol=0.35)
            vivas = self.activas()
            if vivas:
                q = min(vivas, key=lambda q: (sum(q.id in a.vistas_ids for a in self.aldeanos), -q.edad))
                self.pistas.remove(q)
                self.aviso(f"¡Tormenta! La lluvia borró una pista de {q.tipo}.", 6.0, (0.7, 0.85, 1.0))
            else:
                self.aviso("¡Tormenta! La lluvia cae sobre la aldea.", 5.0, (0.7, 0.85, 1.0))
        else:
            creyentes = [a for a in self.visibles() if a.convencido and a.personalidad != "bromista"]
            if creyentes:
                a = min(creyentes, key=lambda a: PERSONALIDADES[a.personalidad]["umbral"] * -1)
                e["hecho"] = True
                a.duda_t = 40.0
                a.convencido = False
                a.decir("era_falso", 3.5)
                self.aviso(f"{a.nombre} empieza a dudar: ¿y si todo es un invento? Ya no cree en la Bestia.", 6.0, (1.0, 0.85, 0.6))
            elif self.t / RONDA_SEG > 0.9:
                e["hecho"] = True

    def _aldeanos(self, dt):
        fase = self.fase_dia()
        if fase != self.fase_prev:
            self.fase_prev = fase
            if fase == "noche":
                for a in self.aldeanos:
                    a.dormir(self.mundo)
                if self.rol == "comerciante":
                    self._salir_ronda()
                for q in self.pistas:               # los destrozos desmentidos: la valla ya está arreglada
                    if q.falsa and q.valla:
                        q.valla, q.reparada = (), True
            elif fase == "manana":
                self.mascara = 0.0
                for a in self.aldeanos:
                    if ronda.en_ronda(a):
                        ronda.volver(a, self.mundo)
                    else:
                        a.despertar(self.mundo)
                self.aviso("Amanece: los aldeanos salen a trabajar por los caminos... y ven lo que dejaste.", 5.0, (1.0, 0.95, 0.6))
            elif fase == "regreso":
                for a in self.aldeanos:
                    a.sale_en = self.rng.uniform(0.0, 7.0)
                self.aviso("Cae la tarde: los aldeanos vuelven del trabajo por los caminos.", 5.0, (1.0, 0.85, 0.5))
            elif fase == "plaza":
                audio.narrar(f"noche_{self.noche_guion()}")
                self.aviso(guion.NOCHES[self.noche_guion()], 6.0, (0.85, 0.85, 1.0))
                self.aviso("Los aldeanos se reúnen en la plaza. ¡Es hora de vender (o de interrogar)!", 5.0, (0.8, 0.9, 1.0))
        for a in self.aldeanos:
            if a.dormido:
                continue
            if fase in ("regreso", "plaza") and a.modo in ("trabajo", "ida"):
                a.sale_en -= dt
                if a.sale_en <= 0:
                    a.modo, a.ruta_i, a.atasco = "vuelta", 0, 0.0
                    a.destino = None
            a.pensar(dt, self.mundo)
            if a.ronda is not None:              # de ronda buscan gente, no pistas (y no charlan entre ellos)
                continue
            for p in self.activas():
                if p.id in a.vistas_ids:
                    continue
                if (p.x - a.x) ** 2 + (p.z - a.z) ** 2 < VISION_TIPO.get(p.tipo, VISION) ** 2:
                    a.vistas_ids.add(p.id)
                    a.espera = max(a.espera, 1.8)
                    a.destino = None
                    a.decir(guion.REACCION.get(a.personalidad, "no_lo_habia_visto"), 3.0)
                    self._revisar(a)
        # conversaciones: el rumor salta de aldeano en aldeano
        for i, a in enumerate(self.aldeanos):
            for b in self.aldeanos[i + 1:]:
                if a.dormido or b.dormido or a.ronda is not None or b.ronda is not None:
                    continue
                if (a.x - b.x) ** 2 + (a.z - b.z) ** 2 > 3.2 * 3.2:
                    continue
                k = (id(a), id(b))
                if self.reloj - self.pares.get(k, -99.0) < 6.0:
                    continue
                self.pares[k] = self.reloj
                for (h, o) in ((a, b), (b, a)):
                    ids = {x for x in h.vistas_ids if any(p.id == x and not p.falsa for p in self.pistas)}
                    if not ids and not h.convencido:
                        continue
                    if self.rng.random() <= PERSONALIDADES[h.personalidad]["contagia"]:
                        nuevos = ids - o.vistas_ids
                        if nuevos:
                            o.vistas_ids |= ids
                            h.decir("sabes_lo_que_vi", 2.0)
                            o.decir("de_verdad", 2.0, retraso=1.3)
                            audio.efecto("rumor", pos=(h.x, h.z))
                            self._revisar(o)
                if self.colectiva() and (a.convencido != b.convencido):
                    for (h, o) in ((a, b), (b, a)):
                        if h.convencido and not o.convencido and o.personalidad != "bromista":
                            o.vistas_ids |= h.vistas_ids
                            self._revisar(o)
        for a in self.aldeanos:
            self._revisar(a)

    # ------------------------------------------------------------------ rival controlado por la IA
    def _puerta_detective(self):
        casa = next((c for c in self.mundo.casas if "detective" in c.get("rol", "")), None)
        return tuple(casa["puerta"]) if casa else (-16.85, -11.0)

    def _detective_duerme(self, dt):
        """De noche el detective rival duerme, igual que cuando el detective eres tú: deja lo que estaba
        analizando, camina a su casa y entra. Su descanso entre pista y pista no corre mientras duerme."""
        d = self.ia
        if self.ia_objetivo is not None:
            self.ia_objetivo.progreso = 0.0
            self.ia_objetivo, self.ia_analisis = None, 0.0
        if self.ia_dormido:
            return
        puerta = self._puerta_detective()
        if math.hypot(puerta[0] - d.x, puerta[1] - d.z) < 1.5:
            self.ia_dormido = True
            return
        if self._ia_camino.get("hacia") != "casa":
            self._ia_camino = {"hacia": "casa"}
        ronda.andar(d, self._ia_camino, puerta, dt, self.mundo, 0.85)

    def _detective_ia(self, dt):
        """El detective (IA) va a las pistas de las que ya habla la gente y las desmiente. De noche duerme."""
        d = self.ia
        d.pensar_ia = True
        if self.fase_dia() == "noche":
            self._detective_duerme(dt)
            return
        if self.ia_dormido:                  # amanece: sale de su casa
            self.ia_dormido = False
            d.x, d.z = self.mundo.resolver(*self._puerta_detective(), 0.5)
            d.vx = d.vz = 0.0
        self.ia_espera -= dt
        if self.ia_objetivo and (self.ia_objetivo.falsa or self.ia_objetivo not in self.pistas):
            self.ia_objetivo, self.ia_analisis = None, 0.0
        if self.ia_objetivo is None:
            if self.ia_espera > 0:
                d.mover(0, 0, dt, self.mundo)
                return
            vistas = set()
            for a in self.aldeanos:
                vistas |= a.vistas_ids
            candidatas = [p for p in self.activas() if p.id in vistas]
            if not candidatas:
                d.mover(0, 0, dt, self.mundo)
                return
            self.ia_objetivo = min(candidatas, key=lambda p: (p.x - d.x) ** 2 + (p.z - d.z) ** 2)
            self.ia_analisis = 0.0
        p = self.ia_objetivo
        dist = math.hypot(p.x - d.x, p.z - d.z)
        if dist > 1.7:                       # rodeando casas, vallas y arbustos (antes iba derecho y se trababa)
            if self._ia_camino.get("hacia") is not p:
                self._ia_camino = {"hacia": p}
            ronda.andar(d, self._ia_camino, (p.x, p.z), dt, self.mundo, 0.85)
        else:
            d.mover(0, 0, dt, self.mundo)
            if self.ia_alerta is not p:
                self.ia_alerta = p
                self._protagonista("comerciante_alerta", espera=0.0)
            self.ia_analisis += dt
            p.progreso = min(1.0, self.ia_analisis / dif()["ia_analisis"])
            if self.ia_analisis >= dif()["ia_analisis"]:
                self._desmentida(p, "el detective")
                self.ia_objetivo = None
                # descansa entre pista y pista (pensado para rondas de 100 s: con rondas más largas, en proporción)
                self.ia_espera = max(22.0, 56.0 - 6.0 * self.ronda) * dif()["ia_espera"] * RONDA_SEG / 100.0

    def _comerciante_ia(self, dt):
        """El comerciante (IA) va dejando pistas falsas por la aldea."""
        m = self.ia
        self.ia_pistas_t -= dt
        if self.ia_pistas_t <= 0 and len(self.activas()) < 6 and self.fase_dia() == "noche":
            self.ia_pistas_t = self.rng.uniform(*dif()["ia_pistas"])
            tipo = self.rng.choice(TIPOS)
            if tipo == "destrozo":
                libres = [t for t in self.tramos_libres(solo_junto=True)
                          if (t["x"] - self.jugador.x) ** 2 + (t["z"] - self.jugador.z) ** 2 > 36]
                if libres:
                    t = self.rng.choice(libres)
                    self._romper(t)
                    nx, nz = -t["uz"], t["ux"]                 # se queda al lado de la valla que rompió
                    if nx * t["x"] + nz * t["z"] > 0:
                        nx, nz = -nx, -nz
                    m.destino = (t["x"] + nx * 1.3, t["z"] + nz * 1.3)
                tipo = None
            for _ in range(30 if tipo else 0):
                ex, ez = self.rng.choice(self.mundo.entradas)
                x, z = ex + self.rng.uniform(-9, 9), ez + self.rng.uniform(-3.5, 3.5)
                if self.mundo.resolver(x, z, 0.6) == (x, z) and                         (x - self.jugador.x) ** 2 + (z - self.jugador.z) ** 2 > 36:
                    self.pistas.append(Pista(tipo, x, z))
                    m.destino = (x, z)
                    break
        if m.destino is not None:
            m.ir_hacia(m.destino, dt, self.mundo, 0.7)
        else:
            m.mover(0, 0, dt, self.mundo)
            if self.rng.random() < dt * 0.15:
                px, pz = self.rng.choice(PLAZA_SPOTS)
                m.destino = (px, pz)
        # sus clientes: si los aldeanos creen, vende solo
        for a in self.aldeanos:
            if a.convencido and a.compras < 2 and a.enfriamiento <= 0 and \
                    PERSONALIDADES[a.personalidad]["compra"] and self.rng.random() < dt * 0.05:
                a.compras += 1
                a.enfriamiento = 20.0
                a.decir("dame_amuleto", 2.5)

    def _desmentir(self, dt, manteniendo_e):
        """Detective (jugador): al acercarse a una pista la descubre; para desmentirla hay que pulsar E y responder el análisis."""
        for q in self.activas():
            if not q.revelada and (q.x - self.jugador.x) ** 2 + (q.z - self.jugador.z) ** 2 < 20:
                q.revelada = True
                self.aviso(f"¡Encontraste una pista sospechosa: {q.tipo}! Pulsa E junto a ella para analizarla", 5.0, (0.6, 1, 0.8))
                if self.desmentidas == 0 and not self.tutorial.get("revelada"):
                    self.tutorial["revelada"] = True
                    self.aviso("El análisis es una pregunta: si te equivocas pierdes credibilidad (3 errores y se acabó).", 6.0, (0.8, 0.95, 1))

    # ------------------------------------------------------------------ la noche: el detective duerme
    def iniciar_sueno(self):
        """De noche el detective no actúa: camina a su casa, se acuesta y piensa mientras el comerciante deja pistas."""
        self.dormido_ronda = self.ronda
        px, pz = self._puerta_detective()
        n = math.hypot(px, pz) or 1.0
        # los pensamientos se dicen uno tras otro, y el cuarto dura lo que duran sus voces
        pens, u = [], 0.6
        for i, texto in enumerate(guion.PENSAMIENTOS[self.noche_guion()], 1):
            d = audio.duracion(f"voces/narrador/pensamiento_{self.noche_guion()}_{i}") or max(3.0, 0.07 * len(texto) + 0.8)
            pens.append((u, d))
            u += d + 0.9
        largo = max(6.8, u + 0.4)
        self.sueno = dict(t=0.0, puerta=(px, pz), inicio=(px - px / n * 9.0, pz - pz / n * 9.0),
                          tele=False, adelanto=False, ronda=self.ronda, noche=self.noche_guion(), pens=pens, largo=largo)
        self.analizando = None

    def alfa_sueno(self):
        """Opacidad del negro de los fundidos de la escena de dormir."""
        t = self._te()
        for fin, f in ((0.8, lambda t: t / 0.8), (1.5, lambda t: 1 - (t - 0.8) / 0.7), (4.4, lambda t: 0.0),
                       (5.2, lambda t: (t - 4.4) / 0.8), (5.9, lambda t: 1 - (t - 5.2) / 0.7),
                       (14.3, lambda t: 0.0), (15.0, lambda t: (t - 14.3) / 0.7), (16.0, lambda t: 1 - (t - 15.0))):
            if t < fin:
                return max(0.0, min(1.0, f(t)))
        return 0.0

    def _te(self):
        """Tiempo de la escena como si el cuarto durara siempre 6,8 s (los fundidos de después se desplazan)."""
        t = self.sueno["t"]
        return t if t < 5.9 else max(5.9, t - (self.sueno["largo"] - 6.8))

    def en_cuarto(self):
        return bool(self.sueno) and 5.2 <= self.sueno["t"] < 5.2 + self.sueno["largo"]

    def saltar_sueno(self):
        s = self.sueno
        if s:
            s["t"] = max(s["t"], 5.2 if s["t"] < 5.2 else 15.0 + s["largo"] - 6.8)

    def _sueno(self, dt):
        s = self.sueno
        s["t"] += dt
        j = self.jugador
        if not s["tele"] and s["t"] >= 0.8:                    # bajo el fundido: aparece a unos pasos de su puerta
            s["tele"] = True
            j.x, j.z = s["inicio"]
        elif s["tele"] and not s["adelanto"] and s["t"] < 4.4:
            dx, dz = s["puerta"][0] - j.x, s["puerta"][1] - j.z
            d = math.hypot(dx, dz) or 1.0
            j.mover(dx / d * (d > 0.9), dz / d * (d > 0.9), dt, self.mundo, factor=0.75)
        if not s["adelanto"] and s["t"] >= 5.2:                # el cuarto tapa la pantalla: pasa la noche
            s["adelanto"] = True
            s["tele"] = True
            j.x, j.z = s["puerta"]
            self.sueno = None
            for _ in range(4000):
                if self.fase != "jugando" or self.fase_dia() != "noche":
                    break
                self.actualizar(1 / 15, False)
            self.sueno = s
            if self.fase == "jugando":
                self.aviso("Amanece. Salgamos a buscar lo que dejó el comerciante.", 5.0, (1.0, 0.9, 0.6))
        if s["t"] >= 16.0 + s["largo"] - 6.8:
            self.sueno = None

    # ------------------------------------------------------------------ análisis de una pista (quiz)
    def iniciar_quiz(self, p):
        if self.quiz or self.fase != "jugando":
            return
        if self.reloj < p.bloqueada:
            self.aviso(f"Tu último análisis falló: espera {int(p.bloqueada - self.reloj) + 1} s para intentarlo otra vez.", 3.0, (1, 0.7, 0.6))
            return
        banco = guion.PREGUNTAS[p.tipo]
        usadas = self.tutorial.setdefault("preguntas", set())
        libres = [i for i in range(len(banco)) if (p.tipo, i) not in usadas]
        if not libres:
            usadas.difference_update({(p.tipo, i) for i in range(len(banco))})
            libres = list(range(len(banco)))
        i = self.rng.choice(libres)
        usadas.add((p.tipo, i))
        texto, opciones, ok, explica = banco[i]
        orden = list(range(len(opciones)))
        self.rng.shuffle(orden)
        t = dif()["quiz_t"]
        self.quiz = dict(pista=p, pregunta=texto, opciones=[opciones[k] for k in orden], correcta=orden.index(ok),
                         t=t, tmax=t, elegido=None, resultado=None, espera=0.0, explica=explica)
        self.analizando = None

    def responder(self, idx):
        q = self.quiz
        if not q or q["resultado"] is not None or not (0 <= idx < len(q["opciones"])):
            return
        q["elegido"], q["resultado"], q["espera"] = idx, idx == q["correcta"], (2.6 if idx == q["correcta"] else 2.0)

    def _quiz(self, dt):
        q = self.quiz
        if q["resultado"] is None:
            q["t"] -= dt
            if q["t"] <= 0:
                q["resultado"], q["espera"] = False, 2.0        # se acabó el tiempo
            return
        q["espera"] -= dt
        if q["espera"] > 0:
            return
        p = q["pista"]
        self.quiz = None
        if q["resultado"]:
            audio.efecto("desmentida")
            self._desmentida(p, "tú")
        else:
            self.credibilidad -= 1
            p.bloqueada = self.reloj + 25.0
            if self.credibilidad <= 0:
                self.terminar("perdio", "credibilidad")
            else:
                self.aviso(f"Análisis incorrecto. Te queda{'n' if self.credibilidad > 1 else ''} {self.credibilidad} "
                           f"{'puntos' if self.credibilidad > 1 else 'punto'} de credibilidad.", 5.0, (1.0, 0.65, 0.55))

    def _desmentida(self, p, quien):
        if p.falsa:
            return
        p.falsa = True
        p.progreso = 1.0
        self.desmentidas += 1
        self.eventos.append(("desmentida", p.x, p.z))
        if self.rol == "detective":
            audio.efecto("desmentida")
            self._protagonista("detective_desmiente", espera=0.0)
        else:
            audio.efecto("pista_perdida")
        for a in self.aldeanos:
            if p.id in a.vistas_ids:
                self._revisar(a)
        if self.rol == "detective":
            self.aviso(f"¡Pista falsa descubierta por {quien}! ({self.desmentidas}/3)", 4.0, (0.5, 1.0, 0.6))
        else:
            self.aviso(f"¡El detective desmintió tu {p.tipo}! -{CRED_DESMENTIDA} de credibilidad", 4.0, (1, 0.55, 0.5))
        if self.rol == "detective" and self.desmentidas == 1 and not self.tutorial.get("interrogar"):
            self.tutorial["interrogar"] = True
            self.aviso("Bien. Para encontrar más: interroga a los aldeanos (E) al volver del trabajo; te dicen qué vieron.", 6.0, (0.8, 0.95, 1))
        if self.rol == "detective":
            if self.desmentidas >= 3:
                self.terminar("gano", "caso_resuelto")
        else:
            self.perder_credibilidad(CRED_DESMENTIDA)

    # ------------------------------------------------------------------ guía de objetivos
    NOMBRE_ENTRADA = ("camino del oeste", "camino del este", "camino del sur")

    def entrada_cercana(self):
        j = self.jugador
        return min(self.mundo.entradas, key=lambda e: (e[0] - j.x) ** 2 + (e[1] - j.z) ** 2)

    def entrada_para_trampa(self):
        """El anillo dorado más cercano que todavía no tiene una trampa al lado (así se reparten por los caminos);
        si todos tienen, el más cercano."""
        j = self.jugador
        vivas = self.activas()
        libres = [e for e in self.mundo.entradas if not any((q.x - e[0]) ** 2 + (q.z - e[1]) ** 2 < 36 for q in vivas)]
        return min(libres or self.mundo.entradas, key=lambda e: (e[0] - j.x) ** 2 + (e[1] - j.z) ** 2)

    def paso_guia(self, destino):
        """Si entre el jugador y el destino hay una muralla o una valla, (x, z, qué hacer) del primer punto del
        rodeo (ver guia.py): ahí apuntan las flechas. Si se puede ir derecho, None."""
        if not destino:
            return None
        return self.guia.paso((self.jugador.x, self.jugador.z), destino)

    def objetivo(self):
        """(texto, (x, z) o None). El primer minuto es un tutorial: primero caminar hacia la flecha."""
        clave = (self.reloj, self.t, self.jugador.x, self.jugador.z, self.fase)
        if getattr(self, "_obj_clave", None) == clave:      # se pide varias veces por cuadro: se calcula una
            return self._obj
        self._obj_clave, self._obj = clave, self._objetivo_con_guia()
        return self._obj

    def _objetivo_con_guia(self):
        texto, destino = self._objetivo()
        paso = self.paso_guia(destino)
        if paso:
            texto = f"{texto}  ·  {paso[2]}"
        if self.ronda == 1 and self.recorrido < 8.0 and self.reloj < 40:
            return ("Camina con W A S D hacia la flecha  ·  Shift corre", destino)
        if self.rol == "detective" and self.ronda == 1 and self.desmentidas == 0 and not any(q.revelada for q in self.activas()):
            return ("Desmiente 3 pistas falsas: búscalas en los caminos", destino)
        return texto, destino

    def _elegir(self, lista):
        """El más cercano, pero sin saltar de uno a otro: se mantiene el elegido antes mientras siga en la lista
        y no haya otro claramente más cerca (así la flecha no cambia de destino a cada paso)."""
        if not lista:
            return None
        j = self.jugador
        d = lambda o: (o.x - j.x) ** 2 + (o.z - j.z) ** 2
        mejor = min(lista, key=d)
        previo = self._guia_previa
        if previo is not None and previo is not mejor and any(o is previo for o in lista) and d(previo) < d(mejor) * 2.25 + 9:
            mejor = previo
        self._guia_previa = mejor
        return mejor

    def _objetivo(self):
        """(texto, (x, z) o None): lo siguiente que debería hacer el jugador, siempre claro."""
        j = self.jugador
        ald = self.visibles()
        fase = self.fase_dia()
        if self.rol == "comerciante":
            atacada = [q for q in self.activas() if q.progreso > 0]
            if atacada:
                q = atacada[0]
                return (f"¡Refuerza tu {q.tipo}! (E · 1 tronco)", (q.x, q.z))
            listos = self.clientes_listos()
            if listos:
                a = self._elegir(listos)
                return (f"Véndele un amuleto a {a.nombre} (E)  ·  ${self.precio(a)}", (a.x, a.z))
            inv = self.inv
            e = self.entrada_para_trampa()             # repartir las trampas por los caminos
            tecla = {"huella": "Z", "ofrenda": "X", "destrozo": "V"}
            faltan = self.plan_noche()[0]
            nombre = OTRA if self.tanda() > 1 else UNA

            def recoger():
                """El insumo que falta para las pistas de esta noche, el más cercano."""
                cortos = [k for k, tengo, nec in self.plan_noche()[1] if tengo < nec]
                if not cortos:
                    return None
                r = self._elegir([x for x in self.recursos if x.activo and x.tipo in cortos])
                tipo = r.tipo if r else cortos[0]
                lugar = r.zona if r else LUGAR_INSUMO[tipo]
                en = "en " if lugar.startswith(("el ", "la ")) else ""      # «junto al pozo», «detrás de una casa»
                return (f"Recoge {tipo} (E) {en}{lugar}", (r.x, r.z) if r else None)
            if fase == "noche":
                opciones = []
                for t in faltan:
                    if not all(inv[k] >= v for k, v in RECETAS[t].items()):
                        continue
                    if t == "destrozo":
                        tr = self.tramo_sugerido()
                        if tr:
                            opciones.append(((tr["x"], tr["z"]), "Rompe otra valla marcada en rojo (V)" if nombre is OTRA
                                             else "Rompe la valla marcada en rojo (V)"))
                    else:
                        opciones.append((e, f"Deja {nombre[t]} ({tecla[t]}) en un anillo dorado"))
                if opciones:
                    destino, texto = min(opciones, key=lambda o: (o[0][0] - j.x) ** 2 + (o[0][1] - j.z) ** 2)
                    return texto, destino
                rec = recoger()
                if rec:
                    return rec
                return ("Pistas listas: espera al amanecer", None)
            sin_oir = self.sin_chisme()
            if sin_oir:
                a = self._elegir(sin_oir)
                return (f"Cuéntale el chisme a {a.nombre} (E)", (a.x, a.z))
            rec = recoger()
            if rec:
                return rec
            if ald:
                a = self._elegir(ald)
                return ("Habla con los aldeanos: el rumor se contagia", (a.x, a.z))
            return ("Espera la noche para dejar más pistas", None)
        # detective
        reveladas = [q for q in self.activas() if q.revelada and self.reloj >= q.bloqueada]
        if reveladas:
            q = self._elegir(reveladas)
            return (f"Analiza la pista de {q.tipo} (E)", (q.x, q.z))
        bloqueadas = [q for q in self.activas() if q.revelada and self.reloj < q.bloqueada]
        ocultas = [q for q in self.activas() if not q.revelada]

        def buscar(texto):
            """Hacia una pista real aún sin descubrir; si no hay ninguna, a un camino de entrada (y al llegar, nada)."""
            if ocultas:
                q = self._elegir(ocultas)
                return ("Algo raro hay por aquí: acércate para descubrirlo", (q.x, q.z))
            e = self.entrada_cercana()
            if (e[0] - j.x) ** 2 + (e[1] - j.z) ** 2 < 36:
                return ("Aún no hay pistas nuevas: espera o habla con los aldeanos", None)
            return (texto, e)

        if fase in ("noche", "manana"):
            if bloqueadas:
                q = min(bloqueadas, key=lambda q: q.bloqueada)
                t, d = buscar("")
                return (f"Reintenta la {q.tipo} en {int(q.bloqueada - self.reloj) + 1} s  ·  busca otras", d)
            return buscar("Busca pistas en los caminos de entrada")
        if ocultas and len(ocultas) >= len([a for a in ald if not a.interrogado]):
            return buscar("")
        sin = [a for a in ald if not a.interrogado]
        if sin:
            a = self._elegir(sin)
            return (f"Interroga a {a.nombre} (E)", (a.x, a.z))
        if ald:
            a = self._elegir(ald)
            return (f"Habla otra vez con {a.nombre} o revisa los caminos", (a.x, a.z))
        return buscar("Revisa los caminos de entrada")
