"""Sonido del juego con pygame.mixer: música por fase con fundido, efectos (algunos suenan desde
su lugar en el mundo: más bajo si están lejos y a la izquierda o derecha), ambiente de día y de
noche, y voces del narrador, los aldeanos, los vendedores y los protagonistas.

Los archivos van en assets/audio/ como .mp3 (tal como se descargan de Suno o ElevenLabs), .wav u
.ogg. Ojo: el .ogg tiene que ser Vorbis; el Opus o FLAC dentro de .ogg no se puede leer. Para
convertir:  ffmpeg -i entrada.mp3 -ac 2 -c:a vorbis -strict -2 -q:a 5 salida.ogg
Si falta un archivo, ese sonido no suena y el juego sigue igual, así que se pueden ir agregando
de a poco. Para ver qué hay, qué falta y qué archivos no se pueden leer:

    python -m aldea.audio          lista de comprobación en la terminal
    python -m aldea.audio --md     reescribe assets/audio/LISTA.md

Variantes: en lugar de un archivo (efectos/paso_tierra.ogg) puede haber una carpeta con el mismo
nombre (efectos/paso_tierra/) con varios archivos dentro; cada vez se elige uno al azar.
"""
import math
import os
import random
import sys

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

from . import guion  # noqa: E402
from .ajustes import A  # noqa: E402

RAIZ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "audio")
EXTENSIONES = (".ogg", ".mp3", ".wav")   # si hay dos con el mismo nombre, gana la primera
CONVERTIR = "ffmpeg -i entrada.mp3 -ac 2 -c:a vorbis -strict -2 -q:a 5 salida.ogg"
RADIO = 30.0            # metros a los que un sonido del mundo deja de oírse
MAX_VOCES_ALDEANOS = 2  # cuántos aldeanos pueden hablar a la vez (el resto solo muestra la burbuja)

# ------------------------------------------------------------------ qué sonidos usa el juego
MUSICA = [   # (archivo, cuándo suena, estilo para pedirla)
    ("menu", "Menú e introducción de cada rol", "misterioso y tranquilo"),
    ("manana", "Mañana: los aldeanos trabajan fuera (22 s por ronda)", "folk ligero y cálido, ritmo calmado"),
    ("tarde", "Tarde: vuelven por los caminos (22 s por ronda)", "sube la tensión, ritmo medio"),
    ("noche", "Anochecer en la plaza y la noche (26 s + 40 s seguidos)", "oscuro, tensión creciente"),
    ("final_comerciante_gana", "Final: la Bestia sobre la muralla y se descubre el engaño", "revelación y caos"),
    ("final_comerciante_pierde", "Final: el acreedor encapuchado se lo lleva todo", "grave, amenazante"),
    ("final_detective_gana", "Final: caso resuelto", "triunfo sobrio"),
    ("final_detective_pierde", "Final: aparece la Bestia", "terror"),
]
EFECTOS = [  # (archivo, cuándo suena, volumen relativo)
    ("paso_tierra", "Pasos del jugador en la plaza y los caminos", 0.12),
    ("paso_pasto", "Pasos del jugador sobre pasto (si falta, usa paso_tierra)", 0.06),
    ("salto", "El jugador salta", 0.5),
    ("aterrizaje", "El jugador cae al suelo", 0.5),
    ("recoger", "Recoger un insumo (tronco, hueso o barro)", 0.7),
    ("fabricar_huella", "Fabricar una huella falsa (Z)", 0.8),
    ("fabricar_aullido", "Fabricar un aullido falso (X)", 0.8),
    ("fabricar_destrozo", "Fabricar un destrozo (V)", 0.8),
    ("reforzar", "Reforzar una pista que el detective analiza", 0.8),
    ("analisis", "BUCLE mientras el detective mantiene E sobre una pista", 0.5),
    ("desmentida", "El jugador detective desmiente una pista", 0.9),
    ("pista_perdida", "El detective rival le desmiente una pista al comerciante", 0.8),
    ("interrogar", "Interrogar a un aldeano", 0.6),
    ("venta", "Vender un amuleto (monedas)", 0.8),
    ("botas", "Comprar las botas veloces", 0.7),
    ("mascara", "El comerciante se pone o se quita la máscara (F, de noche). Si falta, suena botas", 0.7),
    ("visto", "Un chismoso de ronda reconoce al comerciante. Si falta, suena pista_perdida", 0.8),
    ("convencido", "Un aldeano empieza a creer en la Bestia (suena desde el aldeano)", 0.6),
    ("rumor", "Un aldeano le cuenta el rumor a otro (suena desde el aldeano)", 0.35),
    ("campanas", "Alarma de la aldea: la aldea entera cree", 0.8),
    ("aullido_lejano", "Aullido lejano de noche, cada 16 a 32 s", 0.45),
    ("ambiente_dia", "BUCLE de día: pájaros, viento, aldea", 0.45),
    ("ambiente_noche", "BUCLE de noche: grillos, viento", 0.45),
    ("transicion_dia", "Pantalla negra 'Día N' al empezar cada día", 0.7),
    ("rugido", "Rugido de la Bestia en los finales", 1.0),
    ("pasos_acreedor", "Pasos del acreedor encapuchado (final)", 0.9),
    ("clic", "Teclas del menú, de la introducción y de los finales", 0.6),
]
VOL_EFECTO = {n: v for n, _, v in EFECTOS}
ALTERNATIVAS = {"paso_pasto": "paso_tierra", "mascara": "botas", "visto": "pista_perdida"}


