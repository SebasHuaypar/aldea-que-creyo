"""Personaje base y accesorios, en partes separadas para animarlas desde el código.

Torso y cabeza se exportan en sus posiciones finales (pies en el origen).
Brazo y pierna se exportan con el pivote (hombro / cadera) en el origen y cuelgan hacia -Z.
Los materiales 'ropa', 'pantalon', 'piel' y 'pelo' se tiñen desde el juego.
"""
import math
from ayudas import caja, cilindro, cono, esfera, segmento, toro, cerrar


def torso():
    caja((0, 0, 1.05), (0.58, 0.34, 0.54), "ropa", bisel=0.035)
    caja((0, 0, 0.84), (0.595, 0.355, 0.12), "cinto", bisel=0.015)
    caja((0, -0.18, 0.84), (0.14, 0.03, 0.10), "hebilla")
    caja((0, 0, 1.33), (0.34, 0.22, 0.06), "blanco", bisel=0.015)          # cuello de camisa
    caja((-0.15, -0.18, 1.0), (0.17, 0.02, 0.15), "ropa", bisel=0.01)      # bolsillo
    caja((0, 0.19, 1.05), (0.4, 0.08, 0.4), "cinto", bisel=0.02)           # mochilita
    cerrar("personaje_torso")


def cabeza():
    caja((0, 0, 1.57), (0.50, 0.48, 0.50), "piel", bisel=0.05)
    caja((0, -0.255, 1.52), (0.07, 0.06, 0.10), "piel")                    # nariz
    for sx in (-1, 1):
        caja((sx * 0.105, -0.246, 1.61), (0.10, 0.02, 0.085), "blanco")    # ojo
        caja((sx * 0.105, -0.254, 1.605), (0.05, 0.02, 0.06), "ojo")       # pupila
        caja((sx * 0.105, -0.25, 1.69), (0.11, 0.02, 0.025), "pelo")       # ceja
        caja((sx * 0.265, 0, 1.55), (0.04, 0.10, 0.12), "piel")            # oreja
        caja((sx * 0.255, -0.07, 1.7), (0.03, 0.20, 0.12), "pelo")         # patilla
    caja((0, -0.248, 1.45), (0.10, 0.02, 0.025), "boca")
    caja((0, 0.0, 1.79), (0.53, 0.51, 0.16), "pelo", bisel=0.04)           # tapa
    caja((0, 0.17, 1.6), (0.53, 0.17, 0.50), "pelo", bisel=0.03)           # nuca
    caja((0, -0.22, 1.72), (0.53, 0.07, 0.09), "pelo")                     # flequillo
    caja((-0.12, -0.235, 1.665), (0.20, 0.05, 0.05), "pelo")
    cerrar("personaje_cabeza")


def brazo():
    caja((0, 0, -0.21), (0.17, 0.17, 0.50), "ropa", bisel=0.02)
    caja((0, 0, -0.46), (0.185, 0.185, 0.04), "cinto")                     # puño
    caja((0, -0.005, -0.53), (0.15, 0.15, 0.12), "piel", bisel=0.02)
    cerrar("personaje_brazo")


def pierna():
    caja((0, 0, -0.32), (0.22, 0.24, 0.64), "pantalon", bisel=0.02)
    caja((0, -0.04, -0.71), (0.24, 0.34, 0.16), "zapato", bisel=0.03)
    cerrar("personaje_pierna")


