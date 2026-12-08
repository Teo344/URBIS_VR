using System;
using System.Collections.Generic;
using System.Linq;

namespace URBIS.Sesion
{
    /// <summary>Lo que quedó registrado para una decisión D1–D8.</summary>
    public class RegistroDecision
    {
        public string Id;
        public string Nombre;
        /// <summary>Primera respuesta evaluable (prioridad_balance del contrato). Null = sin evidencia.</summary>
        public BalanceDecision? Balance;
        public string Explicacion;
        /// <summary>Respuestas posteriores a la primera. Se guardan aparte y no cambian el balance.</summary>
        public List<BalanceDecision> Correcciones = new List<BalanceDecision>();
        /// <summary>Balance asignado al cerrar porque la rama no se presentó.</summary>
        public bool ResueltaAlCierre;

        public BalanceDecision BalanceFinal => Balance ?? BalanceDecision.SinRegistro;
        public int Numero => int.Parse(Id.Substring(1));
    }

    public class ResultadoEleccion
    {
        public string EstadoOrigen;
        public Opcion Opcion;
        public string Destino;
        public string Decision;
        public BalanceDecision? Balance;
        public bool EsPrimeraRespuesta;
        public string Feedback;
    }

    /// <summary>
    /// Máquina de estados del guion. No depende de la escena: recibe ids de opción y emite estados, efectos y balances.
    /// Reglas tomadas del "contrato" del JSON:
    ///  · una opción solo se ofrece si sus condiciones "si" coinciden con la configuración de la sesión;
    ///  · cada efecto se aplica una sola vez por sesión;
    ///  · se conserva la primera respuesta evaluable de cada decisión y las posteriores se guardan como correcciones;
    ///  · evacuar_ya lleva a C06 desde C02–C05 sin penalizar;
    ///  · al llegar a C10 las ramas omitidas quedan NoAplicaba y D8 se resuelve con sus hechos.
    /// </summary>
    public class MotorFlujo
    {
        public const string EstadoCierre = "C10";
        public const string Menu = "MENU";

        public FlujoSesion Flujo { get; }
        public ModoSesion Modo { get; private set; }
        public EstadoFlujo Actual { get; private set; }
        public bool Activa { get; private set; }
        public bool Pausada { get; private set; }
        public bool Cerrada { get; private set; }
        public bool Interrumpida { get; private set; }

        public IReadOnlyDictionary<string, bool> Configuracion => _config;
        public IReadOnlyCollection<string> Hechos => _hechos;
        public IReadOnlyList<string> Visitados => _visitados;
        public IReadOnlyList<RegistroDecision> Decisiones => _decisiones;

        /// <summary>Sesión nueva o repetida: el escenario debe restablecer humo, alarma, NPC y objetos.</summary>
        public event Action<ModoSesion> AlIniciar;
        public event Action<EstadoFlujo> AlEntrarEstado;
        /// <summary>Se emite una vez por efecto y sesión (ej. "alarma_simulada").</summary>
        public event Action<string> AlAplicarEfecto;
        public event Action<ResultadoEleccion> AlElegir;
        /// <summary>Al llegar a C10 con las decisiones ya resueltas.</summary>
        public event Action AlCerrar;
        /// <summary>Al pedir "salir" desde C10 o abandonar la sesión.</summary>
        public event Action AlVolverAlMenu;

        readonly Dictionary<string, bool> _config = new Dictionary<string, bool>();
        readonly Dictionary<string, bool> _overrides;
        readonly HashSet<string> _hechos = new HashSet<string>();
        readonly List<string> _visitados = new List<string>();
        readonly List<RegistroDecision> _decisiones = new List<RegistroDecision>();

        public MotorFlujo(FlujoSesion flujo, IDictionary<string, bool> configuracion = null)
        {
            Flujo = flujo ?? throw new ArgumentNullException(nameof(flujo));
            _overrides = configuracion != null ? new Dictionary<string, bool>(configuracion) : new Dictionary<string, bool>();
        }

