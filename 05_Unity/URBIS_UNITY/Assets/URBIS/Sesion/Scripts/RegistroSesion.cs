using System;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;

namespace URBIS.Sesion
{
    /// <summary>
    /// CSV de una sesión (para 06_Evaluacion). Un archivo por sesión en
    /// Application.persistentDataPath/URBIS_Sesiones/. Separador ';' para que Excel en español lo abra en columnas.
    /// Filas: cada entrada a checkpoint, elección, efecto, pausa y, al final, una fila "resumen" por decisión D1–D8.
    /// </summary>
    public class RegistroSesion
    {
        public string Ruta { get; private set; }
        StreamWriter _escritor;

        public static RegistroSesion Crear(ModoSesion modo)
        {
            try
            {
                string carpeta = Path.Combine(Application.persistentDataPath, "URBIS_Sesiones");
                Directory.CreateDirectory(carpeta);
                string nombre = $"sesion_{DateTime.Now:yyyyMMdd_HHmmss}_{modo}.csv";
                var r = new RegistroSesion { Ruta = Path.Combine(carpeta, nombre) };
                r._escritor = new StreamWriter(r.Ruta, false, new UTF8Encoding(true)) { AutoFlush = true };
                r._escritor.WriteLine("tiempo_s;estado;accion;decision;balance;detalle");
                r.Evento(0f, null, "inicio", null, null, $"modo={modo};plataforma={(GestorSesion.ModoVR ? "VR" : "PC")}");
                Debug.Log($"[RegistroSesion] {r.Ruta}");
                return r;
            }
            catch (Exception e)
            {
                Debug.LogWarning($"[RegistroSesion] No se pudo crear el CSV: {e.Message}");
                return null;
            }
        }

        public void Evento(float tiempo, string estado, string accion, string decision, string balance, string detalle)
        {
            if (_escritor == null) return;
            _escritor.WriteLine(string.Join(";",
                tiempo.ToString("0.0", CultureInfo.InvariantCulture),
                Campo(estado), Campo(accion), Campo(decision), Campo(balance), Campo(detalle)));
        }

        /// <param name="motor">Null para cerrar sin resumen.</param>
        public void Cerrar(MotorFlujo motor, bool interrumpida, float tiempoActivo = 0f)
        {
            if (_escritor == null) return;
            if (motor != null)
                foreach (var d in motor.Decisiones)
                    Evento(tiempoActivo, null, "resumen", d.Id, d.BalanceFinal.ToString(),
                        ((d.ResueltaAlCierre ? "rama_omitida " : "") +
                         (d.Correcciones.Count > 0 ? "correcciones=" + string.Join("|", d.Correcciones) : "")).Trim());
            Evento(tiempoActivo, motor?.Actual?.Id, interrumpida ? "interrumpida" : "fin", null, null, null);
            _escritor.Dispose();
            _escritor = null;
        }

        static string Campo(string s)
        {
            if (string.IsNullOrEmpty(s)) return "";
            return s.IndexOfAny(new[] { ';', '"', '\n' }) >= 0 ? "\"" + s.Replace("\"", "\"\"") + "\"" : s;
        }
    }
}
