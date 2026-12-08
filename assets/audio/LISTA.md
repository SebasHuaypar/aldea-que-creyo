# Lista de sonidos

Generada con `python -m aldea.audio --md`. Cada archivo va en `assets/audio/<ruta>` con extensión `.mp3`
(tal como se descarga de Suno o ElevenLabs), `.wav` u `.ogg`. El `.ogg` tiene que ser Vorbis; para convertir:
`ffmpeg -i entrada.mp3 -ac 2 -c:a vorbis -strict -2 -q:a 5 salida.ogg`.

Para tener variantes, crea una carpeta con ese nombre y pon varios archivos dentro: se elige uno al azar.
Si un archivo falta, ese sonido no suena y el juego sigue. `python -m aldea.audio` muestra qué falta.

Voces de aldeanos: opcionalmente `voces/aldeanos/<hombre|mujer>_<personalidad>_<clave>` reemplaza a la
voz general para una personalidad (miedoso, bromista, valiente, chismoso, normal).

**Listos: 12/102**

## Música

- [x] `musica/menu`: Menú e introducción de cada rol. Estilo: misterioso y tranquilo
- [x] `musica/manana`: Mañana: los aldeanos trabajan fuera (~42 s por ronda). Estilo: folk ligero y cálido, ritmo calmado
- [x] `musica/tarde`: Tarde: vuelven por los caminos (~22 s por ronda). Estilo: sube la tensión, ritmo medio
- [x] `musica/noche`: Noche en la plaza (~36 s por ronda). Estilo: oscuro, tensión creciente
- [ ] `musica/final_comerciante_gana`: Final: la Bestia sobre la muralla y se descubre el engaño. Estilo: revelación y caos
- [ ] `musica/final_comerciante_pierde`: Final: el acreedor encapuchado se lo lleva todo. Estilo: grave, amenazante
- [ ] `musica/final_detective_gana`: Final: caso resuelto. Estilo: triunfo sobrio
- [ ] `musica/final_detective_pierde`: Final: aparece la Bestia. Estilo: terror

## Efectos

- [x] `efectos/paso_tierra`: Pasos del jugador en la plaza y los caminos
- [x] `efectos/paso_pasto`: Pasos del jugador sobre pasto (si falta, usa paso_tierra)
- [ ] `efectos/salto`: El jugador salta
- [x] `efectos/aterrizaje`: El jugador cae al suelo
- [ ] `efectos/recoger`: Recoger un insumo (tronco, hueso o barro)
- [x] `efectos/fabricar_huella`: Fabricar una huella falsa (Z)
- [x] `efectos/fabricar_aullido`: Fabricar un aullido falso (X)
- [x] `efectos/fabricar_destrozo`: Fabricar un destrozo (V)
- [x] `efectos/reforzar`: Reforzar una pista que el detective analiza
- [ ] `efectos/analisis`: BUCLE mientras el detective mantiene E sobre una pista
- [ ] `efectos/desmentida`: El jugador detective desmiente una pista
- [x] `efectos/pista_perdida`: El detective rival le desmiente una pista al comerciante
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

