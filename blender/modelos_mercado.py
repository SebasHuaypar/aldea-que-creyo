"""Mercado: puestos de venta con distintas mercancías. Se arman sobre un mismo esqueleto.

Tamaño de un puesto: 3.4 (ancho X) x 2.4 (fondo Y); el cliente está en -Y (frente).
"""
import math
from ayudas import caja, cilindro, cono, esfera, segmento, cerrar

ANCHO, FONDO = 3.4, 2.4


def esqueleto(toldo_a="tela", toldo_b="blanco"):
    """Plataforma, postes, mostrador y toldo a rayas inclinado hacia el cliente."""
    caja((0, 0, 0.06), (ANCHO, FONDO, 0.12), "madera", tile=1.5)
    for sx in (-1, 1):
        for sy, alto in ((-1, 2.3), (1, 2.6)):
            cilindro((sx * (ANCHO / 2 - 0.1), sy * (FONDO / 2 - 0.12), 0.1), 0.07, alto, 6, "corteza", tile=1.0)
    caja((0, -FONDO / 2 + 0.3, 0.55), (ANCHO - 0.1, 0.6, 0.9), "madera", tile=1.5)       # mostrador
    caja((0, -FONDO / 2 + 0.3, 1.03), (ANCHO + 0.06, 0.7, 0.08), "marco", tile=1.5)
    caja((0, FONDO / 2 - 0.05, 1.3), (ANCHO - 0.1, 0.08, 2.4), "madera", tile=1.5)         # pared de fondo
    caja((0, FONDO / 2 - 0.32, 0.45), (ANCHO - 0.5, 0.5, 0.7), "madera", tile=1.5, bisel=0.02)  # estante de atrás
    # toldo: tiras alternadas
    n = 6
    ancho_t = ANCHO / n
    inclinacion = math.radians(18)
    for i in range(n):
        x = -ANCHO / 2 + ancho_t * (i + 0.5)
        caja((x, -0.15, 2.45), (ancho_t, FONDO + 0.7, 0.07), toldo_a if i % 2 == 0 else toldo_b,
             rot=(inclinacion, 0, 0), tile=1.0)
        caja((x, -FONDO / 2 - 0.42, 2.12), (ancho_t, 0.07, 0.3), toldo_a if i % 2 == 0 else toldo_b, tile=1.0)


def cajon(x, y, z, mat, ancho=0.9, fondo=0.55):
    caja((x, y, z), (ancho, fondo, 0.2), "madera", tile=1.0)
    for dx in (-1, 1):
        caja((x + dx * ancho / 2, y, z + 0.1), (0.04, fondo, 0.18), "marco", tile=1.0)


def pila_esferas(cx, cy, z0, mat, r=0.11, filas=3):
    for fila in range(filas):
        for i in range(filas - fila):
            for j in range(filas - fila):
                esfera((cx + (i - (filas - fila - 1) / 2) * r * 2, cy + (j - (filas - fila - 1) / 2) * r * 2,
                        z0 + r + fila * r * 1.6), r, mat, sub=1)


def puesto_fruta():
    esqueleto("tela", "blanco")
    z = 1.07
    for i, (mat, x) in enumerate((("flor_roja", -1.0), ("naranja", 0.0), ("verde", 1.0))):
        cajon(x, -FONDO / 2 + 0.3, z + 0.1, mat)
        pila_esferas(x, -FONDO / 2 + 0.3, z + 0.2, mat, r=0.11, filas=3)
    for x in (-1.1, 0.0, 1.1):                                              # cestos en el suelo
        cilindro((x, 0.2, 0.12), 0.3, 0.35, 8, "paja", tile=1.0)
        pila_esferas(x, 0.2, 0.47, "naranja" if x else "flor_roja", r=0.1, filas=2)
    cerrar("puesto_fruta")


def puesto_pan():
    esqueleto("naranja", "blanco")
    z = 1.07
    for x in (-1.0, 0.0, 1.0):
        caja((x, -FONDO / 2 + 0.3, z + 0.03), (0.8, 0.5, 0.06), "paja", tile=1.0)
        for k in range(3):
            esfera((x - 0.25 + k * 0.25, -FONDO / 2 + 0.3, z + 0.14), 0.12, "pan", esc=(1.6, 1.0, 0.8), sub=1)
    for k, x in enumerate((-1.2, -0.4, 0.4, 1.2)):                          # baguettes de pie en estante
        caja((x, FONDO / 2 - 0.3, 1.0), (0.12, 0.12, 0.9), "pan", rot=(0, 0.25, 0), tile=1.0)
    cilindro((1.2, 0.2, 0.12), 0.35, 0.6, 8, "paja", tile=1.0)
    cerrar("puesto_pan")


def puesto_telas():
    esqueleto("tela_azul", "blanco")
    z = 1.07
    colores = ("tela", "tela_azul", "tela_verde", "naranja", "blanco")
    for i, m in enumerate(colores):
        caja((-1.2 + i * 0.6, -FONDO / 2 + 0.3, z + 0.18), (0.52, 0.5, 0.32), m, tile=1.0, bisel=0.03)
    for i, m in enumerate(("tela", "tela_verde", "tela_azul", "naranja")):    # rollos colgados
        caja((-1.2 + i * 0.8, FONDO / 2 - 0.12, 1.6), (0.5, 0.05, 1.2), m, tile=1.0)
    cilindro((0, FONDO / 2 - 0.15, 2.1), 0.03, 1, 6, "hierro", rot=(0, math.pi / 2, 0)) if False else None
    caja((0, FONDO / 2 - 0.1, 2.25), (ANCHO - 0.3, 0.05, 0.05), "hierro", tile=1.0)
    cerrar("puesto_telas")


