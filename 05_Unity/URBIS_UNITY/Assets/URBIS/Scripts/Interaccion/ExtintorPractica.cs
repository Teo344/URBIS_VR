using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.XR.Interaction.Toolkit;
using UnityEngine.XR.Interaction.Toolkit.Interactables;
using URBIS.HUD;
using URBIS.Incendio;
using URBIS.Sesion;

namespace URBIS.Interaccion
{
    /// <summary>
    /// Extintor de G402 y su práctica supervisada (C03–C05 del guion).
    ///
    /// Al tomarlo del soporte:
    ///   C03 con práctica autorizada → opción "practica" (pasa a C04).
    ///   C03 sin autorización        → opción "improvisar" (el docente lo detiene, el foco escala, C05).
    ///   C05                          → opción "persistir" (quedarse o ir por otro extintor).
    ///   Otros estados               → solo se registra; agarrar no acredita nada.
    ///
    /// En C04 emite los cuatro eventos de la secuencia, iguales en PC, VR a dos manos y VR a una mano:
    ///   pasador → base → palanca → barrido.
    ///   · Pasador: VR, la otra mano lo toma; una mano, botón A/X; PC, tecla E.
    ///   · Base: la boquilla apunta a la base del foco (no a las llamas), a distancia de trabajo.
    ///   · Palanca: VR, gatillo con el extintor en la mano; PC, clic izquierdo sostenido.
    ///   · Barrido: vaivén horizontal mientras descarga sobre la base.
    /// El foco solo se apaga del todo si hubo barrido. Completar la secuencia y apagar el foco elige "secuencia".
    /// Descargar apuntando mal varios segundos elige "error". Si el foco deja de ser controlable
    /// o se acaba la carga, se elige "sin_control" (evento del escenario).
    /// Soltar el extintor, perder el tracking o pausar NO cuentan como error (indicación del guion).
    /// </summary>
    [RequireComponent(typeof(ObjetoEnSoporte), typeof(XRGrabInteractable))]
    public class ExtintorPractica : MonoBehaviour
    {
        const string C03 = "C03", C04 = "C04", C05 = "C05";

        [Header("Escena")]
        public GestorSesion gestor;
        public FocoIncendio foco;
        public HudUrbis hud;

        [Header("Partes del extintor")]
        public Transform boquilla;
        [Tooltip("Eje local de la boquilla por el que sale el agente.")]
        public Vector3 ejeBoquilla = Vector3.right;
        public Transform pasador;
        [Tooltip("Interactuable del pasador: en VR la otra mano lo toma para retirarlo.")]
        public XRBaseInteractable agarrePasador;
        public ParticleSystem descarga;
        public AudioSource sonidoDescarga;
        [Tooltip("Colliders del cuerpo: se apagan mientras se lleva en PC para no chocar con el jugador.")]
        public Collider[] colisiones;
        [Tooltip("Muestra las indicaciones generales de C04 (solo uno de los extintores de la escena).")]
        public bool anunciar = true;

        [Header("Técnica")]
        [Tooltip("Distancia máxima a la que el chorro llega a la base (m).")]
        public float alcance = 3.5f;
        [Tooltip("Más cerca de esto se considera demasiado cerca del foco (m).")]
        public float distanciaMinima = 0.7f;
        [Tooltip("Altura de la base del fuego sobre el origen del foco (m).")]
        public float alturaBase = 0.04f;
        [Tooltip("Radio alrededor de la base que cuenta como bien apuntado (m).")]
        public float radioBase = 0.35f;
        [Tooltip("Ángulo horizontal de cada vaivén para contar como barrido (°).")]
        public float anguloBarrido = 6f;
        public int vaivenesNecesarios = 2;
        [Tooltip("Segundos de descarga apuntando mal antes de interrumpir la práctica (opción 'error').")]
        public float toleranciaError = 2.5f;
        [Tooltip("Segundos de descarga disponibles (un PQS pequeño dura alrededor de 10 s).")]
        public float cargaSegundos = 10f;

