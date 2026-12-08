"""Casas (7 tipos), tienda, pozo, muralla y torre de la puerta.

Las casas tienen la puerta hacia -Y (el frente), origen en el centro de la planta, nivel del suelo z = 0.
Los cimientos bajan 1.6 m para que se hundan en el terreno irregular.
"""
import math
from ayudas import caja, cilindro, cono, esfera, segmento, prisma_triangular, cerrar


def techo_dos_aguas(hw, hd, hp, rh, v, mat="techo", frontones="madera"):
    """Techo con cumbrera a lo largo de Y. hw/hd: media planta, hp: altura de pared, rh: alto del techo, v: alero."""
    th = math.atan2(rh, hw + v)
    largo = math.hypot(hw + v, rh) + 0.12
    for s in (-1, 1):
        nx, nz = s * math.sin(th), math.cos(th)
        caja((s * (hw + v) / 2 + nx * 0.07, 0, hp + rh / 2 + nz * 0.07),
             (largo, 2 * (hd + v), 0.14 if mat == "techo" else 0.2), mat, rot=(0, s * th, 0),
             uv_modo=("pendiente", th, s), tile=3.0)
    caja((0, 0, hp + rh + 0.03), (0.32, 2 * (hd + v) + 0.1, 0.16), "corteza", tile=1.5)
    for y in (-hd, hd):
        prisma_triangular(y, 0.14, hw, hp, rh * 0.9, frontones)


def puerta(hd, ancho=1.1, alto=1.9):
    caja((0, -hd - 0.02, 0.4 + alto / 2), (ancho, 0.08, alto), "puerta")
    caja((-ancho / 2 - 0.07, -hd - 0.04, 0.4 + alto / 2 + 0.05), (0.14, 0.10, alto + 0.2), "marco")
    caja((ancho / 2 + 0.07, -hd - 0.04, 0.4 + alto / 2 + 0.05), (0.14, 0.10, alto + 0.2), "marco")
    caja((0, -hd - 0.04, 0.4 + alto + 0.07), (ancho + 0.28, 0.10, 0.14), "marco")
    caja((ancho / 2 - 0.2, -hd - 0.08, 1.35), (0.07, 0.06, 0.07), "dorado")
    caja((0, -hd - 0.4, 0.2), (ancho + 0.8, 0.8, 0.4), "piedra", tile=1.6)


def ventana_frente(vx, vz, hd, maceta=True, ancho=1.3):
    caja((vx, -hd - 0.03, vz), (ancho, 0.10, 1.05), "marco")
    caja((vx, -hd - 0.07, vz), (ancho - 0.26, 0.08, 0.80), "vidrio")
    caja((vx, -hd - 0.10, vz), (0.07, 0.06, 0.80), "marco")
    caja((vx, -hd - 0.10, vz), (ancho - 0.26, 0.06, 0.07), "marco")
    caja((vx - ancho / 2 - 0.1, -hd - 0.05, vz), (0.28, 0.07, 1.0), "marco")
    caja((vx + ancho / 2 + 0.1, -hd - 0.05, vz), (0.28, 0.07, 1.0), "marco")
    if maceta:
        caja((vx, -hd - 0.2, vz - 0.6), (ancho, 0.30, 0.22), "corteza", tile=1.5)
        caja((vx, -hd - 0.2, vz - 0.45), (ancho - 0.1, 0.24, 0.12), "hojas", tile=1.0)
        for k in range(5):
            esfera((vx - 0.5 + k * 0.25, -hd - 0.2, vz - 0.33), 0.07,
                   "flor" if k % 2 else "flor_roja", sub=1)


def chimenea(x, y, z):
    caja((x, y, z), (0.8, 0.8, 2.2), "piedra", tile=1.6)
    caja((x, y, z + 1.15), (0.95, 0.95, 0.12), "piedra", tile=1.6)


