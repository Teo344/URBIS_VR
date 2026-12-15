using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace URBIS.HUD.EditorTools
{
    /// <summary>
    /// URBIS ▸ HUD ▸ Regenerar imagen del minimapa: vista cenital ortográfica del piso 4 (cámara bajo su cielo raso)
    /// y del exterior hasta el punto de encuentro. Guarda Mapa_Piso4.png y ajusta el área de Minimapa.
    /// Volver a ejecutarlo cada vez que cambie el FBX del edificio.
    /// </summary>
    public static class GeneradorMinimapa
    {
        const string Ruta = "Assets/URBIS/HUD/Minimapa/Mapa_Piso4.png";
        const int Resolucion = 2048;
        const float BajoCieloRaso = 11.5f;      // cielo rasos y luminarias a 11.6–11.7 m quedan por encima de la cámara
        const float Margen = 4f;
        static readonly Color Fondo = new Color(0.89f, 0.93f, 0.89f);

        [MenuItem("URBIS/HUD/Regenerar imagen del minimapa")]
        public static void Generar()
        {
            var lab = GameObject.Find("LAB_Piso_Edificio");
            if (lab == null) { Debug.LogError("[GeneradorMinimapa] Falta LAB_Piso_Edificio en la escena."); return; }

            var b = new Bounds(lab.transform.position, Vector3.zero);
            foreach (var r in lab.GetComponentsInChildren<Renderer>()) b.Encapsulate(r.bounds);
            var ruta = GameObject.Find("Puntos_Ruta");
            if (ruta != null) foreach (Transform t in ruta.transform) b.Encapsulate(t.position);

            float lado = Mathf.Ceil(Mathf.Max(b.size.x, b.size.z) + 2 * Margen);
            var min = new Vector2(b.center.x - lado / 2, b.center.z - lado / 2);

            // El rig del jugador y los lienzos no deben salir en la imagen.
            var rig = GameObject.Find("XR Origin (XR Rig)");
            bool rigActivo = rig != null && rig.activeSelf;
            if (rig != null) rig.SetActive(false);

            var go = new GameObject("_CamaraMinimapa") { hideFlags = HideFlags.HideAndDontSave };
            var rt = new RenderTexture(Resolucion, Resolucion, 24, RenderTextureFormat.ARGB32);
            try
            {
                var cam = go.AddComponent<Camera>();
                cam.orthographic = true;
                cam.orthographicSize = lado / 2;
                cam.aspect = 1f;
                cam.clearFlags = CameraClearFlags.SolidColor;
                cam.backgroundColor = Fondo;
                cam.cullingMask = ~(1 << LayerMask.NameToLayer("UI"));
                cam.nearClipPlane = 0.01f;
                cam.farClipPlane = BajoCieloRaso + 1.5f;     // hasta el suelo exterior (z = 0)
                cam.transform.SetPositionAndRotation(new Vector3(b.center.x, BajoCieloRaso, b.center.z), Quaternion.Euler(90f, 0f, 0f));
                cam.targetTexture = rt;
                cam.Render();

                var prev = RenderTexture.active;
                RenderTexture.active = rt;
                var tex = new Texture2D(Resolucion, Resolucion, TextureFormat.RGB24, false);
                tex.ReadPixels(new Rect(0, 0, Resolucion, Resolucion), 0, 0);
                tex.Apply();
                RenderTexture.active = prev;
                File.WriteAllBytes(Ruta, tex.EncodeToPNG());
                Object.DestroyImmediate(tex);
            }
            finally
            {
                Object.DestroyImmediate(go);
                rt.Release();
                Object.DestroyImmediate(rt);
                if (rig != null) rig.SetActive(rigActivo);
            }

            AssetDatabase.ImportAsset(Ruta);
            if (AssetImporter.GetAtPath(Ruta) is TextureImporter imp)
            {
                imp.maxTextureSize = Resolucion;
                imp.textureCompression = TextureImporterCompression.CompressedHQ;
                imp.SaveAndReimport();
            }

            var mini = Object.FindAnyObjectByType<Minimapa>();
            if (mini != null)
            {
                Undo.RecordObject(mini, "Área del minimapa");
                mini.mapa = AssetDatabase.LoadAssetAtPath<Texture>(Ruta);
                mini.mundoMin = min;
                mini.ladoMundo = lado;
                if (mini.completo != null) mini.completo.metrosVisibles = lado;   // el mapa completo muestra toda la imagen
                EditorUtility.SetDirty(mini);
                EditorSceneManager.MarkSceneDirty(mini.gameObject.scene);
            }
            Debug.Log($"[GeneradorMinimapa] {Ruta}: {lado} m de lado desde ({min.x:F1}, {min.y:F1}).");
        }
    }
}
