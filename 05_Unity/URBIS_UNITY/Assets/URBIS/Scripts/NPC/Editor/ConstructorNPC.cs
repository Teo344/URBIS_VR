using System.Collections.Generic;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using URBIS.Sesion;

namespace URBIS.NPC.Editor
{
    /// <summary>
    /// URBIS ▸ NPC ▸ Colocar en escena: pone los seis personajes del guion con su comportamiento por checkpoint
    /// (según la "puesta en escena" de Flujo_G402.json). Se puede repetir: borra y recrea el objeto "NPC".
    /// </summary>
    public static class ConstructorNPC
    {
        const string Carpeta = "Assets/URBIS/Modelos/NPC/";
        const string RutaControlSilla = "Assets/URBIS/Modelos/Animaciones/AC_SillaRuedas.controller";

        /// <summary>Aquí se sueltan FBX humanoides (p. ej. de Mixamo) con clips cuyo nombre contenga "idle" y "walk"/"camin".</summary>
        public const string CarpetaClips = "Assets/URBIS/Modelos/Animaciones/NPC";
        const string RutaControlNpc = "Assets/URBIS/Modelos/Animaciones/AC_NPC.controller";

        static Transform _puntos;
        static RuntimeAnimatorController _controlNpc;

        /// <summary>
        /// Si hay clips de reposo y de caminar en <see cref="CarpetaClips"/>, los configura como humanoides en bucle
        /// y crea un Animator con un blend por "Velocidad". Si no, devuelve null y los NPC usan la pose procedural.
        /// </summary>
        static RuntimeAnimatorController ControlAnimaciones()
        {
            if (!AssetDatabase.IsValidFolder(CarpetaClips)) return null;
            AnimationClip reposo = null, caminar = null;
            foreach (var guid in AssetDatabase.FindAssets("t:Model", new[] { CarpetaClips }))
            {
                string ruta = AssetDatabase.GUIDToAssetPath(guid);
                if (AssetImporter.GetAtPath(ruta) is ModelImporter mi)
                {
                    bool cambiar = mi.animationType != ModelImporterAnimationType.Human;
                    var clips = mi.clipAnimations.Length > 0 ? mi.clipAnimations : mi.defaultClipAnimations;
                    foreach (var c in clips)
                        if (!c.loopTime || !c.lockRootRotation || !c.lockRootHeightY || c.lockRootPositionXZ)
                        {
                            c.loopTime = true;
                            c.lockRootRotation = c.lockRootHeightY = true;
                            // XZ sin hornear: si el clip no es "In Place", el avance sale como root motion y se descarta
                            // (la posición la pone NpcUrbis), así el cuerpo no se adelanta y salta al repetir el ciclo.
                            c.lockRootPositionXZ = false;
                            cambiar = true;
                        }
                    if (cambiar)
                    {
                        mi.animationType = ModelImporterAnimationType.Human;
                        mi.clipAnimations = clips;
                        mi.SaveAndReimport();
                    }
                }
                foreach (var o in AssetDatabase.LoadAllAssetsAtPath(ruta))
                {
                    if (!(o is AnimationClip clip) || clip.name.StartsWith("__preview") || !clip.humanMotion) continue;
                    string n = (System.IO.Path.GetFileNameWithoutExtension(ruta) + " " + clip.name).ToLowerInvariant();
                    if (reposo == null && n.Contains("idle")) reposo = clip;
                    else if (caminar == null && (n.Contains("walk") || n.Contains("camin"))) caminar = clip;
                }
            }
            if (reposo == null || caminar == null) return null;

            AssetDatabase.DeleteAsset(RutaControlNpc);
            var ctrl = AnimatorController.CreateAnimatorControllerAtPath(RutaControlNpc);
            ctrl.AddParameter("Velocidad", AnimatorControllerParameterType.Float);
            ctrl.CreateBlendTreeInController("Movimiento", out var arbol);
            arbol.blendParameter = "Velocidad";
            arbol.AddChild(reposo, 0f);
            arbol.AddChild(caminar, VelocidadNpc);
            // El ciclo se reproduce al ritmo de 1.25 m/s para que los pies no patinen.
            float nativa = caminar.averageSpeed.magnitude;
            if (nativa > 0.3f)
            {
                var hijos = arbol.children;
                hijos[1].timeScale = VelocidadNpc / nativa;
                arbol.children = hijos;
            }
            ActivarIK(ctrl);
            return ctrl;
        }

        const float VelocidadNpc = 1.25f;

        /// <summary>IK Pass en la capa base: hace falta para las manos en las asas y la mirada al jugador.</summary>
        static void ActivarIK(AnimatorController ctrl)
        {
            var capas = ctrl.layers;
            capas[0].iKPass = true;
            ctrl.layers = capas;
            EditorUtility.SetDirty(ctrl);
        }

