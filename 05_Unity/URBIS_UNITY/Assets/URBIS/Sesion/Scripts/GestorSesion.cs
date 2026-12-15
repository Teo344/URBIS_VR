using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.InputSystem;
using URBIS.Incendio;
using URBIS.Menus;

namespace URBIS.Sesion
{
    /// <summary>
    /// Gestor de la sesión: une el flujo del guion (MotorFlujo) con la escena.
    ///  · Escucha al menú (iniciar, reanudar, salir) y le entrega decisiones, duración y resultados.
    ///  · Traduce los efectos del guion a la escena: foco de incendio, alarma y eventos para NPC/puertas.
    ///  · Pausa con Esc, el botón Menú del mando o Start del gamepad.
    ///  · Cuenta el tiempo activo (sin pausas) y escribe el CSV de la sesión.
    /// El HUD y las acciones en el mundo (AccionCheckpoint) solo hablan con este componente.
    /// </summary>
    [DefaultExecutionOrder(-50)]
    public class GestorSesion : MonoBehaviour
    {
        [Serializable]
        public class Condicion
        {
            public string clave;
            public bool valor;
        }

        [Header("Guion")]
        [Tooltip("Copia de 01_Guion/Flujo_G402_vX.json.")]
        public TextAsset flujoJson;
        [Tooltip("Sobrescribe la configuracion_inicial del JSON (ej. tramo_despejado = false para probar la ruta bloqueada).")]
        public List<Condicion> configuracion = new List<Condicion>();

        [Header("Escena")]
        public MenuUrbis menu;
        [Tooltip("Tutorial de orientación: se abre con «Practicar controles» y antes de la primera sesión.")]
        public HUD.TutorialOrientacion tutorial;
        public FocoIncendio foco;
        public AlarmaIncendio alarma;
        [Tooltip("Estado en el que aparece el humo de la regleta.")]
        public string estadoInicioFoco = "C01";
        [Tooltip("En Aprendizaje el fuego solo cambia por las decisiones (sin presión de tiempo).")]
        public bool fuegoCreceEnAprendizaje = false;
        [Range(0, 1), Tooltip("Intensidad mínima al aplicar el efecto escalar_foco (conato).")]
        public float intensidadAlEscalar = 0.6f;
        [Tooltip("Estado en el que el humo pasa a llama pequeña (C03: «Aparece una llama pequeña»).")]
        public string estadoLlamaPequena = "C03";
        [Range(0, 1)] public float intensidadLlamaPequena = 0.22f;

        [Header("Jugador")]
        [Tooltip("Raíz del jugador (XR Origin). Si se deja vacío se busca sola.")]
        public Transform jugador;
        [Tooltip("Punto de partida en el curso. Si se deja vacío se usa la posición del jugador al cargar la escena.")]
        public Transform puntoInicio;

        [Header("Sin menú (pruebas)")]
        [Tooltip("Si no hay menú en la escena, inicia la sesión al dar Play con este modo.")]
        public bool iniciarSinMenu = true;
        public ModoSesion modoSinMenu = ModoSesion.Aprendizaje;

        [Header("Registro")]
        public bool guardarCsv = true;

        [Header("Eventos para la escena (NPC, puertas, audio)")]
        public UnityEvent<string> alEntrarEstado;
        [Tooltip("Cada efecto del guion, una vez por sesión: alarma_simulada, evacuacion, apoyo_confirmado…")]
        public UnityEvent<string> alAplicarEfecto;
        public UnityEvent alPausar;
        public UnityEvent alReanudar;

        // ---- API para el HUD y las acciones del mundo
        public MotorFlujo Motor { get; private set; }
        public EstadoFlujo EstadoActual => Motor?.Actual;
        public ModoSesion Modo => Motor?.Modo ?? ModoSesion.Aprendizaje;
        public bool EnCurso => Motor != null && Motor.Activa && !Motor.Cerrada;
        public bool Pausada => Motor != null && Motor.Pausada;
        /// <summary>El tutorial de orientación está en marcha (sin sesión: el jugador puede moverse y usar el mapa).</summary>
        public bool EnTutorial { get; set; }
        /// <summary>El jugador puede moverse e interactuar: sesión en curso sin pausa, o tutorial.</summary>
        public bool Jugable => EnTutorial || (EnCurso && !Pausada);
        public bool MuestraPistas => Modo == ModoSesion.Aprendizaje;
        public TimeSpan TiempoActivo => TimeSpan.FromSeconds(_tiempoActivo);
        public Preferencias Preferencias { get; private set; } = new Preferencias();
        /// <summary>true con visor (o simulador XR); false en PC sin visor.</summary>
        public static bool ModoVR => Plataforma.EsVR;
        /// <summary>Pausa sin menú (mapa completo abierto).</summary>
        public bool PausaSilenciosa { get; private set; }