        [Header("Computadora")]
        public float distanciaTomarPC = 2.2f;
        [Tooltip("Dónde queda la mano respecto a la cámara al llevarlo en PC.")]
        public Vector3 manoPC = new Vector3(0.24f, -0.42f, 0.42f);
        [Tooltip("Punto de agarre (asa) del modelo, en coordenadas locales.")]
        public Vector3 asaLocal = new Vector3(-0.1f, 0.7f, 0f);

        public bool EnMano => _grab.isSelected || _enManoPC;
        public bool PasadorFuera => _pasadorFuera;
        public float CargaRestante => _carga;

        XRGrabInteractable _grab;
        ObjetoEnSoporte _soporte;
        Rigidbody _rb;
        Transform _camara;
        Vector3 _ejeRaiz;           // eje de la boquilla en coordenadas del extintor
        Pose _posePasador;
        Transform _padrePasador;

        bool _enManoPC, _palancaVR, _pasadorFuera, _apuntoBase, _acciono, _barrio, _cerrado, _bloqueado;
        float _carga, _malApuntado, _yawPrevio, _acumulado, _sinBarrido;
        int _sentido, _vaivenes;
        bool _avisoPalanca, _avisoBase, _avisoBarrido;
        InputAction _tomarPC, _pasadorPC, _soltarPC, _pasadorUnaMano;

        // ---------------------------------------------------------------- ciclo de vida

        void Awake()
        {
            _grab = GetComponent<XRGrabInteractable>();
            _soporte = GetComponent<ObjetoEnSoporte>();
            _rb = GetComponent<Rigidbody>();
            if (gestor == null) gestor = FindAnyObjectByType<GestorSesion>();
            if (foco == null && gestor != null) foco = gestor.foco;
            if (hud == null) hud = FindAnyObjectByType<HudUrbis>();
            if (boquilla == null) boquilla = transform.Find("Boquilla");
            if (boquilla != null)
                _ejeRaiz = Quaternion.Inverse(transform.rotation) * boquilla.TransformDirection(ejeBoquilla).normalized;
            if (pasador != null)
            {
                _padrePasador = pasador.parent;
                _posePasador = new Pose(pasador.localPosition, pasador.localRotation);
            }
            _carga = cargaSegundos;

            _tomarPC = new InputAction("TomarExtintor", InputActionType.Button);
            _tomarPC.AddBinding("<Keyboard>/e");
            _tomarPC.AddBinding("<Mouse>/leftButton");
            _pasadorPC = new InputAction("Pasador", InputActionType.Button, "<Keyboard>/e");
            _soltarPC = new InputAction("SoltarExtintor", InputActionType.Button, "<Keyboard>/q");
            _pasadorUnaMano = new InputAction("PasadorUnaMano", InputActionType.Button);
            _pasadorUnaMano.AddBinding("<XRController>{RightHand}/{PrimaryButton}");
            _pasadorUnaMano.AddBinding("<XRController>{LeftHand}/{PrimaryButton}");
        }

        void OnEnable()
        {
            _grab.selectEntered.AddListener(AlAgarrarVR);
            _grab.selectExited.AddListener(AlSoltarVR);
            _grab.activated.AddListener(AlActivar);
            _grab.deactivated.AddListener(AlDesactivar);
            if (agarrePasador != null) agarrePasador.selectEntered.AddListener(AlTomarPasador);
            _tomarPC.Enable(); _pasadorPC.Enable(); _soltarPC.Enable(); _pasadorUnaMano.Enable();
        }

