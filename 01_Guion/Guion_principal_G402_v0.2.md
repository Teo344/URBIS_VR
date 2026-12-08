# URBIS VR · Humo en el aula G402

**Guion de la simulación principal · v0.2 · Borrador para revisión con el cliente y con Seguridad de la ESPE.** La experiencia empieza dentro de G402, desde el puesto de un estudiante. La aprobación del cliente cubre la experiencia. La Unidad de Seguridad Integrada y los responsables del laboratorio deben validar las acciones, vías de salida y apoyos que se presentarán como aplicables al campus.

[Plano actual del modelo, SVG v4](../04_Blender/referencias/plano_piso/plano_digital_v4.svg) · [Plano con estaciones A–D](Plano_v4_checkpoints.svg) · [Flujo para agentes, JSON](Flujo_G402_v0.2.json)

## La experiencia que se quiere contar

Estás terminando una práctica en G402. Hace un momento, desde tu puesto, pudiste reconocer la puerta. Ahora una compañera mira hacia la mesa contigua. Se oye un chisporroteo y ves humo junto a una regleta. Puedes avisar al grupo sin acercarte. Cuando alguien propone desconectar el equipo, decides qué corresponde a tu papel de estudiante. La salida permanece disponible.

En el umbral, un compañero recuerda su mochila. Más adelante tendrás que interpretar las señales del pasillo y comprobar si el tramo que indican se puede usar. Antes del descenso, un compañero que se desplaza en silla de ruedas te dice qué apoyo necesita. En el exterior, la brigadista te pide dos datos que solo tú conoces: qué observaste y dónde se solicitó ayuda. Ahí termina la historia del estudiante. El final también puede ser una solicitud de asistencia confirmada si la ruta queda bloqueada.

**Público y alcance.** Una persona por sesión, estudiantes de pregrado, en especial quienes empiezan a usar los laboratorios del campus Sangolquí. Sesión sin Internet de 10–15 minutos en Meta Quest 3/3S o Windows. El mismo escenario de incendio eléctrico sirve a ambos modos. Se conserva la numeración de las ocho decisiones del proyecto y su correspondencia con el menú Resultados.

| Momento | Tiempo orientativo de diseño | Qué se espera del estudiante |
|---|---|---|
| Orientación en el puesto | 2 minutos | Ajustar lectura y controles. Reconocer la puerta desde la posición real de inicio. |
| Humo, aviso y decisión en G402 | 2–4 minutos | Comunicar el peligro, evitar el contacto eléctrico y decidir retirarse. La rama supervisada ocupa parte de este tramo cuando esté habilitada. |
| Puerta, pasillo, galería y apoyo | 4–6 minutos | Dejar la mochila, interpretar la señalización, comunicar un bloqueo o coordinar el apoyo. |
| Reporte y reflexión | 2–3 minutos | Dar información concreta y revisar por qué cada elección afectó al grupo. |

Son tiempos de producción. No se usan como umbrales de seguridad ni como plazo para intervenir en un incendio.

## Qué permite afirmar la escena de Unity

La revisión se hizo sobre la escena serializada, sus prefabs, scripts, plano y datos de navegación. La escena habilitada en la compilación es [Piso_Edificio.unity](../05_Unity/URBIS_UNITY/Assets/URBIS/Escenas/Piso_Edificio.unity). El FBX del edificio incluido en Unity coincide por SHA-256 con el exportado desde Blender. La comprobación en Play Mode y en visor sigue pendiente.