def lista():
    """[(sección, archivo sin extensión, descripción)] de todos los sonidos que el juego reproduce."""
    filas = []
    for n, cuando, estilo in MUSICA:
        filas.append(("Música", f"musica/{n}", f"{cuando}. Estilo: {estilo}"))
    for n, cuando, _ in EFECTOS:
        filas.append(("Efectos", f"efectos/{n}", cuando))
    for rol, texto in guion.NARRACION_INTRO.items():
        filas.append(("Narrador", f"voces/narrador/intro_{rol}", f"«{texto}» (introducción del {rol})"))
    for n, texto in guion.NOCHES.items():
        filas.append(("Narrador", f"voces/narrador/noche_{n}", f"«{texto}»"))
    for clave, final in guion.FINALES.items():
        for i, paso in enumerate(final["pasos"], 1):
            texto = paso[1].strip("«»")
            if "{razon}" not in texto:
                voz = f" (VOZ DEL {paso[2].upper()})" if len(paso) > 2 else ""
                filas.append(("Narrador", f"voces/narrador/final_{clave}_{i}", f"«{texto}»{voz}"))
    for n, frases in guion.PENSAMIENTOS.items():
        for i, texto in enumerate(frases, 1):
            filas.append(("Narrador", f"voces/narrador/pensamiento_{n}_{i}", f"«{texto}» (VOZ DEL DETECTIVE, baja, como pensando; noche {n})"))
    for clave in guion.RAZONES_EN_PANTALLA:
        filas.append(("Narrador", f"voces/narrador/razon_{clave}", f"«{guion.RAZONES[clave]}» (1.ª línea de un final)"))
    for genero in ("hombre", "mujer"):
        for clave, (texto, cuando) in guion.ALDEANOS.items():
            filas.append(("Aldeanos", f"voces/aldeanos/{genero}_{clave}", f"«{texto}» ({cuando})"))
    for puesto, (genero, quien, pregones) in guion.VENDEDORES.items():
        textos = " / ".join(f"«{t}»" for t in pregones)
        filas.append(("Vendedores", f"voces/vendedores/{puesto}",
                      f"Carpeta con un archivo por pregón. {quien.capitalize()} (voz de {genero}): {textos}"))
    for clave, (texto, cuando) in guion.PERSONAJES.items():
        filas.append(("Protagonistas", f"voces/personajes/{clave}", f"«{texto}» ({cuando})"))
    return filas


