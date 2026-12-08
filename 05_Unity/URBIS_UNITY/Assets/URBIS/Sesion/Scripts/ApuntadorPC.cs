using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;

namespace URBIS.Sesion
{
    /// <summary>
    /// PC sin visor: clic izquierdo o E sobre un objeto con AccionCheckpoint (modo Seleccionar).
    /// Con el cursor bloqueado (vista en primera persona) apunta al centro de la pantalla; si no, al ratón.
    /// Con un visor activo no hace nada (allí actúan los interactores de XRI).
    /// </summary>
    public class ApuntadorPC : MonoBehaviour
    {
        public Camera camara;
        public float distanciaMaxima = 8f;
        public LayerMask capas = ~0;

        /// <summary>Acción bajo el puntero (para que el HUD muestre su etiqueta). Null si no hay.</summary>
        public AccionCheckpoint Apuntada { get; private set; }

        void Update()
        {
            Apuntada = null;
            if (GestorSesion.ModoVR) return;
            if (camara == null) camara = Camera.main;
            if (camara == null) return;

            var raton = Mouse.current;
            bool bloqueado = Cursor.lockState == CursorLockMode.Locked;
            if (!bloqueado && raton == null) return;
            Vector2 punto = bloqueado || raton == null
                ? new Vector2(Screen.width * 0.5f, Screen.height * 0.5f)
                : raton.position.ReadValue();

            if (!bloqueado && EventSystem.current != null && EventSystem.current.IsPointerOverGameObject()) return;

            Ray rayo = camara.ScreenPointToRay(punto);
            if (Physics.Raycast(rayo, out RaycastHit hit, distanciaMaxima, capas, QueryTriggerInteraction.Ignore))
            {
                var accion = hit.collider.GetComponentInParent<AccionCheckpoint>();
                if (accion != null && accion.activacion == AccionCheckpoint.Activacion.Seleccionar && accion.Disponible)
                    Apuntada = accion;
            }

            bool pulsar = (raton != null && raton.leftButton.wasPressedThisFrame)
                          || (Keyboard.current != null && Keyboard.current.eKey.wasPressedThisFrame);
            if (pulsar && Apuntada != null) Apuntada.Disparar();
        }
    }
}
