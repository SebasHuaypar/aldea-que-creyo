# La Aldea Que Creyó

*El precio de una mentira*: una mentira repetida por suficientes personas se vuelve verdad, y alguien siempre paga por ella.

Videojuego 3D en **PyGame + PyOpenGL** (OpenGL clásico, sin shaders) para Computación Gráfica. Todo el arte 3D está modelado con scripts de **Blender** y las texturas son pixel art generadas por código. Corre en PCs modestas gracias a los ajustes de calidad.

- Diseño: [docs/La_Aldea_Que_Creyo_propuesta.pdf](docs/La_Aldea_Que_Creyo_propuesta.pdf) y [docs/mapa_y_escenas.md](docs/mapa_y_escenas.md)
- Entrega: presentación viernes 11-dic-2026 (8 min por equipo, máx. 5 min de juego).

## Cómo ejecutarlo

```
pip install -r requirements.txt
python main.py
```

Banderas útiles para pruebas: `--calidad baja|media|alta`, `--rol 1|2`, `--camara 1|2|3`, `--bot 1|2` (juega solo y muestra el resultado), `--captura archivo.png --cuadros N`, `--final 1..6` (1 comerciante gana, 2 comerciante pierde por tiempo, 3 detective gana, 4 detective pierde por tiempo, 5 y 6 comerciante y detective sin credibilidad: primero su remate y luego el final; `--tfinal s` va directo a ese segundo del final), `--sin-audio`, `--log-audio` (escribe en la terminal cada sonido que el juego pide).

## La historia y cómo se juega

Un comerciante endeudado inventa una criatura, **la Bestia**, que no existe. Fabrica pistas falsas; si 3 aldeanos se convencen (o ven 3 tipos de pista), la aldea entera cree, y él les vende amuletos. Un detective intenta desmentir las pistas antes de la noche final.

Cada ronda (2 en total, 110 s: noche 40 s, mañana 22 s, tarde 22 s, anochecer 26 s; con la intro y el final, la partida completa dura 5 minutos) empieza **de noche** y tiene cuatro fases; la caja de objetivo (arriba al centro) te dice qué hacer con una flecha y la distancia:

1. **Noche:** los aldeanos duermen dentro de sus casas. Es el único momento en que el comerciante puede dejar pistas falsas, porque nadie lo ve.
2. **Mañana:** los aldeanos salen de sus casas por los caminos hacia sus trabajos (aserradero, cantera, campo, lago) y descubren las pistas que dejaste. El comerciante recoge insumos y **cuenta el chisme**.
3. **Tarde:** vuelven por los mismos caminos y comentan lo que vieron.
4. **Anochecer:** se reúnen en la plaza: es el momento de vender (comerciante) o interrogar (detective).

Personalidades: miedoso (se convence con 1 pista), chismoso (cuenta todo), normal (2), valiente (3), bromista (no cree pero esparce el rumor).

| Rol | Objetivo | Acciones |
|---|---|---|
| **Comerciante** | Reunir $280 antes de la noche final sin quedarse sin credibilidad | **E** recoge insumos (troncos/huesos/barro). **De noche:** **Z** huella, **X** ofrenda de huesos, **V** destrozo, **F** máscara (ver "La ronda de noche"). **De día:** **E** junto a un aldeano le cuenta el chisme de una pista tuya (cuenta como si la hubiera visto, y la repite). **E** junto a un convencido vende amuleto. **E** sobre una pista que el detective analiza la refuerza (1 tronco). **B** botas ($40) |
| **Detective** | Desmentir 3 pistas falsas | Recorre los caminos y busca pistas; mantén **E** junto a una pista (8 s) para desmentirla; **E** sobre un aldeano lo interroga y marca la pista que vio (ojo: si el comerciante le contó un chisme, también delata esa pista) |

**Suceso inesperado:** una vez por partida, en la ronda 2 o 3, pasa algo: una **tormenta** (borra una de las pistas menos vistas y oscurece la aldea) o un aldeano **duda** (deja de creer en la Bestia por 40 s). Al terminar hay un resumen con estadísticas y una pantalla de créditos (**C**).

Finales: comerciante gana → la Bestia aparece sobre la muralla, se revela la verdad y su negocio se hunde; comerciante pierde → un acreedor encapuchado se lleva todo; detective gana → caso resuelto; detective pierde → aparece la Bestia.

