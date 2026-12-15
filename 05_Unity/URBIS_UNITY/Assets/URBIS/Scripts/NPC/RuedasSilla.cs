using UnityEngine;

namespace URBIS.NPC
{
    /// <summary>Hace girar las ruedas grandes de la silla según lo que avanza (sin deslizar sobre el suelo).</summary>
    [DefaultExecutionOrder(110)]
    public class RuedasSilla : MonoBehaviour
    {
        public Transform[] ruedas;
        public float radio = 0.3f;

        Vector3 _anterior;

        void OnEnable() => _anterior = transform.position;

        void LateUpdate()
        {
            Vector3 d = transform.position - _anterior; d.y = 0f;
            _anterior = transform.position;
            if (d.sqrMagnitude < 1e-8f) return;
            // Hacia delante la parte de arriba de la rueda va hacia delante: giro positivo alrededor del eje derecho.
            float grados = Vector3.Dot(d, transform.forward) / radio * Mathf.Rad2Deg;
            foreach (var r in ruedas)
            {
                if (r == null) continue;
                var centro = r.GetComponent<Renderer>() != null ? r.GetComponent<Renderer>().bounds.center : r.position;
                r.RotateAround(centro, transform.right, grados);
            }
        }
    }
}
