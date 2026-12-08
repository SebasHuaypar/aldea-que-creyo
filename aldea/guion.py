"""Textos del juego que se leen en pantalla y que el narrador y los personajes dicen en voz alta.

Para cambiar el guion se edita solo este archivo. Cada texto tiene una clave; la voz grabada
para ese texto se llama igual (ver `python -m aldea.audio` para la lista de archivos).
"""

# ---------------------------------------------------------------- introducción de cada rol
# (texto, color). {deuda} se reemplaza por la deuda del comerciante. Voz: narrador/intro_<rol>
INTRO = {
    "comerciante": [
        ("Todos los comerciantes de la aldea venden... menos tú.", (1, 1, 1, 1)),
        ("Le debes ${deuda} a un acreedor encapuchado y tienes 3 noches para pagarle.", (1, 1, 1, 1)),
        ("Solo hay una salida: que la aldea crea que una Bestia la acecha, y venderles protección.", (1, 0.85, 0.5, 1)),
        ("", None),
        ("MAÑANA   Los aldeanos trabajan fuera. Recoge insumos (E) y fabrica pistas falsas:", (1, 0.9, 0.5, 1)),
        ("            Z huella · X aullido · V destrozo. Déjalas en los caminos de entrada.", (0.9, 0.9, 0.9, 1)),
        ("TARDE    Vuelven del trabajo por esos caminos y encuentran tus trampas.", (1, 0.65, 0.35, 1)),
        ("NOCHE    Se reúnen en la plaza, se cuentan el rumor y te compran amuletos (E).", (0.65, 0.75, 1, 1)),
        ("", None),
        ("Cuidado: el detective desmentirá tus pistas. Si lo ves analizando una, corre a reforzarla (E).", (1, 0.6, 0.6, 1)),
    ],
    "detective": [
        ("Una Bestia acecha la aldea... o eso dicen. Tú sospechas que es un montaje.", (1, 1, 1, 1)),
        ("Alguien deja huellas, cuernos y vallas rotas para que todos crean y compren protección.", (1, 1, 1, 1)),
        ("Desmiente 3 pistas falsas antes de la noche final y la Bestia nunca aparecerá.", (0.6, 1, 0.8, 1)),
        ("", None),
        ("MAÑANA   Recorre los caminos de entrada y busca pistas sospechosas.", (1, 0.9, 0.5, 1)),
        ("TARDE    Los aldeanos vuelven del trabajo: interrógalos (E) y te dirán qué vieron.", (1, 0.65, 0.35, 1)),
        ("NOCHE    Ve a cada pista marcada y mantén E para analizarla y desmentirla.", (0.65, 0.75, 1, 1)),
    ],
}

# ---------------------------------------------------------------- finales
# pasos: (segundo en que aparece, texto). {razon} se reemplaza por el motivo del final.
# Voz: narrador/final_<clave>_<n>, n = número de paso (1, 2, 3...). Si una línea grabada dura
# más que el hueco hasta la siguiente, la siguiente espera a que termine.
FINALES = {
    "comerciante_gana": dict(titulo="¡DEUDA PAGADA!", color=(1.0, 0.85, 0.3, 1), pasos=[
        (2, "Sobre la muralla, una silueta enorme observa la aldea..."),
        (7, "Es la Bestia. Incluso tú empiezas a creer que es real."),
        (13, "Los aldeanos se arman de valor e investigan con antorchas..."),
        (19, "Era una ilusión: ramas, sombras y las antorchas que tú mismo colocaste."),
        (25, "Hallan tus huellas de madera, el cuerno y la valla serrada."),
        (31, "Todos exigen que les devuelvas el dinero. El negocio se desploma."),
        (38, "El comerciante logró que toda una aldea creyera en algo inexistente,"),
        (42, "hasta terminar creyéndolo él mismo. La Bestia nunca existió."),
    ]),
    "comerciante_pierde": dict(titulo="TE QUEDASTE SIN NADA", color=(1.0, 0.4, 0.35, 1), pasos=[
        (2, "{razon}"),
        (6, "No puedes pagar tu deuda. Una figura encapuchada cruza el portón."),
        (12, "El acreedor se lleva tu tienda, tus cajas y hasta tu sombrero."),
        (18, "Quedas solo y abandonado. Nadie volverá a creerte."),
        (24, "Una mentira sin pruebas suficientes no basta para convencer a una aldea."),
    ]),
    "detective_gana": dict(titulo="¡CASO RESUELTO!", color=(0.5, 1.0, 0.65, 1), pasos=[
        (2, "{razon}"),
        (7, "La aldea descubre que las huellas, el cuerno y la valla eran falsos."),
        (13, "La Bestia nunca apareció. El rumor se deshace antes de volverse verdad."),
        (19, "Una mentira puede crecer entre muchos... pero la verdad puede deshacerla."),
    ]),
    "detective_pierde": dict(titulo="LLEGASTE TARDE", color=(1.0, 0.4, 0.35, 1), pasos=[
        (2, "{razon}"),
        (6, "La noche cayó y toda la aldea cree. Sobre la muralla aparece la Bestia."),
        (12, "No existe, pero ya no importa: el rumor la hizo real."),
        (18, "Toda mentira tiene su precio."),
    ]),
}