| Evidencia encontrada | Decisión para implementar este guion |
|---|---|
| El plano y el archivo de navegación identifican G402, con cuatro filas, 24 puestos y dos nodos a ambos lados de su puerta. | Situar al jugador junto a un puesto con visión de la salida y acceso al pasillo central. La primera decisión ocurre dentro del aula. |
| El XR Origin y el marcador Spawn_Jugador comparten la posición de escena. Hay una Regleta_TEMPORAL y el foco de prueba FX_Foco_Incendio_A1. El nombre A1 no acredita que correspondan ya a G402. | Verificar los tres elementos juntos desde el visor. Alinear jugador, regleta y foco con G402 y con la planta elegida. Evitar colocar la regleta entre el jugador y su única salida. |
| FocoIncendio representa humo, llama y crecimiento. Alarma_Edificio tiene audio asignado y su lista de luces de destello está vacía. Hay controles de depuración por teclado. | Conectar el inicio del foco y el aviso al gestor de sesión. Añadir subtítulo, señal visual estable e indicación de dirección. Probar con el sonido desactivado. |
| Existe INT_Extintor_PQS_A1 y lógica para retirarlo del soporte. El plano señala un extintor en el pasillo. Las dos referencias requieren cotejo físico. | Confirmar tipo, posición y autorización. El agarre de un objeto no acredita una secuencia de uso evaluada. |
| El modelo incluye gradas y cuatro niveles. El grafo del recorrido consultado termina en la salida SE de la galería. Sus nodos están en coordenadas locales de Blender. | Elegir la instancia de la planta correcta, verificar colisiones y continuidad del descenso. No pegar coordenadas del JSON como posiciones globales de Unity ni llamar «punto de encuentro» a la puerta SE. |
| Los menús de Inicio, Controles, Accesibilidad, Pausa y Resultados son un módulo aislado. Hay modelos de cinco personajes para los papeles del guion. | Los diálogos, recorridos, checkpoints, asistencia y registro descritos aquí son trabajo de integración. Este documento no modifica la escena ni conecta los menús. |

**Lectura del plano.** A agrupa los acontecimientos del aula. B marca el umbral. C corresponde al acceso a la galería después del pasillo frente a los baños. D corresponde a la aproximación a la salida SE en el caso base. Son zonas narrativas aproximadas. La secuencia de nodos del modelo figura en el JSON. El nombre técnico `Nav_Salida_Exterior` todavía conduce a la galería. La continuación a calle y el punto de reunión requieren información de campo.

## Reparto y reglas de puesta en escena

- **Estudiante.** Toma decisiones desde su puesto y conserva el control de su desplazamiento. Puede dar avisos mediante una opción de interfaz aunque no utilice micrófono.
- **Compañera junto a la mesa.** Hace perceptible el primer indicio. Si falta el aviso inicial, avisa ella y el grupo sigue evacuando.
- **Compañero de la mochila.** Introduce una duda cotidiana y acepta la respuesta. El guion evita ridiculizar su reacción.
- **Compañero en silla de ruedas.** Aparece desde el inicio como parte de la clase. Expresa sus propias necesidades y participa en el acuerdo de ayuda.
- **Docente y brigadista.** El docente confirma el aviso y coordina al grupo. La brigadista confirma la asistencia y recibe el reporte. La voz del instructor de la rama opcional puede presentarse como narración del simulador.

Cada indicación combina voz, texto breve y pictograma. La vibración es opcional. Ofrecer lectura pausada, repetición del mensaje, texto ajustable, alto contraste, teletransporte y la misma elección con una mano o desde una silla. En Evaluación se retiran las pistas pedagógicas. Los subtítulos, indicaciones de emergencia, ajustes de confort y apoyos sensoriales siguen disponibles. Evitar movimiento forzado de cámara y destellos como única señal.

## Cómo leer y ejecutar los checkpoints

Cada ficha indica qué sucede, qué escucha la persona, qué puede hacer y cómo continúa la historia. Los identificadores C00–C10 son estados del guion. D1–D8 son decisiones del menú y del registro. Un checkpoint puede abrirse por un evento o una elección sin obligar al estudiante a detenerse ante un panel.

**Recorrido principal:** C00 → C01 → C02 → C03 → C06 → C07 → C08 → C09 → C10. Una retirada temprana puede ir de C01 a C06. La práctica supervisada pasa por C04. Un intento que debe interrumpirse pasa por C05. Un bloqueo sin ruta habilitada lleva de C07 a C10 con cierre asistido. C08 y C09 reúnen las dos evidencias de D8.


