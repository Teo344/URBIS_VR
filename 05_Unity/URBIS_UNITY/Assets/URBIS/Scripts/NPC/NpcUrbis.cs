using System;
using System.Collections.Generic;
using UnityEngine;
using URBIS.Sesion;

namespace URBIS.NPC
{
    /// <summary>
    /// Personaje del guion. En cada checkpoint puede ir a un punto (en línea recta o por la ruta de evacuación)
    /// y mirar al jugador cuando le habla. Los modelos no traen animaciones: la pose (brazos abajo, respiración)
    /// y el paso se generan aquí con los músculos del avatar humanoide.
    /// </summary>
    [RequireComponent(typeof(Animator))]
    public class NpcUrbis : MonoBehaviour
    {
        [Serializable]
        public class Paso
        {
            [Tooltip("Checkpoint al que reacciona (C00…C10).")]
            public string estado;
            [Tooltip("Puntos a recorrer, en orden. Vacío = se queda donde está.")]
            public List<Transform> puntos = new List<Transform>();
            [Tooltip("Llegar al último punto siguiendo la ruta de evacuación (gradas, rampa…).")]
            public bool porRuta;
            [Tooltip("Aparecer directamente en el último punto (cuando debe estar ahí sí o sí, p. ej. C08).")]
            public bool teletransportar;
            [Tooltip("Al llegar (o si no se mueve), se gira hacia el jugador.")]
            public bool mirarJugador = true;
        }

        public GestorSesion gestor;
        public ObjetivosRuta rutas;
        public List<Paso> pasos = new List<Paso>();
        public float velocidad = 1.25f;
        [Tooltip("Va en silla de ruedas: la animación la pone el Animator, no se genera el paso.")]
        public bool enSilla;
        public float distanciaMirar = 8f;

        Animator _anim;
        Transform _camara;
        Vector3 _inicioPos;
        Quaternion _inicioRot;
        readonly List<Vector3> _camino = new List<Vector3>();
        readonly List<Vector3> _tramo = new List<Vector3>();
        int _i;
        bool _mirar = true;
        float _fase, _ritmo;
        int _capaSuelo;

        HumanPoseHandler _pose;
        HumanPose _hp;
        Transform _cadera;
        Vector3 _caderaPos;
        Quaternion _caderaRot;
        readonly Dictionary<string, int> _musculos = new Dictionary<string, int>();

        public bool Caminando => _i < _camino.Count;

        void Awake()
        {
            _anim = GetComponent<Animator>();
            if (gestor == null) gestor = FindAnyObjectByType<GestorSesion>();
            if (rutas == null) rutas = FindAnyObjectByType<ObjetivosRuta>();
            _inicioPos = transform.position;
            _inicioRot = transform.rotation;
            _capaSuelo = ~LayerMask.GetMask("AccionesURBIS", "UI", "Ignore Raycast");
            if (!enSilla && _anim.avatar != null && _anim.avatar.isHuman)
            {
                _pose = new HumanPoseHandler(_anim.avatar, transform);
                _cadera = _anim.GetBoneTransform(HumanBodyBones.Hips);
                _caderaPos = _cadera.localPosition; _caderaRot = _cadera.localRotation;
                for (int m = 0; m < HumanTrait.MuscleCount; m++) _musculos[HumanTrait.MuscleName[m]] = m;
            }
            _fase = UnityEngine.Random.value * 10f;
        }

        void OnEnable()
        {
            if (gestor == null) return;
            gestor.EstadoCambiado += AlCambiarEstado;
            gestor.JugadorReubicado += Reiniciar;
        }

        void OnDisable()
        {
            if (gestor == null) return;
            gestor.EstadoCambiado -= AlCambiarEstado;
            gestor.JugadorReubicado -= Reiniciar;
        }

        void OnDestroy() => _pose?.Dispose();

        public void Reiniciar()
        {
            _camino.Clear(); _i = 0; _mirar = true;
            transform.SetPositionAndRotation(_inicioPos, _inicioRot);
        }

