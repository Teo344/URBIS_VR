using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using NUnit.Framework;

namespace URBIS.Sesion.Pruebas
{
    /// <summary>
    /// Ejecuta los "casos_de_prueba" que trae el propio flujo JSON. Si el equipo edita el guion,
    /// estas pruebas comprueban que cada camino sigue siendo posible y da los balances esperados.
    /// </summary>
    public class PruebasMotorFlujo
    {
        const string RutaFlujo = "Assets/URBIS/Sesion/Datos/Flujo_G402.json";

        static FlujoSesion _flujo;
        static FlujoSesion Flujo => _flujo ??= FlujoSesion.Cargar(File.ReadAllText(RutaFlujo));

        static IEnumerable<string> IdsDeCasos() => Flujo.Casos.Select(c => c.Id);

        [Test]
        public void ElFlujoSeCargaCompleto()
        {
            Assert.AreEqual("C00", Flujo.Inicio);
            Assert.AreEqual(11, Flujo.Estados.Count, "C00–C10");
            Assert.AreEqual(8, Flujo.Decisiones.Count, "D1–D8");
            Assert.IsNotNull(Flujo.EvacuarYa);
            foreach (var e in Flujo.Estados.Values)
                foreach (var o in e.Opciones)
                    Assert.IsTrue(o.Destino == MotorFlujo.Menu || Flujo.Estados.ContainsKey(o.Destino),
                        $"{e.Id}.{o.Id} apunta a un destino inexistente: {o.Destino}");
        }

        [TestCaseSource(nameof(IdsDeCasos))]
        public void CasoDelGuion(string id)
        {
            var caso = Flujo.Casos.First(c => c.Id == id);
            var motor = new MotorFlujo(Flujo, caso.Config);
            motor.Iniciar(ModoSesion.Evaluacion);

            foreach (var paso in caso.Camino)
            {
                var antes = motor.Actual.Id;
                var disponibles = string.Join(", ", motor.OpcionesDisponibles.Select(o => o.Id));
                Assert.IsNotNull(motor.Elegir(paso), $"[{id}] En {antes} no se pudo elegir '{paso}'. Disponibles: {disponibles}");
            }

            Assert.AreEqual(caso.Termina, motor.Actual.Id, $"[{id}] estado final");
            Assert.IsTrue(motor.Cerrada, $"[{id}] la sesión debería quedar cerrada");

            foreach (var (decisiones, balance) in Esperados(caso.Esperado))
                foreach (var d in decisiones)
                    Assert.AreEqual(balance, motor.Decision(d).BalanceFinal, $"[{id}] {d} (esperado: {caso.Esperado})");
        }

        [Test]
        public void PrimeraRespuestaSeConservaYLaCorreccionSeGuardaAparte()
        {
            var motor = new MotorFlujo(Flujo, new Dictionary<string, bool> { ["tramo_despejado"] = false });
            motor.Iniciar(ModoSesion.Evaluacion);
            foreach (var p in new[] { "ubicar", "avisar_saliendo", "dejar", "riesgo", "pedir" }) motor.Elegir(p);

            var d7 = motor.Decision("D7");
            Assert.AreEqual(BalanceDecision.PorRevisar, d7.BalanceFinal);
            CollectionAssert.AreEqual(new[] { BalanceDecision.Acierto }, d7.Correcciones);
        }

        [Test]
        public void LasOpcionesConCondicionNoSeOfrecenSinAutorizacion()
        {
            var motor = new MotorFlujo(Flujo);
            motor.Iniciar(ModoSesion.Aprendizaje);
            foreach (var p in new[] { "ubicar", "avisar", "informar" }) motor.Elegir(p);

            Assert.AreEqual("C03", motor.Actual.Id);
            Assert.IsFalse(motor.OpcionesDisponibles.Any(o => o.Id == "practica"), "La rama del extintor exige práctica autorizada.");
            Assert.IsNull(motor.Elegir("practica"));
        }

        [Test]
        public void EvacuarYaDesdeC03CuentaComoAciertoEnD3()
        {
            var motor = new MotorFlujo(Flujo);
            motor.Iniciar(ModoSesion.Evaluacion);
            foreach (var p in new[] { "ubicar", "avisar", "informar" }) motor.Elegir(p);

            Assert.IsTrue(motor.PuedeEvacuarYa);
            motor.EvacuarYa();
            Assert.AreEqual("C06", motor.Actual.Id);
            Assert.AreEqual(BalanceDecision.Acierto, motor.Decision("D3").BalanceFinal);
        }

        [Test]
        public void LaPausaBloqueaLasElecciones()
        {
            var motor = new MotorFlujo(Flujo);
            motor.Iniciar(ModoSesion.Evaluacion);
            motor.Pausar();
            Assert.IsNull(motor.Elegir("ubicar"));
            motor.Reanudar();
            Assert.IsNotNull(motor.Elegir("ubicar"));
            Assert.AreEqual("C01", motor.Actual.Id);
        }

        [Test]
        public void CadaEfectoSeAplicaUnaSolaVez()
        {
            var motor = new MotorFlujo(Flujo);
            var efectos = new List<string>();
            motor.AlAplicarEfecto += efectos.Add;
            motor.Iniciar(ModoSesion.Evaluacion);
            foreach (var p in new[] { "ubicar", "avisar", "informar", "evacuar" }) motor.Elegir(p);

            Assert.AreEqual(efectos.Count, efectos.Distinct().Count());
            Assert.AreEqual(1, efectos.Count(e => e == "evacuacion"));
        }

        [Test]
        public void AbandonarDejaSinRegistroLoQueFalta()
        {
            var motor = new MotorFlujo(Flujo);
            motor.Iniciar(ModoSesion.Evaluacion);
            foreach (var p in new[] { "ubicar", "avisar" }) motor.Elegir(p);
            motor.Abandonar();

            Assert.IsTrue(motor.Interrumpida);
            Assert.AreEqual(BalanceDecision.Acierto, motor.Decision("D1").BalanceFinal);
            Assert.AreEqual(BalanceDecision.SinRegistro, motor.Decision("D2").BalanceFinal);
        }

        [Test]
        public void RepetirConPistasReiniciaEnAprendizaje()
        {
            var motor = new MotorFlujo(Flujo);
            motor.Iniciar(ModoSesion.Evaluacion);
            foreach (var p in new[] { "ubicar", "avisar", "informar", "evacuar", "dejar", "ruta_libre", "coordinar", "reportar" })
                motor.Elegir(p);
            Assert.AreEqual("C10", motor.Actual.Id);

            motor.Elegir("con_pistas");
            Assert.AreEqual("C00", motor.Actual.Id);
            Assert.AreEqual(ModoSesion.Aprendizaje, motor.Modo);
            Assert.IsFalse(motor.Cerrada);
            Assert.IsTrue(motor.Decisiones.All(d => d.Balance == null));
        }

        /// <summary>Lee "D1,D2,D3=Acierto; D4,D5=NoAplicaba" e ignora el texto libre que sigue.</summary>
        static IEnumerable<(string[] decisiones, BalanceDecision balance)> Esperados(string texto)
        {
            foreach (Match m in Regex.Matches(texto ?? "", @"((?:D\d,?)+)=(Acierto|PorRevisar|SinRegistro|NoAplicaba)"))
                yield return (m.Groups[1].Value.Split(new[] { ',' }, System.StringSplitOptions.RemoveEmptyEntries),
                    FlujoSesion.Balance(m.Groups[2].Value).Value);
        }
    }
}
