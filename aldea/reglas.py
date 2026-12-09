"""Reglas del juego (sin dibujo): creencia, pistas, aldeanos, comercio y condiciones de victoria.

Regla de tres: 3 pistas distintas (huella, aullido, destrozo) o 3 aldeanos convencidos
hacen que toda la aldea crea en la Bestia, aunque no exista.
"""
import math
import random
from . import audio, guion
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
RONDA_SEG = 100.0
FASES = ((0.0, 0.26, "noche"), (0.26, 0.56, "manana"), (0.56, 0.76, "regreso"), (0.76, 1.01, "plaza"))
EVENTOS = ("tormenta", "duda")
DURACION_TORMENTA = 22.0
PLAZA_SPOTS = [(0, 3.5), (4.5, 5), (-4.5, 5), (7, -2), (-7, -2), (0, -9), (3.5, -14), (-3.5, -19),
               (2, -23), (-14, 5), (-11.5, 8), (11.5, 7), (8, 11), (-8, 11), (0, 13)]
RONDAS = 3
DEUDA = 280
# Dificultad (F4 en el menú). La deuda no cambia: la dice el narrador. Cambian los insumos, el precio de los amuletos,
# lo rápido que actúa la IA rival y lo paciente que hay que ser al analizar una pista.
DIFICULTADES = {
    "facil":   dict(nombre="Fácil",   troncos=9, barro=5, huesos=5, precio=1.25, ia_analisis=9.0, ia_espera=1.35,
                    ia_pistas=(7.0, 12.0), analisis=6.0, quiz_t=22.0),
    "normal":  dict(nombre="Normal",  troncos=7, barro=4, huesos=4, precio=1.0, ia_analisis=7.0, ia_espera=1.0,
                    ia_pistas=(5.0, 9.0), analisis=8.0, quiz_t=16.0),
    "dificil": dict(nombre="Difícil", troncos=5, barro=3, huesos=3, precio=0.85, ia_analisis=5.5, ia_espera=0.75,
                    ia_pistas=(3.5, 6.0), analisis=10.0, quiz_t=11.0),
}


def dif():
    from .ajustes import A
    return DIFICULTADES[A.dificultad]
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
        self.bloqueada = 0.0        # el análisis falló: no se puede volver a intentar hasta este momento
        self.revelada = False       # (detective) ya fue descubierta en el mapa


