using System.Collections.Generic;
using System.Text.RegularExpressions;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;
using URBIS.Incendio;
using URBIS.Menus;
using URBIS.Sesion;

namespace URBIS.HUD
{
    /// <summary>
    /// HUD de la simulación (bocetos aprobados en 03_Diseno_UX / Claude Design):
    ///  1 Subtítulos · 2 Aviso de emergencia · 3 Panel de decisión · 4 Pista · 5 Indicador de dirección
    ///  6 Retroalimentación · 8 Estado y pausa. El resaltado de objetos (7) lo hace AccionCheckpoint y el minimapa, Minimapa.
    /// En Evaluación se retiran pista, indicador y retroalimentación; subtítulos y avisos siguen siempre.
    /// Solo lee del GestorSesion: no decide nada del guion.
    /// </summary>
    public class HudUrbis : MonoBehaviour
    {
        [Header("Fuentes")]
        public GestorSesion gestor;
        public ObjetivosRuta objetivos;
        public FocoIncendio foco;
        public AlarmaIncendio alarma;

        [Header("Raíces")]
        public GameObject raizVista;
        public GameObject minimapaPC;

        [Header("8 · Estado")]
        public Text estadoTexto;
        public Text ayudaTexto;

        [Header("2 · Aviso")]
        public GameObject aviso;
        public Image avisoIcono;
        public Text avisoTitulo;
        public Text avisoDetalle;
        public Sprite iconoFuego;
        public Sprite iconoAlarma;

        [Header("5 · Indicador de dirección")]
        public RectTransform indicador;
        public RectTransform indicadorFlecha;
        public Text indicadorTexto;
        public float anguloIndicador = 40f;

        [Header("6 · Retroalimentación")]
        public GameObject retro;
        public Text retroTexto;

        [Header("1 · Subtítulos")]
        public GameObject subtitulos;
        public Text subtituloSonido;
        public Text subtituloLinea;
        public string sonidoHumo = "[chisporroteo junto a la mesa]";
        [Tooltip("Subtítulo continuo mientras el fuego está cerca, con la dirección desde la que suena (accesibilidad auditiva).")]
        public string sonidoFuego = "[fuego crepitando]";
        public float distanciaSonidoFuego = 12f;

        [Header("3 · Panel de decisión")]
        public GameObject panelDecision;
        public Text decisionEtiqueta;
        public Text decisionConsigna;
        public RectTransform decisionOpciones;
        public Button plantillaOpcion;
        public GameObject decisionPista;
        public Text decisionPistaTexto;
        public Text decisionAyuda;
        [Tooltip("Checkpoints que se resuelven solo con una acción en el escenario: el panel muestra la consigna sin botones.")]
        public List<string> estadosSoloAccion = new List<string> { "C00" };
        [Tooltip("Opciones (estado/opción) que solo se producen en el escenario y no se muestran como botón.")]
        public List<string> opcionesOcultas = new List<string> { "C04/error" };
        [Tooltip("Checkpoints cuyas opciones aparecen solo al llegar a su objetivo (ObjetivosRuta). Mientras tanto, el panel indica a dónde ir.")]
        public List<string> estadosConLlegada = new List<string> { "C09" };
        [Tooltip("Distancia al objetivo (m) que cuenta como llegada.")]
        public float radioLlegada = 6f;

        bool _esperandoLlegada;

        struct Linea { public string hablante, texto; public float segundos; }

        readonly Queue<Linea> _dialogos = new Queue<Linea>();
        float _restanteLinea, _restanteSonido, _restanteRetro;
        readonly List<Button> _botones = new List<Button>();
        readonly List<string> _idsBotones = new List<string>();
        readonly Dictionary<Text, (int tamano, Color color)> _baseTextos = new Dictionary<Text, (int, Color)>();
        Preferencias _prefs = new Preferencias();
        Transform _cabeza;
        EtapaFuego _ultimaEtapa = EtapaFuego.Apagado;

        static readonly Regex Dialogo = new Regex(@"([\p{L}][\p{L} ]{1,30}):\s*«([^»]+)»");