# ------------------------------------------------------------------ estado
_activo = False
_log = False
_archivos = {}           # ruta relativa -> [rutas de archivo]
_sonidos = {}            # ruta de archivo -> pygame.mixer.Sound (None si no se pudo cargar)
_ultimo = {}             # ruta relativa -> última variante elegida
_ultimo_efecto = {}      # efecto -> ms en que sonó por última vez (evita copias sumadas)
_canal = {}              # canales reservados: dia, noche, analisis, narrador
_oyente = [0.0, 0.0, (0.0, 1.0), (-1.0, 0.0)]   # x, z, adelante, derecha
_musica = {"actual": None, "objetivo": None, "k": 0.0, "duck": 1.0}
_amb = {"dia": 0.0, "noche": 0.0}
_analisis = [False]
_cola_narrador = []
_pendientes = []         # [segundos, función]: voces que esperan su turno
_voz_de = {}             # id(aldeano) -> (canal, sonido)
_otras_voces = []        # (canal, sonido) de protagonistas y vendedores que están sonando
_espera = {}             # clave -> segundos hasta poder repetir (frases de protagonistas)
_reloj = {"aullido": 20.0, "pregon": 5.0}


def _registro(texto):
    if _log:
        print("[audio]", texto)


def iniciar(activo=True, log=False):
    """Prepara el mezclador. Con activo=False todo queda en silencio (bot de pruebas, --sin-audio)."""
    global _activo, _log
    _log = log
    if not activo:
        return
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(44100, -16, 2, 512)
        pygame.mixer.set_num_channels(32)
        pygame.mixer.set_reserved(4)
        for i, nombre in enumerate(("dia", "noche", "analisis", "narrador")):
            _canal[nombre] = pygame.mixer.Channel(i)
        _activo = True
    except pygame.error as e:
        print("[audio] no hay dispositivo de sonido, el juego seguirá en silencio:", e)


def _buscar(rel):
    if rel not in _archivos:
        base = os.path.join(RAIZ, *rel.split("/"))
        rutas = [base + e for e in EXTENSIONES if os.path.isfile(base + e)][:1]
        if os.path.isdir(base):
            rutas += sorted(os.path.join(base, f) for f in os.listdir(base) if f.lower().endswith(EXTENSIONES))
        _archivos[rel] = rutas
    return _archivos[rel]


def existe(rel):
    return bool(_buscar(rel))


def duracion(rel):
    """Segundos que dura el archivo de voces/... o efectos/... (ruta sin extensión), o None si no existe."""
    for ruta in _buscar(rel)[:1]:
        try:
            return pygame.mixer.Sound(ruta).get_length()
        except pygame.error:
            return None
    return None


def _nivelar(snd, rms_meta=5600.0, pico_max=30000.0):
    """Sube una voz grabada demasiado baja (p. ej. los pensamientos susurrados) al nivel de las demás voces."""
    try:
        import numpy as np
        datos = pygame.sndarray.array(snd)
        f = datos.astype(np.float32)
        rms = float(np.sqrt((f ** 2).mean())) or 1.0
        ganancia = min(rms_meta / rms, pico_max / max(1.0, float(np.abs(f).max())))
        if ganancia < 1.3:
            return snd
        return pygame.sndarray.make_sound(np.clip(f * ganancia, -32767, 32767).astype(datos.dtype))
    except Exception:
        return snd


def _sonido(rel):
    """Un Sound para la ruta relativa (sin extensión), eligiendo una variante al azar; None si no hay."""
    rutas = _buscar(rel)
    if not rutas:
        return None
    opciones = [r for r in rutas if r != _ultimo.get(rel)] or rutas
    ruta = random.choice(opciones)
    _ultimo[rel] = ruta
    if ruta not in _sonidos:
        try:
            _sonidos[ruta] = _nivelar(pygame.mixer.Sound(ruta)) if "voces" in ruta else pygame.mixer.Sound(ruta)
        except pygame.error as e:
            print(f"[audio] no se pudo cargar {ruta}: {e}. Revisa con: python -m aldea.audio")
            _sonidos[ruta] = None
    return _sonidos[ruta]


