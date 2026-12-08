# La Aldea Que Creyó

Videojuego en PyGame (con PyOpenGL para el 3D) para el curso de Computación Gráfica.
Inspirado en la frase **"Tres personas hacen un tigre"** (三人成虎): una mentira repetida por suficientes personas se vuelve verdad.

Un comerciante endeudado inventa una criatura, **la Bestia**, fabricando pistas falsas para que la aldea la crea y le compre protección. Una detective analiza cada pista para desmentirlo. Duración: unos 5 minutos.

- Roles: comerciante o detective (el otro lo controla la IA).
- Diseño completo: [docs/La_Aldea_Que_Creyo_propuesta.pdf](docs/La_Aldea_Que_Creyo_propuesta.pdf)

## Cómo ejecutarlo

```
pip install -r requirements.txt
python main.py
```

Controles: `WASD` mover, `Q`/`E` o clic derecho + arrastrar para girar la cámara, rueda para el zoom, `T` cambia la hora (día, atardecer, noche), `Esc` sale.

## Estado

- Hecho: mundo 3D (terreno con colinas, caminos, 8 casas, muralla con puerta, bosque de ~400 pinos, pozo, antorchas, cercas), texturas pixel art generadas por código, ciclo día/noche con luces y niebla, personajes 3D con animación de caminar y aldeanos que deambulan.
- Pendiente: sistema de creencia, evidencias, roles (comerciante y detective), las 3 noches, la Bestia y los finales.

Documentos de diseño: [docs/mapa_y_escenas.md](docs/mapa_y_escenas.md).


## Cómo se juega (primera versión jugable)

- `python main.py` → menú. **1** = Comerciante, **2** = Detective.
- Comerciante: recoge troncos/huesos/barro (**E**), fabrica pistas falsas (**Z** huella, **X** aullido, **V** destrozo),
  deja que los aldeanos las vean y véndeles protección (**E** junto a un convencido). Paga la deuda ($260) antes de la noche 3.
- Detective: mantén **E** junto a una pista (puntos rojos del minimapa) para desmentirla. Desmiente 3 antes de la noche final.
- Cámaras: **F1** primera persona, **F2** segunda (retrovisor), **F3** tercera (dron), **C** alterna. WASD mueve; ratón mira (1ª/2ª), clic derecho o Q/R orbita (3ª).
- Regenerar modelos y mapa en Blender: `blender -b -P blender/construir_mapa.py`.
- Pruebas: `python main.py --bot 1` (el bot juega de comerciante) o `--bot 2` (detective).
