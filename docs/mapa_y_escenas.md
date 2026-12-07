# Mapa, escenas y luces

## Mapa (uno solo, grande, estilo Pokémon pero en 3D)

Norte = `-Z`. Coordenadas en metros; el terreno mide 120 x 120.

```
                      bosque de pinos (norte, la Bestia acecha aquí)
        ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
        ####################  [ PUERTA ]  ####################   <- muralla z = -30
              casa              |camino|           TIENDA del
                                |      |           comerciante
                                |      |
        casa            (  plaza + pozo  )          casa
        (detective)     (    centro 0,0  )
                                                    casa
              casa                                  
                          casa (sur)
```

- **Plaza** circular de tierra con un pozo en el centro: punto de encuentro de los aldeanos.
- **Caminos** de tierra desde la plaza hasta la puerta de cada casa y hasta la puerta de la muralla.
- **Muralla** de piedra al norte con almenas y una puerta con dos torres y antorchas. Sobre ella aparece la silueta de la Bestia.
- **Bosque** de pinos detrás de la muralla y alrededor de la aldea. Las colinas suben hacia los bordes y esconden el límite del mapa.
- **Detalles**: cercas de madera, arbustos con flores, cajas y barriles en la tienda, matas de pasto.

## Escenas del juego

| Escena | Qué pasa | Luz |
|---|---|---|
| Menú / elegir rol | Cámara girando sobre la aldea | Atardecer |
| Noche 1 · Siembra | Tutorial integrado, primeras pistas | Atardecer → anochecer |
| Noche 2 · Rumor | Los aldeanos comparten lo que vieron | Noche |
| Noche 3 · Silueta | Aparece la Bestia sobre la muralla | Noche profunda |
| Cierre | Investigan, descubren la trampa, colapso | Amanecer frío |

## Luces

- **Luz principal** (sol o luna): direccional. Cambia de color y de ángulo según la hora.
- **Luz ambiente**: sube de intensidad de día y baja de noche, con tono azul.
- **Antorchas**: luces puntuales naranjas con parpadeo. OpenGL clásico permite 8 luces, así que 1 es la luna y las otras 7 son las antorchas más cercanas a la cámara.
- **Niebla** lineal del mismo color que el cielo, para ocultar el borde del terreno.
- **Cielo**: degradado que pasa de día a atardecer y noche.
- **Sombras**: manchas suaves bajo árboles, casas y personajes (baratas y se ven bien).

## Controles

- `W A S D` o flechas: mover al personaje.
- `Q` / `E` o clic derecho + arrastrar: girar la cámara.
- Rueda del mouse: acercar o alejar.
- `T`: cambiar la hora (día → atardecer → noche). Solo para pruebas.
- `F12`: captura de pantalla.