        [MenuItem("URBIS/NPC/Colocar en escena")]
        public static void Colocar()
        {
            var gestor = Object.FindAnyObjectByType<GestorSesion>();
            var rutas = Object.FindAnyObjectByType<ObjetivosRuta>();
            if (gestor == null || rutas == null) { Debug.LogError("[ConstructorNPC] Falta GestorSesion u ObjetivosRuta en la escena."); return; }

            _controlNpc = ControlAnimaciones();
            Debug.Log(_controlNpc != null
                ? "[ConstructorNPC] Usando animaciones de " + CarpetaClips
                : "[ConstructorNPC] Sin animaciones Idle/Caminar en " + CarpetaClips + ": se usa la pose procedural.");

            var viejo = GameObject.Find("NPC");
            if (viejo != null) Undo.DestroyObjectImmediate(viejo);
            var raiz = new GameObject("NPC");
            Undo.RegisterCreatedObjectUndo(raiz, "NPC");
            _puntos = new GameObject("Puntos").transform;
            _puntos.SetParent(raiz.transform, false);

            // Aula G402: x -25.5..-19.3 (pasillo central x = -22.4), filas F1..F4 en z -1.4, -2.8, -4.2, -5.6;
            // los puestos miran a -z (hacia la puerta, z = -7.93). Punto de encuentro al oeste (-68.5, 0, -17).
            var aparte       = P("Companera_Apartada", -22.9f, 9f, -6.9f, 200f); // fuera del camino hacia la puerta
            var puertaLado   = P("Puerta_Lado_Docente", -21.3f, 9f, -7.2f, 20f);
            var puertaMochila= P("Puerta_Companero_Mochila", -20.9f, 9f, -7.55f, 330f); // pegado al muro: deja libre la puerta
            var pasilloF3    = P("Pasillo_F3", -21.95f, 9f, -3.5f, 180f); // rodea al jugador (puesto en x = -22.6)
            var pasilloF2    = P("Pasillo_F2", -22.4f, 9f, -2.1f, 180f);
            var pasilloFrente= P("Pasillo_Frente", -22.4f, 9f, -6.6f, 180f);
            var galeria      = P("Galeria_Antes_Gradas", -28.2f, 9f, -19.0f, 160f);
            var reunion1     = P("Reunion_Docente", -70.0f, 0f, -15.8f, 120f);
            var reunion2     = P("Reunion_Companera", -69.6f, 0f, -15.0f, 140f);
            var reunion3     = P("Reunion_Companero", -71.0f, 0f, -16.8f, 100f);
            var puertaInt    = P("Puerta_Interior", -20.0f, 9f, -7.1f, 180f);
            var puertaExt    = P("Puerta_Exterior", -19.9f, 9f, -8.7f, 180f);
            var pasilloDocente = P("Pasillo_Docente", -21.1f, 9f, -9.2f, 40f); // fuera del aula, sin cortar la ruta

            // Cada línea del guion la dice el NPC marcado con Habla(): indicador sobre la cabeza, mira al jugador
            // y, si está lejos y no tiene otros puntos, se acerca. El grupo sale DESPUÉS del jugador (C06: "la puerta
            // sigue disponible para las personas que vienen detrás") y el docente le espera en el pasillo para C07.

            // Docente — C00 habla; C02–C03 mantiene al grupo lejos de la mesa y despeja el paso; C05 habla junto a la
            // salida; C06 sale al pasillo; C07 habla allí; C08 sigue al punto de encuentro.
            var docente = Npc(raiz, "NPC_04_Docente", -24.1f, 9f, -6.15f, 0f, gestor, rutas);
            Habla(Paso(docente, "C00", true));
            Paso(docente, "C02", true, puertaLado);
            Habla(Paso(docente, "C05", true, puertaLado));
            Paso(docente, "C06", true, puertaInt, puertaExt, pasilloDocente);
            Habla(Paso(docente, "C07", true));
            Paso(docente, "C08", false, reunion1).porRuta = true;
            Paso(docente, "C09", true);

            // Compañera — C01 se aparta de la regleta y avisa del humo; C07 sale detrás del jugador.
            var companera = Npc(raiz, "NPC_01_Companera", -24.0f, 9f, -3.5f, 180f, gestor, rutas);
            Habla(Paso(companera, "C01", true, pasilloF3, aparte));
            Paso(companera, "C07", false, reunion2).porRuta = true;
            Paso(companera, "C09", true);

            // Compañero de la mochila — C02 y C03 pregunta; C06 se detiene en la puerta mirando la mochila; C07 sale.
            var mochila = Npc(raiz, "NPC_02_Companero_Mochila", -20.6f, 9f, -2.1f, 180f, gestor, rutas);
            Habla(Paso(mochila, "C02", true));
            Habla(Paso(mochila, "C03", true));
            Habla(Paso(mochila, "C06", true, pasilloF2, pasilloFrente, puertaMochila));
            Paso(mochila, "C07", false, reunion3).porRuta = true;
            Paso(mochila, "C09", true);

            // C08: compañero en silla de ruedas al fondo del pasillo central; espera antes de las gradas
            var silla = Npc(raiz, "NPC_03_Companero_Movilidad", -22.4f, 9f, -1.35f, 180f, gestor, rutas);
            silla.enSilla = true;
            silla.velocidad = 1.0f;
            var asas = PonerSilla(silla);
            silla.indicadorHabla.transform.localPosition = new Vector3(0f, 1.65f, 0f); // sentado: la cabeza queda a ~1.3 m

            // El estudiante es su apoyo: empuja la silla desde el inicio y se queda con él (C09: "queda a cargo de los apoyos").
            var estudiante = Npc(raiz, "NPC_06_Estudiante", -22.4f, 9f, -0.6f, 180f, gestor, rutas).gameObject;
            Object.DestroyImmediate(estudiante.GetComponent<NpcUrbis>()); // lo mueve EmpujarSilla, no los pasos del guion
            var empuja = estudiante.AddComponent<EmpujarSilla>();
            empuja.silla = silla; empuja.asaIzq = asas[0]; empuja.asaDer = asas[1]; empuja.gestor = gestor;
            // Con la animación humanoide mira bien sin giro (comprobado en captura; su rig invertido engaña a la medición por hombros).
            empuja.giroModelo = 0f;
            // Quien necesita apoyo evacúa primero con su acompañante: sale en cuanto se da la alarma (C02) o, si el
            // jugador sale directo (C01 → C06), en C06. En C08 habla antes de las gradas.
            Paso(silla, "C02", false, galeria).porRuta = true;
            Paso(silla, "C06", false, galeria).porRuta = true;
            var c08 = Habla(Paso(silla, "C08", true, galeria));
            c08.teletransportar = true; // debe estar ahí aunque el jugador llegue antes

            // C09: brigadista en el punto de encuentro
            var brigadista = Npc(raiz, "NPC_05_Brigadista", -67.4f, 0.08f, -18.4f, 120f, gestor, rutas);
            Habla(Paso(brigadista, "C09", true));

            EditorSceneManager.MarkSceneDirty(raiz.scene);
            Debug.Log("[ConstructorNPC] 6 NPC colocados.");
        }