        public RegistroDecision Decision(string id) => _decisiones.FirstOrDefault(d => d.Id == id);

        // ---------------------------------------------------------------- ciclo de la sesión

        public void Iniciar(ModoSesion modo)
        {
            Modo = modo;
            _config.Clear();
            foreach (var kv in Flujo.ConfiguracionInicial) _config[kv.Key] = kv.Value;
            foreach (var kv in _overrides) _config[kv.Key] = kv.Value;
            _hechos.Clear();
            _visitados.Clear();
            _decisiones.Clear();
            foreach (var d in Flujo.Decisiones)
                _decisiones.Add(new RegistroDecision { Id = d.Key, Nombre = d.Value });
            Activa = true;
            Pausada = false;
            Cerrada = false;
            Interrumpida = false;
            AlIniciar?.Invoke(modo);
            Entrar(Flujo.Inicio);
        }

        public void CambiarCondicion(string clave, bool valor) => _config[clave] = valor;

        public void Pausar() { if (Activa) Pausada = true; }
        public void Reanudar() => Pausada = false;

        /// <summary>abandonar_sesion: conserva las decisiones tomadas; lo que falta queda SinRegistro.</summary>
        public void Abandonar()
        {
            if (!Activa) return;
            Interrumpida = !Cerrada;
            Activa = false;
            Pausada = false;
            AlVolverAlMenu?.Invoke();
        }

        // ---------------------------------------------------------------- opciones

        public bool Disponible(Opcion o)
            => o.Si.All(c => _config.TryGetValue(c.Key, out bool v) ? v == c.Value : !c.Value);

        public IReadOnlyList<Opcion> OpcionesDisponibles
            => Actual == null ? Array.Empty<Opcion>() : (IReadOnlyList<Opcion>)Actual.Opciones.Where(Disponible).ToList();

        /// <summary>Opciones que el estudiante elige (excluye eventos del escenario).</summary>
        public IReadOnlyList<Opcion> OpcionesDelUsuario
            => OpcionesDisponibles.Where(o => o.LaActivaElUsuario).ToList();

        public bool PuedeElegir(string idOpcion)
        {
            if (!Activa || Pausada || Actual == null) return false;
            var o = Actual.Buscar(idOpcion);
            return o != null && Disponible(o);
        }

        /// <summary>Elige una opción del checkpoint actual. Devuelve null si no se permite ahora.</summary>
        public ResultadoEleccion Elegir(string idOpcion)
        {
            if (!PuedeElegir(idOpcion)) return null;
            var origen = Actual;
            var opcion = origen.Buscar(idOpcion);

            var r = new ResultadoEleccion
            {
                EstadoOrigen = origen.Id,
                Opcion = opcion,
                Destino = opcion.Destino,
                Decision = origen.Decision,
                Balance = opcion.Balance,
                Feedback = opcion.Feedback,
            };

            AplicarEfectos(opcion.Efectos);
            if (origen.Decision != null && opcion.Balance.HasValue)
                r.EsPrimeraRespuesta = Registrar(origen.Decision, opcion.Balance.Value, opcion.Feedback);

            AlElegir?.Invoke(r);
            if (opcion.Efectos.Contains("reiniciar"))
                Iniciar(opcion.Efectos.Contains("modo_aprendizaje") ? ModoSesion.Aprendizaje : Modo);
            else
                Ir(opcion.Destino);
            return r;
        }

        public bool PuedeEvacuarYa
            => Activa && !Pausada && Actual != null && Flujo.EvacuarYa != null && Flujo.EvacuarYa.Desde.Contains(Actual.Id);

