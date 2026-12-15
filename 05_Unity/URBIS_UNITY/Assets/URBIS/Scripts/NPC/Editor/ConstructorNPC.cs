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

        static Transform _puntos;

        [MenuItem("URBIS/NPC/Colocar en escena")]
        public static void Colocar()
        {
            var gestor = Object.FindAnyObjectByType<GestorSesion>();
            var rutas = Object.FindAnyObjectByType<ObjetivosRuta>();
            if (gestor == null || rutas == null) { Debug.LogError("[ConstructorNPC] Falta GestorSesion u ObjetivosRuta en la escena."); return; }

            var viejo = GameObject.Find("NPC");
            if (viejo != null) Undo.DestroyObjectImmediate(viejo);
            var raiz = new GameObject("NPC");
            Undo.RegisterCreatedObjectUndo(raiz, "NPC");
            _puntos = new GameObject("Puntos").transform;
            _puntos.SetParent(raiz.transform, false);

            // Aula G402: x -25.5..-19.3 (pasillo central x = -22.4), filas F1..F4 en z -1.4, -2.8, -4.2, -5.6;
            // los puestos miran a -z (hacia la puerta, z = -7.93). Punto de encuentro al oeste (-68.5, 0, -17).
            var aparte       = P("Companera_Apartada", -21.9f, 9f, -6.5f, 200f);
            var puertaLado   = P("Puerta_Lado_Docente", -21.3f, 9f, -7.2f, 20f);
            var puertaMochila= P("Puerta_Companero_Mochila", -20.7f, 9f, -7.3f, 330f);
            var pasilloF3    = P("Pasillo_F3", -21.95f, 9f, -3.5f, 180f); // rodea al jugador (puesto en x = -22.6)
            var pasilloF2    = P("Pasillo_F2", -22.4f, 9f, -2.1f, 180f);
            var pasilloF1    = P("Pasillo_F1", -22.4f, 9f, -0.75f, 180f);
            var pasilloFrente= P("Pasillo_Frente", -22.4f, 9f, -6.6f, 180f);
            var galeria      = P("Galeria_Antes_Gradas", -28.2f, 9f, -19.0f, 160f);
            var reunion1     = P("Reunion_Docente", -70.0f, 0f, -15.8f, 120f);
            var reunion2     = P("Reunion_Companera", -69.6f, 0f, -15.0f, 140f);
            var reunion3     = P("Reunion_Companero", -71.0f, 0f, -16.8f, 100f);
            var reunion4     = P("Reunion_Estudiante", -70.8f, 0f, -14.6f, 130f);

            // C00: el docente recoge la práctica frente a su mesa
            var docente = Npc(raiz, "NPC_04_Docente", -24.1f, 9f, -6.15f, 0f, gestor, rutas);
            Paso(docente, "C00", true);
            Paso(docente, "C02", true, puertaLado);           // mantiene al grupo lejos de la mesa y despeja el paso
            Paso(docente, "C06", false, reunion1).porRuta = true;
            Paso(docente, "C09", true);

            // C01: la compañera, en el puesto junto a la regleta, se aparta hacia el frente
            var companera = Npc(raiz, "NPC_01_Companera", -24.0f, 9f, -3.5f, 180f, gestor, rutas);
            Paso(companera, "C01", true, pasilloF3, aparte);
            Paso(companera, "C06", false, reunion2).porRuta = true;

            // C02–C03: el compañero pregunta; C06: se detiene en la puerta y mira la mochila; C07: sale
            var mochila = Npc(raiz, "NPC_02_Companero_Mochila", -20.6f, 9f, -2.1f, 180f, gestor, rutas);
            Paso(mochila, "C02", true);
            Paso(mochila, "C06", true, pasilloF2, pasilloFrente, puertaMochila);
            Paso(mochila, "C07", false, reunion3).porRuta = true;

            // Estudiante de la fila del fondo: evacúa con el grupo
            var estudiante = Npc(raiz, "NPC_06_Estudiante", -24.2f, 9f, -0.75f, 180f, gestor, rutas);
            var e6 = Paso(estudiante, "C06", false, pasilloF1, reunion4);
            e6.porRuta = true;

            // C08: compañero en silla de ruedas al fondo del pasillo central; espera antes de las gradas
            var silla = Npc(raiz, "NPC_03_Companero_Movilidad", -22.4f, 9f, -0.3f, 180f, gestor, rutas);
            silla.enSilla = true;
            silla.velocidad = 1.0f;
            PonerSilla(silla);
            Paso(silla, "C06", false, galeria).porRuta = true;
            var c08 = Paso(silla, "C08", true, galeria);
            c08.teletransportar = true; // debe estar ahí aunque el jugador llegue antes

            // C09: brigadista en el punto de encuentro
            var brigadista = Npc(raiz, "NPC_05_Brigadista", -67.4f, 0.08f, -18.4f, 120f, gestor, rutas);
            Paso(brigadista, "C09", true);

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
            return npc;
        }

        static NpcUrbis.Paso Paso(NpcUrbis npc, string estado, bool mirar, params Transform[] puntos)
        {
            var p = new NpcUrbis.Paso { estado = estado, mirarJugador = mirar, puntos = new List<Transform>(puntos) };
            npc.pasos.Add(p);
            return p;
        }

        static void PonerSilla(NpcUrbis npc)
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
            var anim = npc.GetComponent<Animator>();
            anim.runtimeAnimatorController = ctrl;
            anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;

            var silla = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/URBIS/Modelos/Mobiliario/MOB_SillaRuedas.fbx");
            if (silla == null) return;
            var s = (GameObject)PrefabUtility.InstantiatePrefab(silla, npc.transform);
            s.name = "SillaRuedas";
            // El pivote de MOB_SillaRuedas está en su centro y atrasado: se apoya en el suelo y el asiento queda bajo los muslos.
            s.transform.localPosition = new Vector3(0f, 0.39f, 0.7f);
            s.transform.localRotation = Quaternion.identity;
        }
    }
}