# Efectos de sonido en los finales: (segundo, efecto)
EFECTOS_FINAL = {
    "comerciante_gana": [(7.0, "rugido")],
    "comerciante_pierde": [(6.0, "pasos_acreedor")],
    "detective_gana": [],
    "detective_pierde": [(6.5, "rugido")],
}


def clave_final(partida):
    """'comerciante_gana', 'comerciante_pierde', 'detective_gana' o 'detective_pierde'."""
    return f"{partida.rol}_{'gana' if partida.fase == 'gano' else 'pierde'}"


# Motivo del final (aparece como primera línea en tres de los finales). Voz: narrador/razon_<clave>
RAZONES = {
    "deuda_pagada": "Pagaste la deuda antes de la noche final.",
    "tiempo": "Llegó la noche final sin cumplir el objetivo.",
    "desmentidas": "El detective desmintió tres pistas. Nadie te compra ya.",
    "caso_resuelto": "Desenmascaraste las tres pistas falsas antes de la noche final.",
}
RAZONES_EN_PANTALLA = ("tiempo", "desmentidas", "caso_resuelto")   # las que se leen en algún final

# ---------------------------------------------------------------- aldeanos
# clave: (texto de la burbuja, cuándo lo dice). Voz: aldeanos/<hombre|mujer>_<clave>
ALDEANOS = {
    "que_es_eso": ("¡¿Qué es eso?!", "miedoso, al ver una pista"),
    "cuentenlo": ("Jajaja... ¡cuéntenlo!", "bromista, al ver una pista"),
    "eso_es_raro": ("Hmm. Eso es raro.", "valiente, al ver una pista"),
    "tengo_que_contarlo": ("¡Tengo que contarlo!", "chismoso, al ver una pista"),
    "no_lo_habia_visto": ("Eso no lo había visto...", "normal, al ver una pista"),
    "bestia_existe": ("¡La Bestia existe!", "cualquiera, al convencerse"),
    "era_falso": ("Mmm... ¿era falso?", "cualquiera, al dejar de creer"),
    "sabes_lo_que_vi": ("¿Sabes lo que vi?", "cuenta el rumor a otro aldeano"),
    "de_verdad": ("¿De verdad?", "escucha el rumor"),
    "nada_raro": ("No he visto nada raro.", "interrogado por el detective, sin pistas"),
    "vi_algo": ("¡Vi algo, te lo marco!", "interrogado por el detective, con pistas"),
    "no_se": ("No sé... no he visto nada raro.", "el comerciante le ofrece amuleto y aún no cree"),
    "ya_protegido": ("Ya estoy protegido.", "ya compró o no quiere comprar"),
    "dame_un_momento": ("Dame un momento...", "acaba de comprar"),
    "dame_amuleto": ("¡Dame un amuleto!", "compra un amuleto"),
}
REACCION = {"miedoso": "que_es_eso", "bromista": "cuentenlo", "valiente": "eso_es_raro",
            "chismoso": "tengo_que_contarlo", "normal": "no_lo_habia_visto"}

# ---------------------------------------------------------------- vendedores del mercado
# puesto: (voz, quién es). Voz: vendedores/<puesto>. El texto del pregón se escribe en el bloque del guion.
VENDEDORES = {
    "puesto_fruta": ("hombre", "frutero"),
    "puesto_pan": ("hombre", "panadero"),
    "puesto_telas": ("mujer", "vendedora de telas"),
    "puesto_herramientas": ("hombre", "herrero"),
    "puesto_pescado": ("hombre", "pescadero"),
    "puesto_ceramica": ("mujer", "alfarera"),
}

# ---------------------------------------------------------------- comerciante y detective (jugador)
# Frases cortas que dice el personaje del jugador. Voz: personajes/<clave>. El texto se escribe en el guion.
PERSONAJES = {
    "comerciante_coloca": "el comerciante coloca una pista falsa",
    "comerciante_vende": "el comerciante vende un amuleto",
    "comerciante_alerta": "el detective rival empieza a analizar una pista del comerciante",
    "detective_encuentra": "el detective encuentra una pista sospechosa",
    "detective_desmiente": "el detective desmiente una pista",
}