def _lados(pos=None, pan=None):
    """Volumen (izquierda, derecha) según dónde suena respecto al jugador."""
    if pan is not None:
        return 1.0 - 0.7 * max(0.0, pan), 1.0 - 0.7 * max(0.0, -pan)
    if pos is None:
        return 1.0, 1.0
    x, z, _, (rx, rz) = _oyente
    dx, dz = pos[0] - x, pos[1] - z
    d = math.hypot(dx, dz)
    k = max(0.0, 1.0 - d / RADIO) ** 1.6
    if d < 0.5:
        return k, k
    lado = (dx * rx + dz * rz) / d          # -1 a la izquierda, 1 a la derecha
    return k * (1.0 - 0.6 * max(0.0, lado)), k * (1.0 - 0.6 * max(0.0, -lado))


def _reproducir(snd, vol, pos=None, pan=None, maxtime=0):
    izq, der = _lados(pos, pan)
    mayor = max(izq, der) * vol
    if mayor < 0.02:
        return None
    # El volumen va en el propio Sound (antes de sonar) y un fundido de entrada corto: si se ajustara solo el
    # canal después de play(), cada sonido empezaría un instante a volumen completo (un "golpe" al pisar).
    snd.set_volume(min(1.0, mayor))
    ch = snd.play(maxtime=maxtime, fade_ms=12)
    if ch is not None:
        m = max(izq, der) or 1.0            # el volumen ya está en el Sound; el canal solo reparte izquierda/derecha
        ch.set_volume(izq / m, der / m)
    return ch


# ------------------------------------------------------------------ lo que llama el juego
def efecto(clave, pos=None, vol=1.0, pan=None):
    """Efecto de efectos/<clave>. pos=(x, z) lo hace sonar desde ese punto del mundo."""
    _registro(f"efecto {clave}" + (f" en ({pos[0]:.0f}, {pos[1]:.0f})" if pos else ""))
    if not _activo:
        return
    # Si varios aldeanos disparan el mismo efecto en el mismo instante (p. ej. todos se convencen a la vez),
    # las copias se sumarían y sonaría demasiado fuerte: solo suena la primera.
    ahora = pygame.time.get_ticks()
    if ahora - _ultimo_efecto.get(clave, -10_000) < 150:
        return
    _ultimo_efecto[clave] = ahora
    snd = _sonido("efectos/" + clave)
    if snd is None and clave in ALTERNATIVAS:
        snd = _sonido("efectos/" + ALTERNATIVAS[clave])
    if snd is not None:
        _reproducir(snd, VOL_EFECTO.get(clave, 1.0) * vol * A.vol_efectos, pos, pan,
                    maxtime=320 if clave.startswith('paso_') else 0)


def decir(aldeano, clave, retraso=0.0):
    """Voz de un aldeano. Busca, en orden: <genero>_<personalidad>_<clave>, <genero>_<clave>, <clave>."""
    genero = getattr(aldeano, "genero", "hombre")
    if not _activo:
        _registro(f"voz {aldeano.nombre} ({aldeano.personalidad}, {genero}): {clave}")
        return
    if retraso > 0:
        _pendientes.append([retraso, lambda: decir(aldeano, clave)])
        return
    if _narrador_habla():           # mientras habla el narrador, el aldeano solo muestra su burbuja
        _registro(f"voz {aldeano.nombre}: {clave} (callada: habla el narrador)")
        return
    _registro(f"voz {aldeano.nombre} ({aldeano.personalidad}, {genero}): {clave}")
    for rel in (f"{genero}_{aldeano.personalidad}_{clave}", f"{genero}_{clave}", clave):
        snd = _sonido("voces/aldeanos/" + rel)
        if snd is not None:
            break
    else:
        return
    previo = _voz_de.pop(id(aldeano), None)
    if previo and previo[0].get_sound() is previo[1]:
        previo[0].stop()
    activas = [k for k, (ch, s) in _voz_de.items() if ch.get_busy() and ch.get_sound() is s]
    if len(activas) >= MAX_VOCES_ALDEANOS:
        return
    ch = _reproducir(snd, A.vol_voces, pos=(aldeano.x, aldeano.z))
    if ch is not None:
        _voz_de[id(aldeano)] = (ch, snd)