        /// <summary>El estado y las opciones que el estudiante puede elegir ahora.</summary>
        public event Action<EstadoFlujo, IReadOnlyList<Opcion>> EstadoCambiado;
        /// <summary>Retroalimentación de una elección (en Evaluación el HUD puede guardarla para el cierre).</summary>
        public event Action<ResultadoEleccion> OpcionElegida;
        public event Action<Preferencias> PreferenciasCambiadas;
        public event Action<bool> PausaCambiada;
        /// <summary>El jugador volvió al punto de partida (al iniciar, repetir o volver al inicio).</summary>
        public event Action JugadorReubicado;

        float _tiempoActivo;
        Vector3 _posInicio;
        Quaternion _rotInicio;
        bool _focoIniciado;
        InputAction _pausa;
        RegistroSesion _registro;

        void Awake()
        {
            if (flujoJson == null)
            {
                Debug.LogError("[GestorSesion] Falta asignar el flujo JSON.", this);
                enabled = false;
                return;
            }
            var config = new Dictionary<string, bool>();
            foreach (var c in configuracion)
                if (!string.IsNullOrWhiteSpace(c.clave)) config[c.clave.Trim()] = c.valor;

            Motor = new MotorFlujo(FlujoSesion.Cargar(flujoJson.text), config);
            Motor.AlIniciar += AlIniciarMotor;
            Motor.AlEntrarEstado += AlEntrarEstadoMotor;
            Motor.AlAplicarEfecto += AplicarEfecto;
            Motor.AlElegir += AlElegirMotor;
            Motor.AlCerrar += Cerrar;
            Motor.AlVolverAlMenu += VolverAlMenu;

            _pausa = new InputAction("Pausa", InputActionType.Button);
            _pausa.AddBinding("<Keyboard>/escape");
            _pausa.AddBinding("<XRController>{LeftHand}/{MenuButton}");
            _pausa.AddBinding("<XRController>{RightHand}/{MenuButton}");
            _pausa.AddBinding("<Gamepad>/start");
            _pausa.performed += _ => AlternarPausa();

            if (jugador == null)
            {
                var origin = FindAnyObjectByType<Unity.XR.CoreUtils.XROrigin>();
                if (origin != null) jugador = origin.transform;
            }
            if (puntoInicio != null) { _posInicio = puntoInicio.position; _rotInicio = puntoInicio.rotation; }
            else if (jugador != null) { _posInicio = jugador.position; _rotInicio = jugador.rotation; }
        }

        void OnEnable()
        {
            _pausa?.Enable();
            if (menu == null) return;
            menu.alIniciar.AddListener(IniciarDesdeMenu);
            menu.alReanudar.AddListener(Reanudar);
            menu.alSalirAlInicio.AddListener(SalirAlInicio);
            menu.alCambiarPreferencias.AddListener(CambiarPreferencias);
        }

        void OnDisable()
        {
            _pausa?.Disable();
            if (menu == null) return;
            menu.alIniciar.RemoveListener(IniciarDesdeMenu);
            menu.alReanudar.RemoveListener(Reanudar);
            menu.alSalirAlInicio.RemoveListener(SalirAlInicio);
            menu.alCambiarPreferencias.RemoveListener(CambiarPreferencias);
        }

        void OnDestroy()
        {
            _pausa?.Dispose();
            _registro?.Cerrar(Motor, interrumpida: true, tiempoActivo: _tiempoActivo);
        }

        void Start()
        {
            if (menu != null) Preferencias = menu.Ajustes;
            if (menu == null && iniciarSinMenu) Iniciar(modoSinMenu);
        }

        void Update()
        {
            if (EnCurso && !Motor.Pausada) _tiempoActivo += Time.deltaTime;
            // Todo el audio de la escena (alarma, fuego, extintor) se congela con la pausa; no hay sonidos de menú.
            AudioListener.pause = Pausada;
        }

        // ---------------------------------------------------------------- acciones públicas

        public void Iniciar(ModoSesion modo) => Motor.Iniciar(modo);

        /// <summary>Elige una opción del checkpoint actual (botón del HUD, acción en el mundo o depuración).</summary>
        public bool Elegir(string idOpcion) => Motor != null && Motor.Elegir(idOpcion) != null;

