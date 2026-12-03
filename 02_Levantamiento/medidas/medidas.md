# Medidas del laboratorio – URBIS VR

**Fuente actual:** foto `fotos/LAB_vista-general_01.jpg` (Avance 1, 26/11/2026). El avance **no trae medidas**: dice
"las dimensiones son aproximadas y quedan pendientes de medición en el laboratorio".
**Laboratorio:** ________ · **Bloque / piso:** ________ · **Fecha de medición:** ________ · **Responsable:** ________

Columna **Modelo actual** = valor que usa hoy `04_Blender/scripts/build_piso.py`. Llenar **Real** en sitio; si difiere,
se corrige el parámetro indicado y se regenera el piso.

## 1. Prioridad alta (cambian todo el edificio)

| Elemento | Modelo actual | Real | Parámetro en `build_piso.py` |
|---|---|---|---|
| **Ancho interior del aula** (pared a pared, perpendicular a la pizarra) | 6.32 m | ____ | `RW` (sale de `MESA_W` y `PASILLO_CENTRAL`). **Toda la escala del piso se deriva de este valor** (`ESC`, `CELDA`) |
| **Largo interior del aula** (pared de la pizarra a la del fondo) | 6.32 m (aula cuadrada) | ____ | `RL` |
| Alto libre (piso a cielo raso) | 2.70 m | ____ | `RH` |
| N.º de filas de mesas por lado | 3 | ____ | `N_FILAS` |
| Distancia entre filas (borde frontal a borde frontal) | 1.40 m | ____ | `PASO_FILA` |
| Distancia de la pizarra a la primera fila | 1.00 m | ____ | `Y_PRIMERA_FILA` |
| Ancho del pasillo central | 1.50 m | ____ | `PASILLO_CENTRAL` |

> ⚠️ En la foto el aula se ve **más larga que ancha y con 4–5 filas por lado**; el modelo tiene 3 filas y planta cuadrada. Es lo primero que hay que medir.

## 2. Mobiliario y puerta

| Elemento | Modelo actual | Real | Observado en la foto |
|---|---|---|---|
| Mesa de estudiantes (largo × fondo × alto) | 2.40 × 0.60 × 0.75 m | ____ | Tablero cerezo / rojizo, estructura metálica negra |
| Puestos por mesa | 3 | ____ | Se ven 2–3 equipos por mesa |
| Mesa del docente | 1.80 × 0.60 × 0.75 m | ____ | — |
| Silla (alto del asiento / alto total) | 0.46 / 0.89 m | ____ | Negra tapizada en vinil, **asiento y respaldo redondeados** (el modelo es rectangular), patas de tubo |
| CPU (ancho × fondo × alto) | 0.18 × 0.40 × 0.38 m | ____ | Torre negra **sobre la mesa** |
| Monitor | 21.5" (0.50 m) | ____ | Negro, base rectangular |
| Puerta: ancho × alto | 0.95 × 2.10 m | ____ | **Verde, esquina frontal izquierda** junto a la pizarra; marco verde |
| Puerta: sentido de apertura / bisagra | hacia el pasillo, bisagra izq. | ____ | En la foto está abierta hacia afuera |
| Pizarras (ancho × alto, altura desde el piso) | 2 × (1.80 × 1.20) | ____ | Dos pizarras blancas juntas en la pared frontal |
| Ventanas (cantidad, ancho, alto, altura de antepecho) | Persianas 1.50 × 1.60 | ____ | Pared derecha completa con **persianas enrollables**. El modelo no tiene vanos de ventana |

## 3. Instalaciones y elementos de seguridad (no visibles en la foto – levantar en sitio)

| Elemento | Ubicación (pared / altura) | Tipo / foto |
|---|---|---|
| Extintor(es) | ____ | Tipo CO₂ / PQS: ____ · foto de la etiqueta |
| Pulsador de alarma | ____ (¿dentro del lab o en el pasillo?) | ____ |
| Tablero eléctrico / breaker | ____ | ____ |
| Tomacorrientes y regletas | ____ | En la pared izquierda se ve una **línea baja que podría ser canaleta eléctrica**: confirmar |
| Objeto pequeño sobre la columna junto a la puerta (parte alta) | ____ | ¿Sensor de humo, parlante, luz de emergencia? Confirmar |
| Objeto blanco en la esquina superior izquierda del fondo | ____ | ¿Aire acondicionado? Confirmar |
| Señalética existente (salida, extintor, ruta) | ____ | Fotos de cada señal |
| Luces de emergencia | ____ | ____ |

## 4. Acabados (para texturas y materiales)

| Elemento | Observado en la foto | Modelo actual |
|---|---|---|
| Piso | Cerámica blanca con **franjas gris verdoso** en el pasillo central y junto a la pared izquierda | Franjas incluidas ✔ |
| Cielo raso | Placas de 60 × 60 suspendidas | ✔ |
| Luminarias | Empotradas 60 × 120 con rejilla, en filas | ✔ (63 en el piso) |
| Proyector | Colgado del techo al frente, al centro | ✔ |
| Paredes | Beige / crema | ✔ |

## 5. Pasillo, escaleras y exterior (sin información todavía)

Ver `../Checklist_Levantamiento.md`, secciones "Pasillo y escaleras" y "Exterior". El modelo actual no incluye escaleras ni punto de encuentro.
