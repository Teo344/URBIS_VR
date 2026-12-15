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
        [Tooltip("Sonido de la alarma en bucle. 2D: se oye igual en todo el edificio y se atenúa al salir (ver zonaEdificio).")]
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

        [Tooltip("Planta del edificio (x, z del mundo). Dentro se oye a volumen completo; fuera se atenúa con la distancia.")]
        public Rect zonaEdificio = Rect.MinMaxRect(-53f, -67f, 15.2f, 7.4f);
        [Tooltip("Metros fuera del edificio a los que el volumen baja a la mitad.")]
        public float mitadVolumenA = 6f;

        public bool Activa { get; private set; }

        float _volumenBase = 1f;
        AudioListener _oyente;

        void Awake()
        {
            if (sonido != null) _volumenBase = sonido.volume;
        }

        /// <summary>Factor de volumen (0–1) para un oyente en esa posición.</summary>
        public float Atenuacion(Vector3 oyente)
        {
            var p = new Vector2(oyente.x, oyente.z);
            var dentro = new Vector2(Mathf.Clamp(p.x, zonaEdificio.xMin, zonaEdificio.xMax), Mathf.Clamp(p.y, zonaEdificio.yMin, zonaEdificio.yMax));
            return 1f / (1f + Vector2.Distance(p, dentro) / Mathf.Max(0.1f, mitadVolumenA));
        }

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
            if (!Activa) return;
            if (sonido != null)
            {
                if (_oyente == null) _oyente = FindAnyObjectByType<AudioListener>();
                if (_oyente != null) sonido.volume = _volumenBase * Atenuacion(_oyente.transform.position);
            }
            if (estroboscopicas == null || estroboscopicas.Length == 0) return;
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