        /// <summary>Elige solo si el checkpoint actual es <paramref name="estado"/>. Evita dobles disparos de volúmenes.</summary>
        public bool Elegir(string estado, string idOpcion)
            => Motor?.Actual != null && Motor.Actual.Id == estado && Elegir(idOpcion);

        public bool PuedeElegir(string estado, string idOpcion)
            => Motor?.Actual != null && Motor.Actual.Id == estado && Motor.PuedeElegir(idOpcion);

        public bool EvacuarYa() => Motor != null && Motor.EvacuarYa() != null;

        /// <summary>Evento del escenario para el CSV (ej. los cuatro pasos del extintor). No cambia el flujo.</summary>
        public void RegistrarEvento(string accion, string detalle = null)
            => _registro?.Evento(_tiempoActivo, Motor?.Actual?.Id, accion, null, null, detalle);

        /// <summary>Cambia una condición de la sesión en vivo (ej. el humo bloquea el tramo antes de C07).</summary>
        public void CambiarCondicion(string clave, bool valor)
        {
            Motor.CambiarCondicion(clave, valor);
            NotificarEstado();
        }

        public void AlternarPausa()
        {
            if (!EnCurso) return;
            if (Motor.Pausada)
            {
                // Reanudar desde el botón físico también oculta el menú.
                if (menu != null && !PausaSilenciosa) menu.Ocultar();
                Reanudar();
            }
            else Pausar();
        }

        public void Pausar() => Pausar(true);

        /// <summary>Congela la sesión sin abrir el menú (ej. mientras se consulta el mapa completo).</summary>
        public void PausarSinMenu() => Pausar(false);

        void Pausar(bool mostrarMenu)
        {
            if (!EnCurso || Motor.Pausada) return;
            PausaSilenciosa = !mostrarMenu;
            Motor.Pausar();
            ActualizarCrecimientoFuego();
            _registro?.Evento(_tiempoActivo, Motor.Actual?.Id, "pausa", null, null, mostrarMenu ? null : "mapa");
            if (menu != null && mostrarMenu) menu.MostrarPausa();
            alPausar?.Invoke();
            PausaCambiada?.Invoke(true);
        }

        public void Reanudar()
        {
            if (Motor == null || !Motor.Pausada) return;
            PausaSilenciosa = false;
            Motor.Reanudar();
            ActualizarCrecimientoFuego();
            _registro?.Evento(_tiempoActivo, Motor.Actual?.Id, "reanudar", null, null, null);
            alReanudar?.Invoke();
            PausaCambiada?.Invoke(false);
        }

        // ---------------------------------------------------------------- menú

        void IniciarDesdeMenu(Menus.Modo modo)
        {
            var m = modo == Menus.Modo.Evaluacion ? ModoSesion.Evaluacion : ModoSesion.Aprendizaje;
            // Fase 1 del 1P (orientación): la primera vez se practican los controles antes del incendio.
            if (tutorial != null && tutorial.antesDeLaPrimeraSesion && !tutorial.Completado)
                tutorial.Ejecutar(() => Iniciar(m), "Comenzar la simulación");
            else Iniciar(m);
        }

        void SalirAlInicio()
        {
            if (Motor.Activa) Motor.Abandonar();
            else RestablecerEscena();
        }

        void CambiarPreferencias(Preferencias p)
        {
            Preferencias = p;
            PreferenciasCambiadas?.Invoke(p);
        }

        // ---------------------------------------------------------------- reacciones al motor

        void AlIniciarMotor(ModoSesion modo)
        {
            // Si quedaba una sesión abierta, el motor ya se reinició: se cierra el archivo sin resumen.
            _registro?.Cerrar(null, interrumpida: true, tiempoActivo: _tiempoActivo);
            _tiempoActivo = 0f;
            RestablecerEscena();
            if (guardarCsv) _registro = RegistroSesion.Crear(modo);
            // Rama C04: solo con la práctica supervisada activada en el menú (rol formado y autorizado).
            if (Preferencias != null && Preferencias.practicaExtintor)
            {
                Motor.CambiarCondicion("practica_autorizada", true);
                Motor.CambiarCondicion("condiciones_intervencion", true);
                _registro?.Evento(0f, null, "configuracion", null, null, "practica_extintor_autorizada");
            }
            if (menu != null) menu.Ocultar();
        }

