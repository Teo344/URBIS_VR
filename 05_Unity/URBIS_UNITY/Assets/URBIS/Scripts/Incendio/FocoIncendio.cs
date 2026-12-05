using UnityEngine;
using UnityEngine.Events;

namespace URBIS.Incendio
{
    /// <summary>Etapas del incendio según el guion (F2 Evento → D1…D5).</summary>
    public enum EtapaFuego { Apagado, Humo, LlamaPequena, Conato, FuegoGrande, Extinguido }

    /// <summary>
    /// Foco de un incendio eléctrico (regleta). Una sola "intensidad" de 0 a 1 controla todo el efecto:
    ///   0.00–0.15 humo de la regleta (D1) · 0.15–0.40 llama pequeña · 0.40–0.75 conato (D3/D4) · 0.75–1 fuego grande (D5).
    /// La intensidad sube sola con el tiempo y baja con <see cref="AplicarAgente"/> (lo llamará el extintor).
    /// Los efectos de partículas se reparten en capas que se encienden por umbral y escalan su emisión con la intensidad.
    /// </summary>
    public class FocoIncendio : MonoBehaviour
    {
        [System.Serializable]
        public class Capa
        {
            public ParticleSystem sistema;
            [Tooltip("Intensidad a la que esta capa empieza a verse.")] public float desde;
            [Tooltip("Intensidad a la que esta capa llega a su emisión máxima.")] public float hasta = 1f;
            [Tooltip("Escala de tamaño al empezar / al máximo.")] public Vector2 escala = new Vector2(0.4f, 1f);
            [Tooltip("Multiplica la emisión original del efecto (algunos del Particle Pack emiten muy poco).")] public float multiplicadorEmision = 1f;
            [HideInInspector] public float emisionBase;
            [HideInInspector] public Vector3 escalaBase;
        }

        [Header("Capas de efecto")]
        public Capa[] capas;
        [Tooltip("Luz que parpadea con el fuego (opcional). Sin sombras para que sea barata en Quest.")]
        public Light luz;
        public float luzMaxima = 2.5f;

        [Header("Sonido (3D, sale del foco)")]
        [Tooltip("Crepitar del fuego en bucle. Sube con la intensidad desde la llama pequeña.")]
        public AudioSource sonidoFuego;
        [Tooltip("Chisporroteo eléctrico de la regleta en bucle. Fuerte al inicio (D1) y se apaga cuando el fuego ya es grande.")]
        public AudioSource sonidoChispas;
        [Range(0, 1)] public float volumenFuegoMax = 1f;
        [Range(0, 1)] public float volumenChispasMax = 0.8f;

        [Header("Comportamiento")]
        [Range(0, 1)] public float intensidad;
        [Tooltip("Cuánto sube la intensidad por segundo cuando nadie lo combate (0.02 ≈ 50 s de humo a fuego grande).")]
        public float velocidadCrecimiento = 0.02f;
        [Tooltip("Si el fuego crece solo. Lo apaga el gestor del escenario en el modo aprendizaje o durante una pausa.")]
        public bool creceSolo = true;
        [Tooltip("Por encima de esta intensidad el extintor ya no alcanza (debe evacuar, D5).")]
        public float limiteControlable = 0.75f;

        [Header("Eventos")]
        public UnityEvent<EtapaFuego> alCambiarEtapa;

        public EtapaFuego Etapa { get; private set; } = EtapaFuego.Apagado;
        public bool Encendido => Etapa != EtapaFuego.Apagado && Etapa != EtapaFuego.Extinguido;
        public bool EsControlable => intensidad < limiteControlable;

        float _semilla;

        void Awake()
        {
            _semilla = Random.value * 100f;
            foreach (var c in capas)
            {
                if (c.sistema == null) continue;
                c.emisionBase = c.sistema.emission.rateOverTimeMultiplier;
                c.escalaBase = c.sistema.transform.localScale;
            }
            Aplicar();
        }

        /// <summary>Inicia el evento: aparece el humo en la regleta.</summary>
        [ContextMenu("Iniciar (humo)")]
        public void Iniciar()
        {
            if (Encendido) return;
            intensidad = Mathf.Max(intensidad, 0.02f);
            Etapa = EtapaFuego.Humo;
            alCambiarEtapa?.Invoke(Etapa);
        }