def _narrador_habla():
    """True mientras el narrador dice una línea o tiene otra en cola: nadie más habla encima."""
    return _activo and (_canal["narrador"].get_busy() or bool(_cola_narrador))


def _anotar(ch, snd):
    """Recuerda una voz de protagonista o vendedor que empezó a sonar, para poder callarla."""
    _otras_voces[:] = [(c, s) for c, s in _otras_voces if c.get_busy() and c.get_sound() is s]
    if ch is not None:
        _otras_voces.append((ch, snd))


def _callar_voces(ms=250):
    """Apaga con un fundido corto a los aldeanos, vendedores y protagonistas que estén hablando
    (solo si su canal sigue con esa voz: los canales se reutilizan para otros sonidos)."""
    for ch, snd in list(_voz_de.values()) + _otras_voces:
        if ch.get_busy() and ch.get_sound() is snd:
            ch.fadeout(ms)
    _voz_de.clear()
    _otras_voces.clear()


def narrar(clave, encolar=False):
    """Voz del narrador (voces/narrador/<clave>). encolar=True espera a que termine la línea anterior."""
    _registro(f"narrador {clave}")
    if not _activo:
        return
    snd = _sonido("voces/narrador/" + clave)
    if snd is None:
        return
    ch = _canal["narrador"]
    if encolar and (ch.get_busy() or _cola_narrador):
        _cola_narrador.append(snd)
        return
    _cola_narrador.clear()
    _callar_voces()                  # el narrador se oye solo: los demás diálogos se callan
    ch.play(snd)
    ch.set_volume(A.vol_voces, A.vol_voces)


def callar_narrador(ms=400):
    _cola_narrador.clear()
    if _activo:
        _canal["narrador"].fadeout(ms)


def protagonista(clave, espera=6.0):
    """Frase corta del comerciante o el detective (voces/personajes/<clave>); no se repite antes de
    `espera` s. Devuelve True si se dijo (para mostrar el subtítulo)."""
    if _espera.get(clave, 0.0) > 0:
        return False
    if _narrador_habla():            # no se le habla encima al narrador: la frase (y su subtítulo) se omite
        _registro(f"protagonista {clave} (callada: habla el narrador)")
        return False
    _espera[clave] = espera
    _registro(f"protagonista {clave}")
    if _activo:
        snd = _sonido("voces/personajes/" + clave)
        if snd is not None:
            _anotar(_reproducir(snd, A.vol_voces), snd)
    return True


def probar(cual):
    """Muestra corta al cambiar el volumen de 'efectos' o 'voces' (la música se oye sola)."""
    if not _activo:
        return
    if cual == "efectos":
        for clave in ("clic", "recoger", "fabricar_huella", "paso_tierra"):
            if existe("efectos/" + clave):
                efecto(clave)
                return
    elif cual == "voces":
        for rel in ("voces/aldeanos/hombre_que_es_eso", "voces/aldeanos/mujer_que_es_eso"):
            snd = _sonido(rel)
            if snd is not None:
                _reproducir(snd, A.vol_voces)
                return


def musica(nombre):
    """Pide la música musica/<nombre>; el cambio se hace con fundido en actualizar()."""
    if nombre != _musica["objetivo"]:
        _registro(f"música {nombre}")
        _musica["objetivo"] = nombre


