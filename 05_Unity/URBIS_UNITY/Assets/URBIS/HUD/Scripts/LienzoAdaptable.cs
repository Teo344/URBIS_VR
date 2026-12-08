using System.Collections;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.XR.Interaction.Toolkit.UI;

namespace URBIS.HUD
{
    /// <summary>
    /// Un mismo Canvas para las dos plataformas:
    ///  · Computadora: Screen Space Overlay con Canvas Scaler (resolución de referencia de diseño).
    ///  · Visor: World Space, con raycaster para los rayos de los mandos, en uno de tres modos:
    ///      Vista   → acompaña a la cabeza con retraso suave (subtítulos, avisos, estado).
    ///      Anclado → se coloca delante y se queda quieto; solo se recoloca si el usuario se aleja o gira mucho
    ///                (panel de decisión, mapa completo, menú).
    ///      Muneca  → va sobre el mando izquierdo (minimapa).
    /// </summary>
    [RequireComponent(typeof(Canvas))]
    public class LienzoAdaptable : MonoBehaviour
    {
        public enum ModoVR { Vista, Anclado, Muneca }

        [Header("Computadora")]
        public Vector2 referenciaPC = new Vector2(1280, 720);
        [Range(0, 1)] public float ajustePC = 0.5f;
        public int ordenPC;
        [Tooltip("Canvas Scaler en modo Expand (lo que pide el menú) en vez de Match.")]
        public bool expandirPC;
        public bool soloVR;

        [Header("Visor")]
        public ModoVR modoVR = ModoVR.Vista;
        public bool soloPC;
        [Tooltip("Tamaño del lienzo en unidades de UI cuando está en el mundo.")]
        public Vector2 tamanoVR = new Vector2(1000, 620);
        [Tooltip("Metros por unidad de UI (0.0015 → 1000 unidades = 1,5 m).")]
        public float escalaVR = 0.0015f;
        public float distancia = 1.6f;
        [Tooltip("Desplazamiento vertical respecto a los ojos (m). Negativo = más abajo.")]
        public float alturaRelativa = -0.05f;
        [Tooltip("Anclado: se recoloca si el usuario gira más de este ángulo…")]
        public float anguloMaximo = 60f;
        [Tooltip("…o se aleja más de esta distancia (m).")]
        public float distanciaMaxima = 2.6f;
        [Header("Muñeca")]
        public Transform muneca;
        public Vector3 posicionMuneca = new Vector3(0f, 0.02f, -0.11f);
        public Vector3 rotacionMuneca = new Vector3(90f, 0f, 0f);
        [Tooltip("Paneles anclados a un borde en PC que en el visor deben ir centrados en su lienzo.")]
        public RectTransform[] centrarEnVR;

        public bool EnVR { get; private set; }
        public bool Configurado { get; private set; }

        Canvas _canvas;
        Transform _cabeza;
        Vector3 _objetivoPos;
        Quaternion _objetivoRot;
        bool _moviendo;

        IEnumerator Start()
        {
            yield return null; // Plataforma necesita un frame para detectar el simulador XR
            Configurar(Plataforma.EsVR);
        }