def casa(nombre, w, d, hp, pared="madera", techo="techo", pisos=1, balcon=False,
         con_chimenea=True, rh=None, vuelo=0.7, frente_ventanas=2, cimiento=True):
    hw, hd = w / 2, d / 2
    caja((0, 0, -0.6), (w + 0.4, d + 0.4, 2.0), "piedra")                       # cimiento
    caja((0, 0, (0.4 + hp) / 2), (w, d, hp - 0.4), pared, tile=2.5)              # paredes
    for sx in (-1, 1):
        for sy in (-1, 1):
            caja((sx * hw, sy * hd, hp / 2 + 0.05), (0.34, 0.34, hp + 0.1), "corteza", tile=1.5)
    caja((0, 0, hp - 0.08), (w + 0.16, d + 0.16, 0.16), "corteza", tile=1.5)      # viga
    if pisos == 2:
        caja((0, 0, 2.95), (w + 0.12, d + 0.12, 0.2), "corteza", tile=1.5)       # viga entre pisos
    rh = rh if rh is not None else 1.8 + w * 0.12
    techo_dos_aguas(hw, hd, hp, rh, vuelo, mat=techo)
    if con_chimenea:
        chimenea(hw * 0.45, hd * 0.15, hp + rh * 0.45 + 0.8)
    puerta(hd)
    posiciones = [(-hw * 0.62, 1.85), (hw * 0.62, 1.85)][:frente_ventanas]
    if pisos == 2:
        posiciones += [(-hw * 0.62, 4.55), (0, 4.55), (hw * 0.62, 4.55)]
    for vx, vz in posiciones:
        ventana_frente(vx, vz, hd, maceta=(vz < 3), ancho=1.3 if vz < 3 else 1.1)
    for sx in (-1, 1):
        for sy in (-hd * 0.3, hd * 0.3):
            caja((sx * hw, sy, 1.85), (0.09, 1.2, 1.0), "marco")
            caja((sx * hw, sy, 1.85), (0.11, 0.96, 0.76), "vidrio")
    if balcon:
        # balcón del segundo piso sobre la puerta
        caja((0, -hd - 0.7, 3.0), (w * 0.62, 1.4, 0.16), "madera", tile=2.0)
        for i in range(6):
            px = -w * 0.31 + i * (w * 0.62 / 5)
            caja((px, -hd - 1.35, 3.5), (0.1, 0.1, 0.9), "corteza", tile=1.0)
        caja((0, -hd - 1.35, 3.97), (w * 0.62, 0.12, 0.1), "corteza", tile=1.0)
        for sx in (-1, 1):
            caja((sx * w * 0.31, -hd - 0.7, 3.5), (0.1, 1.3, 0.1), "corteza", tile=1.0)
            caja((sx * w * 0.31, -hd - 1.35, 1.7), (0.18, 0.18, 2.7), "corteza", tile=1.5)
    cerrar(nombre)