### C00 · La primera vista desde el puesto

**Lugar:** Puesto de estudiante en G402. **Activación:** alIniciar(modo) o repetir sesión. **Registro:** orientación o cierre sin puntuación.

Primera imagen jugable: el monitor frente al estudiante, una mesa contigua y el pasillo entre filas. Se oye el ambiente del aula. La regleta está en reposo. El docente recoge una práctica. Un compañero en silla de ruedas participa en la clase desde el principio.

> Docente: «Antes de entregar, mira a tu alrededor. ¿Por dónde saldrías desde tu puesto?»

**En pantalla:** «Señala la puerta de G402 desde tu puesto.»  
**Pista de aprendizaje:** «Busca la puerta cerca del frente del aula. Puedes señalarla sin caminar.»

| Acción o evento | Respuesta de la simulación | Continúa en |
|---|---|---|
| Señalar la puerta | Ya reconoces la salida desde tu puesto. | C01 |
| Practicar cómo señalar | Prueba el puntero o el clic sobre la señal de la puerta. | C00 |
| Señalar otra referencia | Has localizado otra parte del aula. Busca la puerta por la que se sale al pasillo. | C00 |

Presentar los controles de señalar, moverse y pausar en el propio puesto. Permitir modo sentado, mando único o ratón. El evento espera una confirmación deliberada. Si el usuario ya conoce los controles, basta con señalar la puerta.

### C01 · La regleta empieza a humear

**Lugar:** G402, mesa contigua. **Activación:** puerta reconocida; iniciar el foco una sola vez. **Registro:** D1.

Se oye un chisporroteo. Humo tenue sale de una regleta junto a otro puesto, dejando libre la salida. Aparecen el subtítulo [chisporroteo junto a la mesa] y un icono direccional. La compañera se aparta.

> Compañera: «¿Ves ese humo junto al computador?»

**En pantalla:** «¿Qué haces primero?»  
**Pista de aprendizaje:** «Avisa desde donde estás. Puedes usar el botón de voz simulada.»

| Acción o evento | Respuesta de la simulación | Continúa en |
|---|---|---|
| Avisar al grupo y pedir que se dé la alarma | El grupo ya conoce el peligro. El docente confirma el aviso. | C02 |
| Salir avisando y encargar el aviso al docente | Diste la alerta mientras te alejabas. El docente confirma que comunicará la emergencia. | C06 |
| Esperar a ver si desaparece | La compañera dio la alarma. Ante humo, avisa enseguida desde un lugar seguro. | C02 |

Voz propuesta del jugador: «¡Hay humo en G402! Avise a seguridad». Docente: «Recibido, aviso desde una zona segura». Si se representa la comunicación externa, un interlocutor simulado solicita campus, bloque, aula, señal observada y personas que necesitan ayuda. No inventar extensiones internas. Activar texto e icono de alarma aunque el audio esté silenciado.

### C02 · El equipo sigue encendido

**Lugar:** G402, trayecto hacia la puerta. **Activación:** aviso efectuado; diálogo durante la salida. **Registro:** D2.

Las pantallas cercanas siguen encendidas. El docente mantiene al grupo alejado de la mesa. Si se activa el pulsador en una versión validada, debe estar accesible en el trayecto. Ningún objetivo obliga a regresar a buscarlo.

> Compañero: «Ese equipo sigue encendido. ¿Le digo algo al profe?»

**En pantalla:** «¿Qué le comunicas?»  
**Pista de aprendizaje:** «Describe lo que ves y deja la intervención eléctrica al personal autorizado.»

| Acción o evento | Respuesta de la simulación | Continúa en |
|---|---|---|
| Avisar que el equipo sigue energizado y apartarse | Tu aviso informa del riesgo eléctrico sin exponerte. | C03 |
| Proponer echar agua | El agua puede conducir electricidad. El docente impide la acción y avisa al personal responsable. | C03 |
| Intentar desenchufar la regleta o buscar el tablero | No toques la regleta afectada. El aviso permite que el personal autorizado decida sobre la energía. | C03 |