**Controles generales:** WASD mover, Shift correr, Espacio saltar, ratón mirar. **F1** primera persona (brazos y pies; con ella empieza la partida), **F3** tercera persona (dron: el ratón gira la cámara sin mantener ningún botón; también **Q** y **R**), **C** alterna. El cursor del ratón solo se ve en la pausa (Esc), el menú y el análisis del detective. **Esc** pausa (con la lista de controles; en la pausa **Q** sale del juego y **M** vuelve al menú; **Q** también sale desde el menú y las pantallas finales), **F4** dificultad (en el menú: Fácil, Normal o Difícil cambian los insumos, el precio de los amuletos y la rapidez de la IA rival), **F5** calidad, **F6** resolución, **F7/F8/F9** volumen de música/efectos/voces (bajan de a 20 %, también jugando), **F10** campo de visión (POV: 60°–100°), **F11** pantalla completa (solo desde el menú; reinicia el juego, porque cambiar la ventana en vivo cerraba SDL). En ventana normal se puede maximizar, minimizar y redimensionar, Enter cierra la introducción, Esc menú.

## Estructura del código

| Archivo | Qué hace |
|---|---|
| `main.py` | Punto de entrada |
| `aldea/juego.py` | Bucle principal, entrada, escenas finales, bot de pruebas |
| `aldea/reglas.py` | Reglas del juego sin gráficos: pistas, creencia, aldeanos, IA rival, objetivos, rondas |
| `aldea/guion.py` | Todos los textos narrados: intros, finales, motivos, frases de los aldeanos (cada uno con la clave de su voz) |
| `aldea/audio.py` | Música por fase con fundido, efectos con posición, ambiente día/noche y voces (`pygame.mixer`). `python -m aldea.audio` lista qué sonidos faltan |
| `aldea/mundo.py`, `relieve.py` | Mapa (carga el `.obj` de Blender), colisiones, terreno, pasto, sombras |
| `aldea/personaje.py` | Personajes por partes con animación de caminar, saltos y brazos en primera persona |
| `aldea/camaras.py` | Las 3 cámaras |
| `aldea/luces.py`, `ajustes.py` | Ciclo día/noche, antorchas, niebla; presets de calidad |
| `aldea/interfaz.py` | HUD, minimapa, menús, intro, transiciones, finales |
| `aldea/modelo.py`, `texturas.py` | Cargador OBJ/MTL y texturas pixel art |
| `blender/` | Scripts que modelan todo. Regenerar: `blender -b -P blender/construir_mapa.py` (agrega `-- sinrender` para saltar las capturas) |

## Estado actual

**Hecho**
- Mundo 3D ampliado (100×100): aldea, muralla, mercado con vendedores, caminos, aserradero, cantera, campo, lago con muelle, bosque de 720 árboles.
- 3 cámaras, movimiento con aceleración, correr y saltar.
- Sistema de creencia, pistas, 3 rondas con rutina diaria de los aldeanos, 10 aldeanos aleatorios, insumos dispersos al azar cada partida.
- Los dos roles jugables contra una IA, objetivos guiados, minimapa, intro y 4 finales.
- Calidad gráfica ajustable (baja/media/alta).
- Balance (probado con bots): ambos roles se ganan en ~2-4 min con juego competente. Constantes en `aldea/reglas.py` (`DEUDA`, `RONDA_SEG`, tiempo de análisis, retrasos de la IA).

**Limitaciones conocidas**
- El bot comerciante es simple y a veces se atasca; no representa a un jugador humano.
- No se ha probado en PCs distintas a la del desarrollo.
- El motor de audio ya está; faltan los archivos de sonido (ver abajo).

## Lo que falta: sonido, música, voces y guion (para mi amigo)

**Motor de audio: hecho.** `aldea/audio.py` ya está enganchado en todo el juego (lo descrito abajo en 1 y 2, más voces, narrador sincronizado con los textos de los finales y pregones del mercado). Solo faltan los archivos: van en `assets/audio/` con los nombres de [assets/audio/LISTA.md](assets/audio/LISTA.md). Sirven los `.mp3` tal como se descargan de **Suno** (música) y **ElevenLabs** (voces); un `.ogg` debe ser Vorbis. Si falta un archivo ese sonido no suena y el juego sigue igual. `python -m aldea.audio` muestra qué falta y qué archivos no se pueden leer. Los volúmenes (`vol_musica`, `vol_efectos`, `vol_voces`) se guardan en `ajustes.json`.

