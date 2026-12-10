"""Ventana, ciclo principal, entrada y dibujo de cada cuadro."""
import math
import os
import random
import sys
import pygame
from OpenGL.GL import (
    glViewport, glClear, glClearColor, glEnable, glDisable, glMatrixMode, glPointSize, glBegin, glEnd, glVertex3f,
    GL_POINTS, GL_POINT_SMOOTH,
    glLoadIdentity, glShadeModel, glColorMaterial, glBlendFunc, glReadPixels,
    glColor4f, glColor3f, glPushMatrix, glPopMatrix, glDepthMask, glTranslatef, glRotatef, glScalef,
    glPolygonOffset, glCallList, glGenLists, glNewList, glEndList, GL_COMPILE, GL_POLYGON_OFFSET_FILL, GL_QUADS,
    GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT, GL_DEPTH_TEST, GL_LIGHTING,
    GL_COLOR_MATERIAL, GL_NORMALIZE, GL_TEXTURE_2D, GL_PROJECTION, GL_MODELVIEW,
    GL_SMOOTH, GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE, GL_BLEND, GL_SRC_ALPHA,
    GL_ONE_MINUS_SRC_ALPHA, GL_ONE, GL_RGB, GL_UNSIGNED_BYTE, GL_FALSE, GL_TRUE, GL_MULTISAMPLE,
)
from OpenGL.GLU import gluPerspective

from . import audio, cuarto, guion, malla, modelo, reglas, ronda, venta
from .ajustes import A, CALIDADES
from .camaras import Camaras, PRIMERA, TERCERA
from .config import ANCHO, ALTO, FPS
from .interfaz import Interfaz
from .finales import FINALES as FINALES_CINE
from .intro import INTROS
from .luces import Ambiente
from .mundo import Mundo, altura
from .personaje import Personaje
from .reglas import Aldeano, Partida
from .texturas import Texturas

VENDEDORES = {   # puesto: ropa, pantalón, piel, pelo, tela, accesorios, escala
    "puesto_fruta": ((0.35, 0.62, 0.32), (0.4, 0.3, 0.2), (0.90, 0.70, 0.52), (0.30, 0.18, 0.08),
                     (0.9, 0.9, 0.85), ["acc_paja", "acc_delantal"], 1.0),
    "puesto_pan": ((0.92, 0.88, 0.80), (0.4, 0.3, 0.25), (0.98, 0.80, 0.68), (0.55, 0.30, 0.12),
                   (0.95, 0.95, 0.9), ["acc_gorro", "acc_delantal"], 1.05),
    "puesto_telas": ((0.30, 0.45, 0.75), (0.25, 0.22, 0.35), (0.96, 0.78, 0.62), (0.15, 0.08, 0.05),
                     (0.30, 0.45, 0.75), ["acc_pelo_largo", "acc_falda"], 0.98),
    "puesto_herramientas": ((0.45, 0.32, 0.24), (0.2, 0.18, 0.18), (0.84, 0.64, 0.48), (0.1, 0.08, 0.07),
                            (0.35, 0.25, 0.18), ["acc_barba", "acc_delantal"], 1.1),
    "puesto_pescado": ((0.40, 0.58, 0.68), (0.25, 0.30, 0.40), (0.88, 0.68, 0.52), (0.5, 0.5, 0.52),
                       (0.30, 0.50, 0.70), ["acc_gorro", "acc_barba"], 1.0),
    "puesto_ceramica": ((0.72, 0.40, 0.22), (0.35, 0.25, 0.2), (0.90, 0.72, 0.58), (0.25, 0.15, 0.08),
                        (0.72, 0.36, 0.20), ["acc_panuelo", "acc_falda"], 0.95),
}
LOOK_COMERCIANTE = dict(ropa=(0.88, 0.5, 0.16), pantalon=(0.20, 0.22, 0.38), pelo=(0.30, 0.18, 0.08),
                        tela=(0.5, 0.2, 0.2), accesorios=["acc_copa"])
LOOK_DETECTIVE = dict(ropa=(0.35, 0.40, 0.55), pantalon=(0.25, 0.25, 0.30), pelo=(0.08, 0.07, 0.07),
                      tela=(0.45, 0.33, 0.22), accesorios=["acc_gorra", "acc_abrigo", "acc_lupa"])
LOOKS = {'comerciante': LOOK_COMERCIANTE, 'detective': LOOK_DETECTIVE}
NOMBRES = ["Tomás", "Pipo", "Bruno", "Marta", "Rosa", "Caleb", "Lucía", "Nando", "Elena", "Julián", "Sofía",
           "Mateo", "Inés", "Pedro", "Clara", "Hugo"]
PERSONALIDADES_ORDEN = ["miedoso", "bromista", "valiente", "chismoso", "normal"] * 2
# --final N (pruebas): rol, cómo termina y por qué
FINALES_PRUEBA = {1: ('comerciante', 'gano', 'deuda_pagada'), 2: ('comerciante', 'perdio', 'tiempo'),
                  3: ('detective', 'gano', 'caso_resuelto'), 4: ('detective', 'perdio', 'tiempo'),
                  5: ('comerciante', 'perdio', 'credibilidad_comerciante'), 6: ('detective', 'perdio', 'credibilidad')}
ROPAS = [(0.45, 0.72, 0.45), (0.85, 0.25, 0.25), (0.50, 0.35, 0.25), (0.62, 0.35, 0.70), (0.55, 0.55, 0.60),
         (0.80, 0.75, 0.55), (0.30, 0.55, 0.75), (0.78, 0.55, 0.30), (0.40, 0.65, 0.65), (0.75, 0.40, 0.55)]
PELOS = [(0.85, 0.70, 0.30), (0.35, 0.20, 0.10), (0.10, 0.08, 0.07), (0.20, 0.10, 0.06), (0.82, 0.82, 0.84),
         (0.40, 0.25, 0.10), (0.55, 0.30, 0.12)]
PIELES = [(0.96, 0.78, 0.62), (0.90, 0.70, 0.52), (0.84, 0.64, 0.48), (0.98, 0.82, 0.70), (0.76, 0.56, 0.42)]
ACC_HOMBRE = [["acc_paja", "acc_barba"], ["acc_gorro", "acc_bufanda"], ["acc_barba", "acc_delantal"], ["acc_gorra"],
              ["acc_gorro"], ["acc_paja"]]
BRILLO_INSUMO = {"troncos": (1.0, 0.62, 0.25), "huesos": (0.95, 0.95, 1.0), "barro": (0.85, 0.55, 0.3)}
ACC_MUJER = [["acc_pelo_largo", "acc_falda", "acc_delantal"], ["acc_panuelo", "acc_falda"],
             ["acc_pelo_largo", "acc_falda"], ["acc_panuelo", "acc_falda", "acc_baston"]]


def aspecto_aleatorio(rng, personalidad):
    """Cada partida los aldeanos se ven distintos (ropa, pelo, accesorios y altura al azar)."""
    mujer = rng.random() < 0.45
    acc = list(rng.choice(ACC_MUJER if mujer else ACC_HOMBRE))
    esc = {"bromista": 0.75, "valiente": 1.12}.get(personalidad, rng.uniform(0.93, 1.06))
    return dict(ropa=rng.choice(ROPAS), pantalon=(rng.uniform(0.2, 0.45), rng.uniform(0.2, 0.4), rng.uniform(0.3, 0.6)),
                piel=rng.choice(PIELES), pelo=rng.choice(PELOS), tela=rng.choice(ROPAS), accesorios=acc, escala=esc,
                genero="mujer" if mujer else "hombre")


