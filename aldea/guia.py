"""Por dónde ir: si entre el jugador y su objetivo hay una muralla, una valla o una casa, el primer punto del
rodeo (las flechas del suelo y la brújula apuntan ahí, y al llegar, al siguiente). Es un grafo pequeño de
puntos de paso: la puerta norte, las esquinas de la muralla, las puntas de las vallas y las esquinas de las
casas y de los puestos del mercado. Los árboles no cuentan: se esquivan a ojo. Se arma una vez, con el mundo."""
import math

MURALLA = [((-36.0, -30.0), (-4.0, -30.0)), ((4.0, -30.0), (36.0, -30.0)),
           ((-36.0, -30.0), (-36.0, -10.0)), ((36.0, -30.0), (36.0, -10.0))]
PUERTA = [((0.0, -26.0), "pasa por la puerta norte"), ((0.0, -34.0), "pasa por la puerta norte")]
LLEGADO = 2.5               # a esta distancia de un punto de paso ya se apunta al siguiente


def _cruza(a, b, c, d):
    """¿Se cortan los segmentos ab y cd (sin contar que se toquen en una punta)?"""
    def lado(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return lado(c, d, a) * lado(c, d, b) < 0 and lado(a, b, c) * lado(a, b, d) < 0


class Guia:
    def __init__(self, mundo):
        obstaculos = list(MURALLA)
        lineas = {}
        for x, _, z, yaw, linea in mundo.vallas:
            lineas.setdefault(linea, []).append((x, z, yaw))
        nodos = list(PUERTA)
        for piezas in lineas.values():
            x0, z0, yaw = piezas[0]
            ux, uz = math.cos(math.radians(yaw)), -math.sin(math.radians(yaw))
            x1, z1 = piezas[-1][0] + ux * 1.4, piezas[-1][1] + uz * 1.4
            obstaculos.append(((x0, z0), (x1, z1)))
            for (px, pz), s in (((x0, z0), -1), ((x1, z1), 1)):        # las dos puntas, a cada lado
                for lado in (1, -1):
                    nodos.append(((px + ux * s * 1.5 - uz * lado * 1.3, pz + uz * s * 1.5 + ux * lado * 1.3),
                                  "rodea la valla"))
        for x in (-36.0, 36.0):                                         # los extremos de la muralla
            for dx in (-1.6, 1.6):
                nodos.append(((x + dx, -8.4), "rodea la muralla"))
        for r in mundo.colisiones:                  # casas y puestos de la aldea: sus 4 paredes y sus esquinas
            if r[0] != "r" or not (1.2 < r[3] - r[1] < 12 and 1.2 < r[4] - r[2] < 12):
                continue
            if abs(r[1] + r[3]) / 2 > 45 or abs(r[2] + r[4]) / 2 > 45:      # los lugares de trabajo, lejos
                continue
            nombre = "rodea la casa" if (r[3] - r[1]) * (r[4] - r[2]) > 20 else "rodea el puesto"
            esquinas = [(r[1], r[2]), (r[3], r[2]), (r[3], r[4]), (r[1], r[4])]
            for k in range(4):
                obstaculos.append((esquinas[k], esquinas[(k + 1) % 4]))
            for (ex, ez), (sx, sz) in zip(esquinas, ((-1, -1), (1, -1), (1, 1), (-1, 1))):
                nodos.append(((ex + sx * 1.2, ez + sz * 1.2), nombre))
        # cada obstáculo con su caja (para descartar rápido los que quedan lejos)
        self.obstaculos = [(a, b, (min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])))
                           for a, b in obstaculos]
        libre = lambda p: mundo.resolver(p[0], p[1], 0.75) == p
        for s in (-1, 1):                                               # sus esquinas de afuera (entre los árboles)
            esquina = next((p for p in ((s * 37.6, -31.6), (s * 38.4, -32.4), (s * 37.4, -32.9), (s * 38.9, -31.4))
                            if libre(p)), None)
            if esquina:
                nodos.append((esquina, "rodea la muralla"))
        # solo los puntos donde se puede estar (no dentro de una pared ni entre la muralla y una valla); si uno
        # toca una casa o un árbol, se corre un poco
        self.nodos = []
        for p, nombre in nodos:
            q = mundo.resolver(p[0], p[1], 0.75)
            if libre(q) and math.hypot(q[0] - p[0], q[1] - p[1]) < 1.2:
                self.nodos.append((q, nombre))
        n = len(self.nodos)
        inf = float("inf")
        p = [q for q, _ in self.nodos]
        self.dist = [[0.0] * n for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                self.dist[i][j] = self.dist[j][i] = self._largo(p[i], p[j]) if self._libre(p[i], p[j]) else inf
        self.sig = [[j for j in range(n)] for _ in range(n)]       # siguiente punto del camino de i a j
        for k in range(n):                                  # Floyd-Warshall: el camino más corto entre dos puntos
            fila_k = self.dist[k]
            for i in range(n):
                dik = self.dist[i][k]
                if dik == inf:
                    continue
                fila_i, sig_i = self.dist[i], self.sig[i]
                for j in range(n):
                    if dik + fila_k[j] < fila_i[j]:
                        fila_i[j] = dik + fila_k[j]
                        sig_i[j] = sig_i[k]
        self._memo = {}

    @staticmethod
    def _largo(a, b):
        return math.hypot(a[0] - b[0], a[1] - b[1])

    def _libre(self, a, b):
        x0, x1 = min(a[0], b[0]), max(a[0], b[0])
        z0, z1 = min(a[1], b[1]), max(a[1], b[1])
        for c, d, (cx0, cx1, cz0, cz1) in self.obstaculos:
            if cx0 <= x1 and x0 <= cx1 and cz0 <= z1 and z0 <= cz1 and _cruza(a, b, c, d):
                return False
        return True

    def paso(self, desde, hacia):
        """(x, z, nombre) del primer punto del rodeo, o None si se puede ir derecho."""
        clave = (round(desde[0] * 2), round(desde[1] * 2), round(hacia[0] * 2), round(hacia[1] * 2))
        if clave in self._memo:
            return self._memo[clave]
        if len(self._memo) > 400:
            self._memo.clear()
        r = None
        if not self._libre(desde, hacia):
            ves = [(i, self._largo(desde, p)) for i, (p, _) in enumerate(self.nodos) if self._libre(desde, p)]
            llegan = [(j, self._largo(p, hacia)) for j, (p, _) in enumerate(self.nodos) if self._libre(p, hacia)]
            mejor = None
            for i, di in ves:
                for j, dj in llegan:
                    total = di + self.dist[i][j] + dj
                    if mejor is None or total < mejor[0]:
                        mejor = (total, i, j)
            if mejor:
                _, i, j = mejor
                while i != j and self._largo(desde, self.nodos[i][0]) < LLEGADO:   # ya está ahí: el siguiente
                    i = self.sig[i][j]
                (x, z), nombre = self.nodos[i]
                if self._largo(desde, (x, z)) < LLEGADO:            # en el último punto: ya se ve el destino
                    x, z = hacia
                if any(_cruza(desde, hacia, a, b) for a, b in MURALLA[:2]):     # lo que importa es la puerta
                    nombre = PUERTA[0][1]
                r = (x, z, nombre)
        self._memo[clave] = r
        return r
