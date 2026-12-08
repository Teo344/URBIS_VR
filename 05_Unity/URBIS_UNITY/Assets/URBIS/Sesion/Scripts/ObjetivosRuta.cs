using System;
using System.Collections.Generic;
using UnityEngine;

namespace URBIS.Sesion
{
    /// <summary>
    /// Datos espaciales del guion: la ruta modelo (nodos Nav_* de ruta_modelo) y, por checkpoint,
    /// hacia dónde mirar o ir. Lo usan el minimapa y el indicador de dirección del HUD.
    /// El constructor del HUD (URBIS ▸ HUD ▸ Configurar escena) lo rellena a partir del JSON.
    /// </summary>
    public class ObjetivosRuta : MonoBehaviour
    {
        [Serializable]
        public class Objetivo
        {
            public string estado;
            public Transform punto;
            [Tooltip("Nombre corto para el HUD: \"Puerta de G402\", \"Humo\"…")]
            public string nombre;
            [Tooltip("Dibujar la ruta hasta aquí en el minimapa (no tiene sentido para el humo).")]
            public bool mostrarRuta = true;
        }

        public GestorSesion gestor;
        [Tooltip("Nodos de ruta_modelo, en orden.")]
        public List<Transform> ruta = new List<Transform>();
        public List<Objetivo> objetivos = new List<Objetivo>();

        void Awake()
        {
            if (gestor == null) gestor = FindAnyObjectByType<GestorSesion>();
        }

        public Objetivo Actual
        {
            get
            {
                var e = gestor != null ? gestor.EstadoActual : null;
                if (e == null || gestor == null || !gestor.EnCurso) return null;
                return objetivos.Find(o => o.estado == e.Id && o.punto != null);
            }
        }

        /// <summary>
        /// Puntos de la ruta desde <paramref name="desde"/> hasta el objetivo, siguiendo los nodos de ruta_modelo.
        /// </summary>
        public void TramoHasta(Vector3 desde, Objetivo objetivo, List<Vector3> salida)
        {
            salida.Clear();
            if (objetivo == null || objetivo.punto == null) return;
            salida.Add(desde);
            int iJugador = MasCercano(desde);
            int iObjetivo = MasCercano(objetivo.punto.position);
            if (iJugador >= 0 && iObjetivo > iJugador)
            {
                // Si el jugador ya pasó el nodo más cercano, se empieza por el siguiente.
                int inicio = iJugador;
                if (inicio + 1 < ruta.Count && ruta[inicio] != null && ruta[inicio + 1] != null)
                {
                    Vector3 a = ruta[inicio].position, b = ruta[inicio + 1].position;
                    if (Vector3.Dot(desde - a, b - a) > 0f) inicio++;
                }
                for (int i = inicio; i <= iObjetivo; i++)
                    if (ruta[i] != null) salida.Add(ruta[i].position);
            }
            salida.Add(objetivo.punto.position);
        }

        int MasCercano(Vector3 p)
        {
            int mejor = -1; float d = float.MaxValue;
            for (int i = 0; i < ruta.Count; i++)
            {
                if (ruta[i] == null) continue;
                Vector3 q = ruta[i].position;
                if (Mathf.Abs(q.y - p.y) > 2.5f) continue; // misma planta
                float dd = (new Vector2(q.x, q.z) - new Vector2(p.x, p.z)).sqrMagnitude;
                if (dd < d) { d = dd; mejor = i; }
            }
            return mejor;
        }
    }
}
