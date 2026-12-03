using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit;
using UnityEngine.XR.Interaction.Toolkit.Interactables;

namespace URBIS.Interaccion
{
    /// <summary>
    /// Objeto que empieza fijo en su soporte (extintor colgado en la pared) y se puede agarrar.
    /// Mientras está en el soporte no le afecta la gravedad; al soltarlo por primera vez pasa a tener física normal.
    /// Sin esto, XR Interaction Toolkit lo dejaría flotando donde se suelta (restaura el estado "kinematic" original).
    /// </summary>
    [RequireComponent(typeof(XRGrabInteractable), typeof(Rigidbody))]
    public class ObjetoEnSoporte : MonoBehaviour
    {
        [Tooltip("Se invoca la primera vez que el usuario toma el objeto del soporte (útil para registrar la decisión D3).")]
        public UnityEngine.Events.UnityEvent alRetirarDelSoporte;

        public bool EnSoporte { get; private set; } = true;
        public bool Agarrado => _grab != null && _grab.isSelected;

        XRGrabInteractable _grab;
        Rigidbody _rb;

        void Awake()
        {
            _grab = GetComponent<XRGrabInteractable>();
            _rb = GetComponent<Rigidbody>();
            _rb.isKinematic = true;
            _rb.useGravity = true;
        }

        void OnEnable()
        {
            _grab.selectEntered.AddListener(AlAgarrar);
            _grab.selectExited.AddListener(AlSoltar);
        }

        void OnDisable()
        {
            _grab.selectEntered.RemoveListener(AlAgarrar);
            _grab.selectExited.RemoveListener(AlSoltar);
        }

        void AlAgarrar(SelectEnterEventArgs args)
        {
            if (!EnSoporte) return;
            EnSoporte = false;
            alRetirarDelSoporte?.Invoke();
        }

        void AlSoltar(SelectExitEventArgs args) => _soltado = true;

        bool _soltado;

        void FixedUpdate()
        {
            // XRI restaura isKinematic al soltar en un momento interno variable; por eso se corrige aquí,
            // una vez que el objeto ya salió del soporte y no está en ninguna mano.
            if (!_soltado || _grab.isSelected || !_rb.isKinematic) return;
            _rb.isKinematic = false;
            _rb.useGravity = true;
            _soltado = false;
        }
    }
}
