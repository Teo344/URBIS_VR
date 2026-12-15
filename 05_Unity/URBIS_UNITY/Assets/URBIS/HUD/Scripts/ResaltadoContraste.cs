using System;
using System.Collections.Generic;
using UnityEngine;
using URBIS.Menus;
using URBIS.Sesion;

namespace URBIS.HUD
{
    /// <summary>
    /// Modo de alto contraste (1P · accesibilidad visual): contorno brillante alrededor de salidas, extintores y alarmas.
    /// Se activa con «Contraste» en Accesibilidad. Cada tipo lleva su color, pero el contorno también se distingue
    /// por la forma del objeto que rodea (la información no depende solo del color).
    /// </summary>
    public class ResaltadoContraste : MonoBehaviour
    {
        [Serializable]
        public class Objetivo
        {
            public Transform objeto;
            public Color color = Color.yellow;
        }

        public GestorSesion gestor;
        [Tooltip("Material sin iluminación (URP Unlit); el color de cada contorno va por MaterialPropertyBlock.")]
        public Material material;
        public float grosor = 0.035f;
        public List<Objetivo> objetivos = new List<Objetivo>();

        readonly List<GameObject> _contornos = new List<GameObject>();
        static readonly int BaseColor = Shader.PropertyToID("_BaseColor");

        void Awake()
        {
            if (gestor == null) gestor = FindAnyObjectByType<GestorSesion>();
        }

        void OnEnable() { if (gestor != null) gestor.PreferenciasCambiadas += Aplicar; }
        void OnDisable() { if (gestor != null) gestor.PreferenciasCambiadas -= Aplicar; }
        void Start() => Aplicar(gestor != null ? gestor.Preferencias : null);

        void Aplicar(Preferencias p)
        {
            bool ver = p != null && p.contraste;
            if (ver && _contornos.Count == 0) Construir();
            foreach (var c in _contornos) if (c != null) c.SetActive(ver);
        }

        void Construir()
        {
            var bloque = new MaterialPropertyBlock();
            foreach (var o in objetivos)
            {
                if (o.objeto == null) continue;
                var rs = o.objeto.GetComponentsInChildren<MeshRenderer>(); // sin partículas: sus límites no son el objeto
                if (rs.Length == 0) continue;
                Bounds b = rs[0].bounds;
                foreach (var r in rs) b.Encapsulate(r.bounds);
                b.Expand(grosor * 2f);

                // Alineado con el mundo y colgado del objeto: sigue al extintor si se toma.
                var raiz = new GameObject("Contraste");
                raiz.transform.SetPositionAndRotation(b.center, Quaternion.identity);
                bloque.SetColor(BaseColor, o.color);
                Vector3 e = b.extents;
                for (int eje = 0; eje < 3; eje++)
                    for (int s1 = -1; s1 <= 1; s1 += 2)
                        for (int s2 = -1; s2 <= 1; s2 += 2)
                        {
                            Vector3 pos = Vector3.zero, tam = Vector3.one * grosor;
                            int a = (eje + 1) % 3, c = (eje + 2) % 3;
                            pos[a] = s1 * e[a]; pos[c] = s2 * e[c];
                            tam[eje] = e[eje] * 2f + grosor;
                            Arista(raiz.transform, pos, tam, bloque);
                        }
                raiz.transform.SetParent(o.objeto, true);
                raiz.SetActive(false);
                _contornos.Add(raiz);
            }
        }

        void Arista(Transform padre, Vector3 pos, Vector3 tam, MaterialPropertyBlock bloque)
        {
            var c = GameObject.CreatePrimitive(PrimitiveType.Cube);
            Destroy(c.GetComponent<Collider>());
            c.name = "Arista";
            c.transform.SetParent(padre, false);
            c.transform.localPosition = pos;
            c.transform.localScale = tam;
            var r = c.GetComponent<MeshRenderer>();
            r.sharedMaterial = material;
            r.SetPropertyBlock(bloque);
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
        }
    }
}
