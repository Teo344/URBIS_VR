using System.Collections;
using Unity.XR.CoreUtils;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.XR;
using UnityEngine.XR.Interaction.Toolkit.Inputs.Simulation;
using URBIS.Menus;
using URBIS.Sesion;

namespace URBIS.Jugador
{
    /// <summary>
    /// Modo computadora sin visor, sobre el mismo XR Origin.
    ///   W A S D / flechas = moverse · ratón = mirar · C o Ctrl = agacharse (alterna) · Esc = pausa (GestorSesion)
    ///   Clic izquierdo o E = interactuar (ApuntadorPC, con la mira al centro).
    /// Se activa solo si no hay un visor activo. En el editor se puede elegir entre este modo y el simulador XR.
    /// Mientras está activo apaga lo que solo sirve en VR (seguimiento de la cabeza, mandos, locomoción de XRI).
    /// </summary>
    [RequireComponent(typeof(XROrigin), typeof(CharacterController))]
    public class ModoPC : MonoBehaviour
    {
        public enum EnEditor { SimuladorXR, ModoPC }

        [Tooltip("En el editor sin visor: usar el simulador de XRI (como hasta ahora) o este modo, igual que en la versión final.")]
        public EnEditor enEditor = EnEditor.ModoPC;

        [Header("Movimiento")]
        [Tooltip("Paso de caminata. En una evacuación no se corre.")]
        public float velocidad = 1.4f;
        public float velocidadAgachado = 0.7f;
        [Tooltip("Grados por píxel de movimiento del ratón.")]
        public float sensibilidad = 0.12f;
        public bool invertirY = false;

        [Header("Altura de los ojos (m)")]
        public float alturaDePie = 1.6f;
        public float alturaAgachado = 1.0f;
        public float alturaSentado = 1.25f;

        [Header("Referencias (se buscan solas si se dejan vacías)")]
        public GestorSesion gestor;
        [Tooltip("Objetos que solo sirven con visor: mandos, locomoción de XRI, mirada.")]
        public GameObject[] soloVR;

        [Header("Mira")]
        public bool mostrarMira = true;

        public bool Activo { get; private set; }
        public bool Agachado { get; private set; }

        /// <summary>
        /// Se puede consultar antes de que el modo se active (lo usa Plataforma para no
        /// confundir el simulador XR, que este componente apagará, con un visor).
        /// </summary>
        public bool SeActivara => isActiveAndEnabled && !UnityEngine.XR.XRSettings.isDeviceActive
                                  && !(Application.isEditor && enEditor == EnEditor.SimuladorXR);

        XROrigin _origin;
        CharacterController _cc;
        Transform _camara;
        TrackedPoseDriver _seguimientoCabeza;
        InputAction _mover, _mirar, _agachar;
        float _pitch, _alturaActual, _velocidadVertical;
        bool _sentado;
        int _ajusteCm;

        void Awake()
        {
            _origin = GetComponent<XROrigin>();
            _cc = GetComponent<CharacterController>();
            if (gestor == null) gestor = FindAnyObjectByType<GestorSesion>();

            _mover = new InputAction("Mover");
            _mover.AddCompositeBinding("2DVector")
                .With("Up", "<Keyboard>/w").With("Down", "<Keyboard>/s")
                .With("Left", "<Keyboard>/a").With("Right", "<Keyboard>/d");
            _mover.AddCompositeBinding("2DVector")
                .With("Up", "<Keyboard>/upArrow").With("Down", "<Keyboard>/downArrow")
                .With("Left", "<Keyboard>/leftArrow").With("Right", "<Keyboard>/rightArrow");
            _mirar = new InputAction("Mirar", binding: "<Mouse>/delta");
            _agachar = new InputAction("Agachar", InputActionType.Button);
            _agachar.AddBinding("<Keyboard>/c");
            _agachar.AddBinding("<Keyboard>/leftCtrl");
            _agachar.AddBinding("<Keyboard>/rightCtrl");
            _agachar.performed += _ => { if (Activo && PuedeControlar) Agachado = !Agachado; };
        }