**Estado del audio (7-dic-2026)**
- Guion: hecho (`aldea/guion.py`).
- Música: 4/8 listas (menú, mañana, tarde, noche; hechas con Suno, recortadas y niveladas a −18 LUFS).
  **Pendiente:** los 4 finales: `final_comerciante_gana`, `final_comerciante_pierde`, `final_detective_gana`,
  `final_detective_pierde`. Mientras falten, cada final queda sin música (el resto funciona).
- Efectos: 8/25 listos (pasos en tierra y pasto, aterrizaje, fabricar huella/ofrenda de huesos/destrozo, reforzar,
  pista perdida). **Pendientes:** clic, recoger, venta, análisis, desmentida, ambiente día/noche, campanas,
  ofrenda de huesos lejano, rugido, transición de día, salto, interrogar, botas, convencido, rumor, pasos del acreedor.
- Volumen: hecho (F7/F8/F9 en el menú y en la partida; se guarda en `ajustes.json`).
- Voces: 70/70 listas (ElevenLabs, una tirada por voz cortada en sus pausas y nivelada a −16 LUFS;
  textos en [docs/voces_elevenlabs.md](docs/voces_elevenlabs.md)).

### 1. Música (Suno), en bucle
- Menú / introducción: tema misterioso y tranquilo.
- Día (mañana): folk ligero y cálido, ritmo calmado.
- Tarde: sube la tensión, ritmo medio.
- Noche en la plaza: oscuro, tensión creciente.
- Final comerciante gana: revelación y caos (la Bestia sobre la muralla).
- Final comerciante pierde: grave, amenazante (acreedor).
- Final detective gana: triunfo sobrio. Final detective pierde: terror.
- Cambio de música cuando cambia `partida.fase_dia()` (`"manana"`, `"regreso"`, `"plaza"`); hacer fundido de 1–2 s.

### 2. Efectos de sonido
Dónde engancharlos (todos en `aldea/reglas.py` salvo indicación):
| Sonido | Dónde |
|---|---|
| Pasos (tierra/pasto) | `Personaje.mover` en `aldea/personaje.py`, según la animación de caminar |
| Salto y aterrizaje | `Personaje.saltar` |
| Recoger insumo | `interactuar` (rama `recurso_cercano`) |
| Fabricar pista falsa (huella, ofrenda de huesos, destrozo) | `fabricar` (uno por tipo) |
| Reforzar pista | `interactuar` (rama de pista con progreso) |
| Análisis del detective (bucle mientras mantiene E) y desmentida lograda | `actualizar` / `_desmentida` |
| Interrogar | `interrogar` |
| Venta (monedas) | `vender` |
| Comprar botas | `comprar_botas` |
| Rumor que se esparce / aldeano se convence | `_aldeanos` (cuando `convencido` pasa a verdadero) |
| Aullido lejano (ambiente, de noche) | según `hora_ambiente` |
| Ambiente día (pájaros, viento, aldea) y noche (grillos, viento) | `juego.py` |
| Transición "Día N" | `Interfaz.transicion` |
| Campanas / alarma de la aldea cuando la aldea entera cree | `reglas.py` (colectiva) |
| Rugido de la Bestia, pasos del acreedor | `_escena_final` en `juego.py` |
| Clic de menú | `Interfaz.menu` |

### 3. Voces (ElevenLabs)
- **Narrador** (intro de cada rol y cada final): ver textos en `aldea/interfaz.py` (`intro`, `final`) y `razon` en `reglas.py (terminar)`. Escribir el guion definitivo y pedir cada línea como archivo.
- **Aldeanos:** frases cortas que hoy salen como burbujas de texto con `Aldeano.decir(...)`. Ejemplos actuales: "¡Dame un amuleto!", "No sé... no he visto nada raro.", "Ya estoy protegido.", "Dame un momento...", "No he visto nada raro.", "¡Vi algo, te lo marco!". Grabar 2–3 variantes por personalidad (miedoso, bromista, valiente, chismoso, normal) y reproducirlas dentro de `decir`.
- **Vendedores del mercado:** pregones breves.
- **Comerciante, detective y acreedor encapuchado:** líneas en los finales y al descubrir pistas (`aviso` en `reglas.py`).
- Mantener los subtítulos: el texto ya aparece en pantalla; el audio es un añadido.

### 4. Guion
Hay que escribir: intro del comerciante, intro del detective, un texto breve por noche, y los 4 finales (revelación, acreedor, caso resuelto, la Bestia). Los textos actuales son provisionales; se cambian en `interfaz.py` y `reglas.py`.

