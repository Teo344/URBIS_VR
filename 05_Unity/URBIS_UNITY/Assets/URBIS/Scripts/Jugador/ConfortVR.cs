using URBIS.Incendio;
using URBIS.Menus;
using URBIS.Sesion;
using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit.Feedback;
using UnityEngine.XR.Interaction.Toolkit.Inputs.Haptics;
using UnityEngine.XR.Interaction.Toolkit.Locomotion.Comfort;

namespace URBIS.Jugador
{
    /// <summary>
    /// Aplica las preferencias de confort del menú: viñeta al desplazarse y vibración de los mandos
    /// (pulso largo al sonar la alarma, pulso corto al confirmar una decisión).
    /// </summary>
    public class ConfortVR : MonoBehaviour
    {
        public GestorSesion gestor;
        public AlarmaIncendio alarma;
        public TunnelingVignetteController vineta;

        HapticImpulsePlayer[] _mandos;
        SimpleHapticFeedback[] _hapticosXri;
        bool _vibrar = true;

        void Awake()
        {
            if (gestor == null) gestor = FindAnyObjectByType<GestorSesion>();
            if (alarma == null && gestor != null) alarma = gestor.alarma;
            if (vineta == null) vineta = GetComponentInChildren<TunnelingVignetteController>(true);
            _mandos = GetComponentsInChildren<HapticImpulsePlayer>(true);
            _hapticosXri = GetComponentsInChildren<SimpleHapticFeedback>(true);
        }

        void OnEnable()
        {
            if (gestor != null)
            {
                gestor.PreferenciasCambiadas += Aplicar;
                gestor.OpcionElegida += AlElegir;
                Aplicar(gestor.Preferencias);
            }
            if (alarma != null) alarma.alActivar.AddListener(AlActivarAlarma);
        }

        void OnDisable()
        {
            if (gestor != null)
            {
                gestor.PreferenciasCambiadas -= Aplicar;
                gestor.OpcionElegida -= AlElegir;
            }
            if (alarma != null) alarma.alActivar.RemoveListener(AlActivarAlarma);
        }

        void Aplicar(Preferencias p)
        {
            if (p == null) return;
            if (vineta != null) vineta.gameObject.SetActive(p.vineta);
            _vibrar = p.vibracion;
            // También los pulsos de XRI al apuntar o seleccionar.
            foreach (var h in _hapticosXri) if (h != null) h.enabled = p.vibracion;
        }

        void AlActivarAlarma() => Vibrar(0.7f, 1.2f);
        void AlElegir(ResultadoEleccion _) => Vibrar(0.35f, 0.12f);

        public void Vibrar(float amplitud, float duracion)
        {
            if (!_vibrar) return;
            foreach (var m in _mandos) if (m != null) m.SendHapticImpulse(amplitud, duracion);
        }
    }
}