def oyente(x, z, adelante, derecha):
    _oyente[:] = [x, z, adelante, derecha]


def pregones(dt, vendedores, de_dia):
    """De día, el vendedor más cercano (a menos de 18 m) pregona cada 7 a 14 s."""
    if not de_dia:
        return
    _reloj["pregon"] -= dt
    if _reloj["pregon"] > 0:
        return
    _reloj["pregon"] = random.uniform(7.0, 14.0)
    x, z = _oyente[0], _oyente[1]
    cerca = [v for v in vendedores if (v.x - x) ** 2 + (v.z - z) ** 2 < 18 ** 2]
    if not cerca:
        return
    v = random.choice(cerca)
    _registro(f"pregón {v.puesto}")
    if _activo and not _narrador_habla():
        snd = _sonido("voces/vendedores/" + v.puesto)
        if snd is not None:
            _anotar(_reproducir(snd, A.vol_voces * 0.8, pos=(v.x, v.z)), snd)


def actualizar(dt, jugando=False, hora=0.0, analizando=False):
    """Una vez por cuadro: fundidos de música y ambiente, cola del narrador, bucle de análisis."""
    for k in _espera:
        _espera[k] -= dt
    if not _activo:
        return
    listos = []
    for p in _pendientes:
        p[0] -= dt
        if p[0] <= 0:
            listos.append(p)
    for p in listos:
        _pendientes.remove(p)
        p[1]()
    nar = _canal["narrador"]
    if _cola_narrador and not nar.get_busy():
        _callar_voces()
        nar.play(_cola_narrador.pop(0))
    nar.set_volume(A.vol_voces, A.vol_voces)          # así un cambio de volumen se nota al instante
    _actualizar_musica(dt, nar.get_busy())
    _actualizar_ambiente(dt, jugando, hora)
    ch = _canal["analisis"]
    if analizando and not _analisis[0]:
        _analisis[0] = True
        snd = _sonido("efectos/analisis")
        if snd is not None:
            v = VOL_EFECTO["analisis"] * A.vol_efectos
            ch.play(snd, loops=-1)
            ch.set_volume(v, v)
    elif not analizando and _analisis[0]:
        _analisis[0] = False
        ch.fadeout(250)
    if jugando and hora > 0.75:
        _reloj["aullido"] -= dt
        if _reloj["aullido"] <= 0:
            _reloj["aullido"] = random.uniform(16.0, 32.0)
            efecto("aullido_lejano", pan=random.uniform(-1.0, 1.0))


def _actualizar_musica(dt, narrando):
    m = _musica
    if m["actual"] != m["objetivo"]:
        m["k"] -= dt / 1.2                                    # fundido de salida
        if m["k"] <= 0.0 or not pygame.mixer.music.get_busy():
            m["k"] = 0.0
            pygame.mixer.music.stop()
            m["actual"] = m["objetivo"]
            rutas = _buscar("musica/" + m["actual"]) if m["actual"] else []
            if rutas:
                try:
                    pygame.mixer.music.load(random.choice(rutas))
                    pygame.mixer.music.play(-1)
                except pygame.error as e:
                    print(f"[audio] no se pudo cargar la música {m['actual']}: {e}. Revisa con: python -m aldea.audio")
    else:
        m["k"] = min(1.0, m["k"] + dt / 1.5)                  # fundido de entrada
    duck = 0.45 if narrando else 1.0                          # baja la música mientras habla el narrador
    m["duck"] += (duck - m["duck"]) * min(1.0, dt * 3.0)
    pygame.mixer.music.set_volume(A.vol_musica * m["k"] * m["duck"])


