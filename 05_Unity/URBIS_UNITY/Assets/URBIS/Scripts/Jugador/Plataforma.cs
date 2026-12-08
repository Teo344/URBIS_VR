using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit.Inputs.Simulation;

namespace URBIS
{
    /// <summary>
    /// ¿Se juega con visor o en computadora? Visor real o simulador XR del editor cuentan como VR.
    /// El resultado se fija la primera vez que se consulta a partir del segundo frame
    /// (antes de eso el simulador puede no existir todavía).
    /// </summary>
    public static class Plataforma
    {
        static bool? _esVR;

        public static bool EsVR
        {
            get
            {
                if (UnityEngine.XR.XRSettings.isDeviceActive) return true;
                if (_esVR.HasValue) return _esVR.Value;
                var pc = Object.FindAnyObjectByType<Jugador.ModoPC>();
                if (pc != null && pc.SeActivara) return (_esVR = false).Value;
                var sim = Object.FindAnyObjectByType<XRInteractionSimulator>();
                bool vr = sim != null && sim.isActiveAndEnabled;
                if (Time.frameCount > 1) _esVR = vr;
                return vr;
            }
        }

        /// <summary>Texto corto del botón de interactuar según la plataforma.</summary>
        public static string BotonInteractuar => EsVR ? "Gatillo" : "Clic o E";
        public static string BotonPausa => EsVR ? "botón Menú" : "Esc";

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Reiniciar() => _esVR = null;
    }
}
