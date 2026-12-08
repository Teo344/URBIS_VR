using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json.Linq;

namespace URBIS.Sesion
{
    /// <summary>Mismo orden que URBIS.Menus.Balance para poder convertir con un cast.</summary>
    public enum BalanceDecision { SinRegistro, Acierto, PorRevisar, NoAplicaba }

    public enum ModoSesion { Aprendizaje, Evaluacion }

    /// <summary>Una opción de un checkpoint (fila de la tabla de opciones del guion).</summary>
    public class Opcion
    {
        public string Id;
        public string Texto;
        /// <summary>Condiciones de la sesión que deben coincidir. Vacío = siempre disponible.</summary>
        public Dictionary<string, bool> Si = new Dictionary<string, bool>();
        public List<string> Efectos = new List<string>();
        public BalanceDecision? Balance;
        public string Destino;
        public string Feedback;
        /// <summary>accion_usuario · evento_del_escenario · fin_interaccion_validada</summary>
        public string ActivarPor;
        public string Disparador;

        public bool LaActivaElUsuario => ActivarPor == null || ActivarPor == "accion_usuario";
    }

    /// <summary>Un checkpoint C00–C10 del guion.</summary>
    public class EstadoFlujo
    {
        public string Id;
        public string Lugar;
        public string MarcaSvg;
        public string AlEntrar;
        public string PuestaEnEscena;
        public string Dialogo;
        public string Consigna;
        public string Pista;
        /// <summary>D1–D8 o null si el checkpoint no registra decisión.</summary>
        public string Decision;
        public List<Opcion> Opciones = new List<Opcion>();
        public string IndicacionesProduccion;

        public Opcion Buscar(string idOpcion) => Opciones.FirstOrDefault(o => o.Id == idOpcion);
    }

    /// <summary>Transición "evacuar_ya": retirarse directamente a C06 desde C02–C05.</summary>
    public class TransicionEvacuar
    {
        public List<string> Desde = new List<string>();
        public string Destino;
        public List<string> Efectos = new List<string>();
        public Dictionary<string, Dictionary<string, BalanceDecision>> BalancesPorOrigen =
            new Dictionary<string, Dictionary<string, BalanceDecision>>();
    }

    public class CasoPrueba
    {
        public string Id;
        public Dictionary<string, bool> Config = new Dictionary<string, bool>();
        public List<string> Camino = new List<string>();
        public string Termina;
        public string Esperado;
    }

    /// <summary>
    /// Flujo de decisiones leído desde 01_Guion/Flujo_G402_vX.json (copia en Assets/URBIS/Sesion/Datos).
    /// Solo lee el JSON; la lógica vive en <see cref="MotorFlujo"/>.
    /// </summary>
    public class FlujoSesion
    {
        public string Version;
        public string Inicio;
        public List<string> Terminales = new List<string>();
        public Dictionary<string, bool> ConfiguracionInicial = new Dictionary<string, bool>();
        /// <summary>D1 → "Dar la alarma", etc., en orden.</summary>
        public List<KeyValuePair<string, string>> Decisiones = new List<KeyValuePair<string, string>>();
        public Dictionary<string, EstadoFlujo> Estados = new Dictionary<string, EstadoFlujo>();
        public TransicionEvacuar EvacuarYa;
        public List<CasoPrueba> Casos = new List<CasoPrueba>();

        public EstadoFlujo Estado(string id) => id != null && Estados.TryGetValue(id, out var e) ? e : null;

        public static FlujoSesion Cargar(string json)
        {
            var raiz = JObject.Parse(json);
            var f = new FlujoSesion
            {
                Version = (string)raiz["version"],
                Inicio = (string)raiz["inicio"] ?? "C00",
                Terminales = Lista(raiz["terminales"]),
                ConfiguracionInicial = Condiciones(raiz["configuracion_inicial"]),
            };

            if (raiz["decisiones"] is JObject decisiones)
                foreach (var p in decisiones.Properties())
                    f.Decisiones.Add(new KeyValuePair<string, string>(p.Name, (string)p.Value));

            foreach (var e in raiz["estados"] ?? new JArray())
            {
                var estado = new EstadoFlujo
                {
                    Id = (string)e["id"],
                    Lugar = (string)e["lugar"],
                    MarcaSvg = (string)e["marca_svg"],
                    AlEntrar = (string)e["al_entrar"],
                    PuestaEnEscena = (string)e["puesta_en_escena"],
                    Dialogo = (string)e["dialogo"],
                    Consigna = (string)e["consigna"],
                    Pista = (string)e["pista"],
                    Decision = (string)e["decision"],
                    IndicacionesProduccion = (string)e["indicaciones_produccion"],
                };
                foreach (var o in e["opciones"] ?? new JArray())
                {
                    estado.Opciones.Add(new Opcion
                    {
                        Id = (string)o["id"],
                        Texto = (string)o["texto"],
                        Si = Condiciones(o["si"]),
                        Efectos = Lista(o["efectos"]),
                        Balance = Balance((string)o["balance"]),
                        Destino = (string)o["destino"],
                        Feedback = (string)o["feedback"],
                        ActivarPor = (string)o["activar_por"],
                        Disparador = (string)o["disparador"],
                    });
                }
                f.Estados[estado.Id] = estado;
            }

            foreach (var t in raiz["transiciones_globales"] ?? new JArray())
            {
                if ((string)t["id"] != "evacuar_ya") continue;
                var ev = new TransicionEvacuar
                {
                    Desde = Lista(t["desde"]),
                    Destino = (string)t["destino"],
                    Efectos = Lista(t["efectos"]),
                };
                if (t["balances_por_origen"] is JObject porOrigen)
                    foreach (var origen in porOrigen.Properties())
                    {
                        var balances = new Dictionary<string, BalanceDecision>();
                        if (origen.Value is JObject b)
                            foreach (var d in b.Properties())
                                balances[d.Name] = Balance((string)d.Value) ?? BalanceDecision.SinRegistro;
                        ev.BalancesPorOrigen[origen.Name] = balances;
                    }
                f.EvacuarYa = ev;
            }

            foreach (var c in raiz["casos_de_prueba"] ?? new JArray())
                f.Casos.Add(new CasoPrueba
                {
                    Id = (string)c["id"],
                    Config = Condiciones(c["config"]),
                    Camino = Lista(c["camino"]),
                    Termina = (string)c["termina"],
                    Esperado = (string)c["esperado"],
                });

            return f;
        }

        public static BalanceDecision? Balance(string texto)
        {
            if (string.IsNullOrEmpty(texto)) return null;
            if (Enum.TryParse(texto, out BalanceDecision b)) return b;
            throw new FormatException($"Balance desconocido en el flujo: '{texto}'");
        }

        /// <summary>Acepta una cadena suelta o una lista de cadenas.</summary>
        static List<string> Lista(JToken token)
        {
            if (token == null || token.Type == JTokenType.Null) return new List<string>();
            if (token.Type == JTokenType.String) return new List<string> { (string)token };
            return token.Select(x => (string)x).ToList();
        }

        static Dictionary<string, bool> Condiciones(JToken token)
        {
            var d = new Dictionary<string, bool>();
            if (token is JObject o)
                foreach (var p in o.Properties())
                    d[p.Name] = p.Value.Type == JTokenType.Boolean && (bool)p.Value;
            return d;
        }
    }
}
