"""Ajustes de calidad y pantalla (se guardan en ajustes.json junto a main.py).

Pensado para que el juego corra en cualquier PC: en "baja" casi no hay luces dinámicas,
niebla cercana, pasto reducido y sin suavizado de bordes (MSAA).
"""
import json
import os

RUTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ajustes.json")
CALIDADES = ("baja", "media", "alta")
RESOLUCIONES = ((960, 540), (1280, 720), (1600, 900), (1920, 1080))
PRESETS = {
    #         MSAA  luces antorcha  niebla (ini, fin)  alcance  matas de pasto  sombras de árboles
    "baja":  dict(msaa=0, luces=2, niebla=(18.0, 62.0), alcance=80.0, pasto=0, sombras_arboles=False),
    "media": dict(msaa=2, luces=4, niebla=(28.0, 90.0), alcance=130.0, pasto=320, sombras_arboles=True),
    "alta":  dict(msaa=4, luces=7, niebla=(38.0, 118.0), alcance=300.0, pasto=650, sombras_arboles=True),
}


class Ajustes:
    def __init__(self):
        self.calidad = "media"
        self.resolucion = 1               # índice en RESOLUCIONES
        self.pantalla_completa = False
        self.vol_musica = 0.7             # volúmenes de 0 a 1
        self.vol_efectos = 0.9
        self.vol_voces = 1.0
        self.cargar()

    @property
    def p(self):
        return PRESETS[self.calidad]

    @property
    def tamano(self):
        return RESOLUCIONES[self.resolucion]

    def cargar(self):
        try:
            with open(RUTA, encoding="utf8") as f:
                d = json.load(f)
            if d.get("calidad") in CALIDADES:
                self.calidad = d["calidad"]
            self.resolucion = max(0, min(len(RESOLUCIONES) - 1, int(d.get("resolucion", 1))))
            self.pantalla_completa = bool(d.get("pantalla_completa", False))
            for k in ("vol_musica", "vol_efectos", "vol_voces"):
                setattr(self, k, max(0.0, min(1.0, float(d.get(k, getattr(self, k))))))
        except (OSError, ValueError):
            pass

    def guardar(self):
        try:
            with open(RUTA, "w", encoding="utf8") as f:
                json.dump({"calidad": self.calidad, "resolucion": self.resolucion,
                           "pantalla_completa": self.pantalla_completa, "vol_musica": self.vol_musica,
                           "vol_efectos": self.vol_efectos, "vol_voces": self.vol_voces}, f, indent=1)
        except OSError:
            pass

    def siguiente_calidad(self):
        self.calidad = CALIDADES[(CALIDADES.index(self.calidad) + 1) % len(CALIDADES)]
        self.guardar()

    def siguiente_resolucion(self):
        self.resolucion = (self.resolucion + 1) % len(RESOLUCIONES)
        self.guardar()

    def alternar_pantalla(self):
        self.pantalla_completa = not self.pantalla_completa
        self.guardar()


A = Ajustes()
