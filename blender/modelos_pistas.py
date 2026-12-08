"""Pistas falsas (huella, aullido, destrozo), recursos para fabricarlas y objetos del comercio."""
import math
from ayudas import caja, cilindro, cono, esfera, segmento, toro, cerrar


def pista_huella():
    """Huella de la Bestia: barro hundido con cuatro dedos y garras (se pega al suelo)."""
    cilindro((0, 0, 0), 0.62, 0.05, 10, "barro", tile=1.0)
    esfera((0, 0.05, 0.05), 0.24, "oscuro", esc=(1.2, 1.0, 0.25), sub=1)           # almohadilla
    for i, a in enumerate((-0.55, -0.2, 0.2, 0.55)):
        x, y = math.sin(a) * 0.42, -math.cos(a) * 0.42
        esfera((x, y, 0.05), 0.09, "oscuro", esc=(1, 1.3, 0.3), sub=1)
        cono((x + math.sin(a) * 0.1, y - math.cos(a) * 0.1, 0.05), 0.035, 0.12, 5, "hueso",
             rot=(math.pi / 2 + 0.1, 0, a))                                         # garra
    cerrar("pista_huella")


def pista_aullido():
    """Cuerno de madera clavado en una estaca, con huesos colgando: 'el lugar donde aulló'."""
    cilindro((0, 0, 0), 0.07, 1.5, 6, "corteza", tile=1.0)
    segmento((0, 0, 1.4), (0.1, -0.5, 1.9), 0.18, 0.05, "madera", lados=7)          # cuerno
    segmento((0.1, -0.5, 1.9), (0.12, -0.75, 1.75), 0.05, 0.02, "madera", lados=5)
    toro((0, 0, 1.4), 0.2, 0.025, "dorado", rot=(0.3, 0, 0), lados=8)
    for i, (x, h) in enumerate(((-0.25, 1.1), (0.27, 1.2), (0.0, 0.95))):
        caja((x, 0.1, h), (0.04, 0.04, 0.28), "hueso", tile=1.0)
        esfera((x, 0.1, h - 0.15), 0.045, "hueso", sub=1)
    for r in (0.5, 0.75):                                                            # ondas del aullido
        toro((0.12, -0.9, 1.75), r * 0.5, 0.018, "papel", rot=(math.pi / 2, 0, 0), lados=10)
    cerrar("pista_aullido")


def pista_destrozo():
    """Valla rota y saco desgarrado, como si algo enorme hubiera pasado."""
    for sx in (-1.1, 1.1):
        cilindro((sx, 0, 0), 0.1, 1.15, 6, "corteza", tile=1.0)
    segmento((-1.1, 0, 0.95), (-0.2, 0.1, 0.35), 0.05, 0.05, "madera", lados=5)      # tablas caídas
    segmento((1.1, 0, 0.55), (0.3, -0.1, 0.1), 0.05, 0.05, "madera", lados=5)
    segmento((-1.1, 0, 0.5), (-1.7, 0.1, 0.12), 0.05, 0.05, "madera", lados=5)
    for (x, y, a) in ((0.2, 0.3, 0.4), (-0.5, -0.3, 1.1), (0.7, 0.4, -0.5)):         # astillas
        caja((x, y, 0.03), (0.45, 0.07, 0.04), "madera", rot=(0, 0, a), tile=1.0)
    esfera((0.1, -0.5, 0.25), 0.3, "paja", esc=(1.2, 0.9, 0.8), sub=1)               # saco
    caja((0.4, -0.55, 0.12), (0.5, 0.2, 0.05), "paja", rot=(0, 0, 0.5), tile=1.0)
    for k in range(5):                                                                # grano derramado
        esfera((0.5 + k * 0.09, -0.75 + (k % 2) * 0.1, 0.03), 0.03, "dorado", sub=1)
    cerrar("pista_destrozo")


def marca_falsa():
    """Cruz roja que aparece sobre una pista desmentida."""
    for s in (-1, 1):
        caja((0, 0, 1.6), (0.12, 0.12, 1.1), "rojo", rot=(0, s * 0.78, 0), tile=1.0)
    cerrar("marca_falsa")


def recurso_troncos():
    for (x, y, z) in ((-0.3, 0, 0.2), (0.3, 0, 0.2), (0, 0, 0.55)):
        cilindro((x, -0.7, z), 0.2, 1.4, 8, "corteza", tile=1.0, rot=(-math.pi / 2, 0, 0))
        cilindro((x, -0.7, z), 0.15, 0.02, 8, "madera", tile=1.0, rot=(-math.pi / 2, 0, 0))
    cerrar("recurso_troncos")


def recurso_huesos():
    for (x, y, a) in ((-0.3, 0.1, 0.4), (0.2, -0.2, -0.7), (0.0, 0.25, 1.4), (0.3, 0.25, 0.0)):
        caja((x, y, 0.1), (0.7, 0.1, 0.1), "hueso", rot=(0, 0, a), tile=1.0)
        for e in (-1, 1):
            esfera((x + math.cos(a) * 0.35 * e, y + math.sin(a) * 0.35 * e, 0.1), 0.09, "hueso", sub=1)
    esfera((0, 0, 0.3), 0.22, "hueso", esc=(1, 1.1, 0.9), sub=1)                      # cráneo
    for s in (-1, 1):
        esfera((s * 0.08, -0.17, 0.33), 0.05, "oscuro", sub=1)
    cerrar("recurso_huesos")


def recurso_barro():
    esfera((0, 0, 0.1), 0.65, "barro", esc=(1.2, 1.0, 0.55), sub=2)
    cilindro((0.85, 0.2, 0), 0.22, 0.4, 8, "madera", tile=1.0)                        # cubo
    cilindro((0.85, 0.2, 0.33), 0.2, 0.07, 8, "barro", tile=1.0)
    segmento((0.95, 0.2, 0.1), (1.6, 0.6, 0.45), 0.04, 0.04, "madera", lados=5)       # pala
    caja((0.9, 0.17, 0.05), (0.3, 0.3, 0.04), "hierro", tile=1.0)
    cerrar("recurso_barro")


def amuleto():
    """Amuleto de protección que el comerciante vende (rueda de paja y símbolo dorado)."""
    toro((0, 0, 0.6), 0.32, 0.05, "corteza", rot=(math.pi / 2, 0, 0), lados=10)
    caja((0, 0, 0.6), (0.2, 0.05, 0.2), "dorado", rot=(0, math.pi / 4, 0), tile=1.0)
    cilindro((0, 0, 0.92), 0.02, 0.35, 5, "cinto", tile=1.0)
    cerrar("amuleto")


def bolsa_monedas():
    esfera((0, 0, 0.3), 0.32, "paja", esc=(1, 1, 1.1), sub=2)
    cilindro((0, 0, 0.58), 0.12, 0.12, 8, "paja", tile=1.0)
    toro((0, 0, 0.6), 0.14, 0.02, "cinto", lados=8)
    for k in range(4):
        cilindro((0.55 + (k % 2) * 0.05, -0.2 + k * 0.12, 0.02 + (k // 2) * 0.04), 0.1, 0.03, 10, "dorado", tile=1.0)
    cerrar("bolsa_monedas")


def todo():
    pista_huella()
    pista_aullido()
    pista_destrozo()
    marca_falsa()
    recurso_troncos()
    recurso_huesos()
    recurso_barro()
    amuleto()
    bolsa_monedas()
