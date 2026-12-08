using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.XR.Interaction.Toolkit.Interactables;
using URBIS.HUD;
using URBIS.Menus;
using URBIS.Sesion;

namespace URBIS.Interaccion.Editor
{
    /// <summary>
    /// URBIS ▸ Extintor ▸ Preparar prefab: pasador, partículas de descarga y ExtintorPractica en INT_Extintor_PQS.
    /// URBIS ▸ Extintor ▸ Colocar en G402: instancia el extintor en la pared interior junto a la puerta.
    /// URBIS ▸ Extintor ▸ Interruptor en el menú: fila "Práctica con extintor" en el panel de inicio.
    /// Se puede repetir: reemplaza lo que creó antes.
    /// </summary>
    public static class ConstructorExtintor
    {
        const string RutaPrefab = "Assets/URBIS/Prefabs/Interactivos/INT_Extintor_PQS.prefab";
        const string RutaMaterial = "Assets/URBIS/Prefabs/Interactivos/M_PolvoExtintor.mat";
        const string RutaInicio = "Assets/URBIS/Menus/Paneles/Inicio.prefab";
        const string RutaAccesibilidad = "Assets/URBIS/Menus/Paneles/Accesibilidad.prefab";
        const string NombreEscena = "Extintor_G402";
        const string CapaAcciones = "AccionesURBIS";

        // Pared interior de G402 junto a la puerta (la puerta está en x −19.83, z −7.93; el aula queda hacia +z).
        static readonly Vector3 PuertaG402 = new Vector3(-19.83f, 9f, -7.93f);

        [MenuItem("URBIS/Extintor/1 · Preparar prefab")]
        public static void PrepararPrefab()
        {
            var raiz = PrefabUtility.LoadPrefabContents(RutaPrefab);
            try
            {
                var boquilla = raiz.transform.Find("Boquilla");
                var colisiones = raiz.transform.Find("Colisiones").GetComponentsInChildren<Collider>(true);

                // El agarre del cuerpo usa solo sus colliders (si no, también tomaría el del pasador).
                var grab = raiz.GetComponent<XRGrabInteractable>();
                grab.colliders.Clear();
                grab.colliders.AddRange(colisiones);

                // Pasador con anilla, sobre la válvula.
                var viejo = raiz.transform.Find("Pasador");
                if (viejo != null) Object.DestroyImmediate(viejo.gameObject);
                var pasador = new GameObject("Pasador").transform;
                pasador.SetParent(raiz.transform, false);
                pasador.localPosition = new Vector3(-0.07f, 0.64f, 0.065f);
                int capa = LayerMask.NameToLayer(CapaAcciones);
                if (capa >= 0) pasador.gameObject.layer = capa;
                var matPasador = MaterialSimple("M_PasadorExtintor", new Color(0.95f, 0.78f, 0.1f));
                Pieza(pasador, "Varilla", PrimitiveType.Cylinder, new Vector3(0, 0, -0.03f), new Vector3(90, 0, 0), new Vector3(0.008f, 0.035f, 0.008f), matPasador);
                Pieza(pasador, "Anilla", PrimitiveType.Cylinder, new Vector3(0, 0, 0.018f), new Vector3(90, 0, 0), new Vector3(0.04f, 0.003f, 0.04f), matPasador);
                var caja = pasador.gameObject.AddComponent<BoxCollider>();
                caja.size = new Vector3(0.06f, 0.06f, 0.09f);
                caja.center = new Vector3(0, 0, 0f);
                var agarrePasador = pasador.gameObject.AddComponent<XRSimpleInteractable>();
                agarrePasador.colliders.Add(caja);

                // Chorro de polvo químico.
                var viejaDescarga = boquilla.Find("Descarga");
                if (viejaDescarga != null) Object.DestroyImmediate(viejaDescarga.gameObject);
                var descarga = CrearDescarga(boquilla);

                var ext = raiz.GetComponent<ExtintorPractica>() ?? raiz.AddComponent<ExtintorPractica>();
                ext.boquilla = boquilla;
                ext.ejeBoquilla = Vector3.right;
                ext.pasador = pasador;
                ext.agarrePasador = agarrePasador;
                ext.descarga = descarga;
                ext.sonidoDescarga = raiz.GetComponentsInChildren<AudioSource>(true).FirstOrDefault(a => a.name.StartsWith("Sonido_Descarga"));
                ext.colisiones = colisiones;
                ext.asaLocal = raiz.transform.Find("PuntoAgarre") != null ? raiz.transform.Find("PuntoAgarre").localPosition : ext.asaLocal;

                PrefabUtility.SaveAsPrefabAsset(raiz, RutaPrefab);
                Debug.Log("[ConstructorExtintor] Prefab preparado.");
            }
            finally { PrefabUtility.UnloadPrefabContents(raiz); }
        }