class Recurso:
    def __init__(self, tipo, x, z):
        self.tipo, self.x, self.z = tipo, x, z
        self.y = altura(x, z)
        self.activo = True
        self.respawn = 0.0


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
        self.evento = dict(tipo=self.rng.choice(EVENTOS), ronda=self.rng.choice((2, 3)), f=self.rng.uniform(0.32, 0.5), hecho=False)
        self.tormenta_t = 0.0
        self.credibilidad = 3               # detective: errores que puede cometer antes de perder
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
        self.ia_analisis = 0.0
        self.ia_pistas_t = 6.0
        self.pares = {}
        self.reloj = 0.0
        self.transicion = 2.4
        self.fase_prev = "noche"
        self.colectiva_prev = False          # para tocar las campanas cuando toda la aldea empieza a creer
        self.ia_alerta = None                # última pista a la que llegó el detective rival
        self._asignar_trabajos()
        self._crear_recursos()
        if rol == "detective":
            self.dinero = 0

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
        """Insumos repartidos al azar por toda la zona, bien separados entre sí (cambian cada partida)."""
        d = dif()
        resto = ["troncos"] * (d["troncos"] - 2) + ["barro"] * (d["barro"] - 2) + ["huesos"] * (d["huesos"] - 2)
        self.rng.shuffle(resto)
        tipos = (["troncos", "barro", "huesos", "barro", "troncos", "huesos"] + resto)[::-1]   # se sacan desde el final
        minimo = 17.0
        intentos = 0
        while tipos and intentos < 6000:
            intentos += 1
            if intentos % 1200 == 0:
                minimo = max(9.0, minimo - 2.5)
            x, z = self.rng.uniform(-62, 62), self.rng.uniform(-24, 70)
            if self.mundo.resolver(x, z, 0.8) != (x, z) or abs(x) > 45 and abs(z) < 24 and False:
                continue
            if x * x + z * z < 9 * 9:
                continue
            if any((r.x - x) ** 2 + (r.z - z) ** 2 < minimo * minimo for r in self.recursos):
                continue
            n_cerca = sum(1 for r in self.recursos if r.x ** 2 + r.z ** 2 < 36 ** 2)
            if len(self.recursos) < 6 and x * x + z * z > 36 ** 2:      # los primeros, cerca de la aldea
                continue
            self.recursos.append(Recurso(tipos.pop(), x, z))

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
        a.convencido = len(self.vistas_de(a)) >= self._umbral(a)
        if a.convencido and not antes:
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
        return self.cercano(self.visibles(), self.jugador.x, self.jugador.z, ALCANCE + 0.4)

    def pista_cercana(self):
        return self.cercano(self.activas(), self.jugador.x, self.jugador.z, ALCANCE)

    def precio(self, a):
        return round((18 + 8 * len(self.vistas_de(a)) + (15 if self.colectiva() else 0)) * dif()["precio"])

    def interactuar(self):
        """Tecla E. Comerciante: recoger, reforzar pista o vender. Detective: interrogar."""
        if self.fase != "jugando":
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
            self.aviso(f"+1 {r.tipo}", 1.6, (0.8, 1, 0.8))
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
        elif a.enfriamiento > 0:
            a.decir("dame_un_momento", 2.0)
        else:
            p = self.precio(a)
            self.dinero += p
            a.compras += 1
            self.vendidas += 1
            a.enfriamiento = 16.0
            a.decir("dame_amuleto", 2.5)
            audio.efecto("venta")
            self._protagonista("comerciante_vende")
            self.aviso(f"Vendiste protección a {a.nombre}: +${p}", 3.0, (1.0, 0.85, 0.3))
            if self.dinero >= DEUDA:
                self.terminar("gano", "deuda_pagada")

    def fabricar(self, tipo):
        if self.fase != "jugando" or self.rol != "comerciante":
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
        for k, v in receta.items():
            self.inv[k] -= v
        j = self.jugador
        fx, fz = math.sin(math.radians(j.yaw)), math.cos(math.radians(j.yaw))
        self.pistas.append(Pista(tipo, j.x + fx * 1.4, j.z + fz * 1.4))
        self.fabricadas += 1
        audio.efecto(f"fabricar_{tipo}")
        self._protagonista("comerciante_coloca")
        self.aviso(f"Colocaste una pista falsa: {tipo}", 2.5, (0.9, 0.8, 1.0))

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
        """0 = día, 0.5 = atardecer, 1 = noche. Cada ronda empieza de noche (los aldeanos duermen)."""
        f = self.t / RONDA_SEG
        if f < 0.2:
            h = 1.0
        elif f < 0.3:
            h = 1.0 - (f - 0.2) / 0.1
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
            elif fase == "manana":
                for a in self.aldeanos:
                    a.despertar(self.mundo)
                self.aviso("Amanece: los aldeanos salen a trabajar por los caminos... y ven lo que dejaste.", 5.0, (1.0, 0.95, 0.6))
            elif fase == "regreso":
                for a in self.aldeanos:
                    a.sale_en = self.rng.uniform(0.0, 7.0)
                self.aviso("Cae la tarde: los aldeanos vuelven del trabajo por los caminos.", 5.0, (1.0, 0.85, 0.5))
            elif fase == "plaza":
                audio.narrar(f"noche_{self.ronda}")
                self.aviso(guion.NOCHES[self.ronda], 6.0, (0.85, 0.85, 1.0))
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
            for p in self.activas():
                if p.id in a.vistas_ids:
                    continue
                if (p.x - a.x) ** 2 + (p.z - a.z) ** 2 < VISION * VISION:
                    a.vistas_ids.add(p.id)
                    a.espera = max(a.espera, 1.8)
                    a.destino = None
                    a.decir(guion.REACCION.get(a.personalidad, "no_lo_habia_visto"), 3.0)
                    self._revisar(a)
        # conversaciones: el rumor salta de aldeano en aldeano
        for i, a in enumerate(self.aldeanos):
            for b in self.aldeanos[i + 1:]:
                if a.dormido or b.dormido:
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
            if self.ia_alerta is not p:
                self.ia_alerta = p
                self._protagonista("comerciante_alerta", espera=0.0)
            self.ia_analisis += dt
            p.progreso = min(1.0, self.ia_analisis / dif()["ia_analisis"])
            if self.ia_analisis >= dif()["ia_analisis"]:
                self._desmentida(p, "el detective")
                self.ia_objetivo = None
                self.ia_espera = max(22.0, 56.0 - 6.0 * self.ronda) * dif()["ia_espera"]

    def _comerciante_ia(self, dt):
        """El comerciante (IA) va dejando pistas falsas por la aldea."""
        m = self.ia
        self.ia_pistas_t -= dt
        if self.ia_pistas_t <= 0 and len(self.activas()) < 6 and self.fase_dia() == "noche":
            self.ia_pistas_t = self.rng.uniform(*dif()["ia_pistas"])
            tipo = self.rng.choice(TIPOS)
            for _ in range(30):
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
        casa = next((c for c in self.mundo.casas if "detective" in c.get("rol", "")), None)
        px, pz = casa["puerta"] if casa else (-16.85, -11.0)
        n = math.hypot(px, pz) or 1.0
        # los pensamientos se dicen uno tras otro, y el cuarto dura lo que duran sus voces
        pens, u = [], 0.6
        for i, texto in enumerate(guion.PENSAMIENTOS[min(3, self.ronda)], 1):
            d = audio.duracion(f"voces/narrador/pensamiento_{min(3, self.ronda)}_{i}") or max(3.0, 0.07 * len(texto) + 0.8)
            pens.append((u, d))
            u += d + 0.9
        largo = max(6.8, u + 0.4)
        self.sueno = dict(t=0.0, puerta=(px, pz), inicio=(px - px / n * 9.0, pz - pz / n * 9.0),
                          tele=False, adelanto=False, ronda=self.ronda, pens=pens, largo=largo)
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
        if self.rol == "detective":
            audio.efecto("desmentida")
            self._protagonista("detective_desmiente", espera=0.0)
        else:
            audio.efecto("pista_perdida")
        for a in self.aldeanos:
            if p.id in a.vistas_ids:
                self._revisar(a)
        self.aviso(f"¡Pista falsa descubierta por {quien}! ({self.desmentidas}/3)", 4.0, (0.5, 1.0, 0.6))
        if self.rol == "detective" and self.desmentidas == 1 and not self.tutorial.get("interrogar"):
            self.tutorial["interrogar"] = True
            self.aviso("Bien. Para encontrar más: interroga a los aldeanos (E) al volver del trabajo; te dicen qué vieron.", 6.0, (0.8, 0.95, 1))
        if self.desmentidas >= 3:
            if self.rol == "detective":
                self.terminar("gano", "caso_resuelto")
            else:
                self.terminar("perdio", "desmentidas")

    # ------------------------------------------------------------------ guía de objetivos
    NOMBRE_ENTRADA = ("camino del oeste", "camino del este", "camino del sur")

    def entrada_cercana(self):
        j = self.jugador
        return min(self.mundo.entradas, key=lambda e: (e[0] - j.x) ** 2 + (e[1] - j.z) ** 2)

    def objetivo(self):
        """(texto, (x, z) o None). El primer minuto es un tutorial: primero caminar hacia la flecha."""
        texto, destino = self._objetivo()
        if self.ronda == 1 and self.recorrido < 8.0 and self.reloj < 40:
            return ("Camina con W A S D hacia la flecha celeste (Shift corre · Espacio salta · ratón mira)", destino)
        if self.rol == "detective" and self.ronda == 1 and self.desmentidas == 0 and not any(q.revelada for q in self.activas()):
            return ("Tu meta: desmentir 3 pistas falsas antes de que la aldea se convenza. El comerciante las deja "
                    "de noche en los caminos de entrada: ve hacia la flecha y busca", destino)
        return texto, destino

    def _objetivo(self):
        """(texto, (x, z) o None): lo siguiente que debería hacer el jugador, siempre claro."""
        j = self.jugador
        dist = lambda o: (o.x - j.x) ** 2 + (o.z - j.z) ** 2
        ald = self.visibles()
        fase = self.fase_dia()
        if self.rol == "comerciante":
            atacada = [q for q in self.activas() if q.progreso > 0]
            if atacada:
                q = atacada[0]
                return (f"¡El detective analiza tu {q.tipo}! Corre a reforzarla (E, cuesta 1 tronco)", (q.x, q.z))
            listos = [a for a in ald if a.convencido and a.compras < 3 and a.enfriamiento <= 0
                      and PERSONALIDADES[a.personalidad]["compra"]]
            if listos:
                a = min(listos, key=dist)
                return (f"{a.nombre} cree en la Bestia: véndele un amuleto (E) por ${self.precio(a)}", (a.x, a.z))
            inv = self.inv
            vivas = {q.tipo for q in self.activas()}
            e = self.entrada_cercana()
            tecla = {"huella": "Z", "aullido": "X", "destrozo": "V"}
            faltan = [t for t in TIPOS if t not in vivas]

            def recoger():
                for t in faltan:
                    falta = [k for k, v in RECETAS[t].items() if inv[k] < v]
                    if falta:
                        r = self.cercano([x for x in self.recursos if x.activo and x.tipo == falta[0]], j.x, j.z, 999)
                        return (f"Recoge {falta[0]} (E) para fabricar un {t} esta noche", (r.x, r.z) if r else None)
                return None
            if fase == "noche":
                for t in faltan:
                    if all(inv[k] >= v for k, v in RECETAS[t].items()):
                        return (f"Los aldeanos duermen: nadie te ve. Coloca un {t} ({tecla[t]}) en un camino de entrada "
                                f"(3 pistas distintas = la aldea entera cree)", e)
                rec = recoger()
                if rec:
                    return rec
                return ("Pistas listas. Al amanecer los aldeanos las encontrarán; empieza a contar el chisme", None)
            sin_oir = [a for a in ald if a.personalidad != "bromista" and not a.convencido
                       and any(q.id not in a.vistas_ids for q in self.activas())]
            if sin_oir:
                a = min(sin_oir, key=dist)
                return (f"Cuéntale el chisme a {a.nombre} (E): que repita lo de tus pistas", (a.x, a.z))
            rec = recoger()
            if rec:
                return rec
            if ald:
                a = min(ald, key=dist)
                return ("Sigue hablando con los aldeanos: el rumor se contagia entre ellos", (a.x, a.z))
            return ("Espera a que se haga de noche para dejar más pistas", None)
        # detective
        reveladas = [q for q in self.activas() if q.revelada]
        if reveladas:
            q = min(reveladas, key=dist)
            return (f"Ve a la pista de {q.tipo} y pulsa E para analizarla (responde bien para desmentirla)", (q.x, q.z))
        if fase in ("noche", "manana"):
            return ("El comerciante deja pistas de noche. Recorre los caminos de entrada y búscalas", self.entrada_cercana())
        sin = [a for a in ald if not a.interrogado]
        if sin:
            a = min(sin, key=dist)
            return (f"Interroga a {a.nombre} (E): puede haber visto algo raro", (a.x, a.z))
        if ald:
            a = min(ald, key=dist)
            return (f"Sigue buscando: habla otra vez con {a.nombre} o revisa los caminos", (a.x, a.z))
        return ("Revisa los caminos de entrada", self.entrada_cercana())
