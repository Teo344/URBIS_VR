using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace URBIS.Entorno.EditorTools
{
    /// <summary>
    /// Genera el exterior del campus alrededor del edificio: cielo de media mañana (10h30), sol,
    /// niebla de distancia, césped, plaza y caminos, otros bloques de aulas, árboles, arbustos y
    /// una cordillera lejana. Todo low-poly y sin participar en el lightmap (no obliga a rehornear).
    /// Menú: URBIS ▸ Entorno ▸ Generar exterior. Se puede regenerar: borra «Entorno_Exterior» y lo vuelve a crear.
    /// </summary>
    public static class ConstructorEntorno
    {
        const string Raiz = "Assets/URBIS/Entorno";
        const string NombreRaiz = "Entorno_Exterior";
        const int Semilla = 402;

        // Huella del edificio principal (medida en la escena Piso_Edificio).
        static readonly Rect Edificio = Rect.MinMaxRect(-53.0f, -67.0f, 15.2f, 7.4f);   // v11: bloques G, H, C y D
        // Punto Seguro de Encuentro, salida del Bloque D y patio NE (césped del FBX v11): sin bloques ni vegetación generada.
        static readonly Rect ZonaSegura = Rect.MinMaxRect(-94f, -60f, -30.9f, 14f);
        const float Suelo = -0.2f;
        const float MargenPlaza = 7f;

        // Otros bloques de aulas: x0, z0, x1, z1, pisos, material (0 crema, 1 gris, 2 ladrillo)
        static readonly float[,] Bloques =
        {
            { -30f,  28f,   6f,  44f, 4, 0 },   // frente a las ventanas de las aulas (norte)
            { -130f, -34f, -100f, -10f, 4, 1 }, // oeste, detrás del punto de encuentro (antes tapaba la salida del Bloque D)
            {  22f, -48f,  50f, -26f, 3, 2 },   // este
            { -48f, -98f, -16f, -78f, 3, 0 },   // sur
            {  38f,  14f,  66f,  34f, 2, 1 },   // noreste
            { -98f,  22f, -74f,  48f, 3, 2 },   // noroeste
        };
        const float AlturaPiso = 3.5f;
        const float AnchoVano = 4f;

        [MenuItem("URBIS/Entorno/Generar exterior")]
        public static void Generar()
        {
            CrearCarpetas();
            var mats = CrearMateriales();

            var viejo = GameObject.Find(NombreRaiz);
            if (viejo != null) Object.DestroyImmediate(viejo);
            var raiz = new GameObject(NombreRaiz);
            Undo.RegisterCreatedObjectUndo(raiz, "Generar exterior");

            CrearSuelo(raiz.transform, mats);
            var obstaculos = CrearBloques(raiz.transform, mats);
            var caminos = CrearCaminos(raiz.transform, mats);
            CrearVegetacion(raiz.transform, mats, obstaculos, caminos);
            CrearMontanas(raiz.transform, mats);
            ConfigurarLuzYCielo(mats);

            EditorSceneManager.MarkSceneDirty(raiz.scene);
            Debug.Log("[ConstructorEntorno] Exterior generado.");
        }

        // ================================================================ cielo, sol, niebla

        static void ConfigurarLuzYCielo(Dictionary<string, Material> mats)
        {
            RenderSettings.skybox = mats["Cielo"];
            RenderSettings.ambientMode = AmbientMode.Skybox;
            RenderSettings.ambientIntensity = 1f;
            RenderSettings.defaultReflectionMode = DefaultReflectionMode.Skybox;
            RenderSettings.reflectionIntensity = 0.8f;

            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogColor = new Color(0.74f, 0.82f, 0.9f);
            RenderSettings.fogStartDistance = 90f;
            RenderSettings.fogEndDistance = 900f;

            // Sol de ~10h30 cerca del ecuador: alto (≈58°) y desde el este-noreste.
            Light sol = null;
            foreach (var l in Object.FindObjectsByType<Light>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                if (l.type == LightType.Directional) { sol = l; break; }
            if (sol == null) sol = new GameObject("Sol_10h30").AddComponent<Light>();
            Undo.RecordObject(sol.gameObject, "Sol");
            sol.gameObject.name = "Sol_10h30";
            sol.gameObject.SetActive(true);
            sol.type = LightType.Directional;
            sol.lightmapBakeType = LightmapBakeType.Realtime;
            sol.color = new Color(1f, 0.957f, 0.894f);
            sol.intensity = 1.6f;
            sol.shadows = LightShadows.Soft;
            sol.shadowStrength = 0.85f;
            sol.transform.rotation = Quaternion.Euler(58f, 235f, 0f);
            RenderSettings.sun = sol;

            foreach (var cam in Object.FindObjectsByType<Camera>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                Undo.RecordObject(cam, "Cámara");
                cam.clearFlags = CameraClearFlags.Skybox;
                cam.farClipPlane = Mathf.Max(cam.farClipPlane, 500f);
            }
            DynamicGI.UpdateEnvironment();
        }

        // ================================================================ suelo, plaza, caminos

        static void CrearSuelo(Transform raiz, Dictionary<string, Material> mats)
        {
            var suelo = Objeto("Cesped", raiz, Quad(new Rect(-330f, -340f, 640f, 640f), Suelo, 4f), mats["Cesped"]);
            var bc = suelo.AddComponent<BoxCollider>();
            bc.center = new Vector3(-10f, Suelo - 0.25f, -20f);
            bc.size = new Vector3(640f, 0.5f, 640f);

            var plaza = Rect.MinMaxRect(Edificio.xMin - MargenPlaza, Edificio.yMin - MargenPlaza, Edificio.xMax + MargenPlaza, Edificio.yMax + MargenPlaza);
            Objeto("Plaza", raiz, Quad(plaza, Suelo + 0.03f, 2f), mats["Adoquin"]);
        }

        static List<Vector4> CrearCaminos(Transform raiz, Dictionary<string, Material> mats)
        {
            var padre = new GameObject("Caminos").transform;
            padre.SetParent(raiz, false);
            var segmentos = new List<Vector4>();
            Vector2 c = Edificio.center;
            for (int i = 0; i < Bloques.GetLength(0); i++)
            {
                var b = RectBloque(i);
                // Camino en L desde el borde de la plaza hasta el bloque.
                Vector2 desde = new Vector2(Mathf.Clamp(b.center.x, Edificio.xMin - MargenPlaza, Edificio.xMax + MargenPlaza),
                                            Mathf.Clamp(b.center.y, Edificio.yMin - MargenPlaza, Edificio.yMax + MargenPlaza));
                Vector2 codo = new Vector2(b.center.x, desde.y);
                Vector2 hasta = new Vector2(b.center.x, Mathf.Clamp(desde.y, b.yMin, b.yMax));
                if (Mathf.Abs(b.center.y - c.y) < Mathf.Abs(b.center.x - c.x))
                {
                    codo = new Vector2(desde.x, b.center.y);
                    hasta = new Vector2(Mathf.Clamp(desde.x, b.xMin, b.xMax), b.center.y);
                }
                AgregarTramo(padre, mats, desde, codo, segmentos);
                AgregarTramo(padre, mats, codo, hasta, segmentos);
            }
            return segmentos;
        }

        static void AgregarTramo(Transform padre, Dictionary<string, Material> mats, Vector2 a, Vector2 b, List<Vector4> segmentos)
        {
            if ((a - b).sqrMagnitude < 0.5f) return;
            const float ancho = 3f;
            var r = Rect.MinMaxRect(Mathf.Min(a.x, b.x) - ancho / 2, Mathf.Min(a.y, b.y) - ancho / 2,
                                    Mathf.Max(a.x, b.x) + ancho / 2, Mathf.Max(a.y, b.y) + ancho / 2);
            Objeto("Camino", padre, Quad(r, Suelo + 0.02f, 2f), mats["Adoquin"]);
            segmentos.Add(new Vector4(a.x, a.y, b.x, b.y));
        }

        // ================================================================ bloques de aulas

        static Rect RectBloque(int i) => Rect.MinMaxRect(Bloques[i, 0], Bloques[i, 1], Bloques[i, 2], Bloques[i, 3]);

        static List<Rect> CrearBloques(Transform raiz, Dictionary<string, Material> mats)
        {
            var padre = new GameObject("Bloques_Aulas").transform;
            padre.SetParent(raiz, false);
            var lista = new List<Rect>();
            string[] fachadas = { "Fachada_Crema", "Fachada_Gris", "Fachada_Ladrillo" };
            for (int i = 0; i < Bloques.GetLength(0); i++)
            {
                var r = RectBloque(i);
                float alto = Bloques[i, 4] * AlturaPiso + 0.6f;
                var malla = Caja(r, Suelo, alto);
                GuardarMalla(malla, "Bloque_" + (char)('A' + i));
                var go = Objeto("Bloque_" + (char)('A' + i), padre, malla,
                    mats[fachadas[(int)Bloques[i, 5]]], mats["Techo"]);
                var bc = go.AddComponent<BoxCollider>();
                bc.center = new Vector3(r.center.x, Suelo + alto / 2, r.center.y);
                bc.size = new Vector3(r.width, alto, r.height);
                lista.Add(r);
            }
            lista.Add(Rect.MinMaxRect(Edificio.xMin - MargenPlaza, Edificio.yMin - MargenPlaza, Edificio.xMax + MargenPlaza, Edificio.yMax + MargenPlaza));
            return lista;
        }

        /// <summary>Caja con UV en metros (un vano de 4 m × un piso de 3,5 m por repetición). Submalla 0 fachada, 1 techo.</summary>
        static Mesh Caja(Rect r, float y0, float alto)
        {
            var m = new ConstructorMalla(2);
            float y1 = y0 + alto;
            Vector3[] p =
            {
                new Vector3(r.xMin, y0, r.yMin), new Vector3(r.xMax, y0, r.yMin), new Vector3(r.xMax, y0, r.yMax), new Vector3(r.xMin, y0, r.yMax),
                new Vector3(r.xMin, y1, r.yMin), new Vector3(r.xMax, y1, r.yMin), new Vector3(r.xMax, y1, r.yMax), new Vector3(r.xMin, y1, r.yMax),
            };
            float vy = alto / AlturaPiso;
            void Cara(int a, int b, int c, int d, float largo)
            {
                float u = Mathf.Max(1f, Mathf.Round(largo / AnchoVano));
                // a-b-c-d va en sentido antihorario visto desde fuera: se pasa invertido.
                m.Quad(0, p[a], p[d], p[c], p[b], new Vector2(0, 0), new Vector2(0, vy), new Vector2(u, vy), new Vector2(u, 0));
            }
            Cara(0, 1, 5, 4, r.width);   // -z
            Cara(1, 2, 6, 5, r.height);  // +x
            Cara(2, 3, 7, 6, r.width);   // +z
            Cara(3, 0, 4, 7, r.height);  // -x
            m.Quad(1, p[4], p[7], p[6], p[5],
                new Vector2(r.xMin, r.yMin) / 2f, new Vector2(r.xMin, r.yMax) / 2f, new Vector2(r.xMax, r.yMax) / 2f, new Vector2(r.xMax, r.yMin) / 2f);
            return m.Crear("Caja");
        }

        // ================================================================ vegetación

        static void CrearVegetacion(Transform raiz, Dictionary<string, Material> mats, List<Rect> obstaculos, List<Vector4> caminos)
        {
            var padre = new GameObject("Vegetacion").transform;
            padre.SetParent(raiz, false);
            var rnd = new System.Random(Semilla);

            var arboles = new List<(Mesh malla, Material copa)>();
            string[] copas = { "Copa_1", "Copa_2", "Copa_3" };
            for (int v = 0; v < 4; v++)
            {
                var malla = ArbolFrondoso(new System.Random(Semilla + v));
                GuardarMalla(malla, "Arbol_Frondoso_" + v);
                arboles.Add((malla, mats[copas[v % 3]]));
            }
            for (int v = 0; v < 2; v++)
            {
                var malla = ArbolConifera(new System.Random(Semilla + 10 + v));
                GuardarMalla(malla, "Arbol_Conifera_" + v);
                arboles.Add((malla, mats["Copa_Conifera"]));
            }
            var arbustos = new List<Mesh>();
            for (int v = 0; v < 3; v++)
            {
                var malla = Arbusto(new System.Random(Semilla + 20 + v));
                GuardarMalla(malla, "Arbusto_" + v);
                arbustos.Add(malla);
            }

            var puestos = new List<Vector2>();
            bool Libre(Vector2 p, float sep, float margenObst)
            {
                if (ZonaSegura.Contains(p)) return false;
                foreach (var o in obstaculos)
                    if (p.x > o.xMin - margenObst && p.x < o.xMax + margenObst && p.y > o.yMin - margenObst && p.y < o.yMax + margenObst) return false;
                foreach (var s in caminos)
                    if (DistSegmento(p, new Vector2(s.x, s.y), new Vector2(s.z, s.w)) < 3f) return false;
                foreach (var q in puestos) if ((p - q).sqrMagnitude < sep * sep) return false;
                return true;
            }

            // Árboles: más densos cerca del edificio (se ven desde las aulas) y dispersos hacia lejos.
            var grupoArboles = new GameObject("Arboles").transform;
            grupoArboles.SetParent(padre, false);
            Vector2 centro = Edificio.center;
            int colocados = 0, intentos = 0;
            while (colocados < 190 && intentos++ < 20000)
            {
                float t = (float)rnd.NextDouble();
                float radio = Mathf.Lerp(26f, 190f, t * t);
                float ang = (float)(rnd.NextDouble() * Mathf.PI * 2);
                var p = centro + new Vector2(Mathf.Cos(ang), Mathf.Sin(ang)) * radio;
                if (!Libre(p, 6.5f, 3f)) continue;
                puestos.Add(p);
                var tipo = arboles[rnd.Next(arboles.Count)];
                var go = Objeto("Arbol_" + colocados, grupoArboles, tipo.malla, mats["Tronco"], tipo.copa);
                go.transform.position = new Vector3(p.x, Suelo, p.y);
                go.transform.rotation = Quaternion.Euler(0, (float)rnd.NextDouble() * 360f, 0);
                go.transform.localScale = Vector3.one * Mathf.Lerp(0.8f, 1.35f, (float)rnd.NextDouble());
                colocados++;
            }

            // Fila de árboles frente a la fachada de las aulas (norte), entre la plaza y el bloque A.
            for (float x = Edificio.xMin + 2f; x < Edificio.xMax; x += 8f)
            {
                var p = new Vector2(x + (float)rnd.NextDouble() * 2f, Edificio.yMax + MargenPlaza + 5f);
                if (!Libre(p, 5f, 0.5f)) continue;
                puestos.Add(p);
                var go = Objeto("Arbol_Fila", grupoArboles, arboles[rnd.Next(4)].malla, mats["Tronco"], mats[copas[rnd.Next(3)]]);
                go.transform.position = new Vector3(p.x, Suelo, p.y);
                go.transform.rotation = Quaternion.Euler(0, (float)rnd.NextDouble() * 360f, 0);
                go.transform.localScale = Vector3.one * Mathf.Lerp(0.95f, 1.2f, (float)rnd.NextDouble());
            }

            // Arbustos alrededor de la plaza y al pie de los otros bloques.
            var grupoArbustos = new GameObject("Arbustos").transform;
            grupoArbustos.SetParent(padre, false);
            var bordes = new List<Rect>(obstaculos);
            int n = 0;
            foreach (var r in bordes)
            {
                float perimetro = 2 * (r.width + r.height);
                for (float d = 0; d < perimetro; d += 3.2f + (float)rnd.NextDouble() * 2f)
                {
                    var p = PuntoPerimetro(r, d, 1.6f);
                    if (ZonaSegura.Contains(p)) continue;
                    bool enCamino = false;
                    foreach (var s in caminos) if (DistSegmento(p, new Vector2(s.x, s.y), new Vector2(s.z, s.w)) < 2.8f) { enCamino = true; break; }
                    if (enCamino) continue;
                    var go = Objeto("Arbusto_" + n++, grupoArbustos, arbustos[rnd.Next(arbustos.Count)], mats["Arbusto"]);
                    go.transform.position = new Vector3(p.x, Suelo, p.y);
                    go.transform.rotation = Quaternion.Euler(0, (float)rnd.NextDouble() * 360f, 0);
                    go.transform.localScale = Vector3.one * Mathf.Lerp(0.75f, 1.2f, (float)rnd.NextDouble());
                }
            }
        }

        static Vector2 PuntoPerimetro(Rect r, float d, float fuera)
        {
            float w = r.width, h = r.height;
            if (d < w) return new Vector2(r.xMin + d, r.yMin - fuera);
            d -= w; if (d < h) return new Vector2(r.xMax + fuera, r.yMin + d);
            d -= h; if (d < w) return new Vector2(r.xMax - d, r.yMax + fuera);
            d -= w; return new Vector2(r.xMin - fuera, r.yMax - d);
        }

        static float DistSegmento(Vector2 p, Vector2 a, Vector2 b)
        {
            var ab = b - a;
            float t = ab.sqrMagnitude < 1e-4f ? 0 : Mathf.Clamp01(Vector2.Dot(p - a, ab) / ab.sqrMagnitude);
            return Vector2.Distance(p, a + ab * t);
        }

        static Mesh ArbolFrondoso(System.Random rnd)
        {
            var m = new ConstructorMalla(2);
            float altoTronco = Mathf.Lerp(2.6f, 3.6f, (float)rnd.NextDouble());
            m.Cilindro(0, Vector3.zero, 0.24f, 0.16f, altoTronco + 0.8f, 6);
            int lobulos = 3 + rnd.Next(2);
            for (int i = 0; i < lobulos; i++)
            {
                float ang = i * Mathf.PI * 2 / lobulos + (float)rnd.NextDouble();
                float r = Mathf.Lerp(1.5f, 2.2f, (float)rnd.NextDouble());
                var c = new Vector3(Mathf.Cos(ang) * 1.1f, altoTronco + 1.2f + (float)rnd.NextDouble() * 1.2f, Mathf.Sin(ang) * 1.1f);
                m.Icosfera(1, c, new Vector3(r, r * 0.85f, r), rnd, 0.18f);
            }
            m.Icosfera(1, new Vector3(0, altoTronco + 2.6f, 0), Vector3.one * 1.7f, rnd, 0.18f);
            return m.Crear("Arbol");
        }

        static Mesh ArbolConifera(System.Random rnd)
        {
            var m = new ConstructorMalla(2);
            m.Cilindro(0, Vector3.zero, 0.22f, 0.12f, 2.2f, 6);
            float y = 1.4f, r = 2.4f;
            for (int i = 0; i < 4; i++)
            {
                float h = 3.2f - i * 0.35f;
                m.Cono(1, new Vector3(0, y, 0), r, h, 8, (float)rnd.NextDouble() * 45f);
                y += h * 0.55f; r *= 0.74f;
            }
            return m.Crear("Conifera");
        }

        static Mesh Arbusto(System.Random rnd)
        {
            var m = new ConstructorMalla(1);
            m.Icosfera(0, new Vector3(0, 0.45f, 0), new Vector3(0.9f, 0.65f, 0.9f), rnd, 0.22f);
            m.Icosfera(0, new Vector3(0.55f, 0.35f, 0.2f), new Vector3(0.6f, 0.5f, 0.6f), rnd, 0.22f);
            return m.Crear("Arbusto");
        }

        // ================================================================ cordillera lejana

        static void CrearMontanas(Transform raiz, Dictionary<string, Material> mats)
        {
            var m = new ConstructorMalla(1);
            var rnd = new System.Random(Semilla + 99);
            const int pasos = 96;
            Vector3 c = new Vector3(Edificio.center.x, Suelo - 2f, Edificio.center.y);
            var cimas = new float[pasos];
            for (int i = 0; i < pasos; i++)
                cimas[i] = 35f + 45f * Mathf.PerlinNoise(i * 0.21f, 3.7f) + 30f * Mathf.PerlinNoise(i * 0.63f, 9.1f) + (float)rnd.NextDouble() * 8f;
            for (int i = 0; i < pasos; i++)
            {
                int j = (i + 1) % pasos;
                float a0 = i * Mathf.PI * 2 / pasos, a1 = j * Mathf.PI * 2 / pasos;
                Vector3 D(float a, float r, float y) => c + new Vector3(Mathf.Cos(a) * r, y, Mathf.Sin(a) * r);
                Vector3 b0 = D(a0, 360f, 0), b1 = D(a1, 360f, 0);
                Vector3 t0 = D(a0, 400f, cimas[i]), t1 = D(a1, 400f, cimas[j]);
                Vector3 e0 = D(a0, 450f, cimas[i] * 0.6f), e1 = D(a1, 450f, cimas[j] * 0.6f);
                // Ladera interior mirando al campus y ladera exterior hacia afuera.
                m.Tri(0, b0, t1, t0); m.Tri(0, b0, b1, t1);
                m.Tri(0, t0, e1, e0); m.Tri(0, t0, t1, e1);
            }
            var malla = m.Crear("Cordillera");
            GuardarMalla(malla, "Cordillera");
            var go = Objeto("Cordillera", raiz, malla, mats["Montana"]);
            go.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
        }

        // ================================================================ utilidades de escena

        static GameObject Objeto(string nombre, Transform padre, Mesh malla, params Material[] materiales)
        {
            var go = new GameObject(nombre);
            go.transform.SetParent(padre, false);
            go.AddComponent<MeshFilter>().sharedMesh = malla;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterials = materiales;
            mr.receiveGI = ReceiveGI.LightProbes;
            // Las light probes horneadas son del interior (oscuras afuera): se usa la luz ambiental del cielo.
            mr.lightProbeUsage = LightProbeUsage.Off;
            // Estático para batching, pero fuera del lightmap: no exige volver a hornear el interior.
            GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccludeeStatic);
            return go;
        }

        static Mesh Quad(Rect r, float y, float metrosPorRepeticion)
        {
            var m = new ConstructorMalla(1);
            Vector2 Uv(float x, float z) => new Vector2(x, z) / metrosPorRepeticion;
            m.Quad(0, new Vector3(r.xMin, y, r.yMin), new Vector3(r.xMin, y, r.yMax), new Vector3(r.xMax, y, r.yMax), new Vector3(r.xMax, y, r.yMin),
                Uv(r.xMin, r.yMin), Uv(r.xMin, r.yMax), Uv(r.xMax, r.yMax), Uv(r.xMax, r.yMin));
            return m.Crear("Plano");
        }

        static void CrearCarpetas()
        {
            foreach (var sub in new[] { "Materiales", "Texturas", "Mallas" })
                if (!AssetDatabase.IsValidFolder(Raiz + "/" + sub)) AssetDatabase.CreateFolder(Raiz, sub);
        }

        static void GuardarMalla(Mesh malla, string nombre)
        {
            string ruta = $"{Raiz}/Mallas/{nombre}.asset";
            var existente = AssetDatabase.LoadAssetAtPath<Mesh>(ruta);
            if (existente != null) AssetDatabase.DeleteAsset(ruta);
            malla.name = nombre;
            AssetDatabase.CreateAsset(malla, ruta);
        }

        // ================================================================ materiales y texturas

        static Dictionary<string, Material> CrearMateriales()
        {
            var d = new Dictionary<string, Material>();
            var cesped = Textura("T_Cesped", 256, (x, y) =>
            {
                float n = Ruido(x, y, 8, 1) * 0.5f + Ruido(x, y, 32, 2) * 0.35f + Ruido(x, y, 128, 3) * 0.15f;
                return Color.Lerp(new Color(0.24f, 0.40f, 0.14f), new Color(0.42f, 0.56f, 0.22f), n);
            });
            var adoquin = Textura("T_Adoquin", 256, (x, y) =>
            {
                float n = Ruido(x, y, 64, 4) * 0.6f + Ruido(x, y, 128, 5) * 0.4f;
                bool junta = x % 128 < 3 || (y + (x / 128 % 2) * 64) % 128 < 3;
                var c = Color.Lerp(new Color(0.62f, 0.6f, 0.57f), new Color(0.74f, 0.72f, 0.68f), n);
                return junta ? c * 0.72f : c;
            });
            var fachada = Textura("T_Fachada_Aulas", 256, (x, y) =>
            {
                float n = Ruido(x, y, 64, 6);
                var muro = Color.Lerp(new Color(0.86f, 0.85f, 0.82f), new Color(0.95f, 0.94f, 0.91f), n);
                bool ventana = x > 26 && x < 230 && y > 78 && y < 218;
                bool marco = x > 22 && x < 234 && y > 74 && y < 222;
                bool alfeizar = x > 18 && x < 238 && y > 66 && y <= 74;
                bool parteluz = Mathf.Abs(x - 128) < 3 || Mathf.Abs(y - 168) < 2;
                if (ventana && !parteluz)
                {
                    float g = (y - 78) / 140f;
                    return Color.Lerp(new Color(0.16f, 0.24f, 0.32f), new Color(0.42f, 0.55f, 0.66f), g * 0.8f + n * 0.2f);
                }
                if (ventana || marco) return new Color(0.32f, 0.33f, 0.35f);
                if (alfeizar) return muro * 0.78f;
                if (y < 6) return muro * 0.85f; // franja de losa
                return muro;
            });
            var techo = Textura("T_Techo", 128, (x, y) =>
                Color.Lerp(new Color(0.45f, 0.45f, 0.46f), new Color(0.55f, 0.55f, 0.55f), Ruido(x, y, 32, 7)));

            d["Cesped"] = CrearMaterial("M_Cesped", cesped, Color.white, 0.05f);
            d["Adoquin"] = CrearMaterial("M_Adoquin", adoquin, Color.white, 0.1f);
            d["Fachada_Crema"] = CrearMaterial("M_Fachada_Crema", fachada, new Color(1f, 0.95f, 0.85f), 0.15f);
            d["Fachada_Gris"] = CrearMaterial("M_Fachada_Gris", fachada, new Color(0.86f, 0.88f, 0.9f), 0.15f);
            d["Fachada_Ladrillo"] = CrearMaterial("M_Fachada_Ladrillo", fachada, new Color(0.88f, 0.62f, 0.5f), 0.12f);
            d["Techo"] = CrearMaterial("M_Techo_Bloques", techo, Color.white, 0.05f);
            d["Tronco"] = CrearMaterial("M_Tronco", null, new Color(0.36f, 0.26f, 0.18f), 0.05f);
            d["Copa_1"] = CrearMaterial("M_Copa_1", null, new Color(0.25f, 0.45f, 0.17f), 0.08f);
            d["Copa_2"] = CrearMaterial("M_Copa_2", null, new Color(0.33f, 0.52f, 0.2f), 0.08f);
            d["Copa_3"] = CrearMaterial("M_Copa_3", null, new Color(0.2f, 0.38f, 0.16f), 0.08f);
            d["Copa_Conifera"] = CrearMaterial("M_Copa_Conifera", null, new Color(0.15f, 0.31f, 0.18f), 0.08f);
            d["Arbusto"] = CrearMaterial("M_Arbusto", null, new Color(0.27f, 0.45f, 0.2f), 0.08f);
            d["Montana"] = CrearMaterial("M_Cordillera", null, new Color(0.27f, 0.37f, 0.33f), 0f);

            string rutaCielo = Raiz + "/Materiales/M_Cielo_Manana.mat";
            var cielo = AssetDatabase.LoadAssetAtPath<Material>(rutaCielo);
            if (cielo == null)
            {
                cielo = new Material(Shader.Find("Skybox/Procedural"));
                AssetDatabase.CreateAsset(cielo, rutaCielo);
            }
            cielo.SetFloat("_SunDisk", 2f);
            cielo.SetFloat("_SunSize", 0.035f);
            cielo.SetFloat("_SunSizeConvergence", 6f);
            cielo.SetFloat("_AtmosphereThickness", 0.9f);
            cielo.SetColor("_SkyTint", new Color(0.46f, 0.56f, 0.72f));
            cielo.SetColor("_GroundColor", new Color(0.4f, 0.42f, 0.38f));
            cielo.SetFloat("_Exposure", 1.25f);
            EditorUtility.SetDirty(cielo);
            d["Cielo"] = cielo;

            AssetDatabase.SaveAssets();
            return d;
        }

        static Material CrearMaterial(string nombre, Texture2D tex, Color color, float suavidad)
        {
            string ruta = $"{Raiz}/Materiales/{nombre}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(ruta);
            var shader = Shader.Find("Universal Render Pipeline/Simple Lit") ?? Shader.Find("Universal Render Pipeline/Lit");
            if (mat == null)
            {
                mat = new Material(shader);
                AssetDatabase.CreateAsset(mat, ruta);
            }
            mat.shader = shader;
            mat.SetTexture("_BaseMap", tex);
            mat.SetColor("_BaseColor", color);
            mat.SetFloat("_Smoothness", suavidad);
            mat.enableInstancing = true;
            EditorUtility.SetDirty(mat);
            return mat;
        }

        static Texture2D Textura(string nombre, int tam, System.Func<int, int, Color> pixel)
        {
            var tex = new Texture2D(tam, tam, TextureFormat.RGB24, false);
            for (int y = 0; y < tam; y++)
                for (int x = 0; x < tam; x++)
                    tex.SetPixel(x, y, pixel(x, y));
            string ruta = $"{Raiz}/Texturas/{nombre}.png";
            File.WriteAllBytes(ruta, tex.EncodeToPNG());
            Object.DestroyImmediate(tex);
            AssetDatabase.ImportAsset(ruta);
            var imp = (TextureImporter)AssetImporter.GetAtPath(ruta);
            imp.wrapMode = TextureWrapMode.Repeat;
            imp.mipmapEnabled = true;
            imp.anisoLevel = 4;
            imp.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Texture2D>(ruta);
        }

        /// <summary>Ruido de valor periódico (la textura se repite sin costuras).</summary>
        static float Ruido(int x, int y, int celdas, int semilla)
        {
            const int tam = 256;
            float fx = x * celdas / (float)tam, fy = y * celdas / (float)tam;
            int x0 = Mathf.FloorToInt(fx), y0 = Mathf.FloorToInt(fy);
            float tx = fx - x0, ty = fy - y0;
            tx = tx * tx * (3 - 2 * tx); ty = ty * ty * (3 - 2 * ty);
            float H(int i, int j)
            {
                i = ((i % celdas) + celdas) % celdas; j = ((j % celdas) + celdas) % celdas;
                uint h = (uint)(i * 374761393 + j * 668265263 + semilla * 982451653);
                h = (h ^ (h >> 13)) * 1274126177u;
                return (h & 0xFFFF) / 65535f;
            }
            return Mathf.Lerp(Mathf.Lerp(H(x0, y0), H(x0 + 1, y0), tx), Mathf.Lerp(H(x0, y0 + 1), H(x0 + 1, y0 + 1), tx), ty);
        }

        // ================================================================ mallas low-poly (sombreado plano)

        class ConstructorMalla
        {
            readonly List<Vector3> _v = new List<Vector3>();
            readonly List<Vector3> _n = new List<Vector3>();
            readonly List<Vector2> _uv = new List<Vector2>();
            readonly List<int>[] _t;

            public ConstructorMalla(int submallas)
            {
                _t = new List<int>[submallas];
                for (int i = 0; i < submallas; i++) _t[i] = new List<int>();
            }

            public void Tri(int sub, Vector3 a, Vector3 b, Vector3 c) => Tri(sub, a, b, c, Vector2.zero, Vector2.right, Vector2.up);

            public void Tri(int sub, Vector3 a, Vector3 b, Vector3 c, Vector2 ua, Vector2 ub, Vector2 uc)
            {
                var n = Vector3.Cross(b - a, c - a).normalized;
                int i = _v.Count;
                _v.Add(a); _v.Add(b); _v.Add(c);
                _n.Add(n); _n.Add(n); _n.Add(n);
                _uv.Add(ua); _uv.Add(ub); _uv.Add(uc);
                _t[sub].Add(i); _t[sub].Add(i + 1); _t[sub].Add(i + 2);
            }

            /// <summary>Cuadrilátero a-b-c-d en sentido horario visto desde la cara visible (convención de Unity).</summary>
            public void Quad(int sub, Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector2 ua, Vector2 ub, Vector2 uc, Vector2 ud)
            {
                Tri(sub, a, b, c, ua, ub, uc);
                Tri(sub, a, c, d, ua, uc, ud);
            }

            public void Cilindro(int sub, Vector3 base0, float r0, float r1, float alto, int lados)
            {
                for (int i = 0; i < lados; i++)
                {
                    float a0 = i * Mathf.PI * 2 / lados, a1 = (i + 1) * Mathf.PI * 2 / lados;
                    Vector3 d0 = new Vector3(Mathf.Cos(a0), 0, Mathf.Sin(a0)), d1 = new Vector3(Mathf.Cos(a1), 0, Mathf.Sin(a1));
                    Vector3 p0 = base0 + d0 * r0, p1 = base0 + d1 * r0;
                    Vector3 q0 = base0 + d0 * r1 + Vector3.up * alto, q1 = base0 + d1 * r1 + Vector3.up * alto;
                    Tri(sub, p0, q0, q1); Tri(sub, p0, q1, p1);
                }
            }

            public void Cono(int sub, Vector3 base0, float r, float alto, int lados, float giro)
            {
                Vector3 punta = base0 + Vector3.up * alto;
                for (int i = 0; i < lados; i++)
                {
                    float a0 = (i * 360f / lados + giro) * Mathf.Deg2Rad, a1 = ((i + 1) * 360f / lados + giro) * Mathf.Deg2Rad;
                    Vector3 p0 = base0 + new Vector3(Mathf.Cos(a0), 0, Mathf.Sin(a0)) * r;
                    Vector3 p1 = base0 + new Vector3(Mathf.Cos(a1), 0, Mathf.Sin(a1)) * r;
                    Tri(sub, p0, punta, p1);
                    Tri(sub, p0, p1, base0);
                }
            }

            /// <summary>Icosfera de 80 caras con vértices desplazados al azar (aspecto de follaje).</summary>
            public void Icosfera(int sub, Vector3 centro, Vector3 radio, System.Random rnd, float irregular)
            {
                float t = (1f + Mathf.Sqrt(5f)) / 2f;
                var v = new List<Vector3>
                {
                    new Vector3(-1, t, 0), new Vector3(1, t, 0), new Vector3(-1, -t, 0), new Vector3(1, -t, 0),
                    new Vector3(0, -1, t), new Vector3(0, 1, t), new Vector3(0, -1, -t), new Vector3(0, 1, -t),
                    new Vector3(t, 0, -1), new Vector3(t, 0, 1), new Vector3(-t, 0, -1), new Vector3(-t, 0, 1),
                };
                int[] caras =
                {
                    0,11,5, 0,5,1, 0,1,7, 0,7,10, 0,10,11, 1,5,9, 5,11,4, 11,10,2, 10,7,6, 7,1,8,
                    3,9,4, 3,4,2, 3,2,6, 3,6,8, 3,8,9, 4,9,5, 2,4,11, 6,2,10, 8,6,7, 9,8,1,
                };
                var medios = new Dictionary<long, int>();
                int Medio(int a, int b)
                {
                    long k = a < b ? ((long)a << 32) | (uint)b : ((long)b << 32) | (uint)a;
                    if (medios.TryGetValue(k, out int idx)) return idx;
                    v.Add((v[a] + v[b]) * 0.5f);
                    medios[k] = v.Count - 1;
                    return v.Count - 1;
                }
                var sub1 = new List<int>();
                for (int i = 0; i < caras.Length; i += 3)
                {
                    int a = caras[i], b = caras[i + 1], c = caras[i + 2];
                    int ab = Medio(a, b), bc = Medio(b, c), ca = Medio(c, a);
                    sub1.AddRange(new[] { a, ab, ca, b, bc, ab, c, ca, bc, ab, bc, ca });
                }
                var pos = new Vector3[v.Count];
                for (int i = 0; i < v.Count; i++)
                {
                    float k = 1f + ((float)rnd.NextDouble() * 2f - 1f) * irregular;
                    var n = v[i].normalized * k;
                    pos[i] = centro + Vector3.Scale(n, radio);
                }
                for (int i = 0; i < sub1.Count; i += 3) Tri(sub, pos[sub1[i]], pos[sub1[i + 1]], pos[sub1[i + 2]]);
            }

            public Mesh Crear(string nombre)
            {
                var m = new Mesh { name = nombre };
                if (_v.Count > 65000) m.indexFormat = IndexFormat.UInt32;
                m.SetVertices(_v);
                m.SetNormals(_n);
                m.SetUVs(0, _uv);
                m.subMeshCount = _t.Length;
                for (int i = 0; i < _t.Length; i++) m.SetTriangles(_t[i], i);
                m.RecalculateBounds();
                return m;
            }
        }
    }
}