        IEnumerator Start()
        {
            // El simulador de XRI se crea al cargar la escena; se espera un frame para encontrarlo.
            yield return null;
            if (UnityEngine.XR.XRSettings.isDeviceActive) yield break;

            var simulador = FindAnyObjectByType<XRInteractionSimulator>(FindObjectsInactive.Include);
            if (Application.isEditor && enEditor == EnEditor.SimuladorXR && simulador != null) yield break;
            if (simulador != null) simulador.gameObject.SetActive(false);

            Activar();
        }

        void OnEnable()
        {
            if (gestor != null)
            {
                gestor.PreferenciasCambiadas += AplicarPreferencias;
                gestor.JugadorReubicado += AlReubicar;
            }
        }

        void OnDisable()
        {
            if (gestor != null)
            {
                gestor.PreferenciasCambiadas -= AplicarPreferencias;
                gestor.JugadorReubicado -= AlReubicar;
            }
            if (Activo) LiberarCursor();
            _mover?.Disable(); _mirar?.Disable(); _agachar?.Disable();
        }

        void OnDestroy()
        {
            _mover?.Dispose(); _mirar?.Dispose(); _agachar?.Dispose();
        }

        void Activar()
        {
            Activo = true;
            _camara = _origin.Camera != null ? _origin.Camera.transform : Camera.main.transform;
            _seguimientoCabeza = _camara.GetComponent<TrackedPoseDriver>();
            if (_seguimientoCabeza != null) _seguimientoCabeza.enabled = false;

            // Sin esto el XRUIInputModule ignora el ratón y no se puede pulsar el menú ni el HUD.
            var modulo = FindAnyObjectByType<UnityEngine.XR.Interaction.Toolkit.UI.XRUIInputModule>();
            if (modulo != null) modulo.enableMouseInput = true;

            if (soloVR == null || soloVR.Length == 0) soloVR = BuscarObjetosSoloVR();
            foreach (var go in soloVR) if (go != null) go.SetActive(false);

            _cc.radius = 0.25f;
            _cc.stepOffset = 0.22f;   // gradas (~18 cm) sí; asientos y mesas no
            _cc.slopeLimit = 35f;
            _camara.localPosition = Vector3.zero;
            _camara.localRotation = Quaternion.identity;
            _pitch = 0f;
            if (gestor != null) AplicarPreferencias(gestor.Preferencias);
            _alturaActual = AlturaObjetivo;
            AjustarAltura(_alturaActual);

            _mover.Enable(); _mirar.Enable(); _agachar.Enable();
        }

        GameObject[] BuscarObjetosSoloVR()
        {
            var lista = new System.Collections.Generic.List<GameObject>();
            var offset = _origin.CameraFloorOffsetObject != null ? _origin.CameraFloorOffsetObject.transform : _camara.parent;
            foreach (Transform hijo in offset)
                if (hijo != _camara) lista.Add(hijo.gameObject);
            var locomocion = transform.Find("Locomotion");
            if (locomocion != null) lista.Add(locomocion.gameObject);
            return lista.ToArray();
        }

        /// <summary>Hay sesión en curso y no está en pausa (o no hay gestor, para pruebas sueltas).</summary>
        bool PuedeControlar => gestor == null || (gestor.EnCurso && !gestor.Pausada);

        float AlturaObjetivo
        {
            get
            {
                float baseOjos = _sentado ? alturaSentado : alturaDePie;
                float h = Agachado ? Mathf.Min(alturaAgachado, baseOjos) : baseOjos;
                return Mathf.Max(0.8f, h + _ajusteCm * 0.01f);
            }
        }

        /// <summary>Al volver al punto de partida: de pie, mirando al frente y sin caída acumulada.</summary>
        void AlReubicar()
        {
            if (!Activo) return;
            Agachado = false;
            _velocidadVertical = 0f;
            _pitch = 0f;
            _camara.localRotation = Quaternion.identity;
            _alturaActual = AlturaObjetivo;
            AjustarAltura(_alturaActual);
        }

        void AplicarPreferencias(Preferencias p)
        {
            if (p == null) return;
            _sentado = p.sentado;
            _ajusteCm = p.ajusteAlturaCm;
        }