        /// <summary>evacuar_ya: retirada anticipada hacia C06 sin penalización.</summary>
        public ResultadoEleccion EvacuarYa()
        {
            if (!PuedeEvacuarYa) return null;
            var t = Flujo.EvacuarYa;
            var origen = Actual.Id;
            var r = new ResultadoEleccion { EstadoOrigen = origen, Destino = t.Destino, Feedback = "Te retiras hacia la salida." };

            AplicarEfectos(t.Efectos);
            if (t.BalancesPorOrigen.TryGetValue(origen, out var balances))
                foreach (var kv in balances)
                {
                    // Regla: aplicar solo si no existe primera respuesta evaluable.
                    var reg = Decision(kv.Key);
                    if (reg == null || reg.Balance.HasValue) continue;
                    reg.Balance = kv.Value;
                    reg.Explicacion = "Te retiraste a tiempo hacia la salida.";
                    r.Decision = kv.Key;
                    r.Balance = kv.Value;
                    r.EsPrimeraRespuesta = true;
                }

            AlElegir?.Invoke(r);
            Ir(t.Destino);
            return r;
        }

        // ---------------------------------------------------------------- internos

        void Ir(string destino)
        {
            if (destino == Menu || Flujo.Terminales.Contains(destino))
            {
                Abandonar();
                return;
            }
            Entrar(destino);
        }

        void Entrar(string id)
        {
            var estado = Flujo.Estado(id) ?? throw new InvalidOperationException($"El flujo no tiene el estado '{id}'.");
            Actual = estado;
            _visitados.Add(id);
            if (id == EstadoCierre && !Cerrada) Cerrar();
            AlEntrarEstado?.Invoke(estado);
            if (id == EstadoCierre) AlCerrar?.Invoke();
        }

        void AplicarEfectos(IEnumerable<string> efectos)
        {
            foreach (var e in efectos)
                if (_hechos.Add(e)) AlAplicarEfecto?.Invoke(e);
        }

        /// <returns>true si fue la primera respuesta evaluable.</returns>
        bool Registrar(string decision, BalanceDecision balance, string explicacion)
        {
            var reg = Decision(decision);
            if (reg == null) return false;
            if (!reg.Balance.HasValue)
            {
                reg.Balance = balance;
                reg.Explicacion = explicacion;
                return true;
            }
            reg.Correcciones.Add(balance);
            return false;
        }

        /// <summary>Resuelve D8 y marca NoAplicaba las ramas omitidas en un cierre normal.</summary>
        void Cerrar()
        {
            Cerrada = true;
            ResolverD8();
            foreach (var reg in _decisiones)
            {
                if (reg.Balance.HasValue) continue;
                reg.Balance = BalanceDecision.NoAplicaba;
                reg.Explicacion = "Esta situación no se presentó en tu recorrido.";
                reg.ResueltaAlCierre = true;
            }
        }

        void ResolverD8()
        {
            var d8 = Decision("D8");
            if (d8 == null || d8.Balance.HasValue) return;
            bool llegoAC08 = _visitados.Contains("C08");

            if (_hechos.Contains("apoyo_por_npc") || _hechos.Contains("reporte_asistido"))
            {
                d8.Balance = BalanceDecision.PorRevisar;
                d8.Explicacion = _hechos.Contains("apoyo_por_npc")
                    ? "El compañero pidió que se le consultara; el docente coordinó el apoyo. Pregunta antes de ayudar."
                    : "La brigadista tuvo que pedirte el reporte. Permanece en el punto de reunión y repórtate.";
            }
            else if (_hechos.Contains("apoyo_confirmado") && _hechos.Contains("reporte_completo"))
            {
                d8.Balance = BalanceDecision.Acierto;
                d8.Explicacion = "Acordaste el apoyo con tu compañero y entregaste un reporte completo a la brigada.";
            }
            else if (_hechos.Contains("cierre_asistido") && !llegoAC08)
            {
                d8.Balance = BalanceDecision.NoAplicaba;
                d8.Explicacion = "La sesión terminó con asistencia antes de llegar a la galería.";
                d8.ResueltaAlCierre = true;
            }
            // Si no hay evidencia suficiente queda SinRegistro (no NoAplicaba): se pasó por C08 sin completar.
            else if (llegoAC08)
            {
                d8.Balance = BalanceDecision.SinRegistro;
                d8.Explicacion = "No se registró evidencia suficiente del apoyo y el reporte.";
            }
        }
    }
}