        void AlCambiarEstado(EstadoFlujo estado, IReadOnlyList<Opcion> _)
        {
            if (estado == null) return;
            var paso = pasos.Find(p => p.estado == estado.Id);
            if (paso == null) return;
            _mirar = paso.mirarJugador;
            if (paso.puntos.Count == 0) return;

            _camino.Clear(); _i = 0;
            var destino = paso.puntos[paso.puntos.Count - 1];
            if (paso.teletransportar)
                transform.SetPositionAndRotation(destino.position, destino.rotation);
            else if (paso.porRuta && rutas != null)
            {
                // Puntos intermedios en línea recta (p. ej. salir de entre las mesas) y luego la ruta hasta el último.
                for (int k = 0; k < paso.puntos.Count - 1; k++) if (paso.puntos[k] != null) _camino.Add(paso.puntos[k].position);
                Vector3 desde = _camino.Count > 0 ? _camino[_camino.Count - 1] : transform.position;
                rutas.TramoHasta(desde, new ObjetivosRuta.Objetivo { punto = destino }, _tramo);
                for (int k = 1; k < _tramo.Count; k++) _camino.Add(_tramo[k]); // el primero es el punto de partida
            }
            else
                foreach (var p in paso.puntos) if (p != null) _camino.Add(p.position);
        }

        void Update()
        {
            if (_camara == null && Camera.main != null) _camara = Camera.main.transform;
            float dt = Time.deltaTime;
            _ritmo = 0f;

            if (Caminando)
            {
                Vector3 pos = transform.position, meta = _camino[_i];
                Vector3 plano = new Vector3(meta.x - pos.x, 0f, meta.z - pos.z);
                float paso = velocidad * dt;
                if (plano.magnitude <= Mathf.Max(paso, 0.15f))
                {
                    _i++;
                    if (!Caminando) transform.position = new Vector3(meta.x, transform.position.y, meta.z);
                }
                else
                {
                    pos += plano.normalized * paso;
                    pos.y = Suelo(pos, meta.y);
                    transform.position = pos;
                    Girar(plano, dt);
                    _ritmo = 1f;
                }
            }
            else if (_mirar && _camara != null)
            {
                Vector3 hacia = _camara.position - transform.position; hacia.y = 0f;
                if (hacia.sqrMagnitude < distanciaMirar * distanciaMirar && hacia.sqrMagnitude > 0.01f) Girar(hacia, dt);
            }
        }

        void Girar(Vector3 dir, float dt)
        {
            var obj = Quaternion.LookRotation(dir.normalized, Vector3.up);
            transform.rotation = Quaternion.RotateTowards(transform.rotation, obj, 240f * dt);
        }

        /// <summary>Altura del piso bajo el personaje (sigue gradas y rampas); si no lo encuentra, se acerca a la del punto.</summary>
        float Suelo(Vector3 pos, float yMeta)
        {
            if (Physics.Raycast(pos + Vector3.up * 1.0f, Vector3.down, out var h, 2.2f, _capaSuelo, QueryTriggerInteraction.Ignore))
                return h.point.y;
            return Mathf.MoveTowards(pos.y, yMeta, velocidad * Time.deltaTime);
        }

        void LateUpdate()
        {
            if (_pose == null) return;
            // SetHumanPose también recoloca la raíz: se guarda y restaura para que mande Update.
            Vector3 p = transform.position; Quaternion r = transform.rotation;
            _pose.GetHumanPose(ref _hp);

            float t = Time.time;
            _fase += Time.deltaTime * (_ritmo > 0f ? velocidad * 2.6f : 0f);
            float s = Mathf.Sin(_fase), resp = Mathf.Sin(t * 1.6f + _inicioPos.x) * 0.02f;
            float paso = 0.35f * _ritmo;

            M("Left Arm Down-Up", -0.55f + resp); M("Right Arm Down-Up", -0.55f + resp);
            M("Left Arm Front-Back", 0.05f - s * paso * 0.8f); M("Right Arm Front-Back", 0.05f + s * paso * 0.8f);
            M("Left Forearm Stretch", 0.75f); M("Right Forearm Stretch", 0.75f);
            M("Left Upper Leg Front-Back", s * paso); M("Right Upper Leg Front-Back", -s * paso);
            M("Left Lower Leg Stretch", 0.95f - Mathf.Max(0f, -s) * paso * 1.4f);
            M("Right Lower Leg Stretch", 0.95f - Mathf.Max(0f, s) * paso * 1.4f);
            M("Spine Front-Back", resp);

            _pose.SetHumanPose(ref _hp);
            transform.SetPositionAndRotation(p, r);
            // bodyPosition se acumula de un frame a otro: la cadera vuelve a su sitio original.
            _cadera.SetLocalPositionAndRotation(_caderaPos, _caderaRot);
        }

        void M(string nombre, float valor)
        {
            if (_musculos.TryGetValue(nombre, out int i)) _hp.muscles[i] = valor;
        }
    }
}
