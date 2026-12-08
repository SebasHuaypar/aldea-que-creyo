"""Árboles (8 tipos), arbusto, roca y objetos del escenario (antorcha, valla, carreta, fogata...)."""
import math
import random
from ayudas import caja, cilindro, cono, esfera, segmento, toro, cerrar


# ----------------------------------------------------------------------------- árboles
def pino(nombre, capas, alto_tronco):
    cilindro((0, 0, -0.3), 0.36, 0.45, 6, "corteza", tile=1.5)
    cilindro((0, 0, -0.3), 0.24, alto_tronco, 6, "corteza", tile=1.5)
    for i, (r, h, z) in enumerate(capas):
        cono((0, 0, z), r, h, 7, "hojas", rot=(0, 0, i * 0.45))
    cerrar(nombre)


def abeto():
    """Abeto ancho y frondoso, con muchas capas."""
    cilindro((0, 0, -0.3), 0.3, 1.2, 6, "corteza", tile=1.5)
    capas = ((2.1, 1.3, 0.7), (1.85, 1.3, 1.5), (1.55, 1.25, 2.3), (1.2, 1.2, 3.1), (0.85, 1.1, 3.9), (0.45, 1.0, 4.6))
    for i, (r, h, z) in enumerate(capas):
        cono((0, 0, z), r, h, 8, "hojas", rot=(0, 0, i * 0.4))
    cerrar("abeto")


def roble():
    """Árbol de hoja ancha: tronco grueso y copa de varias esferas."""
    cilindro((0, 0, -0.3), 0.55, 0.5, 8, "corteza", tile=1.5)
    cilindro((0, 0, -0.3), 0.38, 2.6, 8, "corteza", tile=1.5)
    segmento((0, 0, 2.0), (-0.9, 0.2, 3.1), 0.2, 0.1, "corteza", lados=6)
    segmento((0, 0, 2.2), (0.9, -0.2, 3.2), 0.2, 0.1, "corteza", lados=6)
    for (x, y, z, r) in ((0, 0, 3.7, 1.7), (-1.2, 0.3, 3.1, 1.25), (1.2, -0.2, 3.2, 1.3),
                         (0.2, 1.0, 3.2, 1.1), (-0.2, -1.0, 3.5, 1.15), (0.1, 0.1, 4.6, 1.0)):
        esfera((x, y, z), r, "hojas", sub=1, tile=2.0)
    cerrar("roble")


def abedul():
    cilindro((0, 0, -0.3), 0.17, 4.6, 6, "abedul", tile=1.5)
    segmento((0, 0, 2.6), (0.7, 0.1, 3.8), 0.09, 0.04, "abedul", lados=5)
    segmento((0, 0, 3.2), (-0.65, -0.1, 4.3), 0.09, 0.04, "abedul", lados=5)
    for (x, y, z, r) in ((0, 0, 4.7, 0.95), (0.8, 0.1, 3.9, 0.7), (-0.7, -0.1, 4.2, 0.75),
                         (0.1, 0.5, 5.3, 0.65)):
        esfera((x, y, z), r, "hojas", sub=1, tile=2.0)
    cerrar("abedul")


def arbol_seco():
    """Árbol muerto y retorcido: para el bosque donde acecha la Bestia."""
    segmento((0, 0, -0.3), (0.15, 0.05, 1.6), 0.42, 0.28, "corteza", lados=6)
    segmento((0.15, 0.05, 1.6), (-0.1, 0.0, 3.4), 0.28, 0.16, "corteza", lados=6)
    segmento((-0.1, 0.0, 3.4), (0.3, 0.1, 4.7), 0.16, 0.05, "corteza", lados=5)
    ramas = (((0.1, 0.0, 1.9), (1.5, 0.4, 3.0), 0.16),
             ((0.05, 0.0, 2.3), (-1.6, -0.3, 3.3), 0.15),
             ((-0.1, 0.0, 3.0), (1.2, -0.4, 4.2), 0.11),
             ((-0.1, 0.0, 3.6), (-1.1, 0.3, 4.8), 0.1),
             ((0.2, 0.05, 4.2), (0.9, 0.2, 5.4), 0.07))
    for (a, b, r) in ramas:
        segmento(a, b, r, 0.03, "corteza", lados=5)
        mx, my, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2
        segmento((mx, my, mz), (mx + (b[0] - a[0]) * 0.5, my + 0.3, mz + 0.9), r * 0.5, 0.02, "corteza", lados=4)
    cerrar("arbol_seco")


