"""Relieve del terreno (matemática pura: lo usan el motor y el script de Blender del mapa)."""
import math

LADO = 100                     # el mapa mide 2*LADO x 2*LADO metros
# lugares de trabajo fuera de la aldea: (x, z, radio plano)
SITIOS = {
    "aserradero": (-68.0, 6.0, 15.0),
    "cantera": (68.0, 8.0, 15.0),
    "campo": (-8.0, 66.0, 18.0),
    "lago": (34.0, 68.0, 20.0),
}
LAGO = (34.0, 68.0, 13.0)      # centro y radio de agua
NIVEL_AGUA = -0.55


def suave(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def altura(x, z):
    d = max(abs(x), abs(z))
    ondas = 2.0 * math.sin(x * 0.11 + 1.0) * math.cos(z * 0.09) + 1.1 * math.sin(x * 0.23 + z * 0.17)
    h = suave(28, 48, d) * ondas
    for (cx, cz, r) in SITIOS.values():          # explanadas para trabajar
        h *= suave(r * 0.6, r * 1.3, math.hypot(x - cx, z - cz))
    lx, lz, lr = LAGO
    dl = math.hypot(x - lx, z - lz)
    h -= 2.3 * (1.0 - suave(lr * 0.45, lr * 1.12, dl))   # cuenca del lago
    return h + suave(80, 100, d) * 9.0 + suave(36, 64, -z) * 4.0