La elección puede hacerse mientras se avanza. Mantener el tablero y la regleta fuera de las acciones de manipulación del estudiante. Quien evacúa antes de oír la pregunta conserva su salida segura.

### C03 · ¿Intervenir o evacuar?

**Lugar:** G402, salida a la vista. **Activación:** riesgo comunicado o acción interceptada. **Registro:** D3.

Aparece una llama pequeña. El docente despeja el paso. El compañero pregunta por el extintor. Para estudiantes sin formación, se ofrece avisar y evacuar. Solo una variante previamente autorizada puede ofrecer práctica con el equipo.

> Compañero: «Hay un extintor. ¿Qué hacemos nosotros?»

**En pantalla:** «Elige tu siguiente acción.»  
**Pista de aprendizaje:** «Puedes evacuar ahora. Tomar el extintor es opcional.»

| Acción o evento | Respuesta de la simulación | Continúa en |
|---|---|---|
| Evacuar y dejar la intervención al personal preparado | Elegiste una respuesta válida para tu rol. | C06 |
| Intentar intervenir sin comprobar las condiciones | El docente detiene el intento. Revisa cómo cambia la situación. | C05 |
| Elegir el extintor identificado como apto en la práctica supervisada *(variante condicionada)* | La práctica se habilitó para un rol formado y autorizado, con salida disponible. | C04 |

En la sesión principal la salida es una acción inmediata. Para habilitar la variante con extintor se necesitan rol formado y autorizado, equipo y etiqueta verificados, aviso realizado, vía de retirada libre y escenario aprobado. Una fotografía, un nombre de prefab o una llama pequeña por sí solos no habilitan la rama.

### C04 · Práctica opcional con extintor

**Lugar:** G402, práctica supervisada opcional. **Activación:** rama de extintor habilitada en C03. **Registro:** D4.

El instructor virtual comprueba que se mantiene la salida disponible. La etiqueta del equipo puede ampliarse o escucharse. La interacción de escritorio y la alternativa con una mano emiten los mismos cuatro eventos.

> Instructor: «Puedes retirarte en cualquier momento. Mantén disponible tu salida.»

**En pantalla:** «En la práctica autorizada, completa la secuencia o decide retirarte.»  
**Pista de aprendizaje:** «Pasador, base, palanca y barrido. La retirada está disponible en cada paso.»

| Acción o evento | Respuesta de la simulación | Continúa en |
|---|---|---|
| Completar la secuencia validada y controlar el foco simulado *(variante condicionada)* | Completaste la práctica. Continúa hacia la salida y repórtate. | C06 |
| Interrumpir la práctica y evacuar | Reconociste tus límites y conservaste la salida. | C06 |
| El intento deja de ser seguro o el foco aumenta | La situación cambió. El instructor detiene la descarga y se retira. | C05 |
| Intentar descargar sin completar la secuencia | La práctica se interrumpe. El instructor indica la retirada. | C05 |

Subpasos para el agente: retirar pasador, dirigir la boquilla a la base, accionar la palanca y barrer. Ofrecer interacciones equivalentes en PC y Quest. El instructor valida la técnica y los parámetros del equipo real antes de activar esta rama. Una caída del objeto, la pérdida de tracking o una pausa no equivalen a un error de seguridad. Si cambian las condiciones, interrumpir de inmediato.

### C05 · La situación empeora

**Lugar:** G402, al retirarse. **Activación:** el foco crece o se interrumpe el intento. **Registro:** D5.

El humo aumenta junto a la mesa. El docente retrocede hacia la salida libre. Termina la interacción con el extintor.

> Docente: «El fuego está creciendo. Salgamos.»

**En pantalla:** «¿Qué haces ahora?»  
**Pista de aprendizaje:** «Deja el intento y usa la salida disponible.»

