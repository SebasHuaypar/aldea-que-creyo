# Lista de sonidos

Generada con `python -m aldea.audio --md`. Cada archivo va en `assets/audio/<ruta>` con extensión `.mp3`
(tal como se descarga de Suno o ElevenLabs), `.wav` u `.ogg`. El `.ogg` tiene que ser Vorbis; para convertir:
`ffmpeg -i entrada.mp3 -ac 2 -c:a vorbis -strict -2 -q:a 5 salida.ogg`.

Para tener variantes, crea una carpeta con ese nombre y pon varios archivos dentro: se elige uno al azar.
Si un archivo falta, ese sonido no suena y el juego sigue. `python -m aldea.audio` muestra qué falta.

Voces de aldeanos: opcionalmente `voces/aldeanos/<hombre|mujer>_<personalidad>_<clave>` reemplaza a la
voz general para una personalidad (miedoso, bromista, valiente, chismoso, normal).

**Listos: 0/100**

## Música

- [ ] `musica/menu`: Menú e introducción de cada rol. Estilo: misterioso y tranquilo
- [ ] `musica/manana`: Mañana: los aldeanos trabajan fuera (~42 s por ronda). Estilo: folk ligero y cálido, ritmo calmado
- [ ] `musica/tarde`: Tarde: vuelven por los caminos (~22 s por ronda). Estilo: sube la tensión, ritmo medio
- [ ] `musica/noche`: Noche en la plaza (~36 s por ronda). Estilo: oscuro, tensión creciente
- [ ] `musica/final_comerciante_gana`: Final: la Bestia sobre la muralla y se descubre el engaño. Estilo: revelación y caos
- [ ] `musica/final_comerciante_pierde`: Final: el acreedor encapuchado se lo lleva todo. Estilo: grave, amenazante
- [ ] `musica/final_detective_gana`: Final: caso resuelto. Estilo: triunfo sobrio
- [ ] `musica/final_detective_pierde`: Final: aparece la Bestia. Estilo: terror

## Efectos

- [ ] `efectos/paso_tierra`: Pasos del jugador en la plaza y los caminos
- [ ] `efectos/paso_pasto`: Pasos del jugador sobre pasto (si falta, usa paso_tierra)
- [ ] `efectos/salto`: El jugador salta
- [ ] `efectos/aterrizaje`: El jugador cae al suelo
- [ ] `efectos/recoger`: Recoger un insumo (tronco, hueso o barro)
- [ ] `efectos/fabricar_huella`: Fabricar una huella falsa (Z)
- [ ] `efectos/fabricar_aullido`: Fabricar un aullido falso (X)
- [ ] `efectos/fabricar_destrozo`: Fabricar un destrozo (V)
- [ ] `efectos/reforzar`: Reforzar una pista que el detective analiza
- [ ] `efectos/analisis`: BUCLE mientras el detective mantiene E sobre una pista
- [ ] `efectos/desmentida`: El jugador detective desmiente una pista
- [ ] `efectos/pista_perdida`: El detective rival le desmiente una pista al comerciante
- [ ] `efectos/interrogar`: Interrogar a un aldeano
- [ ] `efectos/venta`: Vender un amuleto (monedas)
- [ ] `efectos/botas`: Comprar las botas veloces
- [ ] `efectos/convencido`: Un aldeano empieza a creer en la Bestia (suena desde el aldeano)
- [ ] `efectos/rumor`: Un aldeano le cuenta el rumor a otro (suena desde el aldeano)
- [ ] `efectos/campanas`: Alarma de la aldea: la aldea entera cree
- [ ] `efectos/aullido_lejano`: Aullido lejano de noche, cada 16 a 32 s
- [ ] `efectos/ambiente_dia`: BUCLE de día: pájaros, viento, aldea
- [ ] `efectos/ambiente_noche`: BUCLE de noche: grillos, viento
- [ ] `efectos/transicion_dia`: Pantalla negra 'Día N' al empezar cada día
- [ ] `efectos/rugido`: Rugido de la Bestia en los finales
- [ ] `efectos/pasos_acreedor`: Pasos del acreedor encapuchado (final)
- [ ] `efectos/clic`: Teclas del menú, de la introducción y de los finales

## Narrador