        void OnDisable()
        {
            _grab.selectEntered.RemoveListener(AlAgarrarVR);
            _grab.selectExited.RemoveListener(AlSoltarVR);
            _grab.activated.RemoveListener(AlActivar);
            _grab.deactivated.RemoveListener(AlDesactivar);
            if (agarrePasador != null) agarrePasador.selectEntered.RemoveListener(AlTomarPasador);
            _tomarPC.Disable(); _pasadorPC.Disable(); _soltarPC.Disable(); _pasadorUnaMano.Disable();
            if (gestor != null)
            {
                gestor.EstadoCambiado -= AlCambiarEstado;
                if (gestor.Motor != null) gestor.Motor.AlIniciar -= AlIniciarSesion;
            }
        }

        void Start()
        {
            IgnorarJugador();
            if (gestor == null) return;
            gestor.EstadoCambiado += AlCambiarEstado;
            if (gestor.Motor != null) gestor.Motor.AlIniciar += AlIniciarSesion;
            gestor.alPausar.AddListener(DetenerDescarga);
        }

        void OnDestroy()
        {
            _tomarPC?.Dispose(); _pasadorPC?.Dispose(); _soltarPC?.Dispose(); _pasadorUnaMano?.Dispose();
        }

        // ---------------------------------------------------------------- sesión

        void AlIniciarSesion(ModoSesion _) => Restablecer();