def tienda():
    w, d, hp = 9.0, 7.0, 3.3
    hw, hd = w / 2, d / 2
    caja((0, 0, -0.6), (w + 0.4, d + 0.4, 2.0), "piedra")
    caja((0, 0, (0.4 + hp) / 2), (w, d, hp - 0.4), "madera", tile=2.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            caja((sx * hw, sy * hd, hp / 2 + 0.05), (0.34, 0.34, hp + 0.1), "corteza", tile=1.5)
    caja((0, 0, hp - 0.08), (w + 0.16, d + 0.16, 0.16), "corteza", tile=1.5)
    rh = 1.8 + w * 0.12
    techo_dos_aguas(hw, hd, hp, rh, 0.7)
    chimenea(hw * 0.45, hd * 0.15, hp + rh * 0.45 + 0.8)
    puerta(hd)
    for vx in (-hw * 0.62, hw * 0.62):
        ventana_frente(vx, 1.85, hd, maceta=False)
    for sx in (-1, 1):
        for sy in (-hd * 0.3, hd * 0.3):
            caja((sx * hw, sy, 1.85), (0.09, 1.2, 1.0), "marco")
            caja((sx * hw, sy, 1.85), (0.11, 0.96, 0.76), "vidrio")
    # porche, baranda y toldo
    caja((0, -hd - 1.3, 0.25), (w, 2.6, 0.5), "madera", tile=2.0)
    for i in range(7):
        caja((-hw + i * (w / 6), -hd - 2.5, 0.95), (0.16, 0.16, 0.95), "corteza", tile=1.5)
    caja((0, -hd - 2.5, 1.42), (w, 0.2, 0.12), "corteza", tile=1.5)
    for sx in (-1, 1):
        caja((sx * (hw - 0.1), -hd - 2.5, 1.7), (0.22, 0.22, 2.4), "corteza", tile=1.5)
    caja((0, -hd - 1.25, 3.05), (w + 0.4, 2.9, 0.12), "techo", rot=(0.17, 0, 0), tile=3.0)
    # mostrador, cajas, barril
    caja((-hw + 1.9, -hd - 1.9, 0.95), (2.7, 0.6, 0.9), "madera", tile=1.5, bisel=0.02)
    caja((-hw + 1.9, -hd - 1.9, 1.43), (2.8, 0.7, 0.06), "corteza", tile=1.5)
    caja((hw - 1.2, -hd - 1.0, 0.95), (1.0, 1.0, 0.9), "madera", tile=1.2, bisel=0.03)
    caja((hw - 2.0, -hd - 1.5, 0.82), (0.7, 0.7, 0.64), "madera", tile=1.2, bisel=0.03)
    caja((hw - 1.2, -hd - 1.0, 1.65), (0.6, 0.6, 0.5), "madera", tile=1.2, bisel=0.03)
    cilindro((hw - 0.9, -hd - 2.0, 0.5), 0.42, 0.95, 8, "corteza", tile=1.2)
    # cartel dorado colgante
    caja((0, -hd - 0.12, 3.0), (2.0, 0.12, 0.5), "dorado")
    caja((0, -hd - 0.12, 3.28), (2.1, 0.14, 0.08), "marco")
    for sx in (-0.9, 0.9):
        caja((sx, -hd - 0.12, 3.55), (0.06, 0.06, 0.5), "hierro")
    cerrar("tienda")


def granero():
    w, d, hp = 8.5, 9.0, 3.8
    hw, hd = w / 2, d / 2
    caja((0, 0, -0.6), (w + 0.4, d + 0.4, 2.0), "piedra")
    caja((0, 0, (0.4 + hp) / 2), (w, d, hp - 0.4), "madera", tile=2.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            caja((sx * hw, sy * hd, hp / 2 + 0.05), (0.4, 0.4, hp + 0.1), "corteza", tile=1.5)
    caja((0, 0, hp - 0.08), (w + 0.16, d + 0.16, 0.16), "corteza", tile=1.5)
    techo_dos_aguas(hw, hd, hp, 3.0, 0.8, frontones="madera")
    # portón doble con tirantes en X
    for sx in (-1, 1):
        caja((sx * 0.85, -hd - 0.03, 1.95), (1.65, 0.1, 3.1), "puerta")
        caja((sx * 0.85, -hd - 0.1, 1.95), (1.65, 0.06, 0.14), "marco")
        caja((sx * 0.85, -hd - 0.1, 1.95), (0.14, 0.06, 3.1), "marco")
        largo = math.hypot(1.65, 3.1)
        ang = math.atan2(3.1, 1.65)
        caja((sx * 0.85, -hd - 0.12, 1.95), (largo, 0.05, 0.14), "marco", rot=(0, -sx * ang, 0))
    caja((0, -hd - 0.08, 3.6), (3.6, 0.12, 0.2), "corteza", tile=1.5)
    # ventana del altillo con balda de heno
    caja((0, -hd - 0.03, hp + 1.3), (1.0, 0.1, 1.0), "marco")
    caja((0, -hd - 0.07, hp + 1.3), (0.78, 0.08, 0.78), "puerta")
    caja((0, -hd - 0.5, hp + 0.55), (0.12, 0.12, 0.8), "hierro")
    caja((0, -hd - 0.9, hp + 0.15), (0.12, 0.9, 0.12), "hierro")
    cerrar("granero")


def choza():
    """Casa pequeña de paja, sin chimenea."""
    w, d, hp = 4.4, 4.2, 2.3
    hw, hd = w / 2, d / 2
    caja((0, 0, -0.6), (w + 0.3, d + 0.3, 2.0), "piedra")
    caja((0, 0, (0.4 + hp) / 2), (w, d, hp - 0.4), "madera", tile=2.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            caja((sx * hw, sy * hd, hp / 2 + 0.05), (0.3, 0.3, hp + 0.1), "corteza", tile=1.5)
    techo_dos_aguas(hw, hd, hp, 2.5, 0.55, mat="paja")
    puerta(hd, ancho=0.95, alto=1.7)
    ventana_frente(hw * 0.68, 1.55, hd, maceta=False, ancho=0.9)
    for sy in (-0.3 * hd, 0.3 * hd):
        caja((hw, sy, 1.6), (0.09, 0.9, 0.8), "marco")
    # tinaja junto a la puerta
    esfera((-hw + 0.1, -hd - 0.5, 0.45), 0.4, "marco", esc=(1, 1, 1.15), sub=1)
    cerrar("choza")


def casa_piedra():
    """Casa con muros de piedra y alero corto (la del herrero o la del alcalde)."""
    casa("casa_piedra", 6.4, 5.6, 2.9, pared="piedra", frente_ventanas=2, rh=2.2, vuelo=0.5)


def pozo():
    cilindro((0, 0, -0.2), 1.35, 1.2, 12, "piedra", tile=1.8)
    cilindro((0, 0, 0.99), 1.0, 0.03, 12, "agua")
    for sx in (-1, 1):
        caja((sx * 1.15, 0, 1.95), (0.2, 0.2, 2.1), "corteza", tile=1.5)
    caja((0, 0, 3.0), (2.5, 0.16, 0.16), "corteza", tile=1.5)
    caja((0, 0, 2.2), (0.04, 0.04, 1.6), "marco")
    cilindro((0, 0, 1.2), 0.2, 0.3, 8, "madera", tile=1.0)
    techo_dos_aguas(1.15, 0.9, 3.05, 1.0, 0.45)
    cerrar("pozo")


def muralla_tramo():
    """Un tramo de 4 m a lo largo de X. Se repite en el juego."""
    caja((0, 0, 0.3), (4.0, 1.4, 6.6), "piedra", tile=2.4)
    for x in (-1.0, 1.0):
        caja((x, 0, 3.975), (1.0, 1.4, 0.75), "piedra", tile=1.6)
    for x in (-1.9, 1.9):
        caja((x, -0.8, 0.3), (0.4, 0.3, 6.6), "piedra", tile=2.4)
    caja((0, -0.72, 3.45), (4.0, 0.12, 0.16), "piedra", tile=1.6)
    cerrar("muralla_tramo")


def torre_puerta():
    caja((0, 0, 2.0), (2.4, 3.2, 10.0), "piedra", tile=2.2)
    caja((0, 0, 6.8), (2.7, 3.5, 0.4), "piedra", tile=2.2)
    for x, y in ((-0.8, -1.3), (0.8, -1.3), (-0.8, 1.3), (0.8, 1.3), (-1.0, 0), (1.0, 0)):
        caja((x, y, 7.4), (0.8, 0.8, 0.8), "piedra", tile=1.6)
    for z in (4.6, 2.6):
        caja((0, -1.62, z), (0.18, 0.08, 0.9), "oscuro")
    caja((0, -1.75, 2.0), (0.12, 0.5, 0.12), "hierro")
    cerrar("torre_puerta")


def dintel():
    caja((0, 0, 0), (8.2, 1.4, 0.9), "corteza", tile=1.5, bisel=0.03)
    for x in (-3.4, 3.4):
        caja((x, -0.72, 0), (0.3, 0.06, 1.0), "hierro")
    cerrar("dintel")


def todo():
    casa("casa_a", 6.0, 5.5, 2.8)
    casa("casa_b", 6.8, 5.5, 2.9, frente_ventanas=2)
    casa("casa_alta", 5.6, 5.2, 5.4, pisos=2, balcon=True, rh=2.4)
    tienda()
    granero()
    choza()
    casa_piedra()
    pozo()
    muralla_tramo()
    torre_puerta()
    dintel()
