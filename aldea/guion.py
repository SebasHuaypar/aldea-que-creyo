"""Textos del juego que se leen en pantalla y que el narrador y los personajes dicen en voz alta.

Para cambiar el guion se edita solo este archivo. Cada texto tiene una clave; la voz grabada
para ese texto se llama igual (ver `python -m aldea.audio` para la lista de archivos).
"""

# ---------------------------------------------------------------- introducción de cada rol
# (texto, color). {deuda} se reemplaza por la deuda del comerciante. Las 3 primeras líneas son la
# historia y el narrador las lee (texto exacto para grabar en NARRACION_INTRO); el resto son instrucciones.
INTRO = {
    "comerciante": [
        ("En la aldea, todos los comerciantes venden... todos menos tú.", (1, 1, 1, 1)),
        ("Le debes ${deuda} a un acreedor encapuchado. Tienes tres noches para pagarle.", (1, 1, 1, 1)),
        ("Solo te queda una salida: inventar una Bestia... y venderles protección.", (1, 0.85, 0.5, 1)),
        ("", None),
        ("MAÑANA   Los aldeanos trabajan fuera. Recoge insumos (E) y fabrica pistas falsas:", (1, 0.9, 0.5, 1)),
        ("            Z huella · X ofrenda de huesos · V destrozo. Déjalas en los caminos de entrada.", (0.9, 0.9, 0.9, 1)),
        ("TARDE    Vuelven del trabajo por esos caminos y encuentran tus trampas.", (1, 0.65, 0.35, 1)),
        ("NOCHE    Se reúnen en la plaza, se cuentan el rumor y te compran amuletos (E).", (0.65, 0.75, 1, 1)),
        ("", None),
        ("Cuidado: el detective desmentirá tus pistas. Si lo ves analizando una, corre a reforzarla (E).", (1, 0.6, 0.6, 1)),
    ],
    "detective": [
        ("Dicen que una Bestia acecha la aldea. Tú no crees en monstruos.", (1, 1, 1, 1)),
        ("Alguien deja huellas, cuernos y vallas rotas para que todos compren protección.", (1, 1, 1, 1)),
        ("Desmiente 3 pistas falsas antes de la noche final y la Bestia nunca aparecerá.", (0.6, 1, 0.8, 1)),
        ("", None),
        ("MAÑANA   Recorre los caminos de entrada y busca pistas sospechosas.", (1, 0.9, 0.5, 1)),
        ("TARDE    Los aldeanos vuelven del trabajo: interrógalos (E) y te dirán qué vieron.", (1, 0.65, 0.35, 1)),
        ("NOCHE    Ve a cada pista marcada y pulsa E: responde bien el análisis para desmentirla.", (0.65, 0.75, 1, 1)),
    ],
}
# Voz del narrador: ElevenLabs "Murdock - Deep & commanding"
# Lo que dice el narrador en la introducción (los números van en palabras para que la voz los lea bien).
NARRACION_INTRO = {
    "comerciante": "En la aldea, todos los comerciantes venden... todos menos tú. Le debes doscientas ochenta "
                   "monedas a un acreedor encapuchado. Tienes tres noches para pagarle. Solo te queda una "
                   "salida: inventar una Bestia... y venderles protección.",
    "detective": "Dicen que una Bestia acecha la aldea. Tú no crees en monstruos. Alguien deja huellas, "
                 "cuernos y vallas rotas para que todos compren protección. Desmiente tres pistas falsas "
                 "antes de la noche final... y la Bestia nunca aparecerá.",
}

# ---------------------------------------------------------------- cada noche
# Se lee al llegar los aldeanos a la plaza (aparece también como aviso). Voz: narrador/noche_<n>
NOCHES = {
    1: "Cae la primera noche. En la plaza, los rumores corren más rápido que el viento.",
    2: "Segunda noche. Ya nadie camina solo, y cada sombra parece tener dientes.",
    3: "La última noche. Antes del amanecer, la aldea decidirá en qué cree.",
}