        void Update()
        {
            if (!Activo) return;
            if (UnityEngine.XR.XRSettings.isDeviceActive) { Desactivar(); return; }

            bool control = PuedeControlar;
            GestionarCursor(control);

            // Mirar
            if (control && Cursor.lockState == CursorLockMode.Locked)
            {
                Vector2 d = _mirar.ReadValue<Vector2>() * sensibilidad;
                transform.Rotate(0f, d.x, 0f, UnityEngine.Space.World);
                _pitch = Mathf.Clamp(_pitch + (invertirY ? d.y : -d.y), -80f, 80f);
                _camara.localRotation = Quaternion.Euler(_pitch, 0f, 0f);
            }

            // Altura (agacharse suave)
            float objetivo = AlturaObjetivo;
            if (!Mathf.Approximately(_alturaActual, objetivo))
            {
                float nueva = Mathf.MoveTowards(_alturaActual, objetivo, Time.deltaTime * 2.5f);
                // No levantarse si hay algo encima.
                if (nueva > _alturaActual && Physics.SphereCast(transform.position + Vector3.up * (_alturaActual - _cc.radius),
                        _cc.radius * 0.9f, Vector3.up, out _, nueva - _alturaActual + 0.1f, ~0, QueryTriggerInteraction.Ignore))
                    nueva = _alturaActual;
                _alturaActual = nueva;
                AjustarAltura(_alturaActual);
            }

            // Moverse
            Vector2 m = control ? _mover.ReadValue<Vector2>() : Vector2.zero;
            Vector3 adelante = transform.forward; adelante.y = 0f; adelante.Normalize();
            Vector3 derecha = transform.right; derecha.y = 0f; derecha.Normalize();
            float v = Agachado ? velocidadAgachado : velocidad;
            Vector3 paso = (adelante * m.y + derecha * m.x) * v;

            if (_cc.isGrounded && _velocidadVertical < 0f) _velocidadVertical = -1f;
            else _velocidadVertical += Physics.gravity.y * Time.deltaTime;
            paso.y = _velocidadVertical;
            _cc.Move(paso * Time.deltaTime);
        }

        void AjustarAltura(float ojos)
        {
            if (_origin.CameraFloorOffsetObject != null)
                _origin.CameraFloorOffsetObject.transform.localPosition = new Vector3(0f, ojos, 0f);
            float alto = ojos + 0.12f;
            _cc.height = alto;
            _cc.center = new Vector3(0f, alto * 0.5f + _cc.skinWidth, 0f);
        }

        void GestionarCursor(bool control)
        {
            if (!control) { LiberarCursor(); return; }
            if (Cursor.lockState == CursorLockMode.Locked) return;
            // En el editor el cursor se libera al salir de la ventana: un clic lo vuelve a bloquear.
            bool clic = Mouse.current != null && Mouse.current.leftButton.wasPressedThisFrame;
            if (!Application.isEditor || clic)
            {
                Cursor.lockState = CursorLockMode.Locked;
                Cursor.visible = false;
            }
        }

        void LiberarCursor()
        {
            Cursor.lockState = CursorLockMode.None;
            Cursor.visible = true;
        }

        void Desactivar()
        {
            Activo = false;
            LiberarCursor();
            if (_seguimientoCabeza != null) _seguimientoCabeza.enabled = true;
            foreach (var go in soloVR) if (go != null) go.SetActive(true);
            _mover.Disable(); _mirar.Disable(); _agachar.Disable();
        }

        void OnGUI()
        {
            if (!Activo || !mostrarMira || Cursor.lockState != CursorLockMode.Locked) return;
            // Mira provisional hasta que exista el HUD.
            float x = Screen.width * 0.5f, y = Screen.height * 0.5f;
            var blanco = Texture2D.whiteTexture;
            GUI.color = new Color(0.09f, 0.21f, 0.16f, 0.9f);
            GUI.DrawTexture(new Rect(x - 4, y - 4, 8, 8), blanco);
            GUI.color = Color.white;
            GUI.DrawTexture(new Rect(x - 2, y - 2, 4, 4), blanco);
        }
    }
}
