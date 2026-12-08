"""Reglas del juego (sin dibujo): creencia, pistas, aldeanos, comercio y condiciones de victoria.

Regla de tres (三人成虎): 3 pistas distintas (huella, aullido, destrozo) o 3 aldeanos convencidos
hacen que toda la aldea crea en la Bestia, aunque no exista.
"""
import math
import random
from .mundo import altura
from .personaje import Personaje

TIPOS = ("huella", "aullido", "destrozo")
MODELO_PISTA = {"huella": "pista_huella", "aullido": "pista_aullido", "destrozo": "pista_destrozo"}
MODELO_RECURSO = {"troncos": "recurso_troncos", "huesos": "recurso_huesos", "barro": "recurso_barro"}
RECETAS = {"huella": {"barro": 1, "troncos": 1}, "aullido": {"huesos": 1, "troncos": 1},
           "destrozo": {"troncos": 2}}
PERSONALIDADES = {   # umbral = cuántas pistas distintas hacen falta para convencerse
    "miedoso": dict(umbral=1, contagia=0.9, compra=True, texto="Miedoso: se convence con 1 pista"),
    "chismoso": dict(umbral=2, contagia=1.0, compra=True, texto="Chismoso: cuenta todo lo que ve"),
    "valiente": dict(umbral=3, contagia=0.4, compra=True, texto="Valiente: necesita las 3 pistas"),
    "bromista": dict(umbral=99, contagia=1.0, compra=False, texto="Bromista: no cree, pero lo propaga"),
    "normal": dict(umbral=2, contagia=0.6, compra=True, texto="Aldeano: se convence con 2 pistas"),
}
RONDA_SEG = 90.0
RONDAS = 3
DEUDA = 260
VISION = 5.0
ALCANCE = 2.6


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


class Recurso:
    def __init__(self, tipo, x, z):
        self.tipo, self.x, self.z = tipo, x, z
        self.y = altura(x, z)
        self.activo = True
        self.respawn = 0.0