def puesto_herramientas():
    esqueleto("tela", "hierro")
    z = 1.07
    for i in range(4):                                                       # martillos
        x = -1.1 + i * 0.35
        caja((x, -FONDO / 2 + 0.3, z + 0.06), (0.05, 0.4, 0.05), "madera", rot=(0, 0, 0.2), tile=1.0)
        caja((x + 0.01, -FONDO / 2 + 0.12, z + 0.1), (0.16, 0.1, 0.1), "hierro", tile=1.0)
    for i in range(3):                                                       # palas/hachas en la pared
        x = 0.3 + i * 0.7
        caja((x, FONDO / 2 - 0.15, 1.4), (0.06, 0.06, 1.3), "madera", tile=1.0)
        caja((x, FONDO / 2 - 0.15, 0.8), (0.3, 0.05, 0.3), "hierro", tile=1.0)
    for x in (-1.1, -0.8):
        cilindro((x, 0.3, 0.12), 0.18, 0.9, 6, "madera", tile=1.0)           # mangos en barril
        cilindro((x, 0.3, 0.12), 0.18, 0.5, 6, "hierro", tile=1.0)
    caja((1.2, 0.2, 0.4), (0.7, 0.45, 0.55), "hierro", tile=1.0)             # yunque
    cerrar("puesto_herramientas")


def puesto_pescado():
    esqueleto("tela_azul", "blanco")
    z = 1.07
    caja((0, -FONDO / 2 + 0.3, z + 0.05), (3.0, 0.52, 0.1), "blanco", tile=1.0)
    for i in range(6):
        esfera((-1.2 + i * 0.48, -FONDO / 2 + 0.3, z + 0.18), 0.2, "pescado", esc=(1.0, 0.45, 0.35), sub=1,
               rot=(0, 0, (i % 3 - 1) * 0.2))
        caja((-1.2 + i * 0.48 - 0.24, -FONDO / 2 + 0.3, z + 0.18), (0.1, 0.02, 0.12), "pescado", tile=1.0)
    for x in (-1.0, 0.0, 1.0):
        cilindro((x, 0.3, 0.12), 0.3, 0.4, 8, "madera", tile=1.0)
        esfera((x, 0.3, 0.5), 0.2, "pescado", esc=(1.2, 0.5, 0.4), sub=1)
    for i in range(5):                                                       # pescados colgando
        caja((-1.2 + i * 0.6, FONDO / 2 - 0.2, 1.6), (0.05, 0.03, 0.5), "pescado", tile=1.0)
    cerrar("puesto_pescado")


def puesto_ceramica():
    esqueleto("ceramica" if False else "tela", "paja")
    z = 1.07
    for i, (x, r) in enumerate(((-1.1, 0.2), (-0.5, 0.15), (0.2, 0.22), (0.9, 0.17))):
        esfera((x, -FONDO / 2 + 0.3, z + r), r, "ceramica", sub=1)
        cilindro((x, -FONDO / 2 + 0.3, z + r * 1.6), r * 0.5, 0.1, 8, "ceramica", tile=1.0)
    for x in (-1.2, -0.4, 0.4, 1.2):
        esfera((x, FONDO / 2 - 0.35, 0.85), 0.2, "ceramica", sub=1)
        esfera((x, FONDO / 2 - 0.35, 1.3), 0.17, "ceramica", sub=1)
    for x, r in ((-1.1, 0.35), (0.0, 0.45), (1.1, 0.3)):                      # tinajas en el suelo
        esfera((x, 0.25, 0.12 + r), r, "ceramica", esc=(1, 1, 1.15), sub=1)
        cilindro((x, 0.25, 0.12 + r * 2.0), r * 0.45, 0.12, 8, "ceramica", tile=1.0)
    cerrar("puesto_ceramica")


def puesto_vacio():
    """El puesto del Comerciante: sin mercancía, polvo y una caja vacía. Por eso necesita las mentiras."""
    esqueleto("tela", "paja")
    caja((0.4, -FONDO / 2 + 0.3, 1.2), (0.7, 0.4, 0.28), "madera", tile=1.0)
    caja((-0.9, 0.2, 0.3), (0.6, 0.5, 0.35), "madera", tile=1.0, rot=(0, 0, 0.3))
    caja((-0.4, 0.5, 0.25), (0.5, 0.5, 0.3), "madera", tile=1.0, rot=(0, 0, -0.2))
    caja((0, FONDO / 2 - 0.12, 1.3), (1.4, 0.04, 0.6), "papel", tile=1.0)       # cartel "se vende"
    cerrar("puesto_vacio")


def mesa_larga():
    caja((0, 0, 0.8), (2.4, 0.9, 0.1), "madera", tile=1.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            caja((sx * 1.1, sy * 0.35, 0.4), (0.1, 0.1, 0.8), "corteza", tile=1.0)
    cerrar("mesa_larga")


def todo():
    puesto_fruta()
    puesto_pan()
    puesto_telas()
    puesto_herramientas()
    puesto_pescado()
    puesto_ceramica()
    puesto_vacio()
    mesa_larga()