        /// <summary>
        /// Aplica agente extintor durante <paramref name="segundos"/>. <paramref name="eficacia"/> = 1 si la técnica es correcta
        /// (apuntar a la base, distancia adecuada); menor si no. Si el fuego ya no es controlable, no tiene efecto.
        /// </summary>
        public void AplicarAgente(float eficacia, float segundos)
        {
            if (!Encendido || !EsControlable) return;
            intensidad = Mathf.Max(0f, intensidad - eficacia * 0.12f * segundos);
        }

        /// <summary>Para pruebas en el editor.</summary>
        [ContextMenu("Saltar a conato")] void DebugConato() { Iniciar(); intensidad = 0.5f; }
        [ContextMenu("Saltar a fuego grande")] void DebugGrande() { Iniciar(); intensidad = 0.9f; }
        [ContextMenu("Reiniciar")] public void Reiniciar() { intensidad = 0f; Etapa = EtapaFuego.Apagado; Aplicar(); }

        void Update()
        {
            if (Encendido && creceSolo) intensidad = Mathf.Min(1f, intensidad + velocidadCrecimiento * Time.deltaTime);
            ActualizarEtapa();
            Aplicar();
        }

        void ActualizarEtapa()
        {
            if (Etapa == EtapaFuego.Apagado || Etapa == EtapaFuego.Extinguido) return;
            EtapaFuego nueva;
            if (intensidad <= 0f) nueva = EtapaFuego.Extinguido;
            else if (intensidad < 0.15f) nueva = EtapaFuego.Humo;
            else if (intensidad < 0.40f) nueva = EtapaFuego.LlamaPequena;
            else if (intensidad < limiteControlable) nueva = EtapaFuego.Conato;
            else nueva = EtapaFuego.FuegoGrande;
            if (nueva == Etapa) return;
            Etapa = nueva;
            alCambiarEtapa?.Invoke(Etapa);
        }

        void Aplicar()
        {
            bool activo = Encendido;
            foreach (var c in capas)
            {
                if (c.sistema == null) continue;
                float t = activo ? Mathf.InverseLerp(c.desde, c.hasta, intensidad) : 0f;
                bool visible = activo && intensidad > c.desde;
                var em = c.sistema.emission;
                // desde que la capa aparece emite al menos un 35 % para que se vea; luego crece hasta el 100 %
                em.rateOverTimeMultiplier = visible ? c.emisionBase * c.multiplicadorEmision * Mathf.Lerp(0.35f, 1f, t) : 0f;
                c.sistema.transform.localScale = c.escalaBase * Mathf.Lerp(c.escala.x, c.escala.y, t);
                if (visible && !c.sistema.isPlaying) c.sistema.Play(true);
                else if (!visible && c.sistema.isPlaying) c.sistema.Stop(true, ParticleSystemStopBehavior.StopEmitting);
            }

            // Chispas: aparecen con el humo, máximas en la llama pequeña y se pierden bajo el ruido del fuego grande.
            float chispas = activo ? Mathf.InverseLerp(0f, 0.1f, intensidad) * (1f - Mathf.InverseLerp(0.45f, 0.8f, intensidad)) : 0f;
            AjustarSonido(sonidoChispas, chispas * volumenChispasMax, 1f);
            // Fuego: desde la llama pequeña hasta el máximo; un poco más grave cuando es grande (suena más "pesado").
            float fuego = activo ? Mathf.InverseLerp(0.12f, 1f, intensidad) : 0f;
            AjustarSonido(sonidoFuego, Mathf.Lerp(0.15f, 1f, fuego) * volumenFuegoMax * (fuego > 0 ? 1 : 0), Mathf.Lerp(1.05f, 0.9f, fuego));

            if (luz != null)
            {
                float llama = activo ? Mathf.InverseLerp(0.15f, 1f, intensidad) : 0f;
                float parpadeo = 0.75f + 0.25f * Mathf.PerlinNoise(_semilla, Time.time * 8f);
                luz.intensity = luzMaxima * llama * parpadeo;
                luz.enabled = luz.intensity > 0.01f;
            }
        }

        static void AjustarSonido(AudioSource fuente, float volumen, float tono)
        {
            if (fuente == null) return;
            // transición suave para que no haya saltos de volumen al cambiar de etapa
            fuente.volume = Mathf.MoveTowards(fuente.volume, volumen, Time.deltaTime * 0.8f);
            fuente.pitch = tono;
            if (fuente.volume > 0.001f && !fuente.isPlaying) fuente.Play();
            else if (fuente.volume <= 0.001f && volumen <= 0f && fuente.isPlaying) fuente.Stop();
        }
    }
}
