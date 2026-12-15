using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;
using URBIS.Sesion;

namespace URBIS.HUD
{
    /// <summary>
    /// Minimapa del piso sobre una imagen cenital fija (Mapa_Piso4.png): no usa una cámara extra, así que es barato en Quest.
    /// Si cambia el edificio: URBIS ▸ HUD ▸ Regenerar imagen del minimapa.
    ///  · Esquina (PC) y muñeca (visor): giran con el jugador (arriba = hacia donde mira).
    ///  · Mapa completo: norte arriba. Se abre con M o acercando la muñeca a la cara; pausa la sesión sin menú.
    ///  · Aprendizaje: ruta punteada hasta el siguiente objetivo y su marca. Evaluación: solo posición y orientación.
    /// </summary>
    public class Minimapa : MonoBehaviour
    {
        [Serializable]
        public class VistaMapa
        {
            public RectTransform mascara;
            public RectTransform contenido;
            public RectTransform jugador;
            public RectTransform marcaObjetivo;
            [Tooltip("Metros de mundo que caben en el ancho de la máscara.")]
            public float metrosVisibles = 14f;
            public bool giraConJugador = true;
            [Tooltip("Tamaño de cada punto de la ruta, en unidades de UI.")]
            public float tamanoPunto = 7f;
            [NonSerialized] public readonly List<Image> puntos = new List<Image>();
        }

        public GestorSesion gestor;
        public ObjetivosRuta objetivos;

        [Header("Imagen del piso")]
        public Texture mapa;
        [Tooltip("Esquina inferior izquierda (x, z) del área que cubre la imagen, en metros de mundo.")]
        public Vector2 mundoMin = new Vector2(-98.4f, -85.5f);   // los escribe URBIS ▸ HUD ▸ Regenerar imagen del minimapa
        [Tooltip("Lado del área cuadrada que cubre la imagen, en metros.")]
        public float ladoMundo = 118f;

        [Header("Vistas")]
        public VistaMapa esquina;
        public VistaMapa muneca;
        public VistaMapa completo;
        public GameObject panelCompleto;
        public Sprite spritePunto;

        [Header("Abrir el mapa completo con visor")]
        [Tooltip("Distancia de la muñeca a la cara para abrir el mapa (m).")]
        public float distanciaMuneca = 0.32f;
        public float segundosMirando = 0.6f;
        public Transform transformMuneca;

        public bool CompletoAbierto => panelCompleto != null && panelCompleto.activeSelf;

        Transform _cabeza;
        float _mirandoMuneca;
        readonly List<Vector3> _tramo = new List<Vector3>();
        InputAction _abrir;

        void Awake()
        {
            if (gestor == null) gestor = FindAnyObjectByType<GestorSesion>();
            if (objetivos == null) objetivos = FindAnyObjectByType<ObjetivosRuta>();
            _abrir = new InputAction("Mapa", InputActionType.Button);
            _abrir.AddBinding("<Keyboard>/m");
            _abrir.AddBinding("<XRController>{LeftHand}/{SecondaryButton}");
            _abrir.performed += _ => Alternar();
            if (panelCompleto != null) panelCompleto.SetActive(false);
        }

        void OnEnable()
        {
            _abrir.Enable();
            if (gestor != null) gestor.PausaCambiada += AlCambiarPausa;
        }

        void OnDisable()
        {
            _abrir.Disable();
            if (gestor != null) gestor.PausaCambiada -= AlCambiarPausa;
        }

        void OnDestroy() => _abrir?.Dispose();

        void AlCambiarPausa(bool pausada)
        {
            // Al reanudar por cualquier vía (Esc, botón Menú) se cierra el mapa.
            if (!pausada && CompletoAbierto) panelCompleto.SetActive(false);
        }

        public void Alternar()
        {
            if (CompletoAbierto) Cerrar(); else Abrir();
        }

        public void Abrir()
        {
            if (gestor == null || !(gestor.EnCurso || gestor.EnTutorial) || CompletoAbierto) return;
            if (gestor.Pausada && !gestor.PausaSilenciosa) return; // el menú de pausa está abierto
            gestor.PausarSinMenu();
            panelCompleto.SetActive(true);
        }

        public void Cerrar()
        {
            if (!CompletoAbierto) return;
            panelCompleto.SetActive(false);
            if (gestor != null && gestor.PausaSilenciosa) gestor.Reanudar();
        }

        void LateUpdate()
        {
            if (_cabeza == null && Camera.main != null) _cabeza = Camera.main.transform;
            if (_cabeza == null || gestor == null) return;

            Vector3 p = _cabeza.position;
            float rumbo = _cabeza.eulerAngles.y;
            var objetivo = gestor.MuestraPistas && objetivos != null ? objetivos.Actual : null;
            if (objetivo != null && objetivo.mostrarRuta) objetivos.TramoHasta(ObjetivosRuta.Pies(p), objetivo, _tramo);
            else _tramo.Clear();

            Actualizar(esquina, p, rumbo, objetivo);
            Actualizar(muneca, p, rumbo, objetivo);
            if (CompletoAbierto) Actualizar(completo, p, rumbo, objetivo);

            DetectarMunecaCerca();
        }