class Juego:
    def __init__(self, args=None):
        args = args or {}
        self.args = args
        if args.get('calidad') in CALIDADES:
            A.calidad = args['calidad']
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        audio.iniciar(activo=not args.get('bot') and not args.get('sin_audio'), log=bool(args.get('log_audio')))
        self.captura = args.get('captura')
        self._abrir_ventana()
        pygame.display.set_caption("La Aldea Que Creyó")
        self.reloj = pygame.time.Clock()
        self.ui = Interfaz()
        self._configurar_gl()
        self.tex = Texturas()
        Personaje.texturas = self.tex
        self.mundo = Mundo(self.tex)
        self.ambiente = Ambiente(args.get('hora', 0.5))
        self.camaras = Camaras()
        self.camaras.orbital.yaw = args.get('yaw', 28.0)
        self.camaras.orbital.dist = args.get('dist', 22.0)
        self.camaras.orbital.pitch = args.get('pitch', 50.0)
        self.tiempo = 0.0
        self.corriendo = True
        self.estado = 'menu'
        self.partida = None
        self.vendedores = []
        self.fps = 60.0
        self.bestia_t = 0.0
        self.tarjeta = None
        self.pausa = False
        self.como = False           # tarjeta «Cómo se juega» al empezar (una vez por rol)
        self.vistos_como = set()
        self.sacudida = 0.0         # temblor de cámara en los momentos clave
        self.destello = None        # (color, cuándo) destello de pantalla
        self._reiniciar_pendiente = False
        self.polvo = []             # partículas de polvo al caminar: [x, y, z, vx, vy, vz, vida, (r, g, b)]
        self.creditos = False
        self._paso = 0              # para sonar un paso cada vez que el pie toca el suelo
        self._en_aire = False
        self._final_i = 0           # líneas del final ya narradas
        self._final_ef = 0          # efectos del final ya sonados
        self.intro = None           # animación de la introducción de cada rol
        self.final = None           # animación del final de la partida
        self._preparar_vendedores()
        rol = args.get('rol')
        if rol or self.captura and args.get('camara'):
            self.nueva_partida('detective' if rol == 2 else 'comerciante')
            if 'camara' in args:
                self.camaras.cambiar(PRIMERA if int(args['camara']) == 1 else TERCERA, self.partida.jugador)
                self._capturar_raton()
            if 'x' in args:
                self.partida.jugador.x, self.partida.jugador.z = args['x'], args['z']
        if args.get('final'):
            rol, fase, razon = FINALES_PRUEBA[int(args['final'])]
            self.nueva_partida(rol)
            p = self.partida
            if razon == 'deuda_pagada':                 # lo que muestra el remate antes del final
                p.dinero = reglas.DEUDA + 12
            elif razon == 'caso_resuelto':
                p.desmentidas = 3
            elif razon == 'tiempo':
                p.dinero, p.desmentidas = (140, 0) if rol == 'comerciante' else (0, 1)
            else:
                p.credibilidad = 0
            p.terminar(fase, razon)
            p.tiempo_final = args.get('tfinal', 12.0)
            self.estado = 'jugando'
            self.intro, p.intro = None, False
            audio.callar_narrador(0)
            # primero el remate y luego el final desde el principio; con --tfinal, directo a ese segundo del final
            if 'tfinal' in args:
                self._iniciar_final()
                if self.final:
                    self.final.adelantar(p.tiempo_final)

    # ------------------------------------------------------------------ partida
    def _preparar_vendedores(self):
        self.vendedores = []
        for m in self.mundo.mercaderes:
            if m['jugador']:
                continue
            ropa, pant, piel, pelo, tela, acc, esc = VENDEDORES[m['puesto']]
            v = Personaje(m['x'], m['z'], ropa=ropa, pantalon=pant, piel=piel, pelo=pelo, tela=tela,
                          accesorios=acc, escala=esc)
            v.yaw = m['yaw']
            v.puesto = m['puesto']
            self.vendedores.append(v)

    def nueva_partida(self, rol):
        rng = random.Random()
        puesto = next(m for m in self.mundo.mercaderes if m['jugador'])
        mi = LOOK_COMERCIANTE if rol == 'comerciante' else LOOK_DETECTIVE
        otro = LOOK_DETECTIVE if rol == 'comerciante' else LOOK_COMERCIANTE
        jugador = Personaje(2.0, 8.0, **mi)
        jugador.yaw = 180.0
        ia = Aldeano(-14.0, 16.0, rng=random.Random(5), nombre="Rival", **otro)
        if rol == 'detective':
            ia.x, ia.z = puesto['x'], puesto['z']
        aldeanos = []
        nombres = rng.sample(NOMBRES, len(PERSONALIDADES_ORDEN))
        for i, pers in enumerate(PERSONALIDADES_ORDEN):
            propio = random.Random(rng.random())        # primero, como antes: mismo orden de sorteos
            aspecto = aspecto_aleatorio(rng, pers)
            genero = aspecto.pop("genero")
            a = Aldeano(0.0, 0.0, rng=propio, nombre=nombres[i], personalidad=pers, **aspecto)
            a.genero = genero               # para elegir su voz
            aldeanos.append(a)
        self.partida = Partida(rol, self.mundo, jugador, ia, aldeanos, rng)
        if self.captura or self.args.get('bot'):
            self.partida.intro = False
        self.intro = None
        if not (self.captura or self.args.get('bot')) or 'intro' in self.args:
            self.intro = INTROS[rol](self.mundo, self.vendedores, aldeanos, LOOKS, self.tex)
            self.partida.intro = True
            self.partida.narracion_saltada = True      # la historia la cuenta la animación
            if 'intro' in self.args:
                self.intro.adelantar(self.args['intro'])
        self.camaras.yaw = jugador.yaw
        self.camaras.pitch = 0.0
        self.camaras.modo = PRIMERA                 # la partida empieza en primera persona (F3 o C: tercera)
        self._con_mascara, self._modo_sin_mascara = False, PRIMERA
        self.remate = None              # el momento antes del final (ver _rematar)
        self.camaras.orbital.objetivo[:] = [jugador.x, jugador.y + 1.2, jugador.z]
        self.estado = 'jugando'
        self.final = None
        self.pausa = False
        self.bestia_t = 0.0
        self._final_i = self._final_ef = 0
        if not (self.captura or self.args.get('bot')):
            audio.narrar(f"intro_{rol}")
        self._capturar_raton()

    def _iniciar_final(self):
        """Empieza la animación del final que corresponde (no en las pruebas automáticas)."""
        p = self.partida
        if self.args.get('bot') or p.fase == 'jugando':
            return
        clase = FINALES_CINE.get(guion.clave_final(p))
        if clase:
            audio.callar_narrador(200)
            self.final = clase(self.mundo, self.vendedores, p.aldeanos, LOOKS, self.tex, p)

    def _terminar_intro(self, saltada=False):
        self.partida.intro = False
        self.intro = None
        if saltada:
            audio.efecto('clic')
            audio.callar_narrador()
        audio.efecto('transicion_dia')
        if self.partida.rol not in self.vistos_como and not self.captura and not self.args.get('bot'):
            self.vistos_como.add(self.partida.rol)
            self.como = True
        self._capturar_raton()

    def _capturar_raton(self):
        """Mientras se juega (en primera o en tercera persona, y también en la intro y el final) el cursor no se ve
        y el ratón queda dentro de la ventana. Aparece en la pausa (Esc), en el menú, en el análisis del detective
        (se responde con clic) y en la tarjeta de «Cómo se juega»."""
        capturar = self.estado == 'jugando' and not self.pausa and self.partida is not None and not self.captura \
            and not self.partida.quiz and not self.como
        pygame.event.set_grab(bool(capturar))
        pygame.mouse.set_visible(not capturar)
        if capturar:
            pygame.mouse.get_rel()

    # ------------------------------------------------------------------ inicio
    def _abrir_ventana(self):
        """Ventana de Windows normal (maximizable, redimensionable) o pantalla completa sin bordes del tamaño del escritorio.
        El cambio entre ambas se hace reiniciando el juego (cambiar la ventana en vivo cierra SDL en algunos equipos)."""
        flags = pygame.OPENGL | pygame.DOUBLEBUF
        if A.pantalla_completa:
            os.environ['SDL_VIDEO_WINDOW_POS'] = '0,0'
            os.environ.pop('SDL_VIDEO_CENTERED', None)
            flags |= pygame.NOFRAME
            self.real = tuple(pygame.display.get_desktop_sizes()[0])
        else:
            os.environ.pop('SDL_VIDEO_WINDOW_POS', None)
            os.environ['SDL_VIDEO_CENTERED'] = '1'
            flags |= pygame.RESIZABLE
            self.real = A.tamano
        for muestras in (A.p['msaa'], 0):
            try:
                pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLEBUFFERS, 1 if muestras else 0)
                pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLESAMPLES, muestras)
                pygame.display.gl_set_attribute(pygame.GL_DEPTH_SIZE, 24)
                pygame.display.set_mode(self.real, flags, vsync=1)
                self.msaa = muestras > 0
                return
            except pygame.error:
                continue
        raise RuntimeError("No se pudo crear una ventana OpenGL")

    def _reiniciar(self):
        """Vuelve a abrir el juego (para aplicar pantalla completa o resolución)."""
        pygame.mixer.quit()
        pygame.quit()
        os.execv(sys.executable, [sys.executable] + sys.argv)

    def _configurar_gl(self):
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glEnable(GL_NORMALIZE)
        glEnable(GL_TEXTURE_2D)
        glShadeModel(GL_SMOOTH)
        if self.msaa:
            glEnable(GL_MULTISAMPLE)

    # ------------------------------------------------------------------ bucle
    def ejecutar(self):
        if self.args.get('bot'):
            return self._simular_bot()
        cuadros = 0
        while self.corriendo:
            dt = min(self.reloj.tick(FPS) / 1000.0, 0.05)
            self.fps = self.fps * 0.95 + (1.0 / max(dt, 1e-3)) * 0.05
            self._eventos()
            if self._reiniciar_pendiente:
                self._reiniciar()
            self._actualizar(dt)
            self._sonidos(dt)
            self._dibujar()
            pygame.display.flip()
            cuadros += 1
            if self.captura and cuadros >= self.args.get('cuadros', 6):
                self._guardar_captura(self.captura)
                break
        pygame.quit()

    def _eventos(self):
        p = self.partida
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.corriendo = False
            elif e.type == pygame.KEYDOWN:
                self._tecla(e.key)
            elif self.estado == 'menu' and e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                s = self.tarjeta
                if s is not None:
                    audio.efecto('clic')
                    if s[0] == 'rol':
                        self.nueva_partida(('comerciante', 'detective')[s[1]])
                    elif s[0] == 'dif':
                        A.dificultad = s[1]
                        A.guardar()
                    else:
                        self._tecla(s[1])
            elif self.como and e.type == pygame.MOUSEBUTTONDOWN:
                self._tecla(pygame.K_RETURN)
            elif self.estado == 'jugando' and e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and p and p.quiz:
                q = p.quiz
                if q['resultado'] is None:
                    i = self.ui.opcion_bajo(self._raton_logico())
                    if i is not None:
                        audio.efecto('clic')
                        p.responder(i)
                else:
                    q['espera'] = 0.0
            elif e.type == pygame.MOUSEMOTION:
                jugando = self.estado == 'jugando' and not self.pausa and not self.como and p.fase == 'jugando' \
                    and not p.intro and not p.quiz and not p.sueno
                if jugando and self.camaras.mira_con_raton():
                    self.camaras.mirar(*e.rel)
                elif jugando and not p.venta:       # tercera persona: el ratón gira la cámara, sin mantener ningún botón
                    dx, dy = max(-60, min(60, e.rel[0])), max(-60, min(60, e.rel[1]))
                    self.camaras.orbital.girar(-dx * 0.25, dy * 0.18)
            elif e.type == pygame.MOUSEWHEEL and self.camaras.modo == TERCERA:
                self.camaras.orbital.acercar(e.y * 1.6)

    def _tecla(self, k):
        p = self.partida
        if self.como:                       # la tarjeta de «Cómo se juega» se cierra con cualquier tecla
            self.como = False
            audio.efecto('clic')
            self._capturar_raton()
            return
        if k == pygame.K_ESCAPE:
            if self.estado == 'jugando' and p and p.intro:
                self._terminar_intro(saltada=True)
            elif self.estado == 'menu':
                self.corriendo = False
            elif p.fase == 'jugando':
                self.pausa = not self.pausa
                audio.efecto('clic')
                self._capturar_raton()
            else:
                self.estado = 'menu'
                audio.callar_narrador()
                audio.efecto('clic')
                self._capturar_raton()
            return
        if self.pausa and self.estado == 'jugando':
            if k == pygame.K_q:
                self.corriendo = False
            elif k == pygame.K_m:
                self.pausa = False
                self.estado = 'menu'
                audio.callar_narrador()
                audio.efecto('clic')
                self._capturar_raton()
            return
        if k == pygame.K_F12:
            self._guardar_captura("captura.png")
        if k == pygame.K_F11:
            if self.estado == 'menu':
                A.alternar_pantalla()
                self._reiniciar_pendiente = True       # se reinicia fuera del bucle de eventos
            elif p:
                p.aviso("F11 solo desde el menú principal (Esc, luego M): se reinicia el juego.", 3.5, (1, 0.85, 0.6))
            return
        if k == pygame.K_F10:
            A.siguiente_fov()
            if p and self.estado == 'jugando':
                p.aviso(f"Campo de visión: {A.fov}°   (F10 para cambiar)", 2.5, (0.85, 0.95, 1.0))
            return
        if k in (pygame.K_F7, pygame.K_F8, pygame.K_F9):          # volumen: en el menú y jugando
            cual = {pygame.K_F7: 'musica', pygame.K_F8: 'efectos', pygame.K_F9: 'voces'}[k]
            v = A.bajar_volumen(cual)
            audio.probar(cual)
            if self.estado != 'menu' and p:
                nombre = {'musica': 'música', 'efectos': 'efectos', 'voces': 'voces'}[cual]
                p.aviso(f"Volumen de {nombre}: {round(v * 100)} %   (F7 música · F8 efectos · F9 voces)",
                        2.5, (0.85, 0.95, 1.0))
            return
        if p and p.sueno and k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e) and not self.pausa:
            p.saltar_sueno()
            return
        if p and p.quiz and p.quiz['resultado'] is not None and k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e):
            p.quiz['espera'] = 0.0
            return
        if p and p.quiz and not self.pausa:
            if k in (pygame.K_1, pygame.K_KP1):
                p.responder(0)
            elif k in (pygame.K_2, pygame.K_KP2):
                p.responder(1)
            elif k in (pygame.K_3, pygame.K_KP3):
                p.responder(2)
            return
        if self.creditos:                      # cualquier tecla cierra los créditos
            self.creditos = False
            return
        if k == pygame.K_c and (self.estado == 'menu' or (p and p.fase != 'jugando' and not p.intro)):
            self.creditos = True
            return
        if k == pygame.K_q and (self.estado == 'menu' or (p and p.fase != 'jugando')):
            self.corriendo = False
            return
        if self.estado == 'menu':
            if k in (pygame.K_F4, pygame.K_F5, pygame.K_F6, pygame.K_F11, pygame.K_1, pygame.K_KP1, pygame.K_2, pygame.K_KP2):
                audio.efecto('clic')
            if k == pygame.K_F5:
                A.siguiente_calidad()
                self.mundo.aplicar_calidad()
            elif k == pygame.K_F4:
                A.siguiente_dificultad()
            elif k == pygame.K_F6:
                A.siguiente_resolucion()
                if not A.pantalla_completa:
                    self._reiniciar_pendiente = True
            elif k in (pygame.K_1, pygame.K_KP1):
                self.nueva_partida('comerciante')
            elif k in (pygame.K_2, pygame.K_KP2):
                self.nueva_partida('detective')
            return
        if k in (pygame.K_F1, pygame.K_F3, pygame.K_c) and p and p.mascara > 0:
            p.aviso("Con la máscara puesta solo ves por sus agujeros.", 2.0, (1, 0.8, 0.6))
        elif k in (pygame.K_F1, pygame.K_F3):
            self.camaras.cambiar(PRIMERA if k == pygame.K_F1 else TERCERA, p.jugador)
            self._capturar_raton()
        elif k == pygame.K_c:
            self.camaras.siguiente(p.jugador)
            self._capturar_raton()
        elif p.intro:
            if k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e):
                self._terminar_intro(saltada=True)
        elif p.fase != 'jugando':
            if self.final is None and self.remate is not None:          # el remate se puede adelantar
                if k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e):
                    self.remate['t'] = max(self.remate['t'], self.REMATE - 0.35)
                return
            listo = self.final.terminada() if self.final else p.tiempo_final > 6
            if self.final and not listo:
                if k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e):     # saltar al título del final
                    audio.efecto('clic')
                    self.final.saltar()
            elif k == pygame.K_RETURN and listo:
                self.estado = 'menu'
                audio.efecto('clic')
                audio.callar_narrador()
                self._capturar_raton()
            elif k == pygame.K_r and listo:
                audio.callar_narrador()
                self.nueva_partida('detective' if p.rol == 'comerciante' else 'comerciante')
        elif k == pygame.K_RETURN:
            audio.callar_narrador()
            p.narracion_saltada = True
        elif k == pygame.K_SPACE and not p.venta:
            if p.jugador.hs <= 0.001:
                audio.efecto('salto')
            p.jugador.saltar()
        elif k == pygame.K_e:
            p.interactuar()
        elif k == pygame.K_z:
            p.fabricar('huella')
        elif k == pygame.K_x:
            p.fabricar('ofrenda')
        elif k == pygame.K_v:
            p.fabricar('destrozo')
        elif k == pygame.K_b:
            p.comprar_botas()
        elif k == pygame.K_f:
            p.alternar_mascara()

    def _actualizar(self, dt):
        if (self.pausa or self.como) and self.estado == 'jugando':
            return
        self.tiempo += dt
        if self.estado == 'menu':
            c = self.camaras.orbital
            c.yaw = (c.yaw + 7 * dt) % 360
            c.pitch, c.dist = 32.0, 34.0
            c.objetivo[:] = [0.0, 2.0, -4.0]
            for v in self.vendedores:
                v.tiempo += dt
            self.ambiente.hora = 0.5
            return
        p = self.partida
        if p.intro and self.intro:
            self.intro.actualizar(dt)
            for v in self.vendedores:
                v.tiempo += dt
            self.ambiente.hora = self.intro.hora()
            if self.intro.terminada() and not self.captura:
                self._terminar_intro()
            return
        teclas = pygame.key.get_pressed()
        j = p.jugador
        self._actualizar_polvo(dt)
        if p.fase == 'jugando' and not p.intro and not p.sueno and not p.venta:
            if self.camaras.modo == TERCERA:
                if teclas[pygame.K_q]:
                    self.camaras.orbital.girar(-70 * dt, 0)
                if teclas[pygame.K_r]:
                    self.camaras.orbital.girar(70 * dt, 0)
            adelante = teclas[pygame.K_w] - teclas[pygame.K_s]
            lado = teclas[pygame.K_d] - teclas[pygame.K_a]
            (fx, fz), (rx, rz) = self.camaras.vectores_movimiento()
            dx, dz = fx * adelante + rx * lado, fz * adelante + rz * lado
            largo = math.hypot(dx, dz)
            if largo > 0:
                dx, dz = dx / largo, dz / largo
            orientar = self.camaras.yaw if self.camaras.modo != TERCERA else None
            correr = 1.65 if (teclas[pygame.K_LSHIFT] or teclas[pygame.K_RSHIFT]) and adelante >= 0 else 1.0
            j.mover(dx, dz, dt, self.mundo, factor=correr, yaw=orientar)
            if self.camaras.modo != TERCERA:
                self.camaras.yaw = self.camaras.yaw % 360
        elif not p.sueno and not p.venta:
            j.mover(0, 0, dt, self.mundo)
        if bool(p.quiz) != getattr(self, '_quiz_prev', False):      # el quiz suelta el ratón para poder hacer clic
            self._quiz_prev = bool(p.quiz)
            self._capturar_raton()
        manteniendo = bool(teclas[pygame.K_e])
        p.actualizar(dt, manteniendo)
        self._mascara(p)
        self._momentos(p, dt)
        if p.fase != 'jugando' and self.final is None:
            self._rematar(p, dt)
        for v in self.vendedores:
            v.tiempo += dt
        self.camaras.actualizar(j, dt)
        # hora del día según la ronda
        if p.fase == 'jugando':
            self.ambiente.hora = p.hora_ambiente()
        elif self.final:
            self.final.actualizar(dt)
            self.ambiente.hora = self.final.hora()
        elif self.remate is not None:
            pass                                # durante el remate la escena se queda como estaba
        else:
            self.ambiente.hora = 1.0 if (p.fase == 'gano') == (p.rol == 'comerciante') and not \
                (p.rol == 'comerciante' and p.fase == 'perdio') else 0.5
            if p.rol == 'comerciante' and p.fase == 'perdio':
                self.ambiente.hora = 0.5
            if p.rol == 'detective' and p.fase == 'perdio':
                self.ambiente.hora = 1.0
            if p.rol == 'detective' and p.fase == 'gano':
                self.ambiente.hora = 0.0
            self.bestia_t += dt
            if p.tiempo_final < 0.1:
                self.camaras.modo = TERCERA
                self._capturar_raton()
            o = self.camaras.orbital
            o.objetivo[0] += (0 - o.objetivo[0]) * min(1, dt * 1.2)
            o.objetivo[1] += (8 - o.objetivo[1]) * min(1, dt * 1.2)
            o.objetivo[2] += (-24 - o.objetivo[2]) * min(1, dt * 1.2)
            o.dist += (44 - o.dist) * min(1, dt)
            o.pitch += (24 - o.pitch) * min(1, dt)
            o.yaw += ((0 if o.yaw < 180 else 360) - o.yaw) * min(1, dt)

    REMATE = 2.6        # segundos del momento antes del final

    def _rematar(self, p, dt):
        """Antes de cada final, un momento corto que deja claro cómo terminó: la barra de dinero o las pistas
        desmentidas viajan al centro (llenas si ganaste, con lo que faltó si se acabó el tiempo), o la vela se
        apaga si te quedaste sin credibilidad. Después empieza el final (que abre desde negro). Enter, espacio o E
        lo adelantan."""
        if self.remate is None:
            if p.razon_clave in ('credibilidad', 'credibilidad_comerciante'):
                tipo = 'credibilidad'
            elif p.rol == 'comerciante':
                tipo = 'deuda' if p.fase == 'gano' else 'deuda_falta'
            else:
                tipo = 'caso' if p.fase == 'gano' else 'caso_falta'
            self.remate = dict(tipo=tipo, t=0.0, sono=False)
        r = self.remate
        r['t'] += dt
        if not r['sono'] and r['t'] >= (0.9 if r['tipo'] == 'credibilidad' else 0.45):
            r['sono'] = True
            audio.efecto({'deuda': 'venta', 'caso': 'desmentida'}.get(r['tipo'], 'pista_perdida'))
        if r['t'] >= self.REMATE:
            self._iniciar_final()

    def _mascara(self, p):
        """Con la máscara se ve en primera persona (y por sus agujeros); al quitársela vuelve la cámara de antes."""
        puesta = p.mascara > 0
        if puesta == self._con_mascara:
            return
        self._con_mascara = puesta
        if puesta:
            self._modo_sin_mascara = self.camaras.modo
            self.camaras.cambiar(PRIMERA, p.jugador)
            self.camaras.pitch = 0.0
        else:
            self.camaras.cambiar(self._modo_sin_mascara, p.jugador)
        self._capturar_raton()

    # ------------------------------------------------------------------ momentos clave
    MOMENTOS = {"cree": ("¡CREE!", (1.0, 0.45, 0.35), 0.5), "desmentida": ("¡FALSA!", (0.45, 1.0, 0.6), 0.8),
                "venta": ("¡VENDIDO!", (1.0, 0.85, 0.3), 0.35), "visto": ("¡TE RECONOCIÓ!", (1.0, 0.32, 0.28), 0.6)}

    def _momentos(self, p, dt):
        """Lo que pasa en el mundo se nota: texto que salta, polvo de color, temblor y destello."""
        self.sacudida = max(0.0, self.sacudida - dt * 2.5)
        for tipo, x, z in p.eventos:
            texto, col, fuerza = self.MOMENTOS[tipo]
            if tipo == "venta" and p.venta:            # un solo texto con lo cobrado: dos a la vez se pisaban
                texto = f"{texto}  +${p.venta['precio']}"
            y = altura(x, z)
            self.ui.flotar(texto, x, y + (2.2 if tipo == "venta" else 2.6), z, col)
            for _ in range(18):
                self.polvo.append([x + random.uniform(-0.4, 0.4), y + 1.2, z + random.uniform(-0.4, 0.4),
                                   random.uniform(-1.5, 1.5), random.uniform(1.0, 2.6), random.uniform(-1.5, 1.5),
                                   random.uniform(0.6, 1.1), col])
            self.sacudida = max(self.sacudida, fuerza)
            self.destello = (col, self.tiempo)
        p.eventos.clear()

    # ------------------------------------------------------------------ polvo al caminar
    def _soltar_polvo(self, j, suelo):
        col = (0.78, 0.66, 0.5) if suelo == 'tierra' else (0.5, 0.68, 0.36)
        for _ in range(5):
            self.polvo.append([j.x + random.uniform(-0.25, 0.25), j.y + 0.08, j.z + random.uniform(-0.25, 0.25),
                               random.uniform(-0.5, 0.5), random.uniform(0.5, 1.2), random.uniform(-0.5, 0.5),
                               random.uniform(0.35, 0.7), col])
        del self.polvo[:-60]

    def _actualizar_polvo(self, dt):
        for q in self.polvo:
            q[0] += q[3] * dt
            q[1] += q[4] * dt
            q[2] += q[5] * dt
            q[4] *= 1 - 1.5 * dt
            q[6] -= dt
        self.polvo = [q for q in self.polvo if q[6] > 0]

    def _dibujar_polvo(self):
        if not self.polvo or A.calidad == 'baja':
            return
        glDisable(GL_LIGHTING)
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glDepthMask(GL_FALSE)
        glEnable(GL_POINT_SMOOTH)
        glPointSize(10.0 if A.calidad == 'alta' else 7.5)
        glBegin(GL_POINTS)
        for q in self.polvo:
            glColor4f(*q[7], min(0.8, q[6] * 1.4))
            glVertex3f(q[0], q[1], q[2])
        glEnd()
        glDepthMask(GL_TRUE)
        glEnable(GL_LIGHTING)
        glEnable(GL_TEXTURE_2D)
        glColor3f(1, 1, 1)

    # ------------------------------------------------------------------ sonido
    def _sonidos(self, dt):
        """Qué música, ambiente y sonidos continuos tocan en este cuadro (ver aldea/audio.py)."""
        p = self.partida
        if self.pausa and self.estado == 'jugando':
            audio.actualizar(dt)
            return
        if self.estado == 'menu' or p is None:
            audio.musica('menu')
            audio.actualizar(dt)
            return
        j = p.jugador
        audio.oyente(j.x, j.z, *self.camaras.vectores_movimiento())
        if p.intro:
            audio.musica('menu')
        elif p.fase == 'jugando':
            audio.musica({'manana': 'manana', 'regreso': 'tarde'}.get(p.fase_dia(), 'noche'))
            paso = int(j.fase / math.pi)            # cada media vuelta del ciclo de caminar, un pie toca el suelo
            if paso != self._paso and j.anim > 0.5 and j.hs <= 0.0:
                suelo = self.mundo.suelo(j.x, j.z)
                audio.efecto('paso_' + suelo)
                self._soltar_polvo(j, suelo)
            self._paso = paso
            if self._en_aire and j.hs <= 0.0:
                audio.efecto('aterrizaje')
            self._en_aire = j.hs > 0.0
            audio.pregones(dt, self.vendedores, self.ambiente.hora < 0.6)
        else:
            clave = guion.clave_final(p)
            audio.musica('final_' + clave)
            # con la animación, las voces las lleva ella; y durante el remate no suena nada del final: si no,
            # empezaba una línea que la película cortaba al arrancar (con --final, una de las últimas)
            if not self.final and self.remate is None:
                self._sonidos_final(p, clave)
        audio.actualizar(dt, jugando=True, hora=self.ambiente.hora,
                         analizando=p.fase == 'jugando' and p.analizando is not None)

    def _sonidos_final(self, p, clave):
        """Narración y efectos del final, al ritmo de los textos que aparecen en pantalla."""
        pasos = guion.FINALES[clave]['pasos']
        while self._final_i < len(pasos) and p.tiempo_final >= pasos[self._final_i][0]:
            cuando, texto = pasos[self._final_i][:2]
            self._final_i += 1
            if p.tiempo_final - cuando < 1.0:       # con --final se empieza a mitad: no amontonar voces
                audio.narrar(f"razon_{p.razon_clave}" if "{razon}" in texto else f"final_{clave}_{self._final_i}",
                             encolar=True)
        efectos = guion.EFECTOS_FINAL[clave]
        while self._final_ef < len(efectos) and p.tiempo_final >= efectos[self._final_ef][0]:
            cuando, efecto = efectos[self._final_ef]
            self._final_ef += 1
            if p.tiempo_final - cuando < 1.0:
                audio.efecto(efecto)

    # ------------------------------------------------------------------ dibujo
    def _dibujar(self):
        if not self.captura:
            self.real = tuple(pygame.display.get_window_size())      # sigue al tamaño actual de la ventana (si la maximizan)
        glViewport(0, 0, *self.real)
        glClearColor(*self.ambiente.color_niebla(), 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        self.ambiente.fondo()

        p = self.partida
        if p and self.estado == 'jugando' and p.fase == 'jugando' and p.en_cuarto():
            glMatrixMode(GL_PROJECTION)
            glLoadIdentity()
            gluPerspective(A.fov - 5.0, self.real[0] / max(1, self.real[1]), 0.1, 60.0)
            glMatrixMode(GL_MODELVIEW)
            glLoadIdentity()
            cuarto.dibujar((p.sueno['t'] - 5.2) * 9.8 / p.sueno['largo'], p.jugador, self.tiempo)   # el amanecer llega al final
            self.ui.guardar_matrices()
            self._interfaz()
            return
        intro = None                        # la intro o el final animado que se está viendo
        if p and self.estado == 'jugando':
            if p.intro and self.intro:
                intro = self.intro
            elif p.fase != 'jugando' and self.final:
                intro = self.final
        mezcla = None                       # la cámara se acerca a la venta de un amuleto
        if p and p.venta and not intro and self.estado == 'jugando' and p.fase == 'jugando':
            mezcla = venta.plano(p, self.camaras.pos)
        fov = float(A.fov) if self.camaras.modo == PRIMERA and self.estado == 'jugando' else A.fov - 15.0
        if mezcla:
            fov += (A.fov - 15.0 - fov) * mezcla[0]
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(intro.fov(A.fov - 15.0) if intro else fov,
                       self.real[0] / max(1, self.real[1]), 0.12, A.p['alcance'])
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        j = p.jugador if p else None
        fp = bool(self.estado == 'jugando' and self.camaras.modo == PRIMERA and not intro
                  and not (mezcla and mezcla[0] > 0.12))
        if intro:
            foco = intro.aplicar_camara()
        elif self.estado == 'jugando':
            self.camaras.aplicar(j, mezcla)
            if self.sacudida > 0:                       # temblor corto al convencer, desmentir o vender
                k = self.sacudida * 0.25
                glTranslatef(random.uniform(-k, k), random.uniform(-k, k), 0)
            foco = [j.x, j.y, j.z]
        else:
            self.camaras.orbital.aplicar()
            foco = self.camaras.orbital.objetivo
        self.ui.guardar_matrices()
        extra = intro.luces_extra() if intro else (ronda.luces(p) if p and self.estado == 'jugando' else [])
        self.ambiente.aplicar(self.mundo.antorchas + extra, foco, self.tiempo)

        self.mundo.noche = max(0.0, min(1.0, (self.ambiente.hora - 0.3) / 0.4))
        self.mundo.rotas = p.rotas() if p and self.estado == 'jugando' and not intro else set()
        self.mundo.dibujar()
        gente = list(self.vendedores)
        if intro:
            gente += intro.actores()
        elif p:
            gente += [j] + ([] if p.ia_dormido else [p.ia]) + p.visibles()
        for q in gente:
            q.sombra()
        glEnable(GL_TEXTURE_2D)
        for q in gente:
            q.dibujar(primera_persona=(q is j and fp))
        if intro:
            intro.dibujar_3d(self.tiempo)
        elif p:
            venta.colgantes(p, self.tex)
            self._objetos_del_juego(p)
            ronda.dibujar(p, self.tiempo)
            venta.dibujar(p, self.tex, self.tiempo)
            self._marcadores(p)
            self._dibujar_polvo()
        self._llamas(foco)
        if self.estado == 'jugando' and p.fase != 'jugando' and not intro and self.remate is None:
            self._escena_final(p)
        if fp and p.fase == 'jugando':
            glClear(GL_DEPTH_BUFFER_BIT)
            glLoadIdentity()
            j.dibujar_brazos_vista()
        if intro:
            intro.tras_escena()          # guarda el cuadro para los fundidos encadenados
        self._interfaz()

    _listas_cilindro = {}

    def _cilindro(self, x, y, z, r, h, lados, tapa):
        """malla.cilindro, pero compilado una vez por forma (estos anillos y haces se dibujan cada cuadro)."""
        clave = (lados, tapa)
        if clave not in self._listas_cilindro:
            lista = glGenLists(1)
            glNewList(lista, GL_COMPILE)
            malla.cilindro(0, 0, 0, 1.0, 1.0, lados, tapa=tapa)
            glEndList()
            self._listas_cilindro[clave] = lista
        glPushMatrix()
        glTranslatef(x, y, z)
        glScalef(r, h, r)
        glCallList(self._listas_cilindro[clave])
        glPopMatrix()

    def _marcadores(self, p):
        """Guías en el mundo para saber adónde ir: haz de luz y flechas en el suelo hacia el objetivo; de noche,
        anillos en los caminos de entrada y las vallas que se pueden romper; un anillo del color de cada insumo
        (con haz de luz si te hace falta)."""
        if p.fase != 'jugando' or p.intro or p.venta:
            return
        glDisable(GL_LIGHTING)
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glDepthMask(GL_FALSE)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        pulso = 0.75 + 0.25 * math.sin(self.tiempo * 4)
        mer = p.rol == 'comerciante'
        if mer and p.fase_dia() == 'noche':
            for (x, z) in p.mundo.entradas:
                y = altura(x, z)
                glColor4f(1.0, 0.85, 0.3, 0.30 * pulso)
                self._cilindro(x, y + 0.05, z, 2.0, 0.12, 20, tapa=True)
                glColor4f(1.0, 0.85, 0.3, 0.12)
                self._cilindro(x, y, z, 0.18, 7.0, 8, tapa=False)
            if "destrozo" in p.plan_noche()[0]:
                self._brillo_valla({i for t in p.tramos_libres(solo_junto=True) for i in t["piezas"]}, pulso)
        if mer:
            hace_falta = {k for k, tengo, nec in p.plan_noche()[1] if tengo < nec}
            for r in p.recursos:
                if r.activo:
                    col = BRILLO_INSUMO[r.tipo]
                    glColor4f(*col, 0.34 * pulso)
                    self._cilindro(r.x, r.y + 0.05, r.z, 0.9, 0.08, 14, tapa=True)
                    if r.tipo in hace_falta:
                        glColor4f(*col, 0.16)
                        self._cilindro(r.x, r.y, r.z, 0.12, 6.0, 8, tapa=False)
        txt, destino = p.objetivo()
        if destino:
            x, z = destino
            y = altura(x, z)
            glColor4f(0.3, 0.95, 1.0, 0.33 * pulso)
            self._cilindro(x, y, z, 0.45, 14.0, 12, tapa=False)
            glColor4f(0.3, 0.95, 1.0, 0.55)
            self._cilindro(x, y + 0.05, z, 1.4 * pulso, 0.1, 20, tapa=True)
            self._flechas_suelo(p.jugador, (p.paso_guia(destino) or destino)[:2])
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)
        glEnable(GL_TEXTURE_2D)
        glColor3f(1, 1, 1)

    def _brillo_valla(self, piezas, pulso):
        """Las piezas de valla que se pueden romper brillan en rojo, con una cortina de luz encima."""
        valla = modelo.cargar("valla", self.tex)
        for i in piezas:
            x, y, z, yaw, _ = self.mundo.vallas[i]
            glColor4f(1.0, 0.32, 0.15, 0.55 * pulso)
            glPushMatrix()
            glTranslatef(x, y, z)
            glRotatef(yaw, 0, 1, 0)
            glScalef(1.0, 1.03, 1.9)
            for _, lista, _, _ in valla.grupos:
                glCallList(lista)
            glPopMatrix()
            x1, z1 = x + math.cos(math.radians(yaw)) * 1.5, z - math.sin(math.radians(yaw)) * 1.5
            y1 = altura(x1, z1)
            glBegin(GL_QUADS)
            glColor4f(1.0, 0.35, 0.2, 0.3 * pulso)
            glVertex3f(x, y + 0.05, z)
            glVertex3f(x1, y1 + 0.05, z1)
            glColor4f(1.0, 0.35, 0.2, 0.0)
            glVertex3f(x1, y1 + 2.4, z1)
            glVertex3f(x, y + 2.4, z)
            glEnd()

    def _flechas_suelo(self, j, destino):
        """Flechas en el suelo que salen del jugador hacia el objetivo y avanzan hacia él."""
        dx, dz = destino[0] - j.x, destino[1] - j.z
        d = math.hypot(dx, dz)
        if d < 3.5:
            return
        ux, uz = dx / d, dz / d
        nx, nz = -uz, ux
        fase = (self.tiempo * 1.6) % 1.0
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(-2.0, -2.0)
        glBegin(GL_QUADS)
        for i in range(6):
            k = i + fase
            s = 1.7 + k * 1.5
            if s > d - 1.6:
                break
            alfa = 0.55 * min(1.0, k / 0.7) * (1.0 - k / 6.0)
            glColor4f(0.3, 0.95, 1.0, alfa)
            cx, cz = j.x + ux * s, j.z + uz * s
            punta = (cx + ux * 0.32, cz + uz * 0.32)
            for lado in (1, -1):
                ala = (cx - ux * 0.22 + nx * lado * 0.48, cz - uz * 0.22 + nz * lado * 0.48)
                for (px, pz) in (punta, ala, (ala[0] - ux * 0.22, ala[1] - uz * 0.22),
                                 (punta[0] - ux * 0.22, punta[1] - uz * 0.22)):
                    glVertex3f(px, altura(px, pz) + 0.1, pz)
        glEnd()
        glDisable(GL_POLYGON_OFFSET_FILL)

    def _objetos_del_juego(self, p):
        if p.rol == 'comerciante':          # los insumos solo le sirven al comerciante
            for r in p.recursos:
                if not r.activo:
                    continue
                glPushMatrix()
                glTranslatef(r.x, r.y + 0.05 + 0.04 * math.sin(self.tiempo * 2 + r.x), r.z)
                glRotatef(self.tiempo * 25 + r.z * 40, 0, 1, 0)
                modelo.cargar(reglas.MODELO_RECURSO[r.tipo], self.tex).dibujar()
                glPopMatrix()
        for q in p.pistas:
            if q.reparada:
                continue
            glPushMatrix()
            glTranslatef(q.x, q.y + 0.04, q.z)
            glRotatef(q.yaw, 0, 1, 0)
            glPushMatrix()
            glScalef(q.ancho, 1.0, 1.0)         # el destrozo se estira a lo largo de la valla que rompió
            modelo.cargar(reglas.MODELO_PISTA[q.tipo], self.tex).dibujar()
            glPopMatrix()
            if q.falsa:
                glTranslatef(0, 0.3 * math.sin(self.tiempo * 3) + 0.2, 0)
                modelo.cargar("marca_falsa", self.tex).dibujar()
            glPopMatrix()

    def _escena_final(self, p):
        """Silueta de la Bestia sobre la muralla, o el acreedor encapuchado."""
        mercader = p.rol == 'comerciante'
        if (mercader and p.fase == 'gano') or (not mercader and p.fase == 'perdio'):
            k = min(1.0, self.bestia_t / 4.0)
            # resplandor rojizo detrás de la muralla (las antorchas del truco)
            glDisable(GL_LIGHTING)
            glDisable(GL_TEXTURE_2D)
            glEnable(GL_BLEND)
            glDepthMask(GL_FALSE)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE)
            glColor4f(0.9, 0.25, 0.08, 0.16 * k)
            malla.esfera(0, altura(0, -46) + 8, -48, 17 * k + 1, cortes=12, bandas=8)
            glDepthMask(GL_TRUE)
            glDisable(GL_BLEND)
            glEnable(GL_LIGHTING)
            glEnable(GL_TEXTURE_2D)
            glPushMatrix()
            glTranslatef(0, altura(0, -36) - 1.0 + 0.3 * math.sin(self.tiempo * 0.8), -36)
            glScalef(k * 1.5, k * 1.5, k * 1.5)
            modelo.cargar("bestia", self.tex).dibujar()
            glPopMatrix()
        elif mercader and p.fase == 'perdio':
            j = p.jugador
            glPushMatrix()
            glTranslatef(j.x - math.sin(math.radians(j.yaw)) * 2.4, j.y, j.z - math.cos(math.radians(j.yaw)) * 2.4)
            glRotatef(j.yaw, 0, 1, 0)
            glScalef(1.15, 1.15, 1.15)
            modelo.cargar("encapuchado", self.tex).dibujar()
            glPopMatrix()

    def _llamas(self, foco):
        """Llamas de las antorchas (brillan sin recibir luz)."""
        k = self.ambiente.factor_noche()
        if k <= 0.01:
            return
        glDisable(GL_LIGHTING)
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glDepthMask(GL_FALSE)
        for i, (x, y, z) in enumerate(self.mundo.antorchas):
            if abs(x - foco[0]) > 45 or abs(z - foco[2]) > 45:
                continue
            f = 0.85 + 0.15 * math.sin(self.tiempo * 11 + i * 1.7)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE)
            glColor4f(1.0, 0.45, 0.1, 0.22 * k * f)
            malla.esfera(x, y + 0.05, z, 0.62 * f, cortes=8, bandas=5)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glColor4f(1.0, 0.68 + 0.12 * f, 0.18, 1.0)
            malla.esfera(x, y, z, 0.2 * f, achatada=1.5, cortes=6, bandas=4)
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)
        glEnable(GL_TEXTURE_2D)
        glColor3f(1, 1, 1)

    def _raton_logico(self):
        """Posición del ratón en las coordenadas 1280x720 de la interfaz."""
        mx, my = pygame.mouse.get_pos()
        ancho, alto = self.real
        return mx * ANCHO / ancho, my * ALTO / alto

    def _interfaz(self):
        ui = self.ui
        ui.real, ui.tex = self.real, self.tex
        ui.inicio()
        if self.estado == 'menu':
            self.tarjeta = ui.menu(self.tiempo, self._raton_logico())
        elif self.partida.intro and self.intro:
            self.intro.dibujar_2d(ui)
        elif self.partida.fase != 'jugando' and self.final:
            self.final.dibujar_2d(ui)
        else:
            p = self.partida
            ui.burbujas(p.visibles() + ([] if p.ia_dormido else [p.ia]), p)
            ui.etiquetas(p)
            ui.tick = self.tiempo
            if p.fase == 'jugando' and self.pausa:
                ui.pausa(self.tiempo)          # sin el HUD debajo: la tarjeta del objetivo quedaba bajo el título
            elif p.fase == 'jugando':
                if p.sueno:
                    ui.sueno(p, self.tiempo)
                else:
                    if p.mascara > 0:
                        ui.mascara(p)
                    ui.hud(p, self.camaras, self.fps)
                    ui.transicion(p)
                if not p.quiz:
                    ui.subtitulos(p)
                if p.quiz:
                    ui.quiz(p.quiz, self._raton_logico())
                if self.destello and self.tiempo - self.destello[1] < 0.35:
                    ui.destello(self.destello[0], 1 - (self.tiempo - self.destello[1]) / 0.35)
                if self.como:
                    ui.como_jugar(p.rol, self.tiempo)
            elif self.remate is not None:
                ui.hud(p, self.camaras, self.fps)
                ui.remate(p, self.remate, self.REMATE)
            else:
                ui.final(p)
        if self.creditos:
            ui.creditos(self.tiempo)
        ui.fin()

    def _guardar_captura(self, ruta):
        from PIL import Image
        datos = glReadPixels(0, 0, *self.real, GL_RGB, GL_UNSIGNED_BYTE)
        Image.frombytes("RGB", self.real, bytes(datos)).transpose(
            Image.FLIP_TOP_BOTTOM).save(ruta)
        print("captura guardada en", ruta)

    # ------------------------------------------------------------------ pruebas automáticas
    def _simular_bot(self):
        """Juega solo (sin dibujar) para comprobar que el juego se puede ganar: --bot [comerciante|detective]."""
        rol = 'detective' if self.args.get('bot') == 2 else 'comerciante'
        self.nueva_partida(rol)
        p = self.partida
        j = p.jugador
        dt = 1 / 30
        sig_pista = 0.0
        ultimo, atasco = (0.0, 0.0), 0
        pasos = 0
        while p.fase == 'jugando' and pasos < 30 * 360:   # (las ventas pausan el día)
            pasos += 1
            if p.venta:
                p.actualizar(dt, True)
                continue
            if rol == 'comerciante':
                destino = None
                if p.recurso_cercano():
                    p.interactuar()
                lista = [x for x in p.recursos if x.activo]
                fase = p.fase_dia()
                if fase == 'noche' and p.mascara <= 0 and p.mascara_espera <= 0 and ronda.peligro(p) > 0.3:
                    p.alternar_mascara()            # un chismoso lo está mirando: la máscara antes de que lo reconozca
                vivas = {x.tipo for x in p.activas()}
                posibles = [t for t in reglas.TIPOS if t not in vivas and
                            all(p.inv[k] >= v for k, v in reglas.RECETAS[t].items())]
                visibles = p.visibles()
                convencidos = [a for a in visibles if a.convencido and a.compras < 3 and
                               reglas.PERSONALIDADES[a.personalidad]['compra']]
                sin_oir = [a for a in visibles if not a.convencido and a.personalidad != 'bromista' and
                           any(q.id not in a.vistas_ids for q in p.activas())]
                if fase == 'noche' and posibles:
                    if posibles[0] == 'destrozo':
                        tr = p.tramo_sugerido()
                        destino = (tr['x'], tr['z']) if tr else None
                        cerca = p.tramo_cercano() is not None
                    else:
                        ex, ez = min(p.mundo.entradas, key=lambda e: (e[0] - j.x) ** 2 + (e[1] - j.z) ** 2)
                        destino = (ex, ez)
                        cerca = (ex - j.x) ** 2 + (ez - j.z) ** 2 < 25
                    if cerca and sig_pista <= 0:
                        p.fabricar(posibles[0])
                        sig_pista = 2.5
                    sig_pista -= dt
                elif convencidos:
                    c = min(convencidos, key=lambda a: (a.x - j.x) ** 2 + (a.z - j.z) ** 2)
                    destino = (c.x, c.z)
                    if p.cliente_cercano() is c:
                        p.interactuar()
                elif sin_oir:
                    c = min(sin_oir, key=lambda a: (a.x - j.x) ** 2 + (a.z - j.z) ** 2)
                    destino = (c.x, c.z)
                    if p.cliente_cercano() is c:
                        p.interactuar()
                elif lista:
                    falta = [x for x in lista if (x.tipo == 'huesos' and p.inv['huesos'] < 1) or
                             (x.tipo == 'barro' and p.inv['barro'] < 1) or (x.tipo == 'troncos' and p.inv['troncos'] < 3)]
                    r = min(falta or lista, key=lambda x: (x.x - j.x) ** 2 + (x.z - j.z) ** 2)
                    destino = (r.x, r.z)
                if destino:
                    destino = (p.paso_guia(destino) or destino)[:2]
                    dx, dz = destino[0] - j.x, destino[1] - j.z
                    d = math.hypot(dx, dz) or 1
                    if pasos % 45 == 0:
                        if (j.x - ultimo[0]) ** 2 + (j.z - ultimo[1]) ** 2 < 1.0 and d > 3:
                            atasco = 40
                        ultimo = (j.x, j.z)
                    if atasco > 0:
                        atasco -= 1
                        dx, dz, d = -dz, dx, 1.0
                    j.mover(dx / d * (d > 1.6), dz / d * (d > 1.6), dt, self.mundo)
                if p.dinero >= 40 and not p.botas:
                    p.comprar_botas()
            else:
                vivas = p.activas()
                if vivas:
                    q = min(vivas, key=lambda x: (x.x - j.x) ** 2 + (x.z - j.z) ** 2)
                    dx, dz = q.x - j.x, q.z - j.z
                    d = math.hypot(dx, dz) or 1
                    j.mover(dx / d * (d > 1.2), dz / d * (d > 1.2), dt, self.mundo)
                    if p.quiz:
                        if p.quiz['resultado'] is None:
                            c = p.quiz['correcta']
                            p.responder(c if random.random() < 0.7 else (c + 1) % 3)
                    elif d < 2.5:
                        p.interactuar()
            p.actualizar(dt, True)
        print(f"BOT {rol}: {p.fase} - {p.razon}  (t={pasos * dt:.0f}s, ronda {p.ronda}, dinero {p.dinero}, "
              f"desmentidas {p.desmentidas}, convencidos {p.n_convencidos()}, fab {p.fabricadas}, vend {p.vendidas}, "
              f"credibilidad {p.credibilidad}, reconocido {p.reconocido}, inv {p.inv})")
        pygame.quit()


