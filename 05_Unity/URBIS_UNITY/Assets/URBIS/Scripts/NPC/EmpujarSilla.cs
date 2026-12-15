using UnityEngine;
using URBIS.Sesion;

namespace URBIS.NPC
{
    /// <summary>
    /// Persona que empuja la silla de ruedas: se mantiene detrás de las asas, camina al ritmo de la silla
    /// (parámetro "Velocidad" del Animator) y sujeta las asas con IK de manos.
    /// Requiere un Animator humanoide con "IK Pass" activo en su capa.
    /// </summary>
    [DefaultExecutionOrder(100)] // después de que la silla (NpcUrbis) se mueva en su Update
    [RequireComponent(typeof(Animator))]
    public class EmpujarSilla : MonoBehaviour
    {
        public NpcUrbis silla;
        public Transform asaIzq, asaDer;
        [Tooltip("Distancia de la raíz de esta persona detrás de las asas.")]
        public float separacion = 0.42f;
        [Tooltip("Grados para que el modelo mire hacia delante (180 si su FBX viene de espaldas).")]
        public float giroModelo;
        public GestorSesion gestor;

        Animator _anim;
        Vector3 _anterior;
        float _velocidad;

        void Awake()
        {
            _anim = GetComponent<Animator>();
            if (gestor == null) gestor = FindAnyObjectByType<GestorSesion>();
        }

        void OnEnable() => _anterior = transform.position;

        void Update()
        {
            if (silla == null || asaIzq == null || asaDer == null) return;
            bool pausa = gestor != null && gestor.Pausada;
            _anim.speed = pausa ? 0f : 1f;
            if (pausa) return;

            Transform s = silla.transform;
            Vector3 asas = (asaIzq.position + asaDer.position) * 0.5f;
            Vector3 pos = new Vector3(asas.x, s.position.y, asas.z) - s.forward * separacion;
            transform.SetPositionAndRotation(pos, s.rotation * Quaternion.Euler(0f, giroModelo, 0f));

            float dt = Mathf.Max(Time.deltaTime, 1e-4f);
            Vector3 d = pos - _anterior; d.y = 0f;
            _anterior = pos;
            // Suavizado: al teletransportar la silla no debe dar un salto de velocidad.
            _velocidad = Mathf.Lerp(_velocidad, Mathf.Min(d.magnitude / dt, 2f), 10f * dt);
            if (_anim.runtimeAnimatorController != null) _anim.SetFloat(NpcUrbis.ParamVelocidad, _velocidad);
        }

        void OnAnimatorIK(int capa)
        {
            if (asaIzq == null || asaDer == null) return;
            Mano(AvatarIKGoal.LeftHand, asaIzq);
            Mano(AvatarIKGoal.RightHand, asaDer);
        }

        void Mano(AvatarIKGoal mano, Transform asa)
        {
            _anim.SetIKPositionWeight(mano, 1f);
            _anim.SetIKRotationWeight(mano, 0.6f); // el resto de la muñeca lo deja la animación
            _anim.SetIKPosition(mano, asa.position);
            _anim.SetIKRotation(mano, asa.rotation);
        }
    }
}