        void Awake()
        {
            if (gestor == null) gestor = FindAnyObjectByType<GestorSesion>();
            if (objetivos == null) objetivos = FindAnyObjectByType<ObjetivosRuta>();
            if (foco == null && gestor != null) foco = gestor.foco;
            if (alarma == null && gestor != null) alarma = gestor.alarma;
            foreach (var t in GetComponentsInChildren<Text>(true)) _baseTextos[t] = (t.fontSize, t.color);
            if (plantillaOpcion != null) plantillaOpcion.gameObject.SetActive(false);
        }

        void OnEnable()
        {
            if (gestor != null)
            {
                gestor.EstadoCambiado += AlCambiarEstado;
                gestor.OpcionElegida += AlElegir;
                gestor.PreferenciasCambiadas += AplicarPreferencias;
            }
            if (alarma != null) alarma.alActivar.AddListener(AlActivarAlarma);
            if (foco != null) foco.alCambiarEtapa.AddListener(AlCambiarEtapa);
        }

        void OnDisable()
        {
            if (gestor != null)
            {
                gestor.EstadoCambiado -= AlCambiarEstado;
                gestor.OpcionElegida -= AlElegir;
                gestor.PreferenciasCambiadas -= AplicarPreferencias;
            }
            if (alarma != null) alarma.alActivar.RemoveListener(AlActivarAlarma);
            if (foco != null) foco.alCambiarEtapa.RemoveListener(AlCambiarEtapa);
        }

        void Start()
        {
            if (gestor != null) AplicarPreferencias(gestor.Preferencias);
            if (gestor != null && gestor.EstadoActual != null) AlCambiarEstado(gestor.EstadoActual, gestor.Motor.OpcionesDelUsuario);
            Ocultar(retro); Ocultar(aviso); Ocultar(subtitulos);
            if (indicador != null) indicador.gameObject.SetActive(false);
        }

        // ---------------------------------------------------------------- eventos de la sesión

        void AlCambiarEstado(EstadoFlujo estado, IReadOnlyList<Opcion> opciones)
        {
            if (estado == null) return;
            ActualizarEstado(estado);
            ConstruirPanel(estado, opciones);
            // También se notifica al cambiar una condición sin cambiar de checkpoint: solo un checkpoint nuevo toca los subtítulos.
            if (gestor.EnCurso && estado == _ultimoEstado) return;
            _ultimoEstado = gestor.EnCurso ? estado : null; // al volver al menú, el mismo checkpoint vuelve a contar como nuevo
            // Las líneas pendientes del checkpoint anterior se descartan: el texto siempre corresponde a lo que pasa ahora.
            _dialogos.Clear();
            _restanteLinea = 0f;
            if (gestor.EnCurso && !string.IsNullOrWhiteSpace(estado.Dialogo)) EncolarDialogo(estado.Dialogo);
        }

        EstadoFlujo _ultimoEstado;

        void AlElegir(ResultadoEleccion r)
        {
            if (!gestor.MuestraPistas || string.IsNullOrWhiteSpace(r.Feedback) || retro == null) return;
            retroTexto.text = r.Feedback;
            _restanteRetro = Mathf.Clamp(2.5f + r.Feedback.Length * 0.04f, 4f, 7f);
            retro.SetActive(true);
        }

        void AlActivarAlarma()
        {
            if (alarma != null && !string.IsNullOrEmpty(alarma.subtitulo)) Sonido(alarma.subtitulo);
        }

        void AlCambiarEtapa(EtapaFuego etapa)
        {
            if (etapa == EtapaFuego.Humo && _ultimaEtapa == EtapaFuego.Apagado) Sonido(sonidoHumo, foco.transform);
            _ultimaEtapa = etapa;
        }

        /// <summary>Subtítulo de sonido entre corchetes (ej. "[descarga del extintor]").
        /// Con <paramref name="origen"/> añade desde dónde suena (a tu izquierda, detrás de ti…).</summary>
        public void Sonido(string texto, Transform origen = null)
        {
            if (subtituloSonido == null) return;
            _textoSonido = texto;
            _origenSonido = origen;
            _restanteSonido = 4f;
        }

        string _textoSonido;
        Transform _origenSonido;