| Acción o evento | Respuesta de la simulación | Continúa en |
|---|---|---|
| Abandonar el intento y salir | Al retirarte evitaste una exposición mayor. | C06 |
| Quedarse o ir por otro extintor | El docente te guía a la salida. Cuando el fuego crece, prolongar el intento aumenta la exposición. | C06 |

El crecimiento es un disparador narrativo. Los umbrales internos de intensidad de Unity no se enseñan como plazos o distancias de seguridad. El grupo deja de intentar controlar el foco y continúa al umbral.

### C06 · La mochila en el umbral

**Lugar:** Umbral entre G402 y el pasillo. **Activación:** el grupo inicia la evacuación. **Registro:** D6.

El compañero se detiene en la puerta y mira su mochila. El jugador puede responder sin retroceder. La puerta sigue disponible para las personas que vienen detrás.

> Compañero: «Mi mochila se quedó junto al monitor. ¿Regresamos?»

**En pantalla:** «Responde y cruza el umbral.»  
**Pista de aprendizaje:** «Las pertenencias pueden quedarse. Mantén libre el paso.»

| Acción o evento | Respuesta de la simulación | Continúa en |
|---|---|---|
| Continuar con el grupo y dejar la mochila | Priorizaste a las personas y mantuviste la salida libre. | C07 |
| Volver por la mochila | El compañero deja la mochila. Volver retrasaría la salida. | C07 |

La brigada debe confirmar la conducta con la puerta local. Si lo aprueba, ofrecer cerrarla sin llave al salir, cuando no perjudique a quienes aún evacúan. Mientras esté pendiente, puntuar únicamente la salida sin regreso por pertenencias. No premiar portazos ni obligar a ser la última persona.

### C07 · Elegir un tramo transitable

**Lugar:** Pasillo de G402, acceso G-400 y galería sur. **Activación:** umbral cruzado; evaluar el tramo antes de comprometer la ruta. **Registro:** D7.

Desde la puerta se distinguen el pasillo frente a los baños y la señal hacia G-400. En el caso base el recorrido visible hasta la galería está despejado. En la variante bloqueada, el humo impide el paso antes de entrar al tramo afectado.

> Docente: «Mira el tramo que vas a tomar. ¿Puedes continuar por ahí?»

**En pantalla:** «Elige una ruta que siga disponible.»  
**Pista de aprendizaje:** «Lee las señales junto con lo que ves en el pasillo. Puedes avisar desde tu posición segura.»

| Acción o evento | Respuesta de la simulación | Continúa en |
|---|---|---|
| Seguir la señal por el tramo despejado *(variante condicionada)* | Seguiste una ruta señalizada y transitable. | C08 |
| Seguir el desvío indicado por la brigada *(variante condicionada)* | Informaste del bloqueo y usaste la alternativa habilitada. | C08 |
| Avisar del bloqueo y comunicar ubicación desde un lugar protegido *(variante condicionada)* | La brigada recibe tu ubicación. La escena termina por asistencia. | C10 |
| Intentar usar un ascensor ordinario o entrar en humo que corta el paso | Ese trayecto no está disponible. Retrocede al último lugar seguro y busca la indicación de la brigada. | C07 |

La ruta principal usa el tramo de salida que el grafo asigna a G402. En el desvío, utilizar únicamente el trazado validado para esa variante. Nunca dar puntos por cruzar humo espeso, por elegir una escalera solo por su orientación, por velocidad o por agacharse físicamente. Si ambas rutas son impracticables, terminar con comunicación de ubicación y recepción de ayuda desde una posición protegida conforme al plan.

### C08 · Coordinar el apoyo antes de las gradas

**Lugar:** Galería, antes del acceso a las gradas. **Activación:** ruta transitable; localizar al compañero antes del descenso. **Registro:** D8.

El compañero en silla de ruedas se detiene fuera del flujo de la puerta. Habla directamente al estudiante. La persona puede expresar qué apoyo necesita. El puesto de la brigada recibe el aviso simulado en ese momento.

> Compañero: «No puedo usar esas gradas. ¿Puedes decirles exactamente dónde estoy?»