def manzano():
    cilindro((0, 0, -0.3), 0.4, 0.4, 8, "corteza", tile=1.5)
    cilindro((0, 0, -0.3), 0.26, 1.9, 8, "corteza", tile=1.5)
    for (x, y, z, r) in ((0, 0, 2.7, 1.3), (-0.9, 0.2, 2.3, 0.95), (0.9, -0.2, 2.4, 1.0), (0.1, 0.8, 2.3, 0.85)):
        esfera((x, y, z), r, "hojas", sub=1, tile=2.0)
    random.seed(3)
    for _ in range(14):
        a = random.uniform(0, 6.28)
        r = random.uniform(0.9, 1.35)
        esfera((math.cos(a) * r, math.sin(a) * r, random.uniform(2.0, 3.0)), 0.11, "flor_roja", sub=1)
    cerrar("manzano")


def tocon():
    cilindro((0, 0, -0.1), 0.52, 0.6, 8, "corteza", tile=1.2)
    cilindro((0, 0, 0.5), 0.46, 0.04, 8, "madera", tile=1.0)
    segmento((0.35, -0.25, 0.4), (0.35, -0.25, 0.56), 0.05, 0.045, "blanco", lados=5)
    cono((0.35, -0.25, 0.56), 0.15, 0.1, 6, "flor_roja", radio_arriba=0.03)
    cerrar("tocon")


# ----------------------------------------------------------------------------- vegetación menor
def arbusto():
    esfera((0, 0, 0.38), 0.7, "hojas", esc=(1, 1, 0.75), sub=1, tile=1.0)
    esfera((0.5, 0.2, 0.28), 0.45, "hojas", esc=(1, 1, 0.8), sub=1, tile=1.0)
    for k in range(8):
        a = k * 0.8 + 0.3
        r = 0.6 + (k % 3) * 0.05
        esfera((math.cos(a) * r * 0.9, math.sin(a) * r * 0.9, 0.5 + 0.12 * (k % 3)), 0.075,
               "flor" if k % 2 else "flor_roja", sub=1)
    cerrar("arbusto")


def roca():
    random.seed(5)
    o = esfera((0, 0, 0.3), 0.7, "piedra", esc=(1.0, 0.85, 0.6), sub=1, tile=1.2)
    for v in o.data.vertices:
        v.co.x *= 0.85 + 0.3 * random.random()
        v.co.y *= 0.85 + 0.3 * random.random()
        v.co.z *= 0.9 + 0.2 * random.random()
    cerrar("roca")


# ----------------------------------------------------------------------------- objetos del escenario
def antorcha():
    cilindro((0, 0, -0.2), 0.08, 2.05, 6, "corteza", tile=1.0)
    cono((0, 0, 1.8), 0.11, 0.32, 8, "hierro", radio_arriba=0.2)
    cilindro((0, 0, 1.76), 0.14, 0.05, 8, "hierro")
    cerrar("antorcha")


def valla():
    """Un poste y los dos travesaños hacia +X (1.4 m). Se repite en el juego."""
    cilindro((0, 0, -0.1), 0.1, 1.35, 6, "corteza", tile=1.0)
    for z in (0.5, 0.95):
        caja((0.7, 0, z), (1.4, 0.08, 0.09), "corteza", tile=1.0)
    cerrar("valla")