        /// <summary>"a tu izquierda · 4 m" respecto a la cabeza del jugador.</summary>
        string Direccion(Vector3 punto)
        {
            if (_cabeza == null) return "";
            Vector3 hacia = punto - _cabeza.position; hacia.y = 0f;
            Vector3 adelante = _cabeza.forward; adelante.y = 0f;
            float a = Vector3.SignedAngle(adelante, hacia, Vector3.up);
            string lado = Mathf.Abs(a) < 35f ? "delante de ti" : Mathf.Abs(a) > 145f ? "detrás de ti" : a > 0f ? "a tu derecha" : "a tu izquierda";
            return $"{lado} · {Mathf.RoundToInt(hacia.magnitude)} m";
        }

        // ---------------------------------------------------------------- tutorial de orientación

        System.Action<int> _alPulsarTutorial;

        /// <summary>Usa el panel de decisión para un paso del tutorial (sin sesión en curso).</summary>
        public void MostrarTutorial(string etiqueta, string consigna, string ayuda, string[] botones, System.Action<int> alPulsar)
        {
            if (panelDecision == null) return;
            _alPulsarTutorial = alPulsar;
            if (estadoTexto != null) estadoTexto.text = "Orientación · Aula G402";
            if (decisionEtiqueta != null) decisionEtiqueta.text = etiqueta;
            if (decisionConsigna != null) decisionConsigna.text = consigna;
            if (decisionPista != null) decisionPista.SetActive(false);
            _idsBotones.Clear();
            for (int i = 0; i < botones.Length; i++)
            {
                var b = Boton(i);
                EtiquetaDe(b).text = botones[i];
                var numero = b.transform.Find("Numero/Texto");
                if (numero != null) numero.GetComponent<Text>().text = (i + 1).ToString();
                int indice = i;
                b.onClick.RemoveAllListeners();
                b.onClick.AddListener(() => _alPulsarTutorial?.Invoke(indice));
                b.gameObject.SetActive(true);
                _idsBotones.Add(botones[i]);
            }
            for (int i = botones.Length; i < _botones.Count; i++) _botones[i].gameObject.SetActive(false);
            if (decisionAyuda != null) decisionAyuda.text = ayuda;
            panelDecision.SetActive(true);
            AplicarPreferencias(_prefs);
        }

        public void OcultarTutorial()
        {
            _alPulsarTutorial = null;
            _idsBotones.Clear();
            if (panelDecision != null) panelDecision.SetActive(false);
        }

        /// <summary>Mensaje breve en la tarjeta de retroalimentación (indicaciones del escenario, ej. el extintor).</summary>
        public void MostrarIndicacion(string texto, float segundos = 4f)
        {
            if (retro == null || string.IsNullOrWhiteSpace(texto)) return;
            retroTexto.text = texto;
            _restanteRetro = segundos;
            retro.SetActive(true);
        }

        /// <summary>Reemplaza la línea de ayuda del panel de decisión (null = la de siempre).</summary>
        public void FijarAyuda(string texto)
        {
            _ayudaFija = texto;
            if (decisionAyuda != null && texto != null) decisionAyuda.text = texto;
            else if (gestor != null && gestor.EstadoActual != null) ConstruirPanel(gestor.EstadoActual, gestor.Motor.OpcionesDelUsuario);
        }

        string _ayudaFija;
        float _yIndicador = float.NaN;

        void EncolarDialogo(string dialogo)
        {
            var ms = Dialogo.Matches(dialogo);
            if (ms.Count == 0)
            {
                _dialogos.Enqueue(new Linea { texto = dialogo.Trim(), segundos = Duracion(dialogo) });
                return;
            }
            foreach (Match m in ms)
                _dialogos.Enqueue(new Linea { hablante = m.Groups[1].Value.Trim(), texto = m.Groups[2].Value.Trim(), segundos = Duracion(m.Groups[2].Value) });
        }

        static float Duracion(string t) => Mathf.Clamp(2.5f + t.Length * 0.055f, 3f, 9f);

        // ---------------------------------------------------------------- construcción

        void ActualizarEstado(EstadoFlujo estado)
        {
            if (estadoTexto != null)
            {
                string modo = gestor.Modo == ModoSesion.Evaluacion ? "Evaluación" : "Aprendizaje";
                estadoTexto.text = $"{modo} · {LugarCorto(estado.Lugar)}";
                _segundoMostrado = -1; // en Evaluación el siguiente frame vuelve a añadir el tiempo
            }
            if (ayudaTexto != null)
                ayudaTexto.text = Plataforma.EsVR
                    ? "Pausa: botón Menú · Mapa: acerca la muñeca"
                    : "Pausa: Esc · Mapa: M";
        }