        void AlEntrarEstadoMotor(EstadoFlujo estado)
        {
            _registro?.Evento(_tiempoActivo, estado.Id, "entrar", null, null, null);
            if (estado.Id == estadoInicioFoco && !_focoIniciado && foco != null)
            {
                _focoIniciado = true;
                foco.Iniciar();
                ActualizarCrecimientoFuego();
            }
            if (estado.Id == estadoLlamaPequena && foco != null)
            {
                foco.Iniciar();
                foco.intensidad = Mathf.Max(foco.intensidad, intensidadLlamaPequena);
            }
            alEntrarEstado?.Invoke(estado.Id);
            NotificarEstado();
        }

        void AlElegirMotor(ResultadoEleccion r)
        {
            _registro?.Evento(_tiempoActivo, r.EstadoOrigen, r.Opcion?.Id ?? "evacuar_ya", r.Decision,
                r.Balance?.ToString(), r.EsPrimeraRespuesta ? "primera" : (r.Decision != null && r.Balance.HasValue ? "correccion" : null));
            OpcionElegida?.Invoke(r);
        }

        void AplicarEfecto(string efecto)
        {
            switch (efecto)
            {
                case "alarma_simulada":
                    if (alarma != null) alarma.Activar();
                    break;
                case "escalar_foco":
                    if (foco != null)
                    {
                        foco.Iniciar();
                        foco.intensidad = Mathf.Max(foco.intensidad, intensidadAlEscalar);
                    }
                    break;
                case "foco_controlado":
                    if (foco != null) foco.intensidad = 0f; // FocoIncendio pasa a Extinguido en su Update
                    break;
            }
            _registro?.Evento(_tiempoActivo, Motor.Actual?.Id, "efecto", null, null, efecto);
            alAplicarEfecto?.Invoke(efecto);
        }

        void Cerrar()
        {
            ActualizarCrecimientoFuego();
            _registro?.Cerrar(Motor, interrumpida: false, tiempoActivo: _tiempoActivo);
            _registro = null;
            if (menu == null) return;
            foreach (var d in Motor.Decisiones)
                menu.FijarDecision(d.Numero, (Balance)(int)d.BalanceFinal, d.Explicacion);
            menu.FijarDuracion(TiempoActivo);
            menu.MostrarResultados();
        }

        void VolverAlMenu()
        {
            if (_registro != null)
            {
                _registro.Cerrar(Motor, interrumpida: Motor.Interrumpida, tiempoActivo: _tiempoActivo);
                _registro = null;
            }
            RestablecerEscena();
            if (menu != null) menu.MostrarInicio();
            NotificarEstado();
        }

        // ---------------------------------------------------------------- escena

        void RestablecerEscena()
        {
            _focoIniciado = false;
            if (foco != null) { foco.Reiniciar(); foco.creceSolo = false; }
            if (alarma != null) alarma.Desactivar();
            ReubicarJugador();
        }

        /// <summary>Lleva al jugador al punto de partida del curso, mirando hacia donde miraba al empezar.</summary>
        public void ReubicarJugador()
        {
            if (jugador == null) return;
            // El CharacterController sobrescribe la posición si sigue activo al mover el transform.
            var cc = jugador.GetComponent<CharacterController>();
            bool ccActivo = cc != null && cc.enabled;
            if (ccActivo) cc.enabled = false;

            jugador.SetPositionAndRotation(_posInicio, _rotInicio);

            // Con visor la cabeza no está en el centro del origen (el usuario se movió en su espacio real):
            // se gira y desplaza el origen para que la cabeza quede sobre el punto y mire al frente.
            var origin = jugador.GetComponent<Unity.XR.CoreUtils.XROrigin>();
            if (ModoVR && origin != null && origin.Camera != null)
            {
                origin.MatchOriginUpCameraForward(_rotInicio * Vector3.up, _rotInicio * Vector3.forward);
                var cam = origin.Camera.transform.position;
                origin.MoveCameraToWorldLocation(new Vector3(_posInicio.x, cam.y, _posInicio.z));
                var p = jugador.position; p.y = _posInicio.y; jugador.position = p;
            }

            if (ccActivo) cc.enabled = true;
            Physics.SyncTransforms();
            JugadorReubicado?.Invoke();
        }

        void ActualizarCrecimientoFuego()
        {
            if (foco == null) return;
            bool crece = EnCurso && !Motor.Pausada && (Modo == ModoSesion.Evaluacion || fuegoCreceEnAprendizaje);
            foco.creceSolo = crece;
        }

        void NotificarEstado()
            => EstadoCambiado?.Invoke(Motor.Actual, EnCurso ? Motor.OpcionesDelUsuario : Array.Empty<Opcion>());
    }
}
