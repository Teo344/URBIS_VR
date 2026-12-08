using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace URBIS.Interaccion.Editor
{
    /// <summary>
    /// URBIS ▸ Escena ▸ Reparar colliders sin malla.
    /// Un MeshCollider sin malla existe pero no ocupa espacio: el jugador atraviesa suelos y paredes
    /// (pasó con el pasillo y la galería del piso 4 tras duplicar la planta 1). Asigna a cada uno
    /// la malla de su MeshFilter. Conviene ejecutarlo tras reimportar el FBX del edificio.
    /// </summary>
    public static class RevisionColisiones
    {
        [MenuItem("URBIS/Escena/Reparar colliders sin malla")]
        public static void Reparar()
        {
            int reparados = 0, sinMalla = 0;
            foreach (var mc in Object.FindObjectsByType<MeshCollider>(FindObjectsInactive.Include))
            {
                if (mc.sharedMesh != null) continue;
                var mf = mc.GetComponent<MeshFilter>();
                if (mf == null || mf.sharedMesh == null)
                {
                    sinMalla++;
                    Debug.LogWarning($"[RevisionColisiones] {mc.name} no tiene malla de collider ni de render.", mc);
                    continue;
                }
                Undo.RecordObject(mc, "Reparar MeshCollider");
                mc.sharedMesh = mf.sharedMesh;
                EditorUtility.SetDirty(mc);
                reparados++;
            }
            if (reparados > 0) EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());
            Debug.Log($"[RevisionColisiones] Reparados: {reparados}. Sin malla posible: {sinMalla}. Guarda la escena.");
        }
    }
}