        static string LugarCorto(string lugar)
        {
            if (string.IsNullOrEmpty(lugar)) return "";
            int coma = lugar.IndexOf(',');
            string s = coma > 0 && coma + 1 < lugar.Length ? lugar.Substring(coma + 1).Trim() : lugar;
            return s.Length > 0 ? char.ToUpper(s[0]) + s.Substring(1) : s;
        }

        void ConstruirPanel(EstadoFlujo estado, IReadOnlyList<Opcion> opciones)
        {
            if (panelDecision == null) return;
            bool aprendizaje = gestor.MuestraPistas;

            if (decisionEtiqueta != null)
            {
                string nombre = null;
                if (estado.Decision != null)
                    foreach (var d in gestor.Motor.Flujo.Decisiones) if (d.Key == estado.Decision) nombre = d.Value;
                decisionEtiqueta.text = !aprendizaje ? "ELIGE"
                    : nombre != null ? "DECISIÓN · " + nombre.ToUpperInvariant() : "ORIENTACIÓN";
            }
            if (decisionConsigna != null) decisionConsigna.text = estado.Consigna;

            bool soloAccion = estadosSoloAccion.Contains(estado.Id);
            var destino = estadosConLlegada.Contains(estado.Id) && objetivos != null ? objetivos.Actual : null;
            if (_cabeza == null && Camera.main != null) _cabeza = Camera.main.transform;
            _esperandoLlegada = destino != null && _cabeza != null && !ObjetivosRuta.Llego(_cabeza.position, destino, radioLlegada);
            if (_esperandoLlegada) soloAccion = true;
            _idsBotones.Clear();
            int n = 0;
            if (!soloAccion && opciones != null)
                foreach (var o in opciones)
                {
                    if (opcionesOcultas.Contains(estado.Id + "/" + o.Id)) continue;
                    var b = Boton(n);
                    EtiquetaDe(b).text = o.Texto;
                    var numero = b.transform.Find("Numero/Texto");
                    if (numero != null) numero.GetComponent<Text>().text = (n + 1).ToString();
                    string id = o.Id;
                    b.onClick.RemoveAllListeners();
                    b.onClick.AddListener(() => gestor.Elegir(id));
                    b.gameObject.SetActive(true);
                    _idsBotones.Add(id);
                    n++;
                }
            for (int i = n; i < _botones.Count; i++) _botones[i].gameObject.SetActive(false);

            bool pista = aprendizaje && !string.IsNullOrWhiteSpace(estado.Pista);
            if (decisionPista != null) decisionPista.SetActive(pista);
            if (pista && decisionPistaTexto != null) decisionPistaTexto.text = "<b>Pista.</b> " + estado.Pista;

            if (decisionAyuda != null)
                decisionAyuda.text = soloAccion
                    ? "Hazlo en el escenario · " + Plataforma.BotonInteractuar
                    : Plataforma.EsVR ? "Apunta y pulsa el gatillo" : (n > 0 ? $"Teclas 1 a {n} o clic" : "");
            if (decisionAyuda != null && _ayudaFija != null) decisionAyuda.text = _ayudaFija;
            if (decisionAyuda != null && _esperandoLlegada) decisionAyuda.text = "Dirígete a: " + destino.nombre;

            panelDecision.SetActive(gestor.EnCurso && (n > 0 || soloAccion));
            AplicarPreferencias(_prefs);
        }

        Button Boton(int i)
        {
            while (_botones.Count <= i)
            {
                var b = Instantiate(plantillaOpcion, decisionOpciones);
                b.name = "Opcion" + (_botones.Count + 1);
                foreach (var t in b.GetComponentsInChildren<Text>(true))
                    if (!_baseTextos.ContainsKey(t)) _baseTextos[t] = (t.fontSize, t.color);
                _botones.Add(b);
            }
            return _botones[i];
        }

        /// <summary>El texto de la opción ("Etiqueta"); el primer Text del botón es el número.</summary>
        static Text EtiquetaDe(Button b)
        {
            Text ultimo = null;
            foreach (var t in b.GetComponentsInChildren<Text>(true))
            {
                if (t.name == "Etiqueta") return t;
                ultimo = t;
            }
            return ultimo;
        }

        // ---------------------------------------------------------------- cada frame