        [MenuItem("URBIS/Extintor/2 · Colocar en G402")]
        public static void ColocarEnG402()
        {
            var gestor = Object.FindAnyObjectByType<GestorSesion>();
            if (gestor == null) { Debug.LogError("[ConstructorExtintor] Falta GestorSesion en la escena."); return; }

            var viejo = GameObject.Find(NombreEscena);
            if (viejo != null) Undo.DestroyObjectImmediate(viejo);

            // Busca la pared interior: rayo desde dentro del aula hacia la puerta, a un lado del vano.
            Vector3 normal = Vector3.forward, pared = PuertaG402 + new Vector3(1.0f, 0, 0.08f);
            float mejor = -1f;
            foreach (float lado in new[] { 1.0f, -1.0f, 1.3f, -1.3f })
            {
                var desde = new Vector3(PuertaG402.x + lado, PuertaG402.y + 1.2f, PuertaG402.z + 1.2f);
                if (!Physics.Raycast(desde, Vector3.back, out var hit, 2f, ~0, QueryTriggerInteraction.Ignore)) continue;
                if (hit.distance > 1.5f || Vector3.Dot(hit.normal, Vector3.forward) < 0.8f) continue;
                // Espacio libre delante de la pared (sin muebles).
                var libre = !Physics.CheckBox(hit.point + hit.normal * 0.3f + Vector3.down * 0.6f, new Vector3(0.2f, 0.5f, 0.2f), Quaternion.identity, ~0, QueryTriggerInteraction.Ignore);
                float puntaje = (libre ? 10f : 0f) - Mathf.Abs(lado);
                if (puntaje > mejor) { mejor = puntaje; pared = hit.point; normal = hit.normal; }
            }

            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(RutaPrefab);
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            Undo.RegisterCreatedObjectUndo(go, "Extintor G402");
            go.name = NombreEscena;
            var padre = GameObject.Find("Interactivos");
            if (padre != null) go.transform.SetParent(padre.transform, true);
            // Base a 0,45 m del suelo (asa a ~1,15 m); el cuerpo (radio 0,1) separado de la pared.
            go.transform.position = new Vector3(pared.x, PuertaG402.y + 0.45f, pared.z) + normal * 0.13f;
            go.transform.rotation = Quaternion.LookRotation(normal, Vector3.up);

            // Soporte de pared (solo visual).
            var soporte = GameObject.CreatePrimitive(PrimitiveType.Cube);
            soporte.name = "Soporte";
            Object.DestroyImmediate(soporte.GetComponent<Collider>());
            soporte.transform.SetParent(go.transform.parent, false);
            soporte.transform.position = go.transform.position + Vector3.up * 0.62f - normal * 0.105f;
            soporte.transform.rotation = go.transform.rotation;
            soporte.transform.localScale = new Vector3(0.12f, 0.2f, 0.02f);
            soporte.GetComponent<MeshRenderer>().sharedMaterial = MaterialSimple("M_SoporteExtintor", new Color(0.18f, 0.18f, 0.19f));
            soporte.transform.SetParent(go.transform, true);
            soporte.name = "Soporte_Pared";

            var ext = go.GetComponent<ExtintorPractica>();
            ext.gestor = gestor;
            ext.foco = gestor.foco;
            ext.hud = Object.FindAnyObjectByType<HudUrbis>();
            ext.anunciar = true;
            PrefabUtility.RecordPrefabInstancePropertyModifications(ext);

            // Los demás extintores (pasillo) sirven para "ir por otro extintor" en C05, sin anunciar nada.
            foreach (var otro in Object.FindObjectsByType<ExtintorPractica>(FindObjectsSortMode.None))
            {
                if (otro == ext) continue;
                otro.gestor = gestor; otro.foco = gestor.foco; otro.hud = ext.hud; otro.anunciar = false;
                PrefabUtility.RecordPrefabInstancePropertyModifications(otro);
                EditorUtility.SetDirty(otro);
            }

            EditorSceneManager.MarkSceneDirty(go.scene);
            Selection.activeGameObject = go;
            Debug.Log($"[ConstructorExtintor] Extintor colocado en {go.transform.position} mirando a {normal}.");
        }

        [MenuItem("URBIS/Extintor/3 · Interruptor en el menú")]
        public static void InterruptorMenu()
        {
            var acc = PrefabUtility.LoadPrefabContents(RutaAccesibilidad);
            var inicio = PrefabUtility.LoadPrefabContents(RutaInicio);
            try
            {
                var modelo = acc.GetComponentsInChildren<Transform>(true).First(t => t.name == "Vibracion");
                var viejo = inicio.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "PracticaExtintor");
                if (viejo != null) Object.DestroyImmediate(viejo.gameObject);
                var duracion = inicio.GetComponentsInChildren<RectTransform>(true).First(t => t.name == "Duracion");

                var fila = (RectTransform)Object.Instantiate(modelo.gameObject, duracion.parent, false).transform;
                fila.name = "PracticaExtintor";
                fila.anchorMin = fila.anchorMax = new Vector2(0, 1);
                fila.pivot = new Vector2(0, 1);
                // Ocupa la fila de la duración; la duración sube junto a la ubicación.
                fila.anchoredPosition = new Vector2(duracion.anchoredPosition.x - 15f, duracion.anchoredPosition.y + 2f);
                foreach (var t in fila.GetComponentsInChildren<Text>(true))
                {
                    if (t.name == "Etiqueta") t.text = "Práctica con extintor (supervisada)";
                    if (t.name == "ValorVibracion") { t.name = "ValorPracticaExtintor"; t.text = "No"; }
                }
                duracion.anchoredPosition += new Vector2(0f, 40f);

                PrefabUtility.SaveAsPrefabAsset(inicio, RutaInicio);
                Debug.Log("[ConstructorExtintor] Interruptor añadido al panel de inicio. Revisa la posición en el menú.");
            }
            finally
            {
                PrefabUtility.UnloadPrefabContents(acc);
                PrefabUtility.UnloadPrefabContents(inicio);
            }
        }