        static Transform P(string nombre, float x, float y, float z, float yaw)
        {
            var t = new GameObject(nombre).transform;
            t.SetParent(_puntos, false);
            t.SetPositionAndRotation(new Vector3(x, y, z), Quaternion.Euler(0f, yaw, 0f));
            return t;
        }

        static NpcUrbis Npc(GameObject raiz, string modelo, float x, float y, float z, float yaw, GestorSesion gestor, ObjetivosRuta rutas)
        {
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>(Carpeta + modelo + ".fbx");
            var go = (GameObject)PrefabUtility.InstantiatePrefab(asset, raiz.transform);
            go.transform.SetPositionAndRotation(new Vector3(x, y, z), Quaternion.Euler(0f, yaw, 0f));
            var anim = go.GetComponent<Animator>() ?? go.AddComponent<Animator>();
            anim.applyRootMotion = false;
            anim.cullingMode = AnimatorCullingMode.CullCompletely;
            foreach (var r in go.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; // Quest: sin sombras de personajes
            var npc = go.AddComponent<NpcUrbis>();
            npc.gestor = gestor; npc.rutas = rutas;

            // Cuerpo sólido: el jugador (CharacterController) no lo atraviesa. Rigidbody cinemático porque se mueve por código.
            var cap = go.AddComponent<CapsuleCollider>();
            cap.center = new Vector3(0f, 0.85f, 0f); cap.height = 1.7f; cap.radius = 0.25f;
            var rb = go.AddComponent<Rigidbody>();
            rb.isKinematic = true; rb.useGravity = false;

            if (_controlNpc != null) anim.runtimeAnimatorController = _controlNpc;
            PonerIndicador(npc);
            return npc;
        }

        static NpcUrbis.Paso Habla(NpcUrbis.Paso p) { p.habla = true; return p; }

        /// <summary>Rombo verde que flota sobre la cabeza mientras el NPC dice su línea.</summary>
        static void PonerIndicador(NpcUrbis npc)
        {
            float alto = 0f;
            foreach (var r in npc.GetComponentsInChildren<SkinnedMeshRenderer>(true)) alto = Mathf.Max(alto, r.bounds.max.y);
            var ind = GameObject.CreatePrimitive(PrimitiveType.Cube);
            ind.name = "Indicador_Habla";
            Object.DestroyImmediate(ind.GetComponent<Collider>());
            ind.transform.SetParent(npc.transform, false);
            ind.transform.position = new Vector3(npc.transform.position.x, alto + 0.3f, npc.transform.position.z);
            ind.transform.localRotation = Quaternion.Euler(45f, 0f, 45f);
            ind.transform.localScale = Vector3.one * 0.1f;
            var mr = ind.GetComponent<MeshRenderer>();
            mr.sharedMaterial = AssetDatabase.LoadAssetAtPath<Material>("Assets/URBIS/HUD/Arte/M_Resaltado.mat");
            mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            ind.SetActive(false);
            npc.indicadorHabla = ind;
        }

        static NpcUrbis.Paso Paso(NpcUrbis npc, string estado, bool mirar, params Transform[] puntos)
        {
            var p = new NpcUrbis.Paso { estado = estado, mirarJugador = mirar, puntos = new List<Transform>(puntos) };
            npc.pasos.Add(p);
            return p;
        }

        /// <summary>Monta la silla bajo el NPC y devuelve las asas { izquierda, derecha } para quien la empuja.</summary>
        static Transform[] PonerSilla(NpcUrbis npc)
        {
            var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>("Assets/URBIS/Modelos/Animaciones/Anim_Sentado_SillaRuedas.fbx");
            foreach (var o in AssetDatabase.LoadAllAssetsAtPath("Assets/URBIS/Modelos/Animaciones/Anim_Sentado_SillaRuedas.fbx"))
                if (o is AnimationClip c && !c.name.StartsWith("__preview")) clip = c;
            var ctrl = AssetDatabase.LoadAssetAtPath<AnimatorController>(RutaControlSilla);
            if (ctrl == null)
            {
                ctrl = AnimatorController.CreateAnimatorControllerAtPath(RutaControlSilla);
                ctrl.layers[0].stateMachine.AddState("Sentado").motion = clip;
            }
            ActivarIK(ctrl); // para que gire la cabeza hacia el jugador en C08
            var anim = npc.GetComponent<Animator>();
            anim.runtimeAnimatorController = ctrl;
            var cap = npc.GetComponent<CapsuleCollider>(); // la silla ocupa más que una persona de pie
            cap.center = new Vector3(0f, 0.65f, 0.2f); cap.height = 1.3f; cap.radius = 0.4f;
            anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

            // Asas (detrás del respaldo, a 0.8 m): las sujeta quien empuja. Izquierda = -x mirando hacia delante.
            var asaIzq = new GameObject("Asa_Izq").transform; asaIzq.SetParent(npc.transform, false);
            asaIzq.localPosition = new Vector3(-0.25f, 0.82f, -0.36f);
            var asaDer = new GameObject("Asa_Der").transform; asaDer.SetParent(npc.transform, false);
            asaDer.localPosition = new Vector3(0.25f, 0.82f, -0.36f);
            var asas = new[] { asaIzq, asaDer };

            var silla = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/URBIS/Modelos/Mobiliario/MOB_SillaRuedas.fbx");
            if (silla == null) return asas;
            var s = (GameObject)PrefabUtility.InstantiatePrefab(silla, npc.transform);
            s.name = "SillaRuedas";
            // El pivote de MOB_SillaRuedas está en su centro y atrasado: se apoya en el suelo y el asiento queda bajo los muslos.
            s.transform.localPosition = new Vector3(0f, 0.39f, 0.7f);
            s.transform.localRotation = Quaternion.identity;

            // En el FBX las ruedas grandes están delante (bajo las rodillas) y a 0.28 m del suelo. Van atrás, junto a la
            // cadera, y apoyadas: centro a la altura de su radio (0.3 m), en z = -0.05 respecto al NPC.
            var ruedas = new List<Transform>();
            foreach (var t in s.GetComponentsInChildren<Transform>())
            {
                if (t == s.transform || !t.name.Contains("_Rueda")) continue; // la raíz se llama "SillaRuedas"
                var lp = t.localPosition;
                t.localPosition = new Vector3(lp.x, 0.30f - 0.39f, -0.05f - 0.7f);
                ruedas.Add(t);
            }
            var giro = npc.gameObject.AddComponent<RuedasSilla>();
            giro.ruedas = ruedas.ToArray();
            giro.radio = 0.3f;
            return asas;
        }
    }
}
