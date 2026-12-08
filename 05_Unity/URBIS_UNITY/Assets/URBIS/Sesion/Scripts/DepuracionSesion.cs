using System.Text;
using UnityEngine;
using UnityEngine.InputSystem;

namespace URBIS.Sesion
{
    /// <summary>
    /// SOLO PARA PRUEBAS: panel en pantalla para recorrer el guion sin HUD ni objetos colocados.
    /// Muestra checkpoint, consigna, pista, opciones (clic) y el balance D1–D8.
    /// F1 muestra u oculta el panel. Solo aparece en el editor y en Development Build.
    /// </summary>
    public class DepuracionSesion : MonoBehaviour
    {
        public GestorSesion gestor;
        public bool visible = true;

        Vector2 _scroll;
        string _ultimoFeedback;
        GUIStyle _caja, _titulo, _texto;

        void Awake()
        {
            if (!Application.isEditor && !Debug.isDebugBuild) { enabled = false; return; }
            if (gestor == null) gestor = FindAnyObjectByType<GestorSesion>();
        }

        void OnEnable() { if (gestor != null) gestor.OpcionElegida += Guardar; }
        void OnDisable() { if (gestor != null) gestor.OpcionElegida -= Guardar; }
        void Guardar(ResultadoEleccion r) => _ultimoFeedback = r.Feedback;

        void Update()
        {
            if (Keyboard.current != null && Keyboard.current.f1Key.wasPressedThisFrame) visible = !visible;
        }

        void OnGUI()
        {
            if (!visible || gestor == null || gestor.Motor == null) return;
            _caja ??= new GUIStyle(GUI.skin.box) { alignment = TextAnchor.UpperLeft, padding = new RectOffset(10, 10, 8, 8) };
            _titulo ??= new GUIStyle(GUI.skin.label) { fontSize = 15, fontStyle = FontStyle.Bold, wordWrap = true };
            _texto ??= new GUIStyle(GUI.skin.label) { fontSize = 13, wordWrap = true };

            var m = gestor.Motor;
            GUILayout.BeginArea(new Rect(10, 10, 380, Screen.height - 20), _caja);
            _scroll = GUILayout.BeginScrollView(_scroll);

            GUILayout.Label("SESIÓN · depuración (F1)", _titulo);
            GUILayout.Label($"Modo: {m.Modo} · Tiempo activo: {gestor.TiempoActivo:mm\\:ss}" +
                            (m.Pausada ? " · PAUSA" : "") + (m.Cerrada ? " · CERRADA" : "") +
                            (!m.Activa ? " · sin sesión" : ""), _texto);

            GUILayout.BeginHorizontal();
            if (GUILayout.Button("Iniciar Aprendizaje")) gestor.Iniciar(ModoSesion.Aprendizaje);
            if (GUILayout.Button("Iniciar Evaluación")) gestor.Iniciar(ModoSesion.Evaluacion);
            GUILayout.EndHorizontal();

            if (m.Actual != null && m.Activa)
            {
                var e = m.Actual;
                GUILayout.Space(6);
                GUILayout.Label($"{e.Id} · {e.Lugar}" + (e.Decision != null ? $" · {e.Decision}" : ""), _titulo);
                if (!string.IsNullOrEmpty(e.Dialogo)) GUILayout.Label(e.Dialogo, _texto);
                GUILayout.Label("» " + e.Consigna, _texto);
                if (gestor.MuestraPistas && !string.IsNullOrEmpty(e.Pista)) GUILayout.Label("Pista: " + e.Pista, _texto);

                GUI.enabled = !m.Pausada && !m.Cerrada;
                foreach (var o in m.OpcionesDelUsuario)
                    if (GUILayout.Button($"{o.Id}: {o.Texto}")) gestor.Elegir(o.Id);
                foreach (var o in m.OpcionesDisponibles)
                    if (!o.LaActivaElUsuario && GUILayout.Button($"[evento] {o.Id}: {o.Texto}")) gestor.Elegir(o.Id);
                if (m.PuedeEvacuarYa && GUILayout.Button("» Evacuar ya (retirada anticipada)")) gestor.EvacuarYa();
                GUI.enabled = true;

                if (!m.Cerrada && GUILayout.Button(m.Pausada ? "Reanudar" : "Pausar")) gestor.AlternarPausa();
            }

            if (!string.IsNullOrEmpty(_ultimoFeedback))
            {
                GUILayout.Space(6);
                GUILayout.Label("Última retroalimentación:", _titulo);
                GUILayout.Label(_ultimoFeedback, _texto);
            }

            GUILayout.Space(6);
            GUILayout.Label("Decisiones", _titulo);
            var sb = new StringBuilder();
            foreach (var d in m.Decisiones)
            {
                sb.Append($"{d.Id} {d.Nombre}: {(d.Balance.HasValue ? d.Balance.ToString() : "—")}");
                if (d.Correcciones.Count > 0) sb.Append($" (+{d.Correcciones.Count} corr.)");
                sb.AppendLine();
            }
            GUILayout.Label(sb.ToString(), _texto);

            GUILayout.EndScrollView();
            GUILayout.EndArea();
        }
    }
}