- [ ] `voces/narrador/intro_comerciante`: Introducción del comerciante (pantalla de inicio)
- [ ] `voces/narrador/intro_detective`: Introducción del detective (pantalla de inicio)
- [ ] `voces/narrador/noche_1`: Llega la noche 1: los aldeanos van a la plaza
- [ ] `voces/narrador/noche_2`: Llega la noche 2: los aldeanos van a la plaza
- [ ] `voces/narrador/noche_3`: Llega la noche 3: los aldeanos van a la plaza
- [ ] `voces/narrador/final_comerciante_gana_1`: «Sobre la muralla, una silueta enorme observa la aldea...»
- [ ] `voces/narrador/final_comerciante_gana_2`: «Es la Bestia. Incluso tú empiezas a creer que es real.»
- [ ] `voces/narrador/final_comerciante_gana_3`: «Los aldeanos se arman de valor e investigan con antorchas...»
- [ ] `voces/narrador/final_comerciante_gana_4`: «Era una ilusión: ramas, sombras y las antorchas que tú mismo colocaste.»
- [ ] `voces/narrador/final_comerciante_gana_5`: «Hallan tus huellas de madera, el cuerno y la valla serrada.»
- [ ] `voces/narrador/final_comerciante_gana_6`: «Todos exigen que les devuelvas el dinero. El negocio se desploma.»
- [ ] `voces/narrador/final_comerciante_gana_7`: «El comerciante logró que toda una aldea creyera en algo inexistente,»
- [ ] `voces/narrador/final_comerciante_gana_8`: «hasta terminar creyéndolo él mismo. La Bestia nunca existió.»
- [ ] `voces/narrador/final_comerciante_pierde_2`: «No puedes pagar tu deuda. Una figura encapuchada cruza el portón.»
- [ ] `voces/narrador/final_comerciante_pierde_3`: «El acreedor se lleva tu tienda, tus cajas y hasta tu sombrero.»
- [ ] `voces/narrador/final_comerciante_pierde_4`: «Quedas solo y abandonado. Nadie volverá a creerte.»
- [ ] `voces/narrador/final_comerciante_pierde_5`: «Una mentira sin pruebas suficientes no basta para convencer a una aldea.»
- [ ] `voces/narrador/final_detective_gana_2`: «La aldea descubre que las huellas, el cuerno y la valla eran falsos.»
- [ ] `voces/narrador/final_detective_gana_3`: «La Bestia nunca apareció. El rumor se deshace antes de volverse verdad.»
- [ ] `voces/narrador/final_detective_gana_4`: «Una mentira puede crecer entre muchos... pero la verdad puede deshacerla.»
- [ ] `voces/narrador/final_detective_pierde_2`: «La noche cayó y toda la aldea cree. Sobre la muralla aparece la Bestia.»
- [ ] `voces/narrador/final_detective_pierde_3`: «No existe, pero ya no importa: el rumor la hizo real.»
- [ ] `voces/narrador/final_detective_pierde_4`: «Toda mentira tiene su precio.»
- [ ] `voces/narrador/razon_tiempo`: «Llegó la noche final sin cumplir el objetivo.» (1.ª línea de un final)
- [ ] `voces/narrador/razon_desmentidas`: «El detective desmintió tres pistas. Nadie te compra ya.» (1.ª línea de un final)
- [ ] `voces/narrador/razon_caso_resuelto`: «Desenmascaraste las tres pistas falsas antes de la noche final.» (1.ª línea de un final)

## Aldeanos

