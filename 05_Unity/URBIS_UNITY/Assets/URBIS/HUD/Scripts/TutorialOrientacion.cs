using System;
using UnityEngine;
using URBIS.Sesion;

namespace URBIS.HUD
{
    /// <summary>
    /// Orientación (fase 1 del flujo del 1P): practica los controles en el aula, sin incendio y sin registro.
    /// Pasos: mirar alrededor · caminar al círculo · señalar el panel · abrir y cerrar el mapa · elegir en el panel.
    /// Se abre con «Practicar controles» del menú y, si se quiere, antes de la primera sesión.
    /// Cada paso se puede saltar (tecla 1 o el botón del panel).
    /// </summary>
    public class TutorialOrientacion : MonoBehaviour
    {
        public GestorSesion gestor;
        public HudUrbis hud;
        public Minimapa minimapa;
        [Tooltip("Círculo en el suelo hasta el que hay que caminar.")]
        public GameObject marcador;
        [Tooltip("Panel con AccionCheckpoint (sinGuion) que hay que señalar.")]
        public AccionCheckpoint objetivo;
        public float radioLlegada = 0.8f;
        [Tooltip("Grados que hay que girar la cabeza en el primer paso.")]
        public float giroNecesario = 120f;
        [Tooltip("La primera vez que se inicia una sesión, pasa antes por la orientación.")]
        public bool antesDeLaPrimeraSesion = true;

        public bool Completado { get; private set; }
        public bool Activo => _paso >= 0;

        const int Pasos = 5;
        int _paso = -1;
        Action _alTerminar;
        string _textoFinal;
        float _giro, _yawPrevio;
        bool _senalado, _mapaAbierto;
        Transform _cabeza;

        void Awake()
        {
            if (gestor == null) gestor = FindAnyObjectByType<GestorSesion>();
            if (hud == null) hud = FindAnyObjectByType<HudUrbis>();
            if (minimapa == null) minimapa = FindAnyObjectByType<Minimapa>();
            Mostrar(false);
        }

        void OnEnable()
        {
            if (objetivo != null) objetivo.alDisparar.AddListener(AlSenalar);
            if (gestor != null && gestor.menu != null) gestor.menu.alPracticar.AddListener(Practicar);
        }

        void OnDisable()
        {
            if (objetivo != null) objetivo.alDisparar.RemoveListener(AlSenalar);
            if (gestor != null && gestor.menu != null) gestor.menu.alPracticar.RemoveListener(Practicar);
        }

        void Practicar()
        {
            // Desde la pausa de una sesión en curso no se practica: llevaría al jugador al inicio y perdería su lugar.
            if (gestor.EnCurso) { gestor.menu?.MostrarPausa(); return; }
            Ejecutar(() => { gestor.ReubicarJugador(); gestor.menu?.MostrarInicio(); }, "Volver al menú");
        }

        /// <summary>Empieza la orientación; al terminar o saltarla llama a <paramref name="alTerminar"/>.</summary>
        public void Ejecutar(Action alTerminar, string textoFinal)
        {
            _alTerminar = alTerminar;
            _textoFinal = textoFinal;
            gestor.menu?.Ocultar();
            gestor.ReubicarJugador();
            gestor.EnTutorial = true;
            Ir(0);
        }

        void Ir(int paso)
        {
            _paso = paso;
            _giro = 0f; _senalado = false; _mapaAbierto = false;
            if (_cabeza == null && Camera.main != null) _cabeza = Camera.main.transform;
            if (_cabeza != null) _yawPrevio = _cabeza.eulerAngles.y;
            if (marcador != null) marcador.SetActive(paso == 1);
            if (objetivo != null) objetivo.gameObject.SetActive(paso == 2);

            bool vr = Plataforma.EsVR;
            string etiqueta = $"ORIENTACIÓN · {paso + 1} de {Pasos}";
            switch (paso)
            {
                case 0:
                    Panel(etiqueta, "Mira a tu alrededor para reconocer el aula.",
                        vr ? "Gira la cabeza" : "Mueve el ratón (clic para capturarlo)");
                    break;
                case 1:
                    Panel(etiqueta, "Camina hasta el círculo verde del suelo.",
                        vr ? "Joystick izquierdo, o apunta al suelo para teletransportarte" : "Teclas W A S D");
                    break;
                case 2:
                    Panel(etiqueta, "Señala el panel verde de la pared del frente.",
                        vr ? "Apunta con el rayo y pulsa el gatillo" : "Pon la mira encima y haz clic o pulsa E");
                    break;
                case 3:
                    Panel(etiqueta, "Abre el mapa del edificio y vuelve a cerrarlo.",
                        vr ? "Mira tu muñeca izquierda o pulsa Y" : "Tecla M para abrir y cerrar");
                    break;
                default:
                    hud.MostrarTutorial(etiqueta,
                        "¡Listo! En la simulación decidirás así, eligiendo una opción del panel. "
                        + "Para pausar usa " + Plataforma.BotonPausa + ".",
                        vr ? "Apunta y pulsa el gatillo" : "Tecla 1 o clic",
                        new[] { _textoFinal, "Repetir la orientación" },
                        i => { if (i == 0) Terminar(); else Ir(0); });
                    break;
            }
        }

        void Panel(string etiqueta, string consigna, string ayuda)
            => hud.MostrarTutorial(etiqueta, consigna, ayuda, new[] { "Saltar la orientación" }, _ => Terminar());

        void Update()
        {
            if (_paso < 0) return;
            if (_cabeza == null && Camera.main != null) _cabeza = Camera.main.transform;
            if (_cabeza == null) return;

            switch (_paso)
            {
                case 0:
                    float yaw = _cabeza.eulerAngles.y;
                    _giro += Mathf.Abs(Mathf.DeltaAngle(_yawPrevio, yaw));
                    _yawPrevio = yaw;
                    if (_giro >= giroNecesario) Ir(1);
                    break;
                case 1:
                    if (marcador == null) { Ir(2); break; }
                    Vector3 d = marcador.transform.position - _cabeza.position; d.y = 0f;
                    if (d.magnitude <= radioLlegada) Ir(2);
                    break;
                case 2:
                    if (_senalado || objetivo == null) Ir(3);
                    break;
                case 3:
                    if (minimapa == null) { Ir(4); break; }
                    if (minimapa.CompletoAbierto) _mapaAbierto = true;
                    else if (_mapaAbierto) Ir(4);
                    break;
            }
        }

        void AlSenalar() { if (_paso == 2) _senalado = true; }

        void Terminar()
        {
            if (minimapa != null) minimapa.Cerrar();
            _paso = -1;
            Completado = true;
            gestor.EnTutorial = false;
            Mostrar(false);
            hud.OcultarTutorial();
            var fin = _alTerminar;
            _alTerminar = null;
            fin?.Invoke();
        }

        void Mostrar(bool ver)
        {
            if (marcador != null) marcador.SetActive(ver);
            if (objetivo != null) objetivo.gameObject.SetActive(ver);
        }
    }
}