        void Update()
        {
            if (gestor == null) return;
            if (_alPulsarTutorial != null)
            {
                // Tutorial: solo el panel con su paso; nada del guion (aviso, indicador, subtítulos).
                if (raizVista != null && !raizVista.activeSelf) raizVista.SetActive(true);
                if (minimapaPC != null) minimapaPC.SetActive(!Plataforma.EsVR);
                if (_cabeza == null && Camera.main != null) _cabeza = Camera.main.transform;
                TeclasNumericas();
                return;
            }
            bool enCurso = gestor.EnCurso;
            bool menuAbierto = gestor.Pausada && !gestor.PausaSilenciosa;
            bool visible = enCurso && !menuAbierto;
            if (raizVista != null && raizVista.activeSelf != visible) raizVista.SetActive(visible);
            if (minimapaPC != null) minimapaPC.SetActive(!Plataforma.EsVR);
            if (panelDecision != null && panelDecision.activeSelf && (!visible || gestor.PausaSilenciosa)) panelDecision.SetActive(false);
            else if (panelDecision != null && !panelDecision.activeSelf && visible && !gestor.Pausada
                     && gestor.EstadoActual != null && (_idsBotones.Count > 0 || _esperandoLlegada || estadosSoloAccion.Contains(gestor.EstadoActual.Id)))
                panelDecision.SetActive(true);
            if (!visible) return;

            float dt = gestor.Pausada ? 0f : Time.deltaTime;
            if (_esperandoLlegada && _cabeza != null && gestor.EstadoActual != null
                && ObjetivosRuta.Llego(_cabeza.position, objetivos.Actual, radioLlegada))
                ConstruirPanel(gestor.EstadoActual, gestor.Motor.OpcionesDelUsuario);
            ActualizarSubtitulos(dt);
            ActualizarTiempo();
            ActualizarAviso();
            ActualizarIndicador();

            if (retro != null && retro.activeSelf && (_restanteRetro -= dt) <= 0f) retro.SetActive(false);
            TeclasNumericas();
        }

        void ActualizarSubtitulos(float dt)
        {
            if (subtitulos == null) return;
            if (_restanteLinea > 0f) _restanteLinea -= dt;
            if (_restanteLinea <= 0f && _dialogos.Count > 0)
            {
                var l = _dialogos.Dequeue();
                subtituloLinea.text = string.IsNullOrEmpty(l.hablante) ? l.texto : $"<b><color=#C4E2CB>{l.hablante}:</color></b> {l.texto}";
                _restanteLinea = l.segundos;
            }
            if (_restanteSonido > 0f) _restanteSonido -= dt;

            bool linea = _restanteLinea > 0f;
            bool sonido = _restanteSonido > 0f;
            if (sonido)
                subtituloSonido.text = _origenSonido != null ? $"{_textoSonido}  {Direccion(_origenSonido.position)}" : _textoSonido;
            else if (foco != null && foco.Encendido && _cabeza != null
                     && (foco.transform.position - _cabeza.position).sqrMagnitude < distanciaSonidoFuego * distanciaSonidoFuego)
            {
                // Mientras el fuego suena cerca, el subtítulo indica siempre desde dónde (no solo al aparecer).
                subtituloSonido.text = $"{sonidoFuego}  {Direccion(foco.transform.position)}";
                sonido = true;
            }
            subtituloLinea.gameObject.SetActive(linea);
            subtituloSonido.gameObject.SetActive(sonido);
            subtitulos.SetActive(_prefs.subtitulos && (linea || sonido));
        }

        int _segundoMostrado = -1;

        /// <summary>En Evaluación el tiempo activo (sin pausas) se ve en la barra de estado.</summary>
        void ActualizarTiempo()
        {
            if (estadoTexto == null || gestor.Modo != ModoSesion.Evaluacion || gestor.EstadoActual == null) return;
            int s = (int)gestor.TiempoActivo.TotalSeconds;
            if (s == _segundoMostrado) return;
            _segundoMostrado = s;
            estadoTexto.text = $"Evaluación · {LugarCorto(gestor.EstadoActual.Lugar)} · Tiempo {s / 60:00}:{s % 60:00}";
        }