        public void Configurar(bool vr)
        {
            EnVR = vr;
            _canvas = GetComponent<Canvas>();
            var rt = (RectTransform)transform;
            var escalador = GetComponent<CanvasScaler>();
            var raycasterPC = GetComponent<GraphicRaycaster>();
            var raycasterVR = GetComponent<TrackedDeviceGraphicRaycaster>();

            if ((soloVR && !vr) || (soloPC && vr))
            {
                gameObject.SetActive(false);
                return;
            }

            if (!vr)
            {
                _canvas.renderMode = RenderMode.ScreenSpaceOverlay;
                _canvas.sortingOrder = ordenPC;
                if (escalador != null)
                {
                    escalador.enabled = true;
                    escalador.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
                    escalador.referenceResolution = referenciaPC;
                    escalador.screenMatchMode = expandirPC ? CanvasScaler.ScreenMatchMode.Expand : CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
                    escalador.matchWidthOrHeight = ajustePC;
                }
                if (raycasterPC != null) raycasterPC.enabled = true;
                if (raycasterVR != null) raycasterVR.enabled = false;
            }
            else
            {
                _canvas.renderMode = RenderMode.WorldSpace;
                _canvas.worldCamera = Camera.main;
                if (escalador != null)
                {
                    escalador.uiScaleMode = CanvasScaler.ScaleMode.ConstantPixelSize;
                    escalador.dynamicPixelsPerUnit = 3f;
                }
                if (raycasterPC != null) raycasterPC.enabled = false;
                if (raycasterVR == null) raycasterVR = gameObject.AddComponent<TrackedDeviceGraphicRaycaster>();
                raycasterVR.enabled = true;
                rt.sizeDelta = tamanoVR;
                rt.localScale = Vector3.one * escalaVR;
                if (centrarEnVR != null)
                    foreach (var r in centrarEnVR)
                    {
                        if (r == null) continue;
                        r.anchorMin = r.anchorMax = r.pivot = new Vector2(0.5f, 0.5f);
                        r.anchoredPosition = Vector2.zero;
                    }

                if (modoVR == ModoVR.Muneca)
                {
                    if (muneca == null)
                    {
                        var izq = GameObject.Find("Left Controller");
                        if (izq != null) muneca = izq.transform;
                    }
                    if (muneca != null)
                    {
                        transform.SetParent(muneca, false);
                        transform.localPosition = posicionMuneca;
                        transform.localRotation = Quaternion.Euler(rotacionMuneca);
                    }
                }
                else
                {
                    transform.SetParent(null, true);
                    Recolocar(inmediato: true);
                }
            }
            Configurado = true;
        }

        /// <summary>Coloca el lienzo delante de la cabeza (útil al abrir un panel anclado).</summary>
        public void Recolocar(bool inmediato = false)
        {
            if (!EnVR || modoVR == ModoVR.Muneca) return;
            if (!Cabeza()) return;
            CalcularObjetivo();
            if (inmediato)
            {
                transform.SetPositionAndRotation(_objetivoPos, _objetivoRot);
                _moviendo = false;
            }
            else _moviendo = true;
        }

        void OnEnable()
        {
            if (Configurado && EnVR && modoVR == ModoVR.Anclado) Recolocar(inmediato: true);
        }

        void LateUpdate()
        {
            if (!EnVR || modoVR == ModoVR.Muneca || !Cabeza()) return;

            Vector3 alLienzo = transform.position - _cabeza.position;
            Vector3 adelante = Plano(_cabeza.forward);
            float angulo = Vector3.Angle(Plano(alLienzo), adelante);

            if (modoVR == ModoVR.Vista)
            {
                if (angulo > 18f || Mathf.Abs(alLienzo.magnitude - distancia) > 0.35f) _moviendo = true;
                if (_moviendo) CalcularObjetivo();
            }
            else if (!_moviendo && (angulo > anguloMaximo || alLienzo.magnitude > distanciaMaxima))
            {
                CalcularObjetivo();
                _moviendo = true;
            }

            if (!_moviendo) return;
            float t = 1f - Mathf.Exp(-Time.unscaledDeltaTime * (modoVR == ModoVR.Vista ? 4f : 3f));
            transform.position = Vector3.Lerp(transform.position, _objetivoPos, t);
            transform.rotation = Quaternion.Slerp(transform.rotation, _objetivoRot, t);
            if ((transform.position - _objetivoPos).sqrMagnitude < 0.0004f) _moviendo = false;
        }

        void CalcularObjetivo()
        {
            Vector3 adelante = Plano(_cabeza.forward);
            if (adelante.sqrMagnitude < 0.01f) adelante = Plano(_cabeza.up);
            _objetivoPos = _cabeza.position + adelante.normalized * distancia + Vector3.up * alturaRelativa;
            // El lado legible de un Canvas mira hacia -Z: su forward apunta lejos del usuario.
            _objetivoRot = Quaternion.LookRotation(_objetivoPos - _cabeza.position, Vector3.up);
        }

        bool Cabeza()
        {
            if (_cabeza == null && Camera.main != null) _cabeza = Camera.main.transform;
            return _cabeza != null;
        }

        static Vector3 Plano(Vector3 v) { v.y = 0f; return v.sqrMagnitude > 1e-6f ? v.normalized : Vector3.forward; }
    }
}