- [ ] `voces/narrador/intro_comerciante`: «En la aldea, todos los comerciantes venden... todos menos tú. Le debes doscientas ochenta monedas a un acreedor encapuchado. Tienes tres noches para pagarle. Solo te queda una salida: inventar una Bestia... y venderles protección.» (introducción del comerciante)
- [ ] `voces/narrador/intro_detective`: «Dicen que una Bestia acecha la aldea. Tú no crees en monstruos. Alguien deja huellas, cuernos y vallas rotas para que todos compren protección. Desmiente tres pistas falsas antes de la noche final... y la Bestia nunca aparecerá.» (introducción del detective)
- [ ] `voces/narrador/noche_1`: «Cae la primera noche. En la plaza, los rumores corren más rápido que el viento.»
- [ ] `voces/narrador/noche_2`: «Segunda noche. Ya nadie camina solo, y cada sombra parece tener dientes.»
- [ ] `voces/narrador/noche_3`: «La última noche. Antes del amanecer, la aldea decidirá en qué cree.»
- [ ] `voces/narrador/final_comerciante_gana_1`: «Sobre la muralla, una silueta enorme observa la aldea...»
- [ ] `voces/narrador/final_comerciante_gana_2`: «Es la Bestia. Por un instante, hasta tú crees que es real.»
- [ ] `voces/narrador/final_comerciante_gana_3`: «Los aldeanos toman antorchas y suben a enfrentarla...»
- [ ] `voces/narrador/final_comerciante_gana_4`: «Solo encuentran ramas, sombras y las antorchas que tú mismo pusiste.»
- [ ] `voces/narrador/final_comerciante_gana_5`: «Y junto a ellas, tus huellas de madera, el cuerno y la valla serrada.»
- [ ] `voces/narrador/final_comerciante_gana_6`: «Todos exigen su dinero de vuelta. Tu negocio se derrumba.»
- [ ] `voces/narrador/final_comerciante_gana_7`: «Hiciste que una aldea entera creyera en algo que no existía,»
- [ ] `voces/narrador/final_comerciante_gana_8`: «y al final, también tú lo creíste. La Bestia nunca existió.»
- [ ] `voces/narrador/final_comerciante_pierde_2`: «No puedes pagar. Una figura encapuchada cruza el portón.»
- [ ] `voces/narrador/final_comerciante_pierde_3`: «Las deudas siempre se cobran, comerciante.» (VOZ DEL ACREEDOR)
- [ ] `voces/narrador/final_comerciante_pierde_4`: «El acreedor se lleva tu tienda, tus cajas y hasta tu sombrero.»
- [ ] `voces/narrador/final_comerciante_pierde_5`: «Te quedas solo. Nadie volverá a creerte.»
- [ ] `voces/narrador/final_comerciante_pierde_6`: «Una mentira sin pruebas no basta para engañar a una aldea.»
- [ ] `voces/narrador/final_detective_gana_2`: «La aldea descubre que las huellas, el cuerno y la valla eran falsos.»
- [ ] `voces/narrador/final_detective_gana_3`: «Nunca hubo ninguna Bestia. Solo alguien que necesitaba dinero.» (VOZ DEL DETECTIVE)
- [ ] `voces/narrador/final_detective_gana_4`: «La Bestia nunca llega. El rumor muere antes de volverse verdad.»
- [ ] `voces/narrador/final_detective_gana_5`: «Una mentira puede crecer entre muchos... pero basta una verdad para deshacerla.»
- [ ] `voces/narrador/final_detective_pierde_2`: «Cae la noche y toda la aldea cree. Sobre la muralla aparece la Bestia.»
- [ ] `voces/narrador/final_detective_pierde_3`: «No existe... pero ya no importa: el rumor la hizo real.»
- [ ] `voces/narrador/final_detective_pierde_4`: «Toda mentira tiene su precio.»
- [ ] `voces/narrador/razon_tiempo`: «Llegó la noche final sin cumplir el objetivo.» (1.ª línea de un final)
- [ ] `voces/narrador/razon_desmentidas`: «El detective desmintió tres de tus pistas. Ya nadie te compra.» (1.ª línea de un final)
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

- [ ] `voces/vendedores/puesto_fruta`: Carpeta con un archivo por pregón. Frutero (voz de hombre): «¡Manzanas del valle, dulces y frescas!» / «¡Fruta fresca, recién bajada del huerto!»
- [ ] `voces/vendedores/puesto_pan`: Carpeta con un archivo por pregón. Panadero (voz de hombre): «¡Pan caliente, recién salido del horno!» / «¡Hogazas y bollos, pan del día!»
- [ ] `voces/vendedores/puesto_telas`: Carpeta con un archivo por pregón. Vendedora de telas (voz de mujer): «¡Telas finas, lana y lino para el invierno!» / «¡Paños de colores, mire sin compromiso!»
- [ ] `voces/vendedores/puesto_herramientas`: Carpeta con un archivo por pregón. Herrero (voz de hombre): «¡Hachas, clavos y martillos! ¡Hierro del bueno!» / «¡Herramientas que duran toda la vida!»
- [ ] `voces/vendedores/puesto_pescado`: Carpeta con un archivo por pregón. Pescadero (voz de hombre): «¡Pescado del lago, fresco de esta mañana!» / «¡Truchas, truchas frescas!»
- [ ] `voces/vendedores/puesto_ceramica`: Carpeta con un archivo por pregón. Alfarera (voz de mujer): «¡Jarras y vasijas, barro bien cocido!» / «¡Cerámica hecha a mano, llévese una!»

## Protagonistas

- [ ] `voces/personajes/comerciante_coloca`: «Que la encuentren... y que lo cuenten.» (el comerciante coloca una pista falsa)
- [ ] `voces/personajes/comerciante_vende`: «Un amuleto, por tu seguridad. La Bestia anda cerca.» (el comerciante vende un amuleto)
- [ ] `voces/personajes/comerciante_alerta`: «¡El detective está husmeando mi pista!» (el detective rival empieza a analizar una pista del comerciante)
- [ ] `voces/personajes/detective_encuentra`: «Interesante... esto lo hizo una mano, no una garra.» (el detective encuentra una pista sospechosa)
- [ ] `voces/personajes/detective_desmiente`: «Falso. Como lo sospechaba.» (el detective desmiente una pista)
