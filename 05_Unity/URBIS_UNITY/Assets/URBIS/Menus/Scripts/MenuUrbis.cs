using System;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace URBIS.Menus
{
    public enum Modo { Aprendizaje, Evaluacion }
    public enum Pantalla { Inicio, Controles, Accesibilidad, Pausa, Resultados }
    public enum Balance { SinRegistro, Acierto, PorRevisar, NoAplicaba }

    [Serializable]
    public class Preferencias
    {
        public bool subtitulos = true, contraste, textoGrande, sentado, unaMano, vineta, vibracion = true;
        public int ajusteAlturaCm;
        [Tooltip("Práctica supervisada con extintor (rol formado y autorizado). Habilita la rama C04 del guion.")]
        public bool practicaExtintor;
    }

    public class MenuUrbis : MonoBehaviour
    {
        [SerializeField] GameObject[] paneles;
        public UnityEvent<Modo> alIniciar;
        public UnityEvent alPracticar, alReanudar, alSalirAlInicio;
        public UnityEvent<Preferencias> alCambiarPreferencias;
        public Modo ModoActual { get; private set; }
        public Preferencias Ajustes { get; private set; } = new Preferencias();

        GameObject[] vistas;
        Pantalla origen = Pantalla.Inicio;
        Pantalla actual;
        readonly Balance[] decisiones = new Balance[8];
        readonly string[] explicaciones = new string[8];
        int detalle = -1;
        string duracion = "Sin registro";

        void Awake()
        {
            vistas = new GameObject[paneles.Length];
            for (int i = 0; i < paneles.Length; i++)
            {
                vistas[i] = Instantiate(paneles[i], transform, false);
                foreach (Button b in vistas[i].GetComponentsInChildren<Button>(true))
                {
                    string accion = b.gameObject.name;
                    b.onClick.AddListener(() => Pulsar(accion));
                }
            }
            MostrarInicio();
        }

        void Mostrar(Pantalla pantalla)
        {
            actual = pantalla;
            for (int i = 0; i < vistas.Length; i++)
                vistas[i].SetActive(i == (int)pantalla);
            Actualizar();
            Button primero = vistas[(int)pantalla].GetComponentInChildren<Button>();
            if (primero && EventSystem.current) primero.Select();
        }

        public void MostrarInicio() => Mostrar(Pantalla.Inicio);
        public void MostrarPausa() => Mostrar(Pantalla.Pausa);
        public void MostrarResultados() => Mostrar(Pantalla.Resultados);
        public void Ocultar()
        {
            foreach (GameObject vista in vistas) vista.SetActive(false);
        }

        // El juego entrega el balance de cada decisión según su propia evaluación.
        public void FijarDecision(int numero, Balance balance)
            => FijarDecision(numero, balance, null);

        public void FijarDecision(int numero, Balance balance, string explicacion)
        {
            if (numero < 1 || numero > decisiones.Length)
                throw new ArgumentOutOfRangeException(nameof(numero));
            decisiones[numero - 1] = balance;
            explicaciones[numero - 1] = explicacion;
            if (vistas != null && actual == Pantalla.Resultados) Actualizar();
        }

        public void FijarDuracion(TimeSpan tiempo)
        {
            duracion = $"{(int)tiempo.TotalMinutes} min {tiempo.Seconds:00} s";
            if (vistas != null && actual == Pantalla.Resultados) Actualizar();
        }

        void Pulsar(string accion)
        {
            if (accion.StartsWith("Decision") && int.TryParse(accion.Substring(8), out int numero)
                && numero >= 1 && numero <= decisiones.Length)
            {
                detalle = numero - 1;
                Actualizar();
                return;
            }
            switch (accion)
            {
                case "Aprendizaje": ModoActual = Modo.Aprendizaje; break;
                case "Evaluacion": ModoActual = Modo.Evaluacion; break;
                case "Controles": origen = actual; Mostrar(Pantalla.Controles); return;
                case "Accesibilidad": origen = actual; Mostrar(Pantalla.Accesibilidad); return;
                case "Volver": Mostrar(origen); return;
                case "Inicio": MostrarInicio(); alSalirAlInicio?.Invoke(); return;
                case "Practicar": Ocultar(); alPracticar?.Invoke(); return;
                case "Reanudar": Ocultar(); alReanudar?.Invoke(); return;
                case "RepetirAprendizaje": ModoActual = Modo.Aprendizaje; goto case "Iniciar";
                case "Iniciar":
                    Array.Clear(decisiones, 0, decisiones.Length);
                    Array.Clear(explicaciones, 0, explicaciones.Length);
                    detalle = -1;
                    duracion = "Sin registro";
                    Ocultar(); alIniciar?.Invoke(ModoActual); return;
                case "Subtitulos": Ajustes.subtitulos = !Ajustes.subtitulos; break;
                case "Contraste": Ajustes.contraste = !Ajustes.contraste; break;
                case "Texto": Ajustes.textoGrande = !Ajustes.textoGrande; break;
                case "Sentado": Ajustes.sentado = !Ajustes.sentado; break;
                case "Altura": Ajustes.ajusteAlturaCm = Ajustes.ajusteAlturaCm >= 20 ? -20 : Ajustes.ajusteAlturaCm + 10; break;
                case "UnaMano": Ajustes.unaMano = !Ajustes.unaMano; break;
                case "Vineta": Ajustes.vineta = !Ajustes.vineta; break;
                case "Vibracion": Ajustes.vibracion = !Ajustes.vibracion; break;
                case "PracticaExtintor": Ajustes.practicaExtintor = !Ajustes.practicaExtintor; break;
                default: return;
            }
            Actualizar();
            if (actual == Pantalla.Accesibilidad) alCambiarPreferencias?.Invoke(Ajustes);
        }

        static string Estado(bool activo) => activo ? "Sí" : "No";
        static readonly string[] resultados = { "Sin registro", "Acierto", "Por revisar", "No aplicaba" };

        void Actualizar()
        {
            foreach (TextoMenu campo in vistas[(int)actual].GetComponentsInChildren<TextoMenu>(true))
            {
                string valor = null;
                switch (campo.name)
                {
                    case "Detalle":
                        valor = detalle < 0 ? "Selecciona una decisión para ver su explicación."
                            : $"D{detalle + 1} · " + (string.IsNullOrWhiteSpace(explicaciones[detalle])
                                ? "Sin explicación registrada." : explicaciones[detalle]);
                        break;
                    case "ModoActivo": valor = ModoActual == Modo.Aprendizaje ? "Práctica con pistas · Sin límite de tiempo" : "Sin pistas · Con registro de tiempo"; break;
                    case "ValorAprendizaje": valor = ModoActual == Modo.Aprendizaje ? "●  Aprendizaje" : "○  Aprendizaje"; break;
                    case "ValorEvaluacion": valor = ModoActual == Modo.Evaluacion ? "●  Evaluación" : "○  Evaluación"; break;
                    case "ValorSubtitulos": valor = Estado(Ajustes.subtitulos); break;
                    case "ValorContraste": valor = Estado(Ajustes.contraste); break;
                    case "ValorTexto": valor = Ajustes.textoGrande ? "Grande" : "Normal"; break;
                    case "ValorSentado": valor = Estado(Ajustes.sentado); break;
                    case "ValorAltura": valor = Ajustes.ajusteAlturaCm.ToString("+0;-0;0") + " cm"; break;
                    case "ValorUnaMano": valor = Estado(Ajustes.unaMano); break;
                    case "ValorVineta": valor = Estado(Ajustes.vineta); break;
                    case "ValorVibracion": valor = Estado(Ajustes.vibracion); break;
                    case "ValorPracticaExtintor": valor = Estado(Ajustes.practicaExtintor); break;
                    case "Tiempo": valor = ModoActual == Modo.Aprendizaje ? "Aprendizaje · Sin cronómetro" : "Evaluación · " + duracion; break;
                }
                if (campo.name.StartsWith("Balance") && int.TryParse(campo.name.Substring(7), out int indice) && indice >= 1 && indice <= 8)
                    valor = resultados[(int)decisiones[indice - 1]];
                campo.Aplicar(valor, Ajustes);
            }
        }
    }
}
