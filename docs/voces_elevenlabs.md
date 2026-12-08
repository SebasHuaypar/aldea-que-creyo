# Voces para ElevenLabs

Una tirada por voz. En ElevenLabs: **Text to Speech**, modelo **Eleven Multilingual v2**, elige la voz,
pega el bloque completo, **Generate** y descarga el MP3. Las marcas `<break .../>` son pausas: no se leen.
Luego se corta cada archivo en sus pausas y cada frase queda con su nombre (en el orden de la lista).

## Cómo buscar una voz

En **Voces → Explorar**: filtro **Idioma → Español** (acento latinoamericano o neutro; evita el de España,
el guion usa "tú"), luego busca con las palabras sugeridas en cada sección. Para escuchar una candidata con
nuestro texto, pega su **frase de prueba** en "Introduce texto para previsualizar" (barra de abajo).
Prueba 2 o 3 candidatas antes de generar el bloque completo y anota el nombre de la elegida aquí.

Ajustes de partida: Stability ~45 %, Similarity ~75 %, Style 0–20 %.

## 1. Narrador (26 frases, ~1906 caracteres)

**Qué buscar:** alguien contando una leyenda de pueblo junto al fuego. Tono bajo, lento, con pausas;
misterioso pero tranquilo, nada de locutor de radio ni de tráiler. Hombre o mujer, mejor de edad madura.

- Filtros: Español · categoría **Narración** · edad *Middle aged* u *Old*.
- Buscar: `narrador grave`, `cuentacuentos`, `leyenda`, `misterio`.
- Frase de prueba: `Sobre la muralla, una silueta enorme observa la aldea... Es la Bestia.`
- Speed 0,9 si existe la opción.
- **Voz elegida:** _______

```
En la aldea, todos los comerciantes venden... todos menos tú. Le debes doscientas ochenta monedas a un acreedor encapuchado. Tienes tres noches para pagarle. Solo te queda una salida: inventar una Bestia... y venderles protección. <break time="2.5s" />
Dicen que una Bestia acecha la aldea. Tú no crees en monstruos. Alguien deja huellas, cuernos y vallas rotas para que todos compren protección. Desmiente tres pistas falsas antes de la noche final... y la Bestia nunca aparecerá. <break time="2.5s" />
Cae la primera noche. En la plaza, los rumores corren más rápido que el viento. <break time="2.5s" />
Segunda noche. Ya nadie camina solo, y cada sombra parece tener dientes. <break time="2.5s" />
La última noche. Antes del amanecer, la aldea decidirá en qué cree. <break time="2.5s" />
Llegó la noche final sin cumplir el objetivo. <break time="2.5s" />
El detective desmintió tres de tus pistas. Ya nadie te compra. <break time="2.5s" />
Desenmascaraste las tres pistas falsas antes de la noche final. <break time="2.5s" />
Sobre la muralla, una silueta enorme observa la aldea... <break time="2.5s" />
Es la Bestia. Por un instante, hasta tú crees que es real. <break time="2.5s" />
Los aldeanos toman antorchas y suben a enfrentarla... <break time="2.5s" />
Solo encuentran ramas, sombras y las antorchas que tú mismo pusiste. <break time="2.5s" />
Y junto a ellas, tus huellas de madera, el cuerno y la valla serrada. <break time="2.5s" />
Todos exigen su dinero de vuelta. Tu negocio se derrumba. <break time="2.5s" />
Hiciste que una aldea entera creyera en algo que no existía, <break time="2.5s" />
y al final, también tú lo creíste. La Bestia nunca existió. <break time="2.5s" />
No puedes pagar. Una figura encapuchada cruza el portón. <break time="2.5s" />
El acreedor se lleva tu tienda, tus cajas y hasta tu sombrero. <break time="2.5s" />
Te quedas solo. Nadie volverá a creerte. <break time="2.5s" />
Una mentira sin pruebas no basta para engañar a una aldea. <break time="2.5s" />
La aldea descubre que las huellas, el cuerno y la valla eran falsos. <break time="2.5s" />
La Bestia nunca llega. El rumor muere antes de volverse verdad. <break time="2.5s" />
Una mentira puede crecer entre muchos... pero basta una verdad para deshacerla. <break time="2.5s" />
Cae la noche y toda la aldea cree. Sobre la muralla aparece la Bestia. <break time="2.5s" />
No existe... pero ya no importa: el rumor la hizo real. <break time="2.5s" />
Toda mentira tiene su precio.
```

## 2. Acreedor (1 frases, ~42 caracteres)

**Qué buscar:** un cobrador que no necesita gritar para dar miedo. Hombre mayor, voz ronca o áspera, habla
despacio y frío. Una sola frase, así que vale la pena que sea la voz más inquietante del juego.

- Filtros: Español · categoría **Personajes** · edad *Old*.
- Buscar: `villano`, `ronco`, `oscuro`, `siniestro`.
- Frase de prueba: la del bloque.
- Stability más baja (~35 %) para que suene más áspero.
- **Voz elegida:** _______

```
Las deudas siempre se cobran, comerciante.
```

## 3. Detective (3 frases, ~139 caracteres)

