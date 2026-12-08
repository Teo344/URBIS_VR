using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace URBIS.Entorno.EditorTools
{
    /// <summary>
    /// Mejoras del edificio principal (escena Piso_Edificio):
    ///  1. Pisos elevados (2, 3 y 4): las puertas de vidrio de fachada (que en el piso 1 son entradas
    ///     reales) se reemplazan por antepecho de pared + ventana, como el resto de la fachada.
    ///     El FBX comparte una sola malla para los cuatro pisos, así que se crea una copia sin esas
    ///     puertas para los pisos elevados y el piso 1 conserva la original.
    ///  2. Claraboya de vidrio (cubierta piramidal con perfilería) sobre el patio central.
    /// Menú: URBIS ▸ Edificio ▸ Aplicar mejoras. Se puede volver a ejecutar: regenera todo.
    /// </summary>
    public static class ConstructorMejorasEdificio
    {
        const string RaizEdificio = "LAB_Piso_Edificio";
        const string PisoBase = "P1_Planta4_Estructura";
        static readonly string[] PisosElevados = { "P2_Planta4_Estructura", "P3_Planta4_Estructura", "Planta4_Estructura" };
        const string Carpeta = "Assets/URBIS/Modelos/Edificio/Generado";
        const string NombreRelleno = "Rellenos_Fachada";
        const string NombreClaraboya = "Claraboya_Patio";

        // Submallas del FBX (orden de materiales de *_Planta4_Estructura).
        const int SubPared = 0, SubPerfil = 2, SubVidrioOscuro = 4;

        /// <summary>Vano de puerta en fachada, en coordenadas locales del piso (y = 0 es el piso terminado).</summary>
        struct Vano
        {
            public Vector2 centro;      // x, z
            public bool alongX;         // el vano corre a lo largo de X (fachada sur/norte) o de Z
            public float ancho;         // luz entre jambas
            public float muro0, muro1;  // caras del muro (z si alongX, x si no)
            public int parantes;        // parantes intermedios de la ventana
        }

        static readonly Vano[] Vanos =
        {
            new Vano { centro = new Vector2(-21.634f, -41.81f), alongX = true,  ancho = 3.02f, muro0 = -41.885f, muro1 = -41.735f, parantes = 2 }, // sur, doble
            new Vano { centro = new Vector2(-6.89f,  -20.11f), alongX = false, ancho = 1.80f, muro0 = -6.965f,  muro1 = -6.815f,  parantes = 1 }, // este
            new Vano { centro = new Vector2(-30.89f, -39.51f), alongX = false, ancho = 1.80f, muro0 = -30.965f, muro1 = -30.815f, parantes = 1 }, // oeste
        };
        const float AlturaAntepecho = 1.0f;   // igual que las ventanas existentes
        const float AlturaDintel = 2.22f;     // cara inferior del perfil superior que se conserva

        // Patio: borde exterior del antepecho del pozo (local del piso) y cubierta del edificio.
        static readonly Rect Patio = Rect.MinMaxRect(-25.08f, -36.0f, -12.70f, -23.62f);
        const float AnilloPatio = 0.38f;
        const float CotaCubierta = 12.0f;
        const float AlturaBordillo = 0.35f;
        const float AlturaPiramide = 2.2f;

        [MenuItem("URBIS/Edificio/Aplicar mejoras (ventanas en pisos altos + claraboya)")]
        public static void Aplicar()
        {
            var raiz = GameObject.Find(RaizEdificio);
            var baseGo = raiz != null ? raiz.transform.Find(PisoBase) : null;
            if (baseGo == null) { Debug.LogError("[MejorasEdificio] No se encontró " + RaizEdificio + "/" + PisoBase); return; }
            if (!AssetDatabase.IsValidFolder(Carpeta)) AssetDatabase.CreateFolder("Assets/URBIS/Modelos/Edificio", "Generado");

            var original = baseGo.GetComponent<MeshFilter>().sharedMesh;
            var mats = baseGo.GetComponent<MeshRenderer>().sharedMaterials;

            // 1 · Malla de piso elevado sin puertas de fachada
            var elevada = SinPuertas(original);
            elevada = Guardar(elevada, "Planta_Elevada_Estructura");
            var relleno = Guardar(MallaRelleno(), "Relleno_Fachada_Ventanas");

            foreach (var nombre in PisosElevados)
            {
                var piso = raiz.transform.Find(nombre);
                if (piso == null) { Debug.LogWarning("[MejorasEdificio] Falta " + nombre); continue; }
                Undo.RecordObject(piso.GetComponent<MeshFilter>(), "Mejoras edificio");
                piso.GetComponent<MeshFilter>().sharedMesh = elevada;
                var mc = piso.GetComponent<MeshCollider>();
                if (mc != null) { Undo.RecordObject(mc, "Mejoras edificio"); mc.sharedMesh = elevada; }

                var viejo = piso.Find(NombreRelleno);
                if (viejo != null) Undo.DestroyObjectImmediate(viejo.gameObject);
                var go = Objeto(NombreRelleno, piso, relleno, mats[SubPared], mats[SubPerfil], mats[SubVidrioOscuro]);
                // Colisión de cada vano completo: la malla nueva ya no tiene el vidrio de la puerta.
                foreach (var v in Vanos)
                {
                    var bc = go.AddComponent<BoxCollider>();
                    float m = (v.muro0 + v.muro1) / 2, e = v.muro1 - v.muro0;
                    bc.center = v.alongX ? new Vector3(v.centro.x, AlturaDintel / 2, m) : new Vector3(m, AlturaDintel / 2, v.centro.y);
                    bc.size = v.alongX ? new Vector3(v.ancho, AlturaDintel, e) : new Vector3(e, AlturaDintel, v.ancho);
                }
            }

            // 2 · Claraboya sobre el patio
            var vieja = raiz.transform.Find(NombreClaraboya);
            if (vieja != null) Undo.DestroyObjectImmediate(vieja.gameObject);
            var claraboya = new GameObject(NombreClaraboya);
            Undo.RegisterCreatedObjectUndo(claraboya, "Claraboya");
            claraboya.transform.SetParent(raiz.transform, false);

            var estructura = Guardar(MallaEstructuraClaraboya(), "Claraboya_Estructura");
            Objeto("Estructura", claraboya.transform, estructura, mats[SubPared], mats[SubPerfil]);
            var vidrio = Guardar(MallaVidrioClaraboya(), "Claraboya_Vidrio");
            var goVidrio = Objeto("Vidrio", claraboya.transform, vidrio, MaterialVidrioClaro());
            var mrVidrio = goVidrio.GetComponent<MeshRenderer>();
            mrVidrio.shadowCastingMode = ShadowCastingMode.Off;   // deja pasar el sol al patio
            GameObjectUtility.SetStaticEditorFlags(goVidrio, StaticEditorFlags.BatchingStatic);

            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(raiz.scene);
            Debug.Log("[MejorasEdificio] Ventanas en pisos 2-4 y claraboya del patio aplicadas.");
        }

        // ================================================================ malla sin puertas

        static Mesh SinPuertas(Mesh src)
        {
            var dst = new Mesh { name = "Planta_Elevada_Estructura", indexFormat = src.indexFormat };
            var v = src.vertices;
            dst.vertices = v;
            dst.normals = src.normals;
            if (src.tangents.Length > 0) dst.tangents = src.tangents;
            var uv = new List<Vector2>(); src.GetUVs(0, uv); dst.SetUVs(0, uv);
            var uv2 = new List<Vector2>(); src.GetUVs(1, uv2); if (uv2.Count > 0) dst.SetUVs(1, uv2);
            if (src.colors.Length > 0) dst.colors = src.colors;
            dst.subMeshCount = src.subMeshCount;

            int quitados = 0;
            for (int s = 0; s < src.subMeshCount; s++)
            {
                var tri = src.GetTriangles(s);
                if (s != SubPerfil && s != SubVidrioOscuro) { dst.SetTriangles(tri, s); continue; }
                var lista = new List<int>(tri.Length);
                for (int i = 0; i < tri.Length; i += 3)
                {
                    if (EnPuerta(v[tri[i]]) && EnPuerta(v[tri[i + 1]]) && EnPuerta(v[tri[i + 2]])) { quitados++; continue; }
                    lista.Add(tri[i]); lista.Add(tri[i + 1]); lista.Add(tri[i + 2]);
                }
                dst.SetTriangles(lista, s);
            }
            dst.RecalculateBounds();
            Debug.Log($"[MejorasEdificio] Triángulos de puertas quitados: {quitados}");
            return dst;
        }

        /// <summary>
        /// Hoja de vidrio y parante central de la puerta. El marco perimetral (jambas de 6 cm en los bordes
        /// y dintel) queda fuera de la franja central y se conserva: sirve de marco a la ventana nueva.
        /// </summary>
        static bool EnPuerta(Vector3 p)
        {
            if (p.y < 0.01f || p.y > AlturaDintel + 0.005f) return false;
            foreach (var v in Vanos)
            {
                float a = v.alongX ? p.x : p.z, c = v.alongX ? v.centro.x : v.centro.y;
                float n = v.alongX ? p.z : p.x;
                if (Mathf.Abs(a - c) <= v.ancho / 2 - Jamba + 0.02f && n >= v.muro0 - 0.01f && n <= v.muro1 + 0.01f) return true;
            }
            return false;
        }

        const float Jamba = 0.06f;   // ancho de las jambas originales del marco de la puerta

        // ================================================================ antepecho + ventana

        static Mesh MallaRelleno()
        {
            var m = new Malla(3);
            const float perfil = 0.05f, fondoPerfil = 0.10f;
            foreach (var v in Vanos)
            {
                float mid = (v.muro0 + v.muro1) / 2;
                float a0 = (v.alongX ? v.centro.x : v.centro.y) - v.ancho / 2, a1 = a0 + v.ancho;

                // Muro bajo (antepecho) con el mismo espesor que la fachada.
                m.Caja(0, P(v, a0, 0f, v.muro0), P(v, a1, AlturaAntepecho, v.muro1));
                // Las jambas y el dintel son los del marco original de la puerta; se agregan la repisa y los parantes.
                float i0 = a0 + Jamba, i1 = a1 - Jamba;
                m.Caja(1, P(v, i0, AlturaAntepecho, mid - fondoPerfil / 2), P(v, i1, AlturaAntepecho + perfil, mid + fondoPerfil / 2));
                for (int i = 1; i <= v.parantes; i++)
                {
                    float x = Mathf.Lerp(i0, i1, i / (float)(v.parantes + 1));
                    m.Caja(1, P(v, x - perfil / 2, AlturaAntepecho + perfil, mid - fondoPerfil / 2), P(v, x + perfil / 2, AlturaDintel, mid + fondoPerfil / 2));
                }
                // Vidrio oscuro como el de las demás ventanas de la fachada.
                m.Caja(2, P(v, i0, AlturaAntepecho + perfil, mid - 0.005f), P(v, i1, AlturaDintel, mid + 0.005f));
            }
            return m.Crear("Relleno_Fachada_Ventanas", true);
        }

        /// <summary>Punto en coordenadas del vano: a lo largo, altura, profundidad.</summary>
        static Vector3 P(Vano v, float a, float y, float n) => v.alongX ? new Vector3(a, y, n) : new Vector3(n, y, a);

        // ================================================================ claraboya

        static Mesh MallaEstructuraClaraboya()
        {
            var m = new Malla(2);
            float y0 = CotaCubierta, y1 = CotaCubierta + AlturaBordillo;
            var r = Patio;
            // Bordillo de hormigón sobre el antepecho del patio (cierra la junta con la cubierta).
            m.Caja(0, new Vector3(r.xMin, y0, r.yMin), new Vector3(r.xMax, y1, r.yMin + AnilloPatio));
            m.Caja(0, new Vector3(r.xMin, y0, r.yMax - AnilloPatio), new Vector3(r.xMax, y1, r.yMax));
            m.Caja(0, new Vector3(r.xMin, y0, r.yMin + AnilloPatio), new Vector3(r.xMin + AnilloPatio, y1, r.yMax - AnilloPatio));
            m.Caja(0, new Vector3(r.xMax - AnilloPatio, y0, r.yMin + AnilloPatio), new Vector3(r.xMax, y1, r.yMax - AnilloPatio));

            // Perfilería: solera perimetral, limatesas, cabios y correas.
            Vector3[] b = Base(y1);
            Vector3 cima = Cima(y1);
            const float g = 0.09f;
            for (int i = 0; i < 4; i++)
            {
                Vector3 p0 = b[i], p1 = b[(i + 1) % 4];
                m.Viga(1, p0, p1, 0.14f, 0.12f);           // solera
                m.Viga(1, p0, cima, g, g);                  // limatesa
                for (int k = 1; k <= 4; k++)                // cabios: del borde a la cima (quedan en el plano de la cara)
                    m.Viga(1, Vector3.Lerp(p0, p1, k / 5f), cima, g * 0.8f, g * 0.8f);
                for (int k = 1; k <= 2; k++)                // correas horizontales
                {
                    float t = k / 3f;
                    m.Viga(1, Vector3.Lerp(p0, cima, t), Vector3.Lerp(p1, cima, t), g * 0.8f, g * 0.8f);
                }
            }
            return m.Crear("Claraboya_Estructura", true);
        }

        static Mesh MallaVidrioClaraboya()
        {
            var m = new Malla(1);
            Vector3[] b = Base(CotaCubierta + AlturaBordillo);
            Vector3 cima = Cima(CotaCubierta + AlturaBordillo) + Vector3.down * 0.02f;
            for (int i = 0; i < 4; i++) m.Tri(0, b[i], cima, b[(i + 1) % 4]);   // material de doble cara
            return m.Crear("Claraboya_Vidrio", false);
        }

        static Vector3[] Base(float y) => new[]
        {
            new Vector3(Patio.xMin, y, Patio.yMin), new Vector3(Patio.xMin, y, Patio.yMax),
            new Vector3(Patio.xMax, y, Patio.yMax), new Vector3(Patio.xMax, y, Patio.yMin),
        };

        static Vector3 Cima(float y) => new Vector3(Patio.center.x, y + AlturaPiramide, Patio.center.y);

        static Material MaterialVidrioClaro()
        {
            const string ruta = "Assets/URBIS/Entorno/Materiales/M_Vidrio_Claraboya.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(ruta);
            if (mat == null)
            {
                mat = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                AssetDatabase.CreateAsset(mat, ruta);
            }
            mat.SetColor("_BaseColor", new Color(0.78f, 0.9f, 0.95f, 0.22f));
            mat.SetFloat("_Smoothness", 0.92f);
            mat.SetFloat("_Metallic", 0f);
            mat.SetFloat("_Surface", 1f);           // transparente
            mat.SetFloat("_Blend", 0f);
            mat.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
            mat.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
            mat.SetFloat("_ZWrite", 0f);
            mat.SetFloat("_Cull", (float)CullMode.Off);
            mat.SetOverrideTag("RenderType", "Transparent");
            mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            mat.renderQueue = (int)RenderQueue.Transparent;
            EditorUtility.SetDirty(mat);
            return mat;
        }

        // ================================================================ utilidades

        static GameObject Objeto(string nombre, Transform padre, Mesh malla, params Material[] mats)
        {
            var go = new GameObject(nombre);
            Undo.RegisterCreatedObjectUndo(go, nombre);
            go.transform.SetParent(padre, false);
            go.AddComponent<MeshFilter>().sharedMesh = malla;
            go.AddComponent<MeshRenderer>().sharedMaterials = mats;
            // Igual que el resto del edificio: entra en el próximo horneado de luces.
            GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.ContributeGI | StaticEditorFlags.BatchingStatic
                                                     | StaticEditorFlags.OccludeeStatic | StaticEditorFlags.ReflectionProbeStatic);
            return go;
        }

        static Mesh Guardar(Mesh malla, string nombre)
        {
            string ruta = $"{Carpeta}/{nombre}.asset";
            var existente = AssetDatabase.LoadAssetAtPath<Mesh>(ruta);
            malla.name = nombre;
            if (existente == null) { AssetDatabase.CreateAsset(malla, ruta); return malla; }
            // Se reutiliza el asset para no romper referencias de la escena.
            EditorUtility.CopySerialized(malla, existente);
            existente.name = nombre;
            EditorUtility.SetDirty(existente);
            return existente;
        }

        class Malla
        {
            readonly List<Vector3> _v = new List<Vector3>();
            readonly List<Vector3> _n = new List<Vector3>();
            readonly List<Vector2> _uv = new List<Vector2>();
            readonly List<int>[] _t;

            public Malla(int sub)
            {
                _t = new List<int>[sub];
                for (int i = 0; i < sub; i++) _t[i] = new List<int>();
            }

            /// <summary>Triángulo en sentido horario visto desde su cara visible (convención de Unity).</summary>
            public void Tri(int s, Vector3 a, Vector3 b, Vector3 c)
            {
                var n = Vector3.Cross(b - a, c - a).normalized;
                int i = _v.Count;
                _v.Add(a); _v.Add(b); _v.Add(c);
                _n.Add(n); _n.Add(n); _n.Add(n);
                // UV planar en metros según la orientación de la cara.
                _uv.Add(Uv(a, n)); _uv.Add(Uv(b, n)); _uv.Add(Uv(c, n));
                _t[s].Add(i); _t[s].Add(i + 1); _t[s].Add(i + 2);
            }

            static Vector2 Uv(Vector3 p, Vector3 n)
            {
                var a = new Vector3(Mathf.Abs(n.x), Mathf.Abs(n.y), Mathf.Abs(n.z));
                if (a.y >= a.x && a.y >= a.z) return new Vector2(p.x, p.z);
                return a.x >= a.z ? new Vector2(p.z, p.y) : new Vector2(p.x, p.y);
            }

            void Quad(int s, Vector3 a, Vector3 b, Vector3 c, Vector3 d) { Tri(s, a, b, c); Tri(s, a, c, d); }

            /// <summary>Caja alineada a los ejes entre dos esquinas.</summary>
            public void Caja(int s, Vector3 min, Vector3 max)
            {
                var lo = Vector3.Min(min, max); var hi = Vector3.Max(min, max);
                Vector3 V(int x, int y, int z) => new Vector3(x == 0 ? lo.x : hi.x, y == 0 ? lo.y : hi.y, z == 0 ? lo.z : hi.z);
                Caras(s, V(0,0,0), V(1,0,0), V(1,0,1), V(0,0,1), V(0,1,0), V(1,1,0), V(1,1,1), V(0,1,1));
            }

            /// <summary>Viga de sección rectangular entre dos puntos.</summary>
            public void Viga(int s, Vector3 a, Vector3 b, float ancho, float alto)
            {
                var dir = (b - a).normalized;
                var lado = Vector3.Cross(Mathf.Abs(dir.y) > 0.95f ? Vector3.forward : Vector3.up, dir).normalized * (ancho / 2);
                var arriba = Vector3.Cross(dir, lado).normalized * (alto / 2);
                Vector3 c00 = a - lado - arriba, c10 = a + lado - arriba, c11 = a + lado + arriba, c01 = a - lado + arriba;
                Vector3 d = b - a;
                Caras(s, c00, c10, c10 + d, c00 + d, c01, c11, c11 + d, c01 + d);
            }

            /// <summary>Seis caras de un prisma: base (0-3) y tapa (4-7) con el mismo orden.</summary>
            void Caras(int s, Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, Vector3 p4, Vector3 p5, Vector3 p6, Vector3 p7)
            {
                var centro = (p0 + p1 + p2 + p3 + p4 + p5 + p6 + p7) / 8f;
                void Q(Vector3 a, Vector3 b, Vector3 c, Vector3 d)
                {
                    // Se orienta cada cara hacia afuera del prisma.
                    var n = Vector3.Cross(b - a, c - a);
                    if (Vector3.Dot(n, (a + c) / 2 - centro) < 0) Quad(s, a, d, c, b); else Quad(s, a, b, c, d);
                }
                Q(p0, p1, p2, p3); Q(p4, p5, p6, p7);
                Q(p0, p1, p5, p4); Q(p1, p2, p6, p5); Q(p2, p3, p7, p6); Q(p3, p0, p4, p7);
            }

            public Mesh Crear(string nombre, bool uvLuz)
            {
                var m = new Mesh { name = nombre };
                m.SetVertices(_v); m.SetNormals(_n); m.SetUVs(0, _uv);
                m.subMeshCount = _t.Length;
                for (int i = 0; i < _t.Length; i++) m.SetTriangles(_t[i], i);
                m.RecalculateBounds();
                m.RecalculateTangents();
                if (uvLuz) Unwrapping.GenerateSecondaryUVSet(m);
                return m;
            }
        }
    }
}
