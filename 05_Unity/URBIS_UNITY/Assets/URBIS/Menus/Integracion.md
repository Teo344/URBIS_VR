# Menús de URBIS VR

Abre `Demo/GaleriaMenus.unity` y pulsa Play. La barra inferior permite volver a Inicio y abrir Pausa o Resultados en cualquier momento. Al iniciar, practicar o reanudar, la galería muestra la solicitud recibida. Los datos de resultados comienzan vacíos.

## Colocar en el entorno

1. Arrastra `MenuUrbis.prefab` a un Canvas. Su rectángulo de diseño mide 1100 × 680 unidades y está centrado. Durante la ejecución, el componente instancia los cinco prefabs de `Paneles/`. Para editar su aspecto antes de ejecutar, abre cada prefab en Prefab Mode. Los nombres de los botones y los textos de estado sirven al controlador para identificar acciones.
2. Para PC usa un Canvas de pantalla con Canvas Scaler, Graphic Raycaster y el EventSystem de la escena. La galería utiliza una resolución de referencia de 1200 × 830 con el ajuste Expand.
3. Para Quest usa un Canvas en World Space con Tracked Device Graphic Raycaster y la cámara del rig como Event Camera. Ajusta el tamaño físico y la distancia al estudiante. Usa el EventSystem XR de la escena y activa la interacción con UI en el rayo del mando. La galería está preparada para escritorio.
4. En el Inspector del componente MenuUrbis conecta los eventos al gestor del juego. El menú se oculta al iniciar, practicar o reanudar. Al salir al inicio vuelve a mostrar la pantalla inicial.

| Evento o método | Lo que conecta el juego |
| --- | --- |
| alIniciar(Modo) | Iniciar o repetir con el modo Aprendizaje o Evaluacion. |
| alPracticar | Abrir el tutorial de controles. |
| MostrarPausa() / alReanudar | El juego pausa o reanuda sus sistemas y muestra u oculta el menú. |
| alSalirAlInicio | Cerrar la sesión y devolver el control al menú principal. |
| alCambiarPreferencias(Preferencias) | Aplicar al juego y al rig los subtítulos, vibración, viñeta, altura, modo sentado, uso con una mano y demás preferencias. Los paneles ya aplican el contraste de texto y el tamaño de letra. |
| FijarDecision(numero, balance, explicacion) | Entregar cada decisión del 1 al 8. El balance admite SinRegistro, Acierto, PorRevisar y NoAplicaba. Usar una explicación breve de hasta dos líneas del guion validado. |
| FijarDuracion(TimeSpan) / MostrarResultados() | Entregar el tiempo real y abrir el cierre. Al seleccionar una decisión aparece su explicación. |
| MostrarInicio() / Ocultar() | Controlar la visibilidad desde el flujo anfitrión. |

Las preferencias viven en la instancia durante la sesión. El gestor del juego conserva la responsabilidad sobre los registros CSV, el cronómetro, la simulación y los controles efectivos. Las asignaciones mostradas en Controles siguen el boceto del proyecto y deben coincidir con las que se integren.

La imagen del laboratorio procede de la figura 5 del primer avance del equipo. La lámina de las cinco pantallas está en `URBIS_VR/03_Diseno_UX/Vista_previa_menus.png`.