def leer_argumentos(argv):
    """Banderas de prueba: --captura f.png --hora h --yaw g --dist m --pitch g --x m --z m
    --camara 1|3 --rol 1|2 --final 1..6 --bot 1|2 --sin-audio --log-audio (muestra cada sonido)
    --intro s (la intro animada del rol en el segundo s)
    --final: 1 comerciante gana · 2 comerciante pierde (tiempo) · 3 detective gana · 4 detective pierde (tiempo)
    · 5 comerciante sin credibilidad · 6 detective sin credibilidad. Antes de cada final se ve su remate;
    --tfinal s se lo salta y va directo a ese segundo del final."""
    args, i = {}, 0
    while i < len(argv):
        clave = argv[i]
        if clave == '--captura':
            args['captura'] = argv[i + 1]
        elif clave == '--calidad':
            args['calidad'] = argv[i + 1]
        elif clave in ('--sin-audio', '--log-audio'):
            args[clave[2:].replace('-', '_')] = True
            i += 1
            continue
        elif clave in ('--hora', '--yaw', '--dist', '--pitch', '--x', '--z', '--camara', '--rol',
                       '--final', '--bot', '--cuadros', '--tfinal', '--intro'):
            args[clave[2:]] = float(argv[i + 1])
        else:
            i += 1
            continue
        i += 2
    for k in ('camara', 'rol', 'final', 'bot'):
        if k in args:
            args[k] = int(args[k])
    return args


def main():
    """Arranca el juego. Si algo falla (o el sistema lo cierra de golpe) queda el motivo en crash.log."""
    import faulthandler
    import traceback
    ruta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "crash.log")
    registro = open(ruta, "w", encoding="utf8")
    faulthandler.enable(file=registro, all_threads=True)      # también cuando se cae por dentro de OpenGL/SDL
    try:
        Juego(leer_argumentos(sys.argv[1:])).ejecutar()
    except Exception:
        traceback.print_exc(file=registro)
        registro.flush()
        raise