**En pantalla:** «Acuerda el apoyo y comunica la ubicación.»  
**Pista de aprendizaje:** «Pregunta antes de ayudar. Indica bloque, planta y una referencia visible. Espera confirmación de recepción.»

| Acción o evento | Respuesta de la simulación | Continúa en |
|---|---|---|
| Preguntar qué necesita y avisar a la brigada | La brigada repite la ubicación y confirma la coordinación de la asistencia. | C09 |
| Intentar mover la silla sin preguntar o seguir sin avisar | El compañero pide que se le consulte. El docente coordina el aviso y la brigada lo confirma. | C09 |

Voz propuesta del jugador: «¿Cómo prefieres que te apoyemos? Voy a comunicar nuestra ubicación». Brigada: «Recibido. Coordino el apoyo según el plan». Ante una respuesta incompleta, el docente toma el relevo. No animar al estudiante a cargar personas, improvisar un traslado por gradas o abandonar a alguien en un supuesto refugio. La persona y el equipo designado siguen el plan acordado.

### C09 · Reportarse en el exterior

**Lugar:** Salida al exterior y punto de encuentro. **Activación:** confirmación de asistencia y continuación por el recorrido aprobado. **Registro:** D8.

Variante validada: se recorre el descenso y la salida hasta el punto de reunión acordado. Para la revisión de escritorio usar una transición rotulada «Exterior de demostración». El compañero queda a cargo de los apoyos establecidos en su plan. La brigadista recibe al estudiante.

> Brigadista: «¿De qué aula vienes? ¿Dónde viste humo? ¿Hay alguien que necesite apoyo?»

**En pantalla:** «Repórtate y permanece en el punto de reunión.»  
**Pista de aprendizaje:** «Cuenta únicamente lo que viste y qué ayuda quedó coordinada.»

| Acción o evento | Respuesta de la simulación | Continúa en |
|---|---|---|
| Reportar G402, el humo y la última ubicación conocida del compañero | La brigada puede contrastar el conteo y dar seguimiento al aviso. | C10 |
| Irse sin reportarse o intentar volver al edificio | La brigadista solicita tu reporte. Permanece en el punto indicado hasta recibir instrucciones. | C10 |

Respuesta modelo: «Vengo de G402. Vi humo en una regleta. Antes de bajar, avisamos dónde necesitaba apoyo un compañero y recibimos confirmación». Si desconoce el paradero de alguien, puede decirlo. No hacer declarar que todo el grupo está a salvo. Registrar por separado la ayuda y el reporte.

### C10 · Revisar lo ocurrido

**Lugar:** Resultados y conversación de cierre. **Activación:** llegada y reporte, o final por asistencia. **Registro:** orientación o cierre sin puntuación.

Se abre Tus decisiones. Cada fila muestra lo que hizo el estudiante en esa rama y una explicación breve. En la salida asistida se indica expresamente dónde terminó la simulación.

> Guía: «¿Qué señal te ayudó a decidir? ¿Qué comunicarías si tu salida habitual estuviese bloqueada?»

**En pantalla:** «Revisa una decisión o repite la experiencia.»  
**Pista de aprendizaje:** «Selecciona cualquier fila para escuchar o leer su explicación.»

| Acción o evento | Respuesta de la simulación | Continúa en |
|---|---|---|
| Repetir sesión | Se inicia una sesión nueva. | C00 |
| Repetir con pistas | Volverás a empezar en G402 en modo Aprendizaje. | C00 |
| Volver al inicio | Regresas a Inicio. | MENU |

En Aprendizaje, indicar la acción observada, su consecuencia y una mejora posible. En Evaluación, mostrar la duración activa y la explicación al final. Botones del menú existente: Repetir sesión, Repetir con pistas, Inicio. Repetir restablece humo, alarma, ayudas, NPC, objetos y decisiones.

## Evaluación y registro

