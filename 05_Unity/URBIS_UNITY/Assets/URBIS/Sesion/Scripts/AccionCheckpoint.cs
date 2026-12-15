using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.XR.Interaction.Toolkit;
using UnityEngine.XR.Interaction.Toolkit.Interactables;

namespace URBIS.Sesion
{
    /// <summary>
    /// Acción concreta en el mundo que elige una opción del guion. Ejemplos:
    ///   · Puerta de G402 (C00 · ubicar): Seleccionar. En VR con el rayo, en PC con clic o E.
    ///   · Umbral de la puerta (C06 · dejar): EntrarEnVolumen. Se cumple cuando la cabeza entra en el collider.
    ///   · Pulsador de alarma (C01 · avisar): Seleccionar.
    /// Todas las vías emiten el mismo id de opción (contrato: controles_equivalentes).
    /// Solo funciona cuando el checkpoint actual coincide; si no, se ignora.
    /// </summary>
    public class AccionCheckpoint : MonoBehaviour
    {
        public enum Activacion { Seleccionar, EntrarEnVolumen, SoloDesdeCodigo }

        public GestorSesion gestor;
        [Tooltip("Checkpoint en el que esta acción es válida (C00–C10).")]
        public string estado = "C00";
        [Tooltip("Id de la opción del JSON que se elige (ej. ubicar, avisar, dejar). \"evacuar_ya\" = retirada anticipada desde C02–C05.")]
        public string opcion = "ubicar";
        public Activacion activacion = Activacion.Seleccionar;

        [Header("Volumen")]
        [Tooltip("Collider que delimita el volumen (si se deja vacío, el de este objeto). No necesita ser trigger.")]
        public Collider volumen;
        [Tooltip("Segundos que la acción debe estar disponible antes de que el volumen cuente. Evita que dos volúmenes " +
                 "seguidos encadenen checkpoints sin que el estudiante vea la decisión (ej. salir del aula y cruzar el umbral de C06).")]
        public float esperaMinima;

        [Header("Señalización")]
        [Tooltip("Contorno, brillo o icono que se muestra cuando la acción está disponible.")]
        public GameObject resaltado;
        [Tooltip("En Evaluación no se resalta (sin pistas pedagógicas).")]
        public bool resaltarSoloEnAprendizaje = true;
        [Tooltip("Texto corto que el HUD puede mostrar al apuntar (ej. \"Señalar la puerta\"). Vacío = texto de la opción.")]
        public string etiqueta;

        public UnityEvent alDisparar;

        public static readonly List<AccionCheckpoint> Activas = new List<AccionCheckpoint>();

        XRBaseInteractable _interactable;
        Transform _cabeza;
        float _disponibleDesde = -1f;

        /// <summary>Id especial: retirada anticipada (evacuar_ya) desde C02–C05, sin importar el checkpoint.</summary>
        public const string EvacuarYa = "evacuar_ya";

        [Tooltip("No elige nada del guion: mientras esté activa solo dispara alDisparar (ej. el objetivo del tutorial de orientación).")]
        public bool sinGuion;

        public bool Disponible => sinGuion ? isActiveAndEnabled : gestor != null && (opcion == EvacuarYa
            ? gestor.Motor != null && gestor.Motor.PuedeEvacuarYa
            : gestor.PuedeElegir(estado, opcion));

        public string Etiqueta
        {
            get
            {
                if (!string.IsNullOrEmpty(etiqueta)) return etiqueta;
                var o = gestor?.Motor?.Flujo.Estado(estado)?.Buscar(opcion);
                return o != null ? o.Texto : opcion;
            }
        }

        void Awake()
        {
            if (gestor == null) gestor = FindAnyObjectByType<GestorSesion>();
            if (volumen == null) volumen = GetComponent<Collider>();
            _interactable = GetComponent<XRBaseInteractable>();

            // Las acciones se señalan o se atraviesan: sus colliders nunca deben frenar ni empujar al jugador
            // (el XR Origin puede estar en cualquier capa, así que no basta con la matriz de capas).
            var propios = GetComponentsInChildren<Collider>(true);
            foreach (var cc in FindObjectsByType<CharacterController>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                foreach (var c in propios)
                    Physics.IgnoreCollision(c, cc, true);
        }

        void OnEnable()
        {
            Activas.Add(this);
            if (_interactable != null && activacion == Activacion.Seleccionar)
            {
                _interactable.selectEntered.AddListener(AlSeleccionar);
                _interactable.activated.AddListener(AlActivar);
            }
            if (gestor != null) gestor.EstadoCambiado += AlCambiarEstado;
            ActualizarResaltado();
        }

        void OnDisable()
        {
            Activas.Remove(this);
            if (_interactable != null)
            {
                _interactable.selectEntered.RemoveListener(AlSeleccionar);
                _interactable.activated.RemoveListener(AlActivar);
            }
            if (gestor != null) gestor.EstadoCambiado -= AlCambiarEstado;
        }

        void AlSeleccionar(SelectEnterEventArgs _) => Disparar();
        void AlActivar(ActivateEventArgs _) => Disparar();
        void AlCambiarEstado(EstadoFlujo e, IReadOnlyList<Opcion> o) => ActualizarResaltado();

        void Update()
        {
            if (activacion != Activacion.EntrarEnVolumen || volumen == null) return;
            // En pausa no se puede elegir, así que la espera también vuelve a empezar al reanudar.
            if (!Disponible) { _disponibleDesde = -1f; return; }
            if (_disponibleDesde < 0f) _disponibleDesde = Time.time;
            if (Time.time - _disponibleDesde < esperaMinima) return;
            // Se usa la posición de la cabeza en lugar de OnTriggerEnter: funciona igual con teletransporte,
            // movimiento continuo, modo sentado y PC, sin exigir Rigidbody en el rig.
            if (_cabeza == null && Camera.main != null) _cabeza = Camera.main.transform;
            if (_cabeza == null) return;
            Vector3 p = _cabeza.position;
            if ((volumen.ClosestPoint(p) - p).sqrMagnitude < 1e-6f) Disparar();
        }

        /// <summary>Elige la opción si el checkpoint actual lo permite. Úsalo también desde otros scripts o eventos.</summary>
        public void Disparar()
        {
            if (sinGuion) { alDisparar?.Invoke(); return; }
            if (gestor == null) return;
            bool hecho = opcion == EvacuarYa ? gestor.Motor.PuedeEvacuarYa && gestor.EvacuarYa() : gestor.Elegir(estado, opcion);
            if (hecho) alDisparar?.Invoke();
        }

        void ActualizarResaltado()
        {
            if (resaltado == null) return;
            if (sinGuion) { resaltado.SetActive(true); return; }
            if (gestor == null) return;
            resaltado.SetActive(Disponible && (!resaltarSoloEnAprendizaje || gestor.MuestraPistas));
        }
    }
}