# ---------------------------------------------------------------- finales
# pasos: (segundo en que aparece, texto[, voz]). {razon} se reemplaza por el motivo del final.
# Voz: narrador/final_<clave>_<n>, n = número de paso (1, 2, 3...); si el paso indica otra voz
# (acreedor, detective), ese archivo se graba con esa voz. Si una línea grabada dura más que el
# hueco hasta la siguiente, la siguiente espera a que termine.
FINALES = {
    "comerciante_gana": dict(titulo="¡DEUDA PAGADA!", color=(1.0, 0.85, 0.3, 1), pasos=[
        (2, "Sobre la muralla, una silueta enorme observa la aldea..."),
        (7, "Es la Bestia. Por un instante, hasta tú crees que es real."),
        (13, "Los aldeanos toman antorchas y suben a enfrentarla..."),
        (19, "Solo encuentran ramas, sombras y las antorchas que tú mismo pusiste."),
        (25, "Y junto a ellas, tus huellas de madera, el cuerno y la valla serrada."),
        (31, "Todos exigen su dinero de vuelta. Tu negocio se derrumba."),
        (38, "Hiciste que una aldea entera creyera en algo que no existía,"),
        (42, "y al final, también tú lo creíste. La Bestia nunca existió."),
    ]),
    "comerciante_pierde": dict(titulo="TE QUEDASTE SIN NADA", color=(1.0, 0.4, 0.35, 1), pasos=[
        (2, "{razon}"),
        (6, "No puedes pagar. Una figura encapuchada cruza el portón."),
        (11, "«Las deudas siempre se cobran, comerciante.»", "acreedor"),
        (15, "El acreedor se lleva tu tienda, tus cajas y hasta tu sombrero."),
        (21, "Te quedas solo. Nadie volverá a creerte."),
        (27, "Una mentira sin pruebas no basta para engañar a una aldea."),
    ]),
    "detective_gana": dict(titulo="¡CASO RESUELTO!", color=(0.5, 1.0, 0.65, 1), pasos=[
        (2, "{razon}"),
        (7, "La aldea descubre que las huellas, el cuerno y la valla eran falsos."),
        (12, "«Nunca hubo ninguna Bestia. Solo alguien que necesitaba dinero.»", "detective"),
        (17, "La Bestia nunca llega. El rumor muere antes de volverse verdad."),
        (23, "Una mentira puede crecer entre muchos... pero basta una verdad para deshacerla."),
    ]),
    "detective_pierde": dict(titulo="LLEGASTE TARDE", color=(1.0, 0.4, 0.35, 1), pasos=[
        (2, "{razon}"),
        (6, "Cae la noche y toda la aldea cree. Sobre la muralla aparece la Bestia."),
        (12, "No existe... pero ya no importa: el rumor la hizo real."),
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
    "desmentidas": "El detective desmintió tres de tus pistas. Ya nadie te compra.",
    "caso_resuelto": "Desenmascaraste las tres pistas falsas antes de la noche final.",
    "credibilidad": "Te equivocaste demasiadas veces: el pueblo ya no te escucha.",
    "credibilidad_comerciante": "Perdiste toda tu credibilidad: ya nadie le compra amuletos a un mentiroso.",
}
RAZONES_EN_PANTALLA = ("tiempo", "desmentidas", "caso_resuelto", "credibilidad",    # las que se leen en algún final
                       "credibilidad_comerciante")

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
# puesto: (voz, quién es, pregones). Voz: vendedores/<puesto>/ (una carpeta con un archivo por pregón).
VENDEDORES = {
    "puesto_fruta": ("hombre", "frutero", ["¡Manzanas del valle, dulces y frescas!",
                                          "¡Fruta fresca, recién bajada del huerto!"]),
    "puesto_pan": ("hombre", "panadero", ["¡Pan caliente, recién salido del horno!",
                                         "¡Hogazas y bollos, pan del día!"]),
    "puesto_telas": ("mujer", "vendedora de telas", ["¡Telas finas, lana y lino para el invierno!",
                                                    "¡Paños de colores, mire sin compromiso!"]),
    "puesto_herramientas": ("hombre", "herrero", ["¡Hachas, clavos y martillos! ¡Hierro del bueno!",
                                                 "¡Herramientas que duran toda la vida!"]),
    "puesto_pescado": ("hombre", "pescadero", ["¡Pescado del lago, fresco de esta mañana!",
                                              "¡Truchas, truchas frescas!"]),
    "puesto_ceramica": ("mujer", "alfarera", ["¡Jarras y vasijas, barro bien cocido!",
                                             "¡Cerámica hecha a mano, llévese una!"]),
}

# ---------------------------------------------------------------- comerciante y detective (jugador)
# clave: (texto, cuándo lo dice). Se oye y aparece como aviso entre comillas. Voz: personajes/<clave>
PERSONAJES = {
    "comerciante_coloca": ("Que la encuentren... y que lo cuenten.", "el comerciante coloca una pista falsa"),
    "comerciante_vende": ("Un amuleto, por tu seguridad. La Bestia anda cerca.", "el comerciante vende un amuleto"),
    "comerciante_alerta": ("¡El detective está husmeando mi pista!",
                           "el detective rival empieza a analizar una pista del comerciante"),
    "detective_encuentra": ("Interesante... esto lo hizo una mano, no una garra.",
                            "el detective encuentra una pista sospechosa"),
    "detective_desmiente": ("Falso. Como lo sospechaba.", "el detective desmiente una pista"),
}


# ---------------------------------------------------------------- análisis de pistas (el detective responde un quiz)
# tipo de pista: lista de (pregunta, [3 opciones], índice de la correcta, explicación). Las opciones se barajan.
PREGUNTAS = {
    "huella": [
        ("Las cuatro marcas de garra están a la misma distancia exacta y el talón no se hunde más que los dedos. ¿Qué indica?",
         ["Una criatura enorme y muy pesada", "Un sello o molde hecho a mano", "Un animal que camina de puntillas"], 1,
         "Un animal real se hunde más en el talón y nunca repite las distancias con esa exactitud."),
        ("Junto a la huella hay una marca redonda de madera, como la de un mango. ¿Qué concluyes?",
         ["La Bestia usa herramientas", "Es el rastro de un carro", "Alguien clavó un sello de madera"], 2,
         "La marca del mango delata el sello: alguien lo apoyó con las manos."),
        ("La huella aparece sola en medio del camino: no hay otras antes ni después. ¿Qué indica?",
         ["Fue colocada ahí, no es un rastro", "La Bestia saltó desde lejos", "El resto lo borró la lluvia"], 0,
         "Una criatura que camina deja un rastro continuo. Una huella aislada fue puesta a propósito."),
        ("El barro de la huella es rojizo, pero la tierra de este camino es oscura. ¿Qué te dice?",
         ["La Bestia viene de muy lejos", "Trajeron barro de otro lugar para hacerla", "La lluvia cambió el color"], 1,
         "El barro no es de aquí: alguien lo acarreó para fabricar la huella."),
    ],
    "ofrenda": [
        ("Los huesos de la ofrenda están limpios, cortados recto y sin marcas de dientes. ¿Qué indica?",
         ["Que la Bestia los royó con cuidado", "Que salieron de la carnicería, no de una presa", "Que son muy antiguos"], 1,
         "Un depredador deja marcas de dientes. Cortes rectos son de cuchillo: huesos de carnicería."),
        ("La estaca de la ofrenda está clavada con golpes de mazo: la punta está astillada y aplanada. ¿Qué te dice?",
         ["La clavó una persona con herramientas", "La Bestia la empujó con la cabeza", "Cayó de un árbol"], 0,
         "Ninguna bestia usa un mazo. La cabeza aplastada de la estaca delata a quien la clavó."),
        ("Los huesos cuelgan de un cordel anudado con un nudo de pescador. ¿Qué concluyes?",
         ["La Bestia sabe hacer nudos", "El viento los enredó así", "Alguien de la aldea la armó"], 2,
         "Un nudo así lo hace una mano humana que sabe atar."),
        ("El cuerno de la ofrenda es de una cabra de la aldea: tiene la misma marca de pintura que el corral. ¿Qué indica?",
         ["La Bestia se comió la cabra", "Alguien tomó el cuerno del corral para la ofrenda", "Las cabras pierden los cuernos solas"], 1,
         "La marca del corral dice de dónde salió el cuerno: alguien lo llevó hasta ahí."),
    ],
    "destrozo": [
        ("La valla se rompió desde adentro: las astillas caen hacia el bosque. ¿Qué indica?",
         ["La Bestia escapó de la aldea", "El viento la empujó", "Alguien de la aldea la rompió"], 2,
         "Si algo entrara del bosque, las astillas caerían hacia la aldea. Aquí pasó al revés."),
        ("El corte de la madera es limpio y recto, sin marcas de dientes ni de garras. ¿Qué te dice?",
         ["Garras muy afiladas", "Se usó un hacha o una sierra", "La madera ya estaba vieja"], 1,
         "Las garras desgarran; un corte recto es de una herramienta."),
        ("El destrozo no tocó ni la comida ni el ganado, solo la valla. ¿Qué indica?",
         ["Solo se buscaba que alguien lo viera", "La Bestia no tenía hambre", "La Bestia es vegetariana"], 0,
         "Una bestia de verdad buscaría comida; esto solo sirve para asustar."),
        ("Hay aserrín fresco en el suelo y una sierra faltando en el aserradero. ¿Qué concluyes?",
         ["Un árbol cayó cerca", "La Bestia mordió la valla", "Alguien usó la sierra para fingir el destrozo"], 2,
         "El aserrín fresco y la sierra que falta señalan a una persona con herramientas."),
    ],
}


# ---------------------------------------------------------------- pensamientos del detective al dormir
# Tres frases por noche. Voz: narrador/pensamiento_<noche>_<1..3> (voz del detective, baja, como pensando).
# Voz: ElevenLabs "David - Deep, Attractive, Mysterious" (la misma del detective)
PENSAMIENTOS = {
    1: ("Una Bestia, dicen. Y todos lo repiten como si la hubieran visto.",
        "Pero esas huellas son demasiado perfectas: una garra de verdad nunca dibuja dos veces lo mismo.",
        "Alguien las pone de noche, cuando nadie mira. Mañana lo descubro."),
    2: ("Hoy hay más miedo que ayer. El rumor corre más rápido que la verdad.",
        "El mentiroso trabaja mientras el pueblo duerme... pero ya sé dónde buscar.",
        "Mañana saldré antes de que despierten."),
    3: ("Última noche. Si no los convenzo ahora, la Bestia existirá para siempre.",
        "Una mentira repetida cien veces se vuelve verdad. Yo tengo algo mejor: pruebas.",
        "Que amanezca de una vez."),
}