        void ActualizarAviso()
        {
            if (aviso == null) return;
            string titulo = null, detalle = null; Sprite icono = iconoFuego;
            if (alarma != null && alarma.Activa) { titulo = "Alarma de incendio"; detalle = "Evacuación en curso"; icono = iconoAlarma; }
            else if (foco != null && foco.Encendido)
            {
                if (foco.Etapa == EtapaFuego.FuegoGrande) { titulo = "El fuego está creciendo"; detalle = "Retírate hacia la salida"; }
                else if (foco.Etapa == EtapaFuego.Humo) { titulo = "Humo junto a una mesa"; detalle = "La salida sigue libre"; }
                else { titulo = "Fuego junto a una mesa"; detalle = "Mantén libre tu salida"; }
            }
            if (gestor.Motor.Cerrada) titulo = null;
            bool ver = titulo != null;
            if (aviso.activeSelf != ver) aviso.SetActive(ver);
            if (!ver) return;
            avisoTitulo.text = titulo;
            avisoDetalle.text = detalle;
            if (avisoIcono != null && icono != null) avisoIcono.sprite = icono;
        }

        void ActualizarIndicador()
        {
            if (indicador == null) return;
            var obj = gestor.MuestraPistas && objetivos != null ? objetivos.Actual : null;
            if (_cabeza == null && Camera.main != null) _cabeza = Camera.main.transform;
            if (obj == null || _cabeza == null) { indicador.gameObject.SetActive(false); return; }

            Vector3 haciaObj = objetivos.SiguientePunto(_cabeza.position, obj) - _cabeza.position; haciaObj.y = 0f;
            Vector3 adelante = _cabeza.forward; adelante.y = 0f;
            float angulo = Vector3.SignedAngle(adelante, haciaObj, Vector3.up);
            bool ver = Mathf.Abs(angulo) > anguloIndicador && haciaObj.magnitude > 0.8f;
            indicador.gameObject.SetActive(ver);
            if (!ver) return;

            bool derecha = angulo > 0f;
            var padre = (RectTransform)indicador.parent;
            float x = padre.rect.width * 0.5f - indicador.rect.width * 0.5f - 24f;
            if (float.IsNaN(_yIndicador)) _yIndicador = indicador.anchoredPosition.y;
            // En PC el panel de decisión ocupa el centro del borde derecho: el indicador baja para no quedar encima.
            bool chocaConPanel = derecha && !Plataforma.EsVR && panelDecision != null && panelDecision.activeInHierarchy;
            float y = chocaConPanel ? -padre.rect.height * 0.5f + 190f : _yIndicador;
            indicador.anchoredPosition = new Vector2(derecha ? x : -x, y);
            if (indicadorFlecha != null) indicadorFlecha.localEulerAngles = new Vector3(0, 0, derecha ? 0f : 180f);
            string lado = Mathf.Abs(angulo) > 150f ? "detrás de ti" : derecha ? "a tu derecha" : "a tu izquierda";
            indicadorTexto.text = $"{obj.nombre} {lado}";
        }

        void TeclasNumericas()
        {
            if (Plataforma.EsVR || Keyboard.current == null || panelDecision == null || !panelDecision.activeSelf || gestor.Pausada) return;
            var kb = Keyboard.current;
            for (int i = 0; i < _idsBotones.Count && i < 9; i++)
            {
                var tecla = kb[(Key)((int)Key.Digit1 + i)];
                var numpad = kb[(Key)((int)Key.Numpad1 + i)];
                if ((tecla != null && tecla.wasPressedThisFrame) || (numpad != null && numpad.wasPressedThisFrame))
                {
                    if (_alPulsarTutorial != null) _alPulsarTutorial(i);
                    else gestor.Elegir(_idsBotones[i]);
                    return;
                }
            }
        }

        // ---------------------------------------------------------------- accesibilidad

        void AplicarPreferencias(Preferencias p)
        {
            _prefs = p ?? new Preferencias();
            foreach (var kv in _baseTextos)
            {
                if (kv.Key == null) continue;
                kv.Key.fontSize = _prefs.textoGrande ? Mathf.RoundToInt(kv.Value.tamano * 1.14f) : kv.Value.tamano;
                kv.Key.color = _prefs.contraste ? (kv.Value.color.grayscale > 0.45f ? Color.white : Color.black) : kv.Value.color;
            }
        }

        static void Ocultar(GameObject go) { if (go != null) go.SetActive(false); }
    }
}