class Aldeano(Personaje):
    """Aldeano con personalidad que deambula, ve pistas y se las cuenta a otros."""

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
        self.burbuja = ("", 0.0)

    def decir(self, texto, seg=2.5):
        self.burbuja = (texto, seg)

    def pensar(self, dt, mundo):
        txt, t = self.burbuja
        if t > 0:
            self.burbuja = (txt, t - dt)
        self.enfriamiento = max(0.0, self.enfriamiento - dt)
        if self.espera > 0:
            self.espera -= dt
            self.mover(0, 0, dt, mundo)
            return
        if self.destino is None:
            px, pz = self.rng.choice(mundo.puntos_camino)
            self.destino = (px + self.rng.uniform(-1, 1), pz + self.rng.uniform(-1, 1))
            self.en_camino = 0.0
        self.ir_hacia(self.destino, dt, mundo, 0.55)

    def ir_hacia(self, destino, dt, mundo, factor):
        dx, dz = destino[0] - self.x, destino[1] - self.z
        d = math.hypot(dx, dz)
        self.en_camino += dt
        if d < 0.7 or self.en_camino > 14.0:
            self.destino = None
            self.espera = self.rng.uniform(1.0, 4.5)
            self.mover(0, 0, dt, mundo)
            return True
        self.mover(dx / d, dz / d, dt, mundo, factor=factor)
        return False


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
        self.razon = ""
        self.desmentidas = 0
        self.botas = False
        self.avisos = []                    # (texto, segundos, color)
        self.tiempo_final = 0.0
        self.analizando = None              # pista que el jugador está desmintiendo
        self.ia_espera = 34.0
        self.ia_objetivo = None
        self.ia_analisis = 0.0
        self.ia_pistas_t = 6.0
        self.pares = {}
        self.reloj = 0.0
        self._crear_recursos()
        if rol == "detective":
            self.dinero = 0

    # ------------------------------------------------------------------ utilidades
    def aviso(self, texto, seg=3.0, color=(1, 1, 1)):
        self.avisos.append([texto, seg, color])
        self.avisos = self.avisos[-5:]

    def _crear_recursos(self):
        puntos = self.mundo.puntos_camino
        for tipo in ("troncos", "huesos", "barro"):
            n = 0
            intentos = 0
            while n < 4 and intentos < 500:
                intentos += 1
                px, pz = self.rng.choice(puntos)
                x, z = px + self.rng.uniform(-6, 6), pz + self.rng.uniform(-6, 6)
                if abs(x) > 34 or z > 30 or z < -26 or x * x + z * z < 12 * 12:
                    continue
                if self.mundo.resolver(x, z, 0.6) != (x, z):
                    continue
                if any((r.x - x) ** 2 + (r.z - z) ** 2 < 36 for r in self.recursos):
                    continue
                self.recursos.append(Recurso(tipo, x, z))
                n += 1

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
        a.convencido = len(self.vistas_de(a)) >= self._umbral(a)
        if a.convencido and not antes:
            a.decir("¡La Bestia existe!", 3.5)
            self.aviso(f"{a.nombre} ya cree en la Bestia ({self.n_convencidos()}/{len(self.aldeanos)})",
                       3.5, (1.0, 0.8, 0.4))
        elif antes and not a.convencido:
            a.decir("Mmm... ¿era falso?", 3.0)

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

    def cliente_cercano(self):
        return self.cercano(self.aldeanos, self.jugador.x, self.jugador.z, ALCANCE + 0.4)

    def pista_cercana(self):
        return self.cercano(self.activas(), self.jugador.x, self.jugador.z, ALCANCE)

    def precio(self, a):
        return 18 + 8 * len(self.vistas_de(a)) + (15 if self.colectiva() else 0)

    def interactuar(self):
        """Tecla E (comerciante): recoger recurso o vender protección."""
        if self.fase != "jugando" or self.rol != "comerciante":
            return
        r = self.recurso_cercano()
        if r:
            r.activo, r.respawn = False, 22.0
            self.inv[r.tipo] += 1
            self.aviso(f"+1 {r.tipo}", 1.6, (0.8, 1, 0.8))
            return
        a = self.cliente_cercano()
        if a:
            self.vender(a)

    def vender(self, a):
        info = PERSONALIDADES[a.personalidad]
        if not a.convencido:
            a.decir("No sé... no he visto nada raro.", 2.5)
            self.aviso(f"{a.nombre} aún no cree en la Bestia", 2.5, (1, 0.6, 0.6))
        elif not info["compra"] or a.compras >= 3:
            a.decir("Ya estoy protegido.", 2.5)
        elif a.enfriamiento > 0:
            a.decir("Dame un momento...", 2.0)
        else:
            p = self.precio(a)
            self.dinero += p
            a.compras += 1
            a.enfriamiento = 16.0
            a.decir("¡Dame un amuleto!", 2.5)
            self.aviso(f"Vendiste protección a {a.nombre}: +${p}", 3.0, (1.0, 0.85, 0.3))
            if self.dinero >= DEUDA:
                self.terminar("gano", "Pagaste la deuda antes de la noche final.")

    def fabricar(self, tipo):
        if self.fase != "jugando" or self.rol != "comerciante":
            return
        if len(self.activas()) >= 8:
            self.aviso("Ya hay demasiadas pistas en la aldea", 2.5, (1, 0.6, 0.6))
            return
        receta = RECETAS[tipo]
        if any(self.inv[k] < v for k, v in receta.items()):
            falta = ", ".join(f"{v} {k}" for k, v in receta.items())
            self.aviso(f"Necesitas {falta} para fabricar: {tipo}", 2.8, (1, 0.6, 0.6))
            return
        for k, v in receta.items():
            self.inv[k] -= v
        j = self.jugador
        fx, fz = math.sin(math.radians(j.yaw)), math.cos(math.radians(j.yaw))
        self.pistas.append(Pista(tipo, j.x + fx * 1.4, j.z + fz * 1.4))
        self.aviso(f"Colocaste una pista falsa: {tipo}", 2.5, (0.9, 0.8, 1.0))

    def comprar_botas(self):
        if self.rol == "comerciante" and not self.botas and self.dinero >= 40 and self.fase == "jugando":
            self.dinero -= 40
            self.botas = True
            self.jugador.velocidad *= 1.3
            self.aviso("Compraste botas veloces (-$40)", 3.0, (0.8, 0.9, 1))
        elif self.rol == "comerciante" and not self.botas:
            self.aviso("Botas veloces cuestan $40", 2.0, (1, 0.7, 0.7))

    def terminar(self, fase, razon):
        if self.fase == "jugando":
            self.fase, self.razon, self.tiempo_final = fase, razon, 0.0

    # ------------------------------------------------------------------ simulación
    def actualizar(self, dt, manteniendo_e):
        for av in self.avisos:
            av[1] -= dt
        self.avisos = [a for a in self.avisos if a[1] > 0]
        if self.fase != "jugando":
            self.tiempo_final += dt
            for a in self.aldeanos:
                a.pensar(dt, self.mundo)
            return
        self.t += dt
        self.reloj += dt
        if self.t >= RONDA_SEG:
            if self.ronda >= RONDAS:
                self.t = RONDA_SEG
                self.terminar("perdio", "Llegó la noche final sin cumplir el objetivo.")
                return
            self.ronda += 1
            self.t = 0.0
            self.ia_espera = max(8.0, self.ia_espera)
            self.aviso(f"Amanece. Noche {self.ronda - 1} superada.", 4.0, (0.9, 0.95, 1.0))
        for r in self.recursos:
            if not r.activo:
                r.respawn -= dt
                if r.respawn <= 0:
                    r.activo = True
        for p in self.pistas:
            p.edad += dt
        self._aldeanos(dt)
        if self.rol == "comerciante":
            self._detective_ia(dt)
        else:
            self._comerciante_ia(dt)
            self._desmentir(dt, manteniendo_e)

    def hora_ambiente(self):
        """0 = día, 0.5 = atardecer, 1 = noche (cada ronda termina cayendo la noche)."""
        f = self.t / RONDA_SEG
        if f < 0.5:
            return 0.0
        if f < 0.78:
            return (f - 0.5) / 0.28 * 0.5
        return 0.5 + min(1.0, (f - 0.78) / 0.2) * 0.5

    def _aldeanos(self, dt):
        for a in self.aldeanos:
            a.pensar(dt, self.mundo)
            for p in self.activas():
                if p.id in a.vistas_ids:
                    continue
                if (p.x - a.x) ** 2 + (p.z - a.z) ** 2 < VISION * VISION:
                    a.vistas_ids.add(p.id)
                    a.espera = max(a.espera, 1.8)
                    a.destino = None
                    frase = {"miedoso": "¡¿Qué es eso?!", "bromista": "Jajaja... ¡cuéntenlo!",
                             "valiente": "Hmm. Eso es raro.", "chismoso": "¡Tengo que contarlo!"}.get(
                        a.personalidad, "Eso no lo había visto...")
                    a.decir(frase, 3.0)
                    self._revisar(a)
        # conversaciones: el rumor salta de aldeano en aldeano
        for i, a in enumerate(self.aldeanos):
            for b in self.aldeanos[i + 1:]:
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
                            h.decir("¿Sabes lo que vi?", 2.0)
                            o.decir("¿De verdad?", 2.0)
                            self._revisar(o)
                if self.colectiva() and (a.convencido != b.convencido):
                    for (h, o) in ((a, b), (b, a)):
                        if h.convencido and not o.convencido and o.personalidad != "bromista":
                            o.vistas_ids |= h.vistas_ids
                            self._revisar(o)
        for a in self.aldeanos:
            self._revisar(a)

    # ------------------------------------------------------------------ rival controlado por la IA
    def _detective_ia(self, dt):
        """El detective (IA) va a las pistas de las que ya habla la gente y las desmiente."""
        d = self.ia
        d.pensar_ia = True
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
        dx, dz = p.x - d.x, p.z - d.z
        dist = math.hypot(dx, dz)
        if dist > 1.7:
            d.mover(dx / dist, dz / dist, dt, self.mundo, factor=0.85)
        else:
            d.mover(0, 0, dt, self.mundo)
            self.ia_analisis += dt
            p.progreso = min(1.0, self.ia_analisis / 6.0)
            if self.ia_analisis >= 6.0:
                self._desmentida(p, "el detective")
                self.ia_objetivo = None
                self.ia_espera = max(16.0, 44.0 - 6.0 * self.ronda)

    def _comerciante_ia(self, dt):
        """El comerciante (IA) va dejando pistas falsas por la aldea."""
        m = self.ia
        self.ia_pistas_t -= dt
        if self.ia_pistas_t <= 0 and len(self.activas()) < 6:
            self.ia_pistas_t = self.rng.uniform(9.0, 14.0)
            tipo = self.rng.choice(TIPOS)
            for _ in range(30):
                px, pz = self.rng.choice(self.mundo.puntos_camino)
                x, z = px + self.rng.uniform(-3, 3), pz + self.rng.uniform(-3, 3)
                if self.mundo.resolver(x, z, 0.6) == (x, z) and \
                        (x - self.jugador.x) ** 2 + (z - self.jugador.z) ** 2 > 36:
                    self.pistas.append(Pista(tipo, x, z))
                    m.destino = (x, z)
                    break
        if m.destino is not None:
            m.ir_hacia(m.destino, dt, self.mundo, 0.7)
        else:
            m.mover(0, 0, dt, self.mundo)
            if self.rng.random() < dt * 0.15:
                px, pz = self.rng.choice(self.mundo.puntos_camino)
                m.destino = (px, pz)
        # sus clientes: si los aldeanos creen, vende solo
        for a in self.aldeanos:
            if a.convencido and a.compras < 2 and a.enfriamiento <= 0 and \
                    PERSONALIDADES[a.personalidad]["compra"] and self.rng.random() < dt * 0.05:
                a.compras += 1
                a.enfriamiento = 20.0
                a.decir("¡Dame un amuleto!", 2.5)

    def _desmentir(self, dt, manteniendo_e):
        """Detective (jugador): mantén E junto a una pista para analizarla y desmentirla."""
        p = self.pista_cercana()
        if p is not None and manteniendo_e:
            if self.analizando is not p:
                self.analizando = p
            p.progreso += dt / 2.5
            if p.progreso >= 1.0:
                self._desmentida(p, "tú")
                self.analizando = None
        else:
            if self.analizando is not None:
                self.analizando.progreso = max(0.0, self.analizando.progreso - dt * 0.8)
            self.analizando = None

    def _desmentida(self, p, quien):
        if p.falsa:
            return
        p.falsa = True
        p.progreso = 1.0
        self.desmentidas += 1
        for a in self.aldeanos:
            if p.id in a.vistas_ids:
                self._revisar(a)
        self.aviso(f"¡Pista falsa descubierta por {quien}! ({self.desmentidas}/3)", 4.0, (0.5, 1.0, 0.6))
        if self.desmentidas >= 3:
            if self.rol == "detective":
                self.terminar("gano", "Desenmascaraste las tres pistas falsas antes de la noche final.")
            else:
                self.terminar("perdio", "El detective desmintió tres pistas. Nadie te compra ya.")