Registrar una entrada por decisión con el identificador anónimo de sesión, modo, plataforma, checkpoint, decisión, opción, balance, tiempo activo y ayuda utilizada. Si se repite una elección, conservar el primer intento y anotar la corrección por separado. El reloj de Evaluación se detiene al pausar. El tiempo describe la sesión y no concede puntos por correr. En Aprendizaje se puede repetir una indicación sin penalización.

| Balance del menú | Cuándo corresponde | Ejemplo |
|---|---|---|
| Acierto | Respuesta segura observada en una situación presentada. | Avisar mientras se sale de G402. |
| PorRevisar | Primera elección que requiere una corrección, aunque luego se resuelva. | Intentar volver por la mochila. |
| NoAplicaba | La rama terminó normalmente sin que correspondiera esa acción. | Evacuar sin utilizar el extintor. |
| SinRegistro | Faltó evidencia, hubo una interrupción o todavía no concluyó la decisión. | Pausar durante una práctica y cerrar la sesión. |

D8 combina consentimiento y aviso temprano en C08 con reporte en C09. Registrar **Acierto** si se observan ambos. Si un NPC tuvo que suplir cualquiera, registrar **PorRevisar** y explicar cuál. Si C07 termina con asistencia antes de C08, D8 queda **NoAplicaba**. En un informe de aciertos, usar como denominador únicamente Acierto + PorRevisar. Las decisiones no aplicables o interrumpidas se informan aparte.

**Ejemplo de cierre para el estudiante:** «Avisaste al grupo de G402 y saliste sin volver por la mochila. En el pasillo intentaste avanzar por un tramo bloqueado. En otro intento, detente antes del humo y comunica dónde necesitas ayuda». Ajustar la redacción a los hechos registrados. Mostrar una confirmación de asistencia únicamente si la simulación la recibió.

## Entrega a los agentes de Unity

1. **Escena y orientación.** Tomar los identificadores del JSON y resolverlos en el modelo importado. Verificar en G402 la vista sentado y de pie, la visibilidad del foco y de la puerta, la planta y el paso libre. Preparar los volúmenes en el lado correcto de cada umbral. Las paredes y los pisos contiguos no deben dispararlos.
2. **Gestor de sesión.** Cargar la configuración, comenzar en C00 y aplicar la condición de cada opción antes de mostrarla. Confirmar la elección, registrar sus efectos una vez y entonces cambiar de estado. Durante voz, subtítulos o pausa debe seguir siendo posible retirarse cuando corresponda. Evitar que la permanencia en un volumen repita diálogos o puntúe dos veces.
3. **Efectos y personajes.** Vincular `FocoIncendio.Iniciar()` y `AlarmaIncendio.Activar()` a los eventos del guion. El agarre del extintor no activa por sí solo el evento de descarga válida. Al repetir, reiniciar efectos, devolver el extintor al soporte, recolocar al grupo y vaciar los resultados anteriores. Antes del piloto retirar o deshabilitar los atajos de prueba.
4. **Interfaz y datos.** El anfitrión recibe `alIniciar(modo)`, abre `MostrarPausa()` cuando corresponda y aplica `alReanudar`. Entregar D1–D8 con `FijarDecision(numero, balance, explicacion)`, pasar la duración activa con `FijarDuracion(...)` y finalmente llamar a `MostrarResultados()`. Mantener los checkpoints fuera de los prefabs visuales. Guardar CSV local conforme al proyecto.
5. **Pruebas.** Ejecutar los casos del JSON en Windows y Quest. Repetir el recorrido principal sentado, con una mano, sin audio y con texto grande. Probar pausa durante el aviso, repetición desde resultados, error con corrección y ayuda recibida por un NPC. Intentar atravesar una pared o saltar de planta con teletransporte. Confirmar que ningún caso habilita una ruta inválida ni marca como fallo la retirada.

## Validación con responsables del campus

