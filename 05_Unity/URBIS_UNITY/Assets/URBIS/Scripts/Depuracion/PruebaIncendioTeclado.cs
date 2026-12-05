using UnityEngine;
using UnityEngine.InputSystem;
using URBIS.Incendio;

namespace URBIS.Depuracion
{
    /// <summary>
    /// SOLO PARA PRUEBAS en el editor: controla el foco de incendio con el teclado y muestra la etapa en pantalla.
    ///   F5 = iniciar (humo) · F6 = conato · F7 = fuego grande · F8 = reiniciar (apagar) · F9 = crecimiento automático sí/no
    ///   F10 = alarma sí/no
    /// Se usan teclas de función porque el XR Interaction Simulator ya ocupa letras y números.
    /// No se incluye en las compilaciones finales (solo en el editor y en "Development Build").
    /// </summary>
    public class PruebaIncendioTeclado : MonoBehaviour
    {
        public FocoIncendio foco;
        public AlarmaIncendio alarma;
        public bool mostrarAyuda = true;

#if UNITY_EDITOR || DEVELOPMENT_BUILD
        GUIStyle _estilo;

        void Update()
        {
            var kb = Keyboard.current;
            if (kb == null || foco == null) return;
            if (kb.f5Key.wasPressedThisFrame) foco.Iniciar();
            if (kb.f6Key.wasPressedThisFrame) { foco.Iniciar(); foco.intensidad = 0.55f; }
            if (kb.f7Key.wasPressedThisFrame) { foco.Iniciar(); foco.intensidad = 0.90f; }
            if (kb.f8Key.wasPressedThisFrame) foco.Reiniciar();
            if (kb.f9Key.wasPressedThisFrame) foco.creceSolo = !foco.creceSolo;
            if (kb.f10Key.wasPressedThisFrame && alarma != null) { if (alarma.Activa) alarma.Desactivar(); else alarma.Activar(); }
        }

        void OnGUI()
        {
            if (!mostrarAyuda || foco == null) return;
            _estilo ??= new GUIStyle(GUI.skin.box) { fontSize = 16, alignment = TextAnchor.UpperLeft, wordWrap = true };
            string texto =
                "PRUEBA DEL INCENDIO\n" +
                "F5  Iniciar (humo)\nF6  Conato\nF7  Fuego grande\nF8  Apagar / reiniciar\n" +
                $"F9  Crece solo: {(foco.creceSolo ? "SÍ" : "NO")}\n" +
                $"F10 Alarma: {(alarma != null && alarma.Activa ? "SONANDO" : "apagada")}\n\n" +
                $"Etapa: {foco.Etapa}\nIntensidad: {foco.intensidad:0.00}";
            GUI.Box(new Rect(Screen.width - 250, 10, 240, 235), texto, _estilo);
        }
#endif
    }
}