def accesorios():
    """Se colocan sobre el personaje en su posición final. 'tela' se tiñe desde el juego."""
    # sombrero de copa (comerciante)
    cilindro((0, 0, 1.83), 0.44, 0.05, 12, "copa")
    cilindro((0, 0, 1.87), 0.26, 0.30, 12, "copa")
    cilindro((0, 0, 1.87), 0.268, 0.07, 12, "dorado")
    cerrar("acc_copa")
    # gorra de detective
    caja((0, 0, 1.86), (0.58, 0.56, 0.14), "gorra", bisel=0.04)
    caja((0, -0.36, 1.80), (0.44, 0.22, 0.04), "gorra")
    cilindro((0, 0, 1.92), 0.05, 0.04, 8, "dorado")
    cerrar("acc_gorra")
    # sombrero de paja (granjero)
    cilindro((0, 0, 1.82), 0.56, 0.03, 12, "paja")
    cilindro((0, 0, 1.84), 0.27, 0.2, 12, "paja")
    cilindro((0, 0, 1.85), 0.278, 0.05, 12, "marco")
    cerrar("acc_paja")
    # gorro de lana con pompón
    caja((0, 0, 1.86), (0.56, 0.54, 0.2), "tela", bisel=0.05)
    caja((0, 0, 1.78), (0.58, 0.56, 0.06), "blanco")
    esfera((0, 0, 2.02), 0.08, "blanco", sub=1)
    cerrar("acc_gorro")
    # pañuelo en la cabeza
    caja((0, 0.0, 1.82), (0.55, 0.53, 0.12), "tela", bisel=0.03)
    caja((0, 0.3, 1.72), (0.16, 0.12, 0.22), "tela")
    cerrar("acc_panuelo")
    # pelo largo (por detrás y a los lados)
    caja((0, 0.2, 1.5), (0.5, 0.12, 0.78), "pelo", bisel=0.03)
    for sx in (-1, 1):
        caja((sx * 0.26, 0.05, 1.45), (0.07, 0.3, 0.55), "pelo")
    cerrar("acc_pelo_largo")
    # barba y bigote
    caja((0, -0.26, 1.38), (0.38, 0.07, 0.2), "pelo", bisel=0.02)
    caja((0, -0.265, 1.47), (0.3, 0.05, 0.05), "pelo")
    cerrar("acc_barba")
    # falda
    cono((0, 0, 0.3), 0.52, 0.62, 10, "pantalon", radio_arriba=0.33)
    cerrar("acc_falda")
    # delantal
    caja((0, -0.19, 0.98), (0.44, 0.03, 0.72), "tela", bisel=0.01)
    caja((0, -0.19, 1.28), (0.2, 0.03, 0.1), "tela")
    caja((0, 0.0, 0.9), (0.6, 0.36, 0.04), "tela")
    cerrar("acc_delantal")
    # gabardina (solapas y faldones)
    caja((0, 0, 0.6), (0.64, 0.4, 0.6), "tela", bisel=0.03)
    caja((0, 0, 1.4), (0.42, 0.28, 0.12), "tela", bisel=0.02)
    for sx in (-1, 1):
        caja((sx * 0.12, -0.19, 1.15), (0.1, 0.04, 0.34), "tela")
    cerrar("acc_abrigo")
    # bufanda
    cilindro((0, 0, 1.27), 0.31, 0.12, 8, "tela")
    caja((0.12, -0.2, 1.02), (0.12, 0.04, 0.4), "tela")
    cerrar("acc_bufanda")
    # lupa (se sostiene con la mano derecha)
    segmento((0, 0, 0), (0, -0.32, 0.02), 0.022, 0.022, "marco", lados=5)
    toro((0, -0.5, 0.02), 0.17, 0.025, "dorado", rot=(math.pi / 2, 0, 0))
    cilindro((0, -0.5, 0.02), 0.16, 0.012, 12, "vidrio", rot=(math.pi / 2, 0, 0))
    cerrar("acc_lupa")
    # bastón (mano izquierda)
    segmento((0, 0, -0.62), (0, 0, 0.42), 0.03, 0.03, "marco", lados=5)
    toro((0, -0.08, 0.45), 0.08, 0.025, "marco", rot=(0, math.pi / 2, 0))
    cerrar("acc_baston")


def todo():
    torso()
    cabeza()
    brazo()
    pierna()
    accesorios()