| Pregunta que debe resolverse | Quién aporta la evidencia | Comportamiento provisional |
|---|---|---|
| ¿Qué procedimiento y canal de aviso están vigentes para G402? ¿Hay pulsador y dónde queda respecto a la puerta? | Seguridad Integrada y técnico de laboratorio, con documento vigente y visita | Aviso simulado al grupo con confirmación del docente. |
| ¿Qué extintor hay y qué roles pueden usarlo o intervenir en el tablero? | Seguridad y responsable del laboratorio, con etiqueta y autorización | Estudiante evacúa. Tablero fuera de interacción. Rama supervisada desactivada. |
| ¿Qué ruta principal y alternativa sirven a G402? ¿Dónde termina el descenso y cuál es el punto de encuentro? | Brigada del bloque y Seguridad, con recorrido real y plano aprobado | El SVG representa la geometría digital. El exterior de demostración lleva rótulo provisional. |
| ¿Cuál es el procedimiento de asistencia para personas que no pueden utilizar escaleras y quién confirma el relevo? | Seguridad, responsables de inclusión y personas usuarias que quieran participar | Practicar la comunicación y su confirmación. No fijar refugio ni método de traslado sin verificación. |
| ¿Qué señales y textos comprenden los estudiantes y qué debe hacerse con la puerta? | Brigada, técnico y estudiantes de perfiles diversos | Evaluar comprensión desde un puesto real. Puntuar la salida sin regreso. |

Para pasar a v1.0 registrar persona revisora, cargo, fecha, identificación del plan del bloque, ruta autorizada, ubicación exterior y decisiones aprobadas. Vincular el acta a la [guía de validación](Validacion_Seguridad.md). En el piloto previsto con 15–20 estudiantes se podrá contrastar conocimientos antes y después, usabilidad, comodidad y errores frecuentes. Constituye una evaluación formativa.

## Fuentes y materiales


- [ESPE · Guía de seguridad en laboratorios, USIN-GUI-V1-2023-042, sección 6](https://dece-el.espe.edu.ec/wp-content/uploads/2023/07/2023_usin_uthm_guia_seguridad_laboratorios_espe.pdf#page=12). Reconocer salidas y equipos, limitar la intervención al nivel de conocimiento y seguir las indicaciones de seguridad. Verificar vigencia y plan del bloque con la Unidad de Seguridad Integrada.
- [ECU 911 · Cómo reportar una emergencia](https://www.ecu911.gob.ec/como-reportar-al-9-1-1/). Usar lugar y descripción del suceso en el diálogo. En el prototipo toda llamada es simulada.
- [US Fire Administration · Choosing and Using Fire Extinguishers](https://www.usfa.fema.gov/prevention/home-fires/prepare-for-fire/fire-extinguishers/). Referencia técnica sobre equipos energizados y criterios para retirarse. La etiqueta del extintor real debe ser revisada.
- [OSHA · Fire Extinguisher Use](https://www.osha.gov/etools/evacuation-plans-procedures/emergency-standards/portable-extinguishers/use). Referencia técnica para la variante supervisada. El nivel de formación, la salida disponible y la evolución del fuego condicionan la práctica.
- [Hampshire & Isle of Wight Fire and Rescue Service · Supporting people with disabilities](https://www.hantsfire.gov.uk/safety/the-workplace/supporting-people-with-disabilities/). Referencia de diseño para acordar apoyos individualizados y responsables. El procedimiento real lo define la institución.
- [Ministerio de Transporte y Obras Públicas de Ecuador · Plan de emergencias de planta central, 2024](https://www.mit.gob.ec/wp-content/uploads/downloads/2025/01/Plan-de-emergencia-y-contingencia-MTOP-Planta-Central-2024.pdf#page=30). Ejemplo ecuatoriano de conteo, permanencia y autorización de reingreso. La ubicación del punto del campus requiere su propio plan.

Antecedentes del equipo: [guion v0.1](Guion_URBIS_VR_v0.1.md), [documentación del modelo](../04_Blender/README.md), [nodos de navegación](../05_Unity/URBIS_UNITY/Assets/URBIS/Modelos/Edificio/navegacion_npc.json) y [contrato del menú](../05_Unity/URBIS_UNITY/Assets/URBIS/Menus/Integracion.md).
