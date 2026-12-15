using UnityEngine;
using UnityEngine.Events;

namespace URBIS.Incendio
{
    /// <summary>
    /// Alarma de incendio del edificio (D1: el estudiante activa el pulsador).
    /// Sonido en bucle con el patrón de evacuación de tres pitidos ("temporal-3") y, opcionalmente, luces estroboscópicas.
    /// Accesibilidad: las luces destellan como máximo 2 veces por segundo (WCAG 2.3.1 exige menos de 3 por segundo).
    /// </summary>
    public class AlarmaIncendio : MonoBehaviour
    {
        [Tooltip("Sonido de la alarma en bucle. 2D: se oye igual en todo el edificio.")]
        public AudioSource sonido;
        [Tooltip("Luces estroboscópicas (opcional). Se encienden y apagan con la alarma.")]
        public Light[] estroboscopicas;
        [Range(0.5f, 2f), Tooltip("Destellos por segundo. No subir de 2 (riesgo de convulsiones con más de 3).")]
        public float destellosPorSegundo = 1.5f;
        public float intensidadDestello = 3f;

        [Tooltip("Texto para los subtítulos (se mostrará cuando exista el sistema de subtítulos).")]
        public string subtitulo = "[alarma de incendio]";

        public UnityEvent alActivar;
        public UnityEvent alDesactivar;

        public bool Activa { get; private set; }

        [ContextMenu("Activar")]
        public void Activar()
        {
            if (Activa) return;
            Activa = true;
            if (sonido != null) { sonido.loop = true; sonido.Play(); }
            alActivar?.Invoke();
        }

        [ContextMenu("Desactivar")]
        public void Desactivar()
        {
            if (!Activa) return;
            Activa = false;
            if (sonido != null) sonido.Stop();
            foreach (var l in estroboscopicas) if (l != null) l.gameObject.SetActive(false);
            alDesactivar?.Invoke();
        }

        void Update()
        {
            if (!Activa || estroboscopicas == null || estroboscopicas.Length == 0) return;
            float f = Mathf.Min(destellosPorSegundo, 2f);
            bool encendida = Mathf.Repeat(Time.time * f, 1f) < 0.2f;   // destello corto (20 % del ciclo)
            foreach (var l in estroboscopicas)
            {
                if (l == null) continue;
                // Se activa el objeto, no solo la luz: así destella también la lente visible que cuelga de él.
                l.gameObject.SetActive(encendida);
                l.intensity = intensidadDestello;
            }
        }
    }
}
