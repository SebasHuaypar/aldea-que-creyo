"""Lugares de trabajo fuera de la aldea: campo de cultivo, aserradero, cantera y muelle."""
import math
import random
from ayudas import caja, cilindro, cono, esfera, segmento, toro, cerrar


def campo_surcos():
    """Huerto de 20 x 13 m con surcos y plantas."""
    caja((0, 0, 0.02), (20, 13, 0.04), "tierra", tile=3.0)
    rng = random.Random(4)
    for k in range(9):
        y = -5.4 + k * 1.35
        caja((0, y, 0.12), (18.4, 0.7, 0.22), "barro", tile=2.0)
        for i in range(14):
            x = -8.6 + i * 1.32
            esfera((x + rng.uniform(-0.1, 0.1), y, 0.34), 0.2 + rng.uniform(0, 0.08), "verde" if k % 3 else "naranja",
                   esc=(1, 1, 1.2), sub=1)
    cerrar("campo_surcos")


def aserradero():
    """Cobertizo abierto con mesa de sierra, tocones y pilas de troncos."""
    caja((0, 0, 0.1), (7.5, 5.0, 0.2), "madera", tile=2.0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cilindro((sx * 3.4, sy * 2.2, 0.2), 0.14, 3.0, 6, "corteza", tile=1.0)
    caja((0, -0.0, 3.35), (7.9, 5.4, 0.18), "techo", tile=2.0, rot=(0.15, 0, 0))
    caja((0, 0, 0.9), (4.0, 0.7, 0.14), "madera", tile=1.0)                           # mesa de corte
    for sx in (-1.8, 1.8):
        caja((sx, 0, 0.5), (0.2, 0.7, 0.8), "corteza", tile=1.0)
    toro((0.4, -0.45, 1.3), 0.55, 0.04, "hierro", rot=(math.pi / 2, 0, 0), lados=14)  # sierra circular
    caja((0.4, -0.45, 1.3), (0.12, 0.05, 0.12), "oscuro", tile=1.0)
    for k in range(3):                                                                # tronco por cortar
        cilindro((-3.4 + k * 0.01, 0.0, 1.1), 0.3 - k * 0.02, 2.4, 8, "corteza", tile=1.0, rot=(0, math.pi / 2, 0))
    for (x, y) in ((4.6, 2.9), (4.9, 3.4)):                                           # troncos apilados
        for z in range(3):
            for i in range(3 - z):
                cilindro((x - 0.8 * (3 - z) / 2 + i * 0.8 + 0.4, y, 0.3 + z * 0.55), 0.28, 2.8, 8, "corteza",
                         tile=1.0, rot=(math.pi / 2, 0, 0))
    cilindro((-4.8, -3.0, 0), 0.5, 0.7, 8, "corteza", tile=1.0)                      # tocón de hachar
    segmento((-4.8, -3.0, 0.7), (-4.55, -2.8, 1.35), 0.04, 0.03, "madera", lados=5)
    caja((-4.55, -2.75, 1.4), (0.35, 0.06, 0.2), "hierro", tile=1.0)
    cerrar("aserradero")


def cantera():
    """Pozo de piedra con entrada de mina, rocas y una vagoneta."""
    rng = random.Random(8)
    for (x, y, r) in ((-5, 4, 2.4), (-2, 5.5, 2.9), (2, 5, 3.2), (6, 4, 2.6), (-7, 1.5, 2.0), (8, 1.5, 2.1)):
        esfera((x, y, r * 0.55), r, "piedra", esc=(1, 1, 0.78), sub=1, tile=2.5)
    caja((0, 3.1, 1.2), (4.2, 0.5, 2.4), "oscuro", tile=1.0)                           # boca de la mina
    for sx in (-1, 1):
        cilindro((sx * 2.2, 2.7, 0), 0.2, 2.8, 6, "corteza", tile=1.0)
    caja((0, 2.7, 2.7), (4.8, 0.4, 0.4), "corteza", tile=1.0)
    for i in range(7):                                                                 # rieles
        caja((0, 1.9 - i * 0.9, 0.04), (1.0, 0.1, 0.05), "hierro", tile=1.0)
    for sx in (-0.4, 0.4):
        caja((sx, -1.0, 0.1), (0.07, 7.0, 0.07), "hierro", tile=1.0)
    caja((0, -2.2, 0.7), (1.3, 1.6, 0.55), "madera", tile=1.0, bisel=0.03)             # vagoneta
    for k in range(4):
        esfera((rng.uniform(-0.4, 0.4), -2.2 + rng.uniform(-0.5, 0.5), 1.15), 0.22, "piedra", sub=1, tile=1.0)
    for sx in (-0.55, 0.55):
        for sy in (-2.7, -1.7):
            cilindro((sx, sy, 0.22), 0.2, 0.08, 8, "hierro", tile=1.0, rot=(0, math.pi / 2, 0))
    # pilas de piedra cortada
    for k in range(3):
        for i in range(3 - k):
            caja((4.5 - (3 - k) * 0.4 + i * 0.85, -2.5, 0.3 + k * 0.55), (0.8, 0.8, 0.5), "piedra", tile=1.0, bisel=0.03)
    cerrar("cantera")


def muelle():
    """Embarcadero de madera con barca (el origen está en la orilla)."""
    caja((0, -3.5, 0.65), (2.0, 7.0, 0.14), "madera", tile=1.2)
    for k in range(4):
        for sx in (-1.0, 1.0):
            cilindro((sx, -0.6 - k * 1.8, -0.7), 0.1, 1.55, 6, "corteza", tile=1.0)
    caja((1.8, -4.2, 0.0), (1.3, 2.8, 0.3), "madera", tile=1.5, bisel=0.05, rot=(0, 0, 0.1))      # barca
    caja((1.8, -4.2, 0.2), (1.1, 2.6, 0.05), "marco", tile=1.5)
    caja((1.8, -5.3, 0.45), (0.9, 0.12, 0.3), "madera", tile=1.0)
    for sy in (-1.5, -4.0, -6.2):
        caja((0.3, sy, 0.0), (0.0001, 0.0001, 0.0001), "madera", tile=1.0)
    cerrar("muelle")


def todo():
    campo_surcos()
    aserradero()
    cantera()
    muelle()