        void Actualizar(VistaMapa v, Vector3 jugador, float rumbo, ObjetivosRuta.Objetivo objetivo)
        {
            if (v == null || v.mascara == null || v.contenido == null || !v.mascara.gameObject.activeInHierarchy) return;

            float ancho = v.mascara.rect.width;
            float lado = ancho * ladoMundo / Mathf.Max(1f, v.metrosVisibles);
            v.contenido.anchorMin = v.contenido.anchorMax = new Vector2(0.5f, 0.5f);
            v.contenido.sizeDelta = new Vector2(lado, lado);

            Vector2 uvJugador = AUv(jugador);
            if (v.giraConJugador)
            {
                // El pivote en la posición del jugador hace que el mapa gire a su alrededor.
                v.contenido.pivot = uvJugador;
                v.contenido.anchoredPosition = Vector2.zero;
                v.contenido.localEulerAngles = new Vector3(0f, 0f, rumbo);
                if (v.jugador != null)
                {
                    v.jugador.anchoredPosition = Vector2.zero;
                    v.jugador.localEulerAngles = Vector3.zero;
                }
            }
            else
            {
                v.contenido.pivot = new Vector2(0.5f, 0.5f);
                v.contenido.anchoredPosition = Vector2.zero;
                v.contenido.localEulerAngles = Vector3.zero;
                if (v.jugador != null)
                {
                    v.jugador.anchorMin = v.jugador.anchorMax = Vector2.zero;
                    v.jugador.anchoredPosition = uvJugador * lado;
                    v.jugador.localEulerAngles = new Vector3(0f, 0f, -rumbo);
                }
            }

            // Marca del objetivo
            if (v.marcaObjetivo != null)
            {
                bool ver = objetivo != null && objetivo.punto != null;
                v.marcaObjetivo.gameObject.SetActive(ver);
                if (ver)
                {
                    v.marcaObjetivo.anchorMin = v.marcaObjetivo.anchorMax = Vector2.zero;
                    v.marcaObjetivo.anchoredPosition = AUv(objetivo.punto.position) * lado;
                    v.marcaObjetivo.localEulerAngles = v.giraConJugador ? new Vector3(0, 0, -rumbo) : Vector3.zero;
                }
            }

            DibujarRuta(v, lado);
        }

        void DibujarRuta(VistaMapa v, float lado)
        {
            float metrosPorPunto = 0.9f;
            int usados = 0;
            for (int i = 0; i + 1 < _tramo.Count; i++)
            {
                Vector3 a = _tramo[i], b = _tramo[i + 1];
                float largo = Vector2.Distance(new Vector2(a.x, a.z), new Vector2(b.x, b.z));
                int n = Mathf.Max(1, Mathf.FloorToInt(largo / metrosPorPunto));
                for (int k = (i == 0 ? 1 : 0); k < n; k++)
                {
                    Vector3 q = Vector3.Lerp(a, b, k / (float)n);
                    var punto = Punto(v, usados++);
                    punto.rectTransform.anchoredPosition = AUv(q) * lado;
                }
            }
            for (int i = usados; i < v.puntos.Count; i++) v.puntos[i].gameObject.SetActive(false);
        }

        Image Punto(VistaMapa v, int i)
        {
            while (v.puntos.Count <= i)
            {
                var go = new GameObject("PuntoRuta", typeof(RectTransform), typeof(Image));
                var img = go.GetComponent<Image>();
                img.sprite = spritePunto;
                img.color = EstiloUrbis.Primario;
                img.raycastTarget = false;
                var rt = img.rectTransform;
                rt.SetParent(v.contenido, false);
                rt.anchorMin = rt.anchorMax = Vector2.zero;
                rt.sizeDelta = Vector2.one * v.tamanoPunto;
                // Bajo la marca del objetivo y la flecha del jugador.
                rt.SetSiblingIndex(1);
                v.puntos.Add(img);
            }
            var p = v.puntos[i];
            p.gameObject.SetActive(true);
            return p;
        }

        Vector2 AUv(Vector3 mundo) => new Vector2((mundo.x - mundoMin.x) / ladoMundo, (mundo.z - mundoMin.y) / ladoMundo);

        void DetectarMunecaCerca()
        {
            if (!Plataforma.EsVR || muneca == null || muneca.mascara == null) return;
            if (transformMuneca == null) transformMuneca = muneca.mascara;
            if (CompletoAbierto || !gestor.Jugable) { _mirandoMuneca = 0f; return; }

            Vector3 haciaMuneca = transformMuneca.position - _cabeza.position;
            bool cerca = haciaMuneca.magnitude < distanciaMuneca;
            // La cara del lienzo mira a -forward; se considera "mirando" si apunta a la cabeza.
            bool deFrente = Vector3.Dot(transformMuneca.forward, haciaMuneca.normalized) > 0.6f;
            _mirandoMuneca = cerca && deFrente ? _mirandoMuneca + Time.unscaledDeltaTime : 0f;
            if (_mirandoMuneca >= segundosMirando) { _mirandoMuneca = 0f; Abrir(); }
        }
    }
}