        [MenuItem("URBIS/Extintor/Todo")]
        public static void Todo()
        {
            PrepararPrefab();
            ColocarEnG402();
            InterruptorMenu();
        }

        // ---------------------------------------------------------------- utilidades

        static ParticleSystem CrearDescarga(Transform boquilla)
        {
            var go = new GameObject("Descarga");
            go.transform.SetParent(boquilla, false);
            // El cono de Unity emite por +Z; la boquilla expulsa por su +X.
            go.transform.localRotation = Quaternion.Euler(0f, 90f, 0f);
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);

            var main = ps.main;
            main.playOnAwake = false;
            main.loop = true;
            main.duration = 1f;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.45f, 0.8f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(6f, 8.5f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.06f, 0.16f);
            main.startColor = new Color(0.97f, 0.97f, 0.95f, 0.55f);
            main.gravityModifier = 0.25f;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.maxParticles = 600;

            var em = ps.emission; em.rateOverTime = 260f;
            var forma = ps.shape; forma.shapeType = ParticleSystemShapeType.Cone; forma.angle = 7f; forma.radius = 0.01f;
            var tam = ps.sizeOverLifetime; tam.enabled = true;
            tam.size = new ParticleSystem.MinMaxCurve(1f, new AnimationCurve(new Keyframe(0, 0.4f), new Keyframe(1, 4f)));
            var col = ps.colorOverLifetime; col.enabled = true;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(new Color(0.9f, 0.9f, 0.88f), 1) },
                      new[] { new GradientAlphaKey(0.7f, 0), new GradientAlphaKey(0.35f, 0.5f), new GradientAlphaKey(0f, 1) });
            col.color = g;
            var vel = ps.limitVelocityOverLifetime; vel.enabled = true; vel.limit = 2.5f; vel.dampen = 0.25f;
            var colision = ps.collision; colision.enabled = true; colision.type = ParticleSystemCollisionType.World;
            colision.dampen = 0.6f; colision.bounce = 0.05f; colision.quality = ParticleSystemCollisionQuality.Low;

            var r = go.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = MaterialPolvo();
            r.renderMode = ParticleSystemRenderMode.Billboard;
            return ps;
        }

        static Material MaterialPolvo()
        {
            var mat = AssetDatabase.LoadAssetAtPath<Material>(RutaMaterial);
            if (mat != null) return mat;
            // Se reutiliza la textura de humo del Particle Pack si está; si no, la partícula por defecto.
            Texture tex = null;
            foreach (var guid in AssetDatabase.FindAssets("t:Texture Smoke", new[] { "Assets/UnityTechnologies" }))
            {
                tex = AssetDatabase.LoadAssetAtPath<Texture>(AssetDatabase.GUIDToAssetPath(guid));
                if (tex != null) break;
            }
            if (tex == null) tex = AssetDatabase.GetBuiltinExtraResource<Texture2D>("Default-Particle.psd");
            mat = new Material(Shader.Find("Universal Render Pipeline/Particles/Unlit"));
            mat.SetFloat("_Surface", 1f);   // transparente
            mat.SetFloat("_Blend", 0f);     // alpha
            mat.SetOverrideTag("RenderType", "Transparent");
            mat.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
            mat.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            mat.SetInt("_ZWrite", 0);
            mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            mat.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent;
            mat.SetTexture("_BaseMap", tex);
            mat.SetColor("_BaseColor", Color.white);
            AssetDatabase.CreateAsset(mat, RutaMaterial);
            return mat;
        }

        static Material MaterialSimple(string nombre, Color color)
        {
            string ruta = "Assets/URBIS/Prefabs/Interactivos/" + nombre + ".mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(ruta);
            if (mat != null) return mat;
            mat = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            mat.SetColor("_BaseColor", color);
            mat.SetFloat("_Smoothness", 0.4f);
            AssetDatabase.CreateAsset(mat, ruta);
            return mat;
        }

        static void Pieza(Transform padre, string nombre, PrimitiveType tipo, Vector3 pos, Vector3 rot, Vector3 escala, Material mat)
        {
            var p = GameObject.CreatePrimitive(tipo);
            p.name = nombre;
            Object.DestroyImmediate(p.GetComponent<Collider>());
            p.transform.SetParent(padre, false);
            p.transform.localPosition = pos;
            p.transform.localEulerAngles = rot;
            p.transform.localScale = escala;
            p.layer = padre.gameObject.layer;
            var mr = p.GetComponent<MeshRenderer>();
            mr.sharedMaterial = mat;
            mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }
    }
}