### 5. Otros pendientes
- ~~Opciones de volumen en el menú~~: hecho (F7/F8/F9).
- Probar en otra PC y ajustar los presets de calidad.
- Pulir la escena final y los modelos si hay tiempo.
- Grabar el video del gameplay y subir el repo a GitHub (entregar enlaces).
- Presentación: 8 min por equipo; juega un compañero que no sea del equipo, así que la introducción en pantalla debe explicarlo todo.


## Análisis de pistas (detective)
Al llegar a una pista se pulsa **E** y aparece un mini quiz de 3 opciones (teclas **1/2/3**) con tiempo límite según la dificultad. Acertar la desmiente; fallar (o agotar el tiempo) cuesta 1 de 3 puntos de **credibilidad** (una de sus tres velas se apaga) y bloquea esa pista 25 s. Sin credibilidad el detective pierde. Las preguntas viven en `aldea/guion.py` (`PREGUNTAS`, 4 por tipo de pista) para que Darcy pueda añadir más.

## Remate antes de cada final
Antes de cada final hay un remate de 2,6 s que deja claro cómo terminó: la barra de dinero (comerciante) o las pistas desmentidas (detective) viajan al centro, llenas y con monedas o chispas si ganaste ("¡DEUDA PAGADA!", "¡CASO RESUELTO!"), o temblando con lo que faltó si se acabó el tiempo ("SE ACABÓ EL TIEMPO"); si alguien pierde por credibilidad, su vela viaja al centro y se apaga ("SIN CREDIBILIDAD"). Enter lo adelanta (`_rematar` en `juego.py`, `remate` en `interfaz.py`). Para verlos: `python main.py --final 1..6`.

## La ronda de noche (comerciante)
Cada noche salen chismosos con antorcha (2 en fácil, 3 en normal, 4 en difícil). Uno vigila la plaza y el barro (el pozo y los charcos detrás de las casas); los demás vigilan un camino de entrada distinto cada uno, entre el anillo dorado, un punto camino adentro y una valla rompible. Su cono de luz se ve en el suelo; las casas y la muralla les tapan la vista. Si te ven, se llena un **?** sobre su cabeza (1,3 s) y los bordes de la pantalla se ponen rojos: es el margen para esconderte o ponerte la **máscara (F)**, que te deja en primera persona viendo solo por sus agujeros, dura 5 s y luego hay que esperar 8 s. Si te reconoce, pierdes 15 de **credibilidad** (en la tarjeta es una vela que se consume); si el detective te desmiente una pista, 34 (tres desmentidas siguen bastando para perder). Con credibilidad 0 el comerciante pierde ("SIN CREDIBILIDAD"). Todo está en `aldea/ronda.py`; la máscara y la credibilidad, en `reglas.py` (`alternar_mascara`, `perder_credibilidad`). El detective rival (IA) camina rodeando casas, vallas y arbustos (`ronda.andar`) y, como cuando el detective eres tú, de noche duerme en su casa: solo investiga de día.

## La noche del detective
De día actúa el detective; de noche, el comerciante. Cuando cae la noche el detective camina a su casa y entra: escena de dormir (cuarto armado por código en `aldea/cuarto.py`: cama, vela, ventana con luna y tablero de pistas) con sus pensamientos, mientras la noche pasa y el comerciante deja pistas. Se puede saltar con Enter. El quiz de análisis tiene interfaz nueva y se cierra rápido (Enter lo cierra al instante).

**Pendiente de Darcy:** voz del detective "pensando" (susurrada, baja) para las 9 frases de la escena de dormir (`PENSAMIENTOS` en `aldea/guion.py`). Archivos: `assets/audio/voces/narrador/pensamiento_<noche>_<1..3>.mp3`. Si no existen, el juego solo muestra el texto. `python -m aldea.audio` lista los textos exactos.

## Últimos cambios de interfaz
- Tarjeta «Cómo se juega» (3 pasos con modelos 3D) al empezar cada rol por primera vez.
- Momentos clave con respuesta: ¡CREE!, ¡FALSA!, ¡VENDIDO! sobre el mundo, chispas de color, temblor corto y destello en los bordes.
- Guía: el destino no salta entre objetivos parecidos (se mantiene el elegido) y, si no se ve en pantalla, una flecha en el borde indica hacia dónde ir.
- Pausa nueva en tarjetas (controles y opciones).