def caja_madera():
    caja((0, 0, 0.45), (0.9, 0.9, 0.9), "madera", tile=1.2, bisel=0.03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            caja((sx * 0.43, sy * 0.43, 0.46), (0.1, 0.1, 0.92), "corteza", tile=1.0)
    caja((0, 0, 0.9), (0.94, 0.94, 0.04), "corteza", tile=1.0)
    cerrar("caja")


def barril():
    cilindro((0, 0, 0), 0.4, 0.95, 8, "corteza", tile=1.2)
    for z in (0.18, 0.7):
        cilindro((0, 0, z), 0.415, 0.06, 8, "hierro")
    cerrar("barril")


def carreta():
    caja((0, 0, 0.75), (1.5, 2.6, 0.12), "madera", tile=1.5)
    for sx in (-1, 1):
        caja((sx * 0.75, 0, 1.05), (0.1, 2.6, 0.5), "madera", tile=1.5)
        toro((sx * 0.95, 0.3, 0.55), 0.55, 0.06, "corteza", rot=(0, math.pi / 2, 0))
        cilindro((sx * 0.95, 0.3, 0.55), 0.1, 0.14, 8, "marco", rot=(0, math.pi / 2, 0))
        for a in (0.0, 0.79, 1.57, 2.36):
            caja((sx * 0.95, 0.3, 0.55), (0.06, 1.0, 0.07), "corteza", rot=(a, 0, 0))
    caja((0, 1.3, 1.0), (1.5, 0.1, 0.5), "madera", tile=1.5)
    caja((0, -1.3, 1.0), (1.5, 0.1, 0.5), "madera", tile=1.5)
    for sx in (-0.35, 0.35):
        segmento((sx, -1.3, 0.8), (sx, -3.3, 0.9), 0.06, 0.05, "corteza", lados=5)
    for (x, y) in ((-0.3, 0.5), (0.3, -0.3), (0.0, 0.1)):
        caja((x, y, 1.15), (0.55, 0.6, 0.55), "paja", tile=1.0)
    cerrar("carreta")


def pajar():
    cilindro((0, 0, 0), 1.0, 1.3, 10, "paja", tile=1.5)
    cono((0, 0, 1.3), 1.15, 1.0, 10, "paja", tile=1.5)
    cerrar("pajar")


def banco():
    caja((0, 0, 0.5), (1.7, 0.5, 0.09), "madera", tile=1.2)
    caja((0, 0.22, 0.95), (1.7, 0.08, 0.5), "madera", tile=1.2)
    for sx in (-0.7, 0.7):
        caja((sx, 0, 0.25), (0.1, 0.45, 0.5), "corteza", tile=1.0)
        caja((sx, 0.22, 0.75), (0.1, 0.1, 1.0), "corteza", tile=1.0)
    cerrar("banco")


def cartel():
    cilindro((0, 0, -0.2), 0.1, 2.5, 6, "corteza", tile=1.0)
    caja((0.45, -0.1, 2.0), (1.1, 0.08, 0.34), "madera", rot=(0, 0.08, 0), tile=1.0)
    caja((-0.4, -0.1, 1.55), (1.0, 0.08, 0.34), "madera", rot=(0, -0.1, 0), tile=1.0)
    for z in (2.0, 1.55):
        cilindro((0, -0.12, z - 0.02), 0.045, 0.05, 6, "hierro", rot=(math.pi / 2, 0, 0))
    cerrar("cartel")


def fogata():
    for k in range(8):
        a = k * math.pi / 4
        esfera((math.cos(a) * 0.65, math.sin(a) * 0.65, 0.12), 0.2, "piedra", esc=(1, 1, 0.8), sub=1, tile=1.0)
    for a in (0.0, 1.05, 2.1):
        segmento((math.cos(a) * 0.5, math.sin(a) * 0.5, 0.18), (-math.cos(a) * 0.5, -math.sin(a) * 0.5, 0.3),
                 0.09, 0.09, "corteza", lados=6)
    cerrar("fogata")


def espantapajaros():
    cilindro((0, 0, -0.2), 0.07, 2.5, 6, "corteza", tile=1.0)
    caja((0, 0, 1.75), (1.7, 0.1, 0.1), "corteza", tile=1.0)
    caja((0, 0, 1.4), (0.5, 0.3, 0.7), "ropa", tile=1.0, bisel=0.03)
    esfera((0, 0, 2.05), 0.26, "paja", sub=1, tile=1.0)
    cono((0, 0, 2.2), 0.4, 0.06, 8, "gorra", radio_arriba=0.38)
    cilindro((0, 0, 2.24), 0.24, 0.3, 8, "gorra")
    for s in (-1, 1):
        cono((s * 0.95, 0, 1.7), 0.1, 0.35, 5, "paja", rot=(0, s * 1.57, 0))
        cono((s * 0.2, 0, 0.95), 0.12, 0.35, 5, "paja", rot=(math.pi, 0, 0))
    cerrar("espantapajaros")


def todo():
    pino("pino_a", ((1.65, 1.9, 1.1), (1.3, 1.7, 2.3), (0.9, 1.5, 3.4), (0.45, 1.1, 4.4)), 1.9)
    pino("pino_b", ((1.25, 2.2, 1.5), (1.0, 2.0, 3.0), (0.75, 1.8, 4.4), (0.45, 1.4, 5.7)), 2.4)
    abeto()
    roble()
    abedul()
    arbol_seco()
    manzano()
    tocon()
    arbusto()
    roca()
    antorcha()
    valla()
    caja_madera()
    barril()
    carreta()
    pajar()
    banco()
    cartel()
    fogata()
    espantapajaros()