**Qué buscar:** un investigador frío y observador que ya sospechaba la verdad. Hombre adulto (30 a 50 años),
voz media o algo grave, clara y **segura**; habla sin prisa y sin emoción exagerada, con un punto de ironía
("Falso. Como lo sospechaba."). Que no suene a héroe de acción ni a narrador: tiene que diferenciarse del
narrador, así que si el narrador es muy grave, que el detective sea más medio y nítido.

- Filtros: Español · categoría **Personajes** o **Conversacional** · género masculino · edad *Middle aged*.
- Buscar: `detective`, `investigador`, `serio`, `calmado`, `noir`.
- Frase de prueba: `Interesante... esto lo hizo una mano, no una garra.`
- Evita: voces muy jóvenes, muy alegres, de anuncio o de doblaje de dibujos animados.
- Stability ~50 % (más estable = más sereno).
- **Voz elegida:** _______

```
Nunca hubo ninguna Bestia. Solo alguien que necesitaba dinero. <break time="2.5s" />
Interesante... esto lo hizo una mano, no una garra. <break time="2.5s" />
Falso. Como lo sospechaba.
```

## 4. Comerciante (3 frases, ~127 caracteres)

**Qué buscar:** un vendedor endeudado y con labia: simpático por fuera, nervioso por dentro. Hombre adulto,
voz media, rápida y expresiva. Debe sonar claramente distinto del detective.

- Filtros: Español · categoría **Personajes** · género masculino.
- Buscar: `vendedor`, `pícaro`, `nervioso`, `expresivo`.
- Frase de prueba: `Un amuleto, por tu seguridad. La Bestia anda cerca.`
- Stability ~35 % para que tenga más vida.
- **Voz elegida:** _______

```
Que la encuentren... y que lo cuenten. <break time="2.5s" />
Un amuleto, por tu seguridad. La Bestia anda cerca. <break time="2.5s" />
¡El detective está husmeando mi pista!
```

## 5. Aldeano (hombre) (23 frases, ~588 caracteres)

**Qué buscar:** un hombre común del pueblo: natural, cálido, nada de locutor. Tiene que poder asustarse
("¡¿Qué es eso?!") y también gritar pregones del mercado, así que mejor una voz expresiva.

- Filtros: Español · categoría **Conversacional** · género masculino.
- Buscar: `campesino`, `natural`, `cálido`, `expresivo`.
- Frase de prueba: `¡¿Qué es eso?! ... ¡Pan caliente, recién salido del horno!`
- **Voz elegida:** _______

```
¡¿Qué es eso?! <break time="2.5s" />
Jajaja... ¡cuéntenlo! <break time="2.5s" />
Hmm. Eso es raro. <break time="2.5s" />
¡Tengo que contarlo! <break time="2.5s" />
Eso no lo había visto... <break time="2.5s" />
¡La Bestia existe! <break time="2.5s" />
Mmm... ¿era falso? <break time="2.5s" />
¿Sabes lo que vi? <break time="2.5s" />
¿De verdad? <break time="2.5s" />
No he visto nada raro. <break time="2.5s" />
¡Vi algo, te lo marco! <break time="2.5s" />
No sé... no he visto nada raro. <break time="2.5s" />
Ya estoy protegido. <break time="2.5s" />
Dame un momento... <break time="2.5s" />
¡Dame un amuleto! <break time="2.5s" />
¡Manzanas del valle, dulces y frescas! <break time="2.5s" />
¡Fruta fresca, recién bajada del huerto! <break time="2.5s" />
¡Pan caliente, recién salido del horno! <break time="2.5s" />
¡Hogazas y bollos, pan del día! <break time="2.5s" />
¡Hachas, clavos y martillos! ¡Hierro del bueno! <break time="2.5s" />
¡Herramientas que duran toda la vida! <break time="2.5s" />
¡Pescado del lago, fresco de esta mañana! <break time="2.5s" />
¡Truchas, truchas frescas!
```

## 6. Aldeana (mujer) (19 frases, ~444 caracteres)

**Qué buscar:** una mujer común del pueblo: natural y expresiva, que pueda asustarse, chismear y pregonar.

- Filtros: Español · categoría **Conversacional** · género femenino.
- Buscar: `natural`, `cálida`, `expresiva`, `señora`.
- Frase de prueba: `¡Tengo que contarlo! ... ¡Telas finas, lana y lino para el invierno!`
- **Voz elegida:** _______

```
¡¿Qué es eso?! <break time="2.5s" />
Jajaja... ¡cuéntenlo! <break time="2.5s" />
Hmm. Eso es raro. <break time="2.5s" />
¡Tengo que contarlo! <break time="2.5s" />
Eso no lo había visto... <break time="2.5s" />
¡La Bestia existe! <break time="2.5s" />
Mmm... ¿era falso? <break time="2.5s" />
¿Sabes lo que vi? <break time="2.5s" />
¿De verdad? <break time="2.5s" />
No he visto nada raro. <break time="2.5s" />
¡Vi algo, te lo marco! <break time="2.5s" />
No sé... no he visto nada raro. <break time="2.5s" />
Ya estoy protegido. <break time="2.5s" />
Dame un momento... <break time="2.5s" />
¡Dame un amuleto! <break time="2.5s" />
¡Telas finas, lana y lino para el invierno! <break time="2.5s" />
¡Paños de colores, mire sin compromiso! <break time="2.5s" />
¡Jarras y vasijas, barro bien cocido! <break time="2.5s" />
¡Cerámica hecha a mano, llévese una!
```