def _actualizar_ambiente(dt, jugando, hora):
    noche = min(1.0, max(0.0, (hora - 0.35) / 0.5))
    for nombre, objetivo in (("dia", 1.0 - noche), ("noche", noche)):
        objetivo = objetivo if jugando else 0.0
        _amb[nombre] += (objetivo - _amb[nombre]) * min(1.0, dt * 1.5)
        ch = _canal[nombre]
        v = _amb[nombre] * VOL_EFECTO["ambiente_" + nombre] * A.vol_efectos
        if v > 0.01:
            if not ch.get_busy():
                snd = _sonido("efectos/ambiente_" + nombre)
                if snd is not None:
                    ch.play(snd, loops=-1)
            ch.set_volume(v, v)
        elif ch.get_busy():
            ch.stop()


# ------------------------------------------------------------------ lista de comprobación
def _legible(rel):
    """None si todos los archivos de rel se pueden abrir; si no, el nombre del primero que falla."""
    for ruta in _buscar(rel):
        try:
            if rel.startswith("musica/"):
                pygame.mixer.music.load(ruta)
            else:
                pygame.mixer.Sound(ruta)
        except pygame.error:
            return os.path.relpath(ruta, RAIZ)
    return None


def _comprobar(escribir_md=False):
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")      # solo para abrir los archivos, sin sonar
    if not pygame.mixer.get_init():
        pygame.mixer.init(44100, -16, 2, 512)
    filas = lista()
    estado = {}
    for _, rel, _ in filas:
        estado[rel] = " " if not existe(rel) else ("!" if _legible(rel) else "x")
    hechos = sum(1 for v in estado.values() if v == "x")
    malos = [(rel, _legible(rel)) for rel, v in estado.items() if v == "!"]
    secciones = []
    for sec, _, _ in filas:
        if sec not in secciones:
            secciones.append(sec)
    if not escribir_md:
        print(f"Audio del juego: {hechos}/{len(filas)} sonidos listos  (carpeta assets/audio/)")
        print("[x] listo   [ ] falta   [!] existe pero no se puede leer\n")
        for sec in secciones:
            propias = [f for f in filas if f[0] == sec]
            listos = sum(1 for f in propias if estado[f[1]] == "x")
            print(f"{sec.upper()}  ({listos}/{len(propias)})")
            for _, rel, desc in propias:
                print(f"  [{estado[rel]}] {rel:<44} {desc}")
            print()
        if malos:
            print("NO SE PUEDEN LEER (¿.ogg que no es Vorbis?). Usa el .mp3 original o convierte con:")
            print("  " + CONVERTIR)
            for rel, archivo in malos:
                print("  -", archivo)
        return
    lineas = [
        "# Lista de sonidos",
        "",
        "Generada con `python -m aldea.audio --md`. Cada archivo va en `assets/audio/<ruta>` con extensión `.mp3`",
        "(tal como se descarga de Suno o ElevenLabs), `.wav` u `.ogg`. El `.ogg` tiene que ser Vorbis; para convertir:",
        "`" + CONVERTIR + "`.",
        "",
        "Para tener variantes, crea una carpeta con ese nombre y pon varios archivos dentro: se elige uno al azar.",
        "Si un archivo falta, ese sonido no suena y el juego sigue. `python -m aldea.audio` muestra qué falta.",
        "",
        "Voces de aldeanos: opcionalmente `voces/aldeanos/<hombre|mujer>_<personalidad>_<clave>` reemplaza a la",
        "voz general para una personalidad (miedoso, bromista, valiente, chismoso, normal).",
        "",
        f"**Listos: {hechos}/{len(filas)}**",
    ]
    for sec in secciones:
        lineas += ["", f"## {sec}", ""]
        for s, rel, desc in filas:
            if s == sec:
                lineas.append(f"- [{'x' if estado[rel] == 'x' else ' '}] `{rel}`: {desc}")
    ruta = os.path.join(RAIZ, "LISTA.md")
    os.makedirs(RAIZ, exist_ok=True)
    with open(ruta, "w", encoding="utf8") as f:
        f.write("\n".join(lineas) + "\n")
    print(f"Escrita {ruta} ({hechos}/{len(filas)} listos)")


if __name__ == "__main__":
    _comprobar("--md" in sys.argv)