- [ ] `voces/aldeanos/hombre_que_es_eso`: «¡¿Qué es eso?!» (miedoso, al ver una pista)
- [ ] `voces/aldeanos/hombre_cuentenlo`: «Jajaja... ¡cuéntenlo!» (bromista, al ver una pista)
- [ ] `voces/aldeanos/hombre_eso_es_raro`: «Hmm. Eso es raro.» (valiente, al ver una pista)
- [ ] `voces/aldeanos/hombre_tengo_que_contarlo`: «¡Tengo que contarlo!» (chismoso, al ver una pista)
- [ ] `voces/aldeanos/hombre_no_lo_habia_visto`: «Eso no lo había visto...» (normal, al ver una pista)
- [ ] `voces/aldeanos/hombre_bestia_existe`: «¡La Bestia existe!» (cualquiera, al convencerse)
- [ ] `voces/aldeanos/hombre_era_falso`: «Mmm... ¿era falso?» (cualquiera, al dejar de creer)
- [ ] `voces/aldeanos/hombre_sabes_lo_que_vi`: «¿Sabes lo que vi?» (cuenta el rumor a otro aldeano)
- [ ] `voces/aldeanos/hombre_de_verdad`: «¿De verdad?» (escucha el rumor)
- [ ] `voces/aldeanos/hombre_nada_raro`: «No he visto nada raro.» (interrogado por el detective, sin pistas)
- [ ] `voces/aldeanos/hombre_vi_algo`: «¡Vi algo, te lo marco!» (interrogado por el detective, con pistas)
- [ ] `voces/aldeanos/hombre_no_se`: «No sé... no he visto nada raro.» (el comerciante le ofrece amuleto y aún no cree)
- [ ] `voces/aldeanos/hombre_ya_protegido`: «Ya estoy protegido.» (ya compró o no quiere comprar)
- [ ] `voces/aldeanos/hombre_dame_un_momento`: «Dame un momento...» (acaba de comprar)
- [ ] `voces/aldeanos/hombre_dame_amuleto`: «¡Dame un amuleto!» (compra un amuleto)
- [ ] `voces/aldeanos/mujer_que_es_eso`: «¡¿Qué es eso?!» (miedoso, al ver una pista)
- [ ] `voces/aldeanos/mujer_cuentenlo`: «Jajaja... ¡cuéntenlo!» (bromista, al ver una pista)
- [ ] `voces/aldeanos/mujer_eso_es_raro`: «Hmm. Eso es raro.» (valiente, al ver una pista)
- [ ] `voces/aldeanos/mujer_tengo_que_contarlo`: «¡Tengo que contarlo!» (chismoso, al ver una pista)
- [ ] `voces/aldeanos/mujer_no_lo_habia_visto`: «Eso no lo había visto...» (normal, al ver una pista)
- [ ] `voces/aldeanos/mujer_bestia_existe`: «¡La Bestia existe!» (cualquiera, al convencerse)
- [ ] `voces/aldeanos/mujer_era_falso`: «Mmm... ¿era falso?» (cualquiera, al dejar de creer)
- [ ] `voces/aldeanos/mujer_sabes_lo_que_vi`: «¿Sabes lo que vi?» (cuenta el rumor a otro aldeano)
- [ ] `voces/aldeanos/mujer_de_verdad`: «¿De verdad?» (escucha el rumor)
- [ ] `voces/aldeanos/mujer_nada_raro`: «No he visto nada raro.» (interrogado por el detective, sin pistas)
- [ ] `voces/aldeanos/mujer_vi_algo`: «¡Vi algo, te lo marco!» (interrogado por el detective, con pistas)
- [ ] `voces/aldeanos/mujer_no_se`: «No sé... no he visto nada raro.» (el comerciante le ofrece amuleto y aún no cree)
- [ ] `voces/aldeanos/mujer_ya_protegido`: «Ya estoy protegido.» (ya compró o no quiere comprar)
- [ ] `voces/aldeanos/mujer_dame_un_momento`: «Dame un momento...» (acaba de comprar)
- [ ] `voces/aldeanos/mujer_dame_amuleto`: «¡Dame un amuleto!» (compra un amuleto)

## Vendedores

- [ ] `voces/vendedores/puesto_fruta`: Pregón del frutero (voz de hombre)
- [ ] `voces/vendedores/puesto_pan`: Pregón del panadero (voz de hombre)
- [ ] `voces/vendedores/puesto_telas`: Pregón del vendedora de telas (voz de mujer)
- [ ] `voces/vendedores/puesto_herramientas`: Pregón del herrero (voz de hombre)
- [ ] `voces/vendedores/puesto_pescado`: Pregón del pescadero (voz de hombre)
- [ ] `voces/vendedores/puesto_ceramica`: Pregón del alfarera (voz de mujer)

## Protagonistas

- [ ] `voces/personajes/comerciante_coloca`: el comerciante coloca una pista falsa
- [ ] `voces/personajes/comerciante_vende`: el comerciante vende un amuleto
- [ ] `voces/personajes/comerciante_alerta`: el detective rival empieza a analizar una pista del comerciante
- [ ] `voces/personajes/detective_encuentra`: el detective encuentra una pista sospechosa
- [ ] `voces/personajes/detective_desmiente`: el detective desmiente una pista
