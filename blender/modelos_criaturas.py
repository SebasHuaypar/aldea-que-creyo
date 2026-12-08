"""La Bestia (silueta con astas de ramas) y el encapuchado que cobra la deuda."""
import math
from ayudas import caja, cono, esfera, segmento, cerrar


def bestia():
    M = "bestia"
    esfera((0, 0.2, 4.4), 1.0, M, esc=(0.85, 0.7, 1.35), sub=2)              # pecho
    esfera((0, 0.55, 2.9), 0.85, M, esc=(0.9, 0.8, 0.8), sub=2)              # cadera
    segmento((0, -0.3, 4.9), (0, -0.9, 5.7), 0.45, 0.32, M, lados=8)          # cuello
    esfera((0, -1.2, 5.95), 0.62, M, esc=(0.8, 1.2, 0.85), sub=2)             # cabeza
    segmento((0, -1.5, 5.85), (0, -2.5, 5.7), 0.34, 0.14, M, lados=8)         # hocico
    for s in (-1, 1):
        segmento((s * 0.3, -1.0, 6.4), (s * 0.5, -1.0, 7.0), 0.16, 0.0, M, lados=5)   # orejas
        esfera((s * 0.28, -1.65, 6.05), 0.1, "brillo", sub=1)                          # ojos
        # astas: tronco principal y ramas, como ramas de árbol
        base = (s * 0.32, -1.0, 6.5)
        punta = (s * 1.5, -1.1, 9.0)
        segmento(base, punta, 0.13, 0.04, M, lados=5)
        for t, giro, largo in ((0.35, 0.9, 1.5), (0.6, 0.8, 1.4), (0.82, 0.7, 1.0)):
            px = base[0] + (punta[0] - base[0]) * t
            pz = base[2] + (punta[2] - base[2]) * t
            segmento((px, -1.05, pz), (px + s * giro * largo, -1.2, pz + largo * 0.7), 0.07, 0.0, M, lados=5)
        # brazos largos con garras
        hombro = (s * 1.05, 0.0, 5.0)
        codo = (s * 1.55, -0.4, 3.4)
        mano = (s * 1.6, -1.0, 1.9)
        segmento(hombro, codo, 0.34, 0.26, M, lados=7)
        segmento(codo, mano, 0.26, 0.16, M, lados=7)
        for k in (-1, 0, 1):
            segmento(mano, (mano[0] + k * 0.28, mano[1] - 0.45, mano[2] - 0.85), 0.08, 0.0, M, lados=4)
        # patas
        cadera = (s * 0.5, 0.5, 2.9)
        rodilla = (s * 0.75, 0.15, 1.6)
        pie = (s * 0.65, -0.3, 0.2)
        segmento(cadera, rodilla, 0.5, 0.32, M, lados=7)
        segmento(rodilla, pie, 0.32, 0.2, M, lados=7)
        caja((s * 0.65, -0.55, 0.1), (0.5, 0.95, 0.2), M)
    segmento((0, 0.9, 2.8), (0, 2.7, 1.1), 0.36, 0.04, M, lados=6)           # cola
    cerrar("bestia")


def encapuchado():
    cono((0, 0, 0), 0.75, 1.7, 10, "capa", radio_arriba=0.28)                  # túnica
    esfera((0, 0, 1.55), 0.42, "capa", esc=(1.25, 0.85, 0.6), sub=1)           # hombros
    cono((0, 0, 1.45), 0.42, 0.9, 8, "capa", radio_arriba=0.05)                # capucha
    esfera((0, -0.2, 1.72), 0.2, "oscuro", esc=(0.9, 0.6, 1.0), sub=1)         # cara en sombra
    for s in (-1, 1):
        esfera((s * 0.075, -0.33, 1.76), 0.035, "brillo", sub=1)                # ojos
    segmento((0.42, -0.05, 1.45), (0.5, -0.75, 1.15), 0.19, 0.14, "capa", lados=6)   # brazo con libro
    caja((0.5, -0.95, 1.15), (0.5, 0.09, 0.65), "marco", rot=(0, 0.3, 0))
    caja((0.5, -0.99, 1.15), (0.44, 0.04, 0.58), "papel", rot=(0, 0.3, 0))
    segmento((-0.42, -0.05, 1.45), (-0.5, -0.4, 0.95), 0.19, 0.14, "capa", lados=6)
    cerrar("encapuchado")


def todo():
    bestia()
    encapuchado()