        /// <summary>
        /// El extintor nunca choca con el jugador. Si no, al llevarlo pegado al cuerpo el CharacterController
        /// lo detecta como solapado y empuja al jugador fuera en cada frame (sale disparado).
        /// </summary>
        void IgnorarJugador()
        {
            var propios = GetComponentsInChildren<Collider>(true);
            foreach (var cc in FindObjectsByType<CharacterController>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                foreach (var c in propios)
                    Physics.IgnoreCollision(c, cc, true);
        }

        /// <summary>Devuelve el extintor al soporte, con pasador y carga completa (al iniciar o repetir).</summary>
        public void Restablecer()
        {
            if (_grab.isSelected && _grab.interactionManager != null)
                _grab.interactionManager.CancelInteractableSelection((IXRSelectInteractable)_grab);
            _enManoPC = false;
            Colisiones(true);
            _grab.enabled = true;
            _soporte.Devolver();
            if (pasador != null)
            {
                pasador.SetParent(_padrePasador, false);
                pasador.localPosition = _posePasador.position;
                pasador.localRotation = _posePasador.rotation;
                pasador.gameObject.SetActive(true);
            }
            IgnorarJugador();
            _pasadorFuera = _apuntoBase = _acciono = _barrio = _cerrado = _bloqueado = false;
            _avisoPalanca = _avisoBase = _avisoBarrido = false;
            _palancaVR = false;
            _carga = cargaSegundos;
            _malApuntado = _acumulado = _sinBarrido = 0f;
            _vaivenes = _sentido = 0;
            DetenerDescarga();
        }

        void AlCambiarEstado(EstadoFlujo estado, System.Collections.Generic.IReadOnlyList<Opcion> _)
        {
            if (estado == null) return;
            if (estado.Id == C04)
            {
                _cerrado = false;
                _bloqueado = false;
                if (hud != null && anunciar) hud.FijarAyuda(TextoControles());
                if (anunciar && !AlgunoEnMano()) Indicar("Toma el extintor que está junto a la puerta.", soloPistas: false);
            }
            else
            {
                // Al salir de C04 la práctica termina: no se puede seguir descargando.
                if (hud != null && anunciar) hud.FijarAyuda(null);
                _bloqueado = estado.Id != C03;
                DetenerDescarga();
            }
        }

        static bool AlgunoEnMano()
        {
            foreach (var e in FindObjectsByType<ExtintorPractica>(FindObjectsSortMode.None)) if (e.EnMano) return true;
            return false;
        }

        string TextoControles()
        {
            if (Plataforma.EsVR)
                return (gestor.Preferencias != null && gestor.Preferencias.unaMano)
                    ? "Botón A/X: pasador · Gatillo: descargar · Barre de lado a lado"
                    : "Otra mano: tira del pasador · Gatillo: descargar · Barre de lado a lado";
            return "E: pasador · Mira: apuntar · Clic sostenido: descargar · Ratón: barrer · Q: soltar";
        }

        // ---------------------------------------------------------------- tomar y soltar

        void AlAgarrarVR(SelectEnterEventArgs args)
        {
            // Solo el primer agarre (la otra mano sobre el cuerpo no cuenta como volver a tomarlo).
            if (_grab.interactorsSelecting.Count == 1) AlTomar();
        }

        void AlSoltarVR(SelectExitEventArgs args)
        {
            if (!_grab.isSelected) { _palancaVR = false; DetenerDescarga(); }
        }

        void AlActivar(ActivateEventArgs args) => _palancaVR = true;
        void AlDesactivar(DeactivateEventArgs args) => _palancaVR = false;

        void AlTomar()
        {
            gestor?.RegistrarEvento("extintor", "tomado");
            if (gestor == null || gestor.EstadoActual == null || !gestor.EnCurso) return;
            switch (gestor.EstadoActual.Id)
            {
                case C03:
                    if (gestor.PuedeElegir(C03, "practica")) gestor.Elegir(C03, "practica");
                    else gestor.Elegir(C03, "improvisar");
                    break;
                case C05:
                    gestor.Elegir(C05, "persistir");
                    break;
            }
        }

        void TomarPC()
        {
            _enManoPC = true;
            _grab.enabled = false;           // XRI no debe pelear por el transform
            _rb.isKinematic = true;
            _soporte.MarcarRetirado();
            Colisiones(false);
            AlTomar();
        }

        void SoltarPC()
        {
            _enManoPC = false;
            DetenerDescarga();
            Colisiones(true);
            _grab.enabled = true;
            if (_camara != null)
            {
                Vector3 frente = _camara.forward; frente.y = 0f;
                transform.position = _camara.position + frente.normalized * 0.5f + Vector3.down * 0.9f;
                transform.rotation = Quaternion.LookRotation(frente.normalized, Vector3.up);
            }
            _rb.isKinematic = false;
            _rb.useGravity = true;
            gestor?.RegistrarEvento("extintor", "soltado");
        }

        void Colisiones(bool activas)
        {
            if (colisiones != null)
                foreach (var c in colisiones) if (c != null) c.enabled = activas;
            // El pasador tampoco debe interceptar la mira mientras se lleva en PC.
            if (agarrePasador != null)
                foreach (var c in agarrePasador.colliders) if (c != null) c.enabled = activas;
            // Desactivar un collider borra su IgnoreCollision: se vuelve a aplicar.
            if (activas) IgnorarJugador();
        }

        // ---------------------------------------------------------------- pasador

        void AlTomarPasador(SelectEnterEventArgs args)
        {
            if (EnMano) QuitarPasador();
            if (agarrePasador.interactionManager != null)
                agarrePasador.interactionManager.CancelInteractableSelection((IXRSelectInteractable)agarrePasador);
        }

        public void QuitarPasador()
        {
            if (_pasadorFuera || !EnMano) return;
            _pasadorFuera = true;
            if (pasador != null) pasador.gameObject.SetActive(false);
            Paso("pasador", "Pasador fuera. Ahora apunta la boquilla a la base del fuego.");
        }

        // ---------------------------------------------------------------- cada frame

        void Update()
        {
            if (gestor == null) return;
            if (_camara == null && Camera.main != null) _camara = Camera.main.transform;
            bool pausada = gestor.Pausada;

            if (!Plataforma.EsVR && !pausada) EntradaPC();
            if (Plataforma.EsVR && !pausada && _grab.isSelected && _pasadorUnaMano.WasPressedThisFrame()) QuitarPasador();

            bool palanca = !pausada && EnMano && (_palancaVR || (_enManoPC && Mouse.current != null && Mouse.current.leftButton.isPressed));
            bool enPractica = gestor.EnCurso && gestor.EstadoActual != null && gestor.EstadoActual.Id == C04 && !_cerrado && !_bloqueado;

            if (!palanca || !enPractica || _carga <= 0f)
            {
                DetenerDescarga();
                if (palanca && enPractica && _carga <= 0f) Interrumpir("sin_control", "carga_agotada");
                if (enPractica) { RevisarControlable(); if (foco != null && foco.intensidad <= 0f) Completar(); }
                return;
            }

            if (!_pasadorFuera)
            {
                DetenerDescarga();
                if (!_avisoPalanca)
                {
                    _avisoPalanca = true;
                    gestor.RegistrarEvento("extintor", "palanca_bloqueada");
                    Indicar("La palanca no baja: primero retira el pasador.", soloPistas: false);
                }
                return;
            }

            Descargar(Time.deltaTime);
            RevisarControlable();
        }

        void EntradaPC()
        {
            if (_enManoPC)
            {
                if (_pasadorPC.WasPressedThisFrame()) QuitarPasador();
                if (_soltarPC.WasPressedThisFrame()) SoltarPC();
                return;
            }
            if (!_tomarPC.WasPressedThisFrame() || _camara == null || !gestor.EnCurso) return;
            if (Cursor.lockState != CursorLockMode.Locked) return; // el clic era para la interfaz
            var rayo = new Ray(_camara.position, _camara.forward);
            if (Physics.Raycast(rayo, out var hit, distanciaTomarPC, ~0, QueryTriggerInteraction.Ignore)
                && hit.collider.GetComponentInParent<ExtintorPractica>() == this)
                TomarPC();
        }

        void LateUpdate()
        {
            if (!_enManoPC || _camara == null) return;
            // La boquilla apunta a lo que marca la mira; el asa queda en la mano derecha.
            Vector3 objetivo = Physics.Raycast(_camara.position, _camara.forward, out var hit, 6f, ~0, QueryTriggerInteraction.Ignore)
                ? hit.point : _camara.position + _camara.forward * 3f;
            Vector3 desde = boquilla != null ? boquilla.position : transform.position;
            Vector3 dir = objetivo - desde;
            if (dir.sqrMagnitude < 0.01f) dir = _camara.forward;
            Quaternion rot = Quaternion.LookRotation(dir.normalized, Vector3.up) * Quaternion.Inverse(Quaternion.LookRotation(_ejeRaiz, Vector3.up));
            transform.rotation = Quaternion.Slerp(transform.rotation, rot, 1f - Mathf.Exp(-Time.unscaledDeltaTime * 18f));
            transform.position = _camara.TransformPoint(manoPC) - transform.rotation * asaLocal;
        }

        // ---------------------------------------------------------------- descarga

        void Descargar(float dt)
        {
            _carga -= dt;
            if (descarga != null && !descarga.isPlaying) descarga.Play();
            if (sonidoDescarga != null && !sonidoDescarga.isPlaying) sonidoDescarga.Play();
            if (!_acciono)
            {
                _acciono = true;
                hud?.Sonido("[descarga del extintor]");
                Paso("palanca", null);
            }
            if (foco == null || boquilla == null) return;

            Vector3 eje = boquilla.TransformDirection(ejeBoquilla).normalized;
            Vector3 basePunto = foco.transform.position + Vector3.up * alturaBase;
            Vector3 aBase = basePunto - boquilla.position;
            float t = Vector3.Dot(aBase, eje);
            float desvio = (aBase - eje * t).magnitude;
            // La llama está por encima de la base: apuntar alto se nota como desvío vertical positivo.
            bool enBase = t >= distanciaMinima && t <= alcance && desvio <= radioBase;

            float yaw = Mathf.Atan2(eje.x, eje.z) * Mathf.Rad2Deg;
            float dYaw = Mathf.DeltaAngle(_yawPrevio, yaw);
            _yawPrevio = yaw;

            if (!enBase)
            {
                _malApuntado += dt;
                if (t < distanciaMinima && t > 0f) Indicar("Estás demasiado cerca. Retrocede un paso.", soloPistas: true, unaVez: ref _avisoBase);
                else if (t > alcance) Indicar("Desde aquí no llegas. Acércate un poco.", soloPistas: true, unaVez: ref _avisoBase);
                else if (_malApuntado > 0.7f) Indicar("Apunta a la base del fuego, no a las llamas.", soloPistas: true, unaVez: ref _avisoBase);
                if (_malApuntado >= toleranciaError) Interrumpir("error", "descarga_mal_dirigida");
                return;
            }

            _malApuntado = 0f;
            _avisoBase = false;
            if (!_apuntoBase) { _apuntoBase = true; Paso("base", "Bien: a la base. Barre de lado a lado."); }

            // Barrido: vaivenes horizontales de al menos anguloBarrido grados.
            int sentido = dYaw > 0.05f ? 1 : dYaw < -0.05f ? -1 : 0;
            if (sentido != 0)
            {
                if (sentido != _sentido && Mathf.Abs(_acumulado) >= anguloBarrido) { _vaivenes++; _acumulado = 0f; }
                if (sentido != _sentido) _acumulado = 0f;
                _sentido = sentido;
                _acumulado += dYaw;
            }
            if (!_barrio && _vaivenes >= vaivenesNecesarios) { _barrio = true; Paso("barrido", null); }

            bool barriendo = Mathf.Abs(dYaw) / Mathf.Max(dt, 1e-4f) > 12f;
            _sinBarrido = barriendo ? 0f : _sinBarrido + dt;
            if (!_barrio && _sinBarrido > 1.2f) Indicar("Mueve la boquilla de lado a lado sobre la base.", soloPistas: true, unaVez: ref _avisoBarrido);

            float eficacia = barriendo || _barrio ? 1f : 0.4f;
            // Sin barrido el foco no termina de apagarse (la secuencia debe completarse).
            float antes = foco.intensidad;
            foco.AplicarAgente(eficacia, dt);
            if (!_barrio && foco.intensidad < 0.06f) foco.intensidad = Mathf.Max(0.06f, Mathf.Min(antes, 0.06f));

            if (foco.intensidad <= 0f) Completar();
        }

        void Completar()
        {
            if (_cerrado) return;
            DetenerDescarga();
            if (_pasadorFuera && _apuntoBase && _acciono && _barrio)
            {
                _cerrado = true;
                gestor.CambiarCondicion("secuencia_valida", true);
                gestor.CambiarCondicion("foco_controlado_sim", true);
                gestor.RegistrarEvento("extintor", "secuencia_completa");
                gestor.Elegir(C04, "secuencia");
            }
        }

        void RevisarControlable()
        {
            if (foco != null && foco.Encendido && !foco.EsControlable) Interrumpir("sin_control", "foco_fuera_de_control");
        }

        void Interrumpir(string opcion, string motivo)
        {
            if (_cerrado) return;
            _cerrado = true;
            DetenerDescarga();
            gestor.RegistrarEvento("extintor", motivo);
            gestor.Elegir(C04, opcion);
        }

        void DetenerDescarga()
        {
            if (descarga != null && descarga.isPlaying) descarga.Stop(true, ParticleSystemStopBehavior.StopEmitting);
            if (sonidoDescarga != null && sonidoDescarga.isPlaying) sonidoDescarga.Stop();
        }

        // ---------------------------------------------------------------- avisos

        void Paso(string evento, string pista)
        {
            gestor?.RegistrarEvento("extintor_" + evento, null);
            if (pista != null) Indicar(pista, soloPistas: true);
        }

        void Indicar(string texto, bool soloPistas)
        {
            if (hud == null || gestor == null) return;
            if (soloPistas && !gestor.MuestraPistas) return;
            hud.MostrarIndicacion(texto, 4f);
        }

        void Indicar(string texto, bool soloPistas, ref bool unaVez)
        {
            if (unaVez) return;
            unaVez = true;
            Indicar(texto, soloPistas);
        }
    }
}
