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
            [Tooltip("Este NPC dice el diálogo del checkpoint: muestra el indicador, mira al jugador y, si no tiene puntos " +
                     "y está lejos, se acerca (solo si el camino está libre).")]
            public bool habla;
        }

        [Tooltip("Marcador sobre la cabeza que se enciende mientras dice su línea.")]
        public GameObject indicadorHabla;
        [Tooltip("Si habla y está más lejos que esto, se acerca hasta 'distanciaConversacion'.")]
        public float distanciaAcercarse = 3.5f;
        public float distanciaConversacion = 1.6f;

        public GestorSesion gestor;
        public ObjetivosRuta rutas;
        public List<Paso> pasos = new List<Paso>();
        public float velocidad = 1.25f;
        [Tooltip("Va en silla de ruedas: la animación la pone el Animator, no se genera el paso.")]
        public bool enSilla;
        public float distanciaMirar = 8f;
        [Tooltip("Grados que hay que girar el modelo para que mire hacia su avance (180 si el FBX viene de espaldas).")]
        public float giroModelo;

        /// <summary>Parámetro del Animator con animaciones reales (Idle/Caminar): velocidad en m/s.</summary>
        public static readonly int ParamVelocidad = Animator.StringToHash("Velocidad");
        static readonly List<NpcUrbis> Todos = new List<NpcUrbis>();

        Animator _anim;
        bool _usaClips;
        float _bloqueado;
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
        Vector3 _cuerpoPos;
        Quaternion _cuerpoRot;
        Transform _cadera, _hombroIzq, _hombroDer;
        float _alturaCadera;
        float _pesoMirada;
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
            _usaClips = !enSilla && _anim.runtimeAnimatorController != null;
            if (!enSilla && !_usaClips && _anim.avatar != null && _anim.avatar.isHuman)
            {
                _pose = new HumanPoseHandler(_anim.avatar, transform);
                _pose.GetHumanPose(ref _hp);
                _cuerpoPos = _hp.bodyPosition; _cuerpoRot = _hp.bodyRotation;
                _cadera = _anim.GetBoneTransform(HumanBodyBones.Hips);
                _hombroIzq = _anim.GetBoneTransform(HumanBodyBones.LeftUpperArm);
                _hombroDer = _anim.GetBoneTransform(HumanBodyBones.RightUpperArm);
                _alturaCadera = _cadera.position.y - transform.position.y;
                for (int m = 0; m < HumanTrait.MuscleCount; m++) _musculos[HumanTrait.MuscleName[m]] = m;
            }
            _fase = UnityEngine.Random.value * 10f;
        }

        void OnEnable()
        {
            Todos.Add(this);
            if (gestor == null) return;
            gestor.EstadoCambiado += AlCambiarEstado;
            gestor.JugadorReubicado += Reiniciar;
        }

        void OnDisable()
        {
            Todos.Remove(this);
            if (gestor == null) return;
            gestor.EstadoCambiado -= AlCambiarEstado;
            gestor.JugadorReubicado -= Reiniciar;
        }

        void OnDestroy() => _pose?.Dispose();

        public void Reiniciar()
        {
            _camino.Clear(); _i = 0; _mirar = true; _bloqueado = 0f;
            Hablar(false);
            transform.SetPositionAndRotation(_inicioPos, _inicioRot);
        }

        void AlCambiarEstado(EstadoFlujo estado, IReadOnlyList<Opcion> _)
        {
            if (estado == null) return;
            var paso = pasos.Find(p => p.estado == estado.Id);
            Hablar(paso != null && paso.habla);
            if (paso == null) return;
            _mirar = paso.mirarJugador || paso.habla;
            if (paso.puntos.Count == 0)
            {
                if (paso.habla) Acercarse();
                return;
            }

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

        bool _hablando;
        Vector3 _indicadorBase;

        void Hablar(bool si)
        {
            _hablando = si;
            if (indicadorHabla == null) return;
            if (si && !indicadorHabla.activeSelf) _indicadorBase = indicadorHabla.transform.localPosition;
            indicadorHabla.SetActive(si);
        }

        /// <summary>Si está lejos del jugador y hay vía libre (sin mesas ni muros en medio), camina hasta quedar a su lado.</summary>
        void Acercarse()
        {
            if (_camara == null && Camera.main != null) _camara = Camera.main.transform;
            if (_camara == null) return;
            Vector3 jugador = ObjetivosRuta.Pies(_camara.position), pos = transform.position;
            Vector3 v = jugador - pos;
            if (Mathf.Abs(v.y) > 1.2f) return;
            v.y = 0f;
            if (v.magnitude < distanciaAcercarse) return;
            Vector3 meta = pos + v.normalized * (v.magnitude - distanciaConversacion);
            // Barrido a la altura de las rodillas: las mesas y los muros bloquean, los NPC y triggers no.
            Vector3 a = pos + Vector3.up * 0.5f, b = meta + Vector3.up * 0.5f;
            foreach (var h in Physics.SphereCastAll(a, 0.2f, (b - a).normalized, Vector3.Distance(a, b), _capaSuelo, QueryTriggerInteraction.Ignore))
                if (h.collider.GetComponentInParent<NpcUrbis>() == null && h.collider.GetComponentInParent<CharacterController>() == null) return;
            _camino.Clear(); _i = 0;
            _camino.Add(meta);
        }

        void Update()
        {
            if (_hablando && indicadorHabla != null) // flota suavemente para llamar la atención
                indicadorHabla.transform.localPosition = _indicadorBase + Vector3.up * (Mathf.Sin(Time.time * 3f) * 0.03f);
            if (_camara == null && Camera.main != null) _camara = Camera.main.transform;
            bool pausa = gestor != null && gestor.Pausada;
            _anim.speed = pausa ? 0f : 1f;
            if (pausa) return;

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
                else if (EsperarTurno(plano.normalized) && _bloqueado < 3f)
                {
                    _bloqueado += dt; // hace fila detrás de otro NPC; a los 3 s sigue para no atascarse
                }
                else
                {
                    if (!EsperarTurno(plano.normalized)) _bloqueado = 0f;
                    Vector3 dir = RodearJugador(pos, plano.normalized, plano.magnitude);
                    pos += dir * paso;
                    pos.y = Suelo(pos, meta.y);
                    transform.position = pos;
                    Girar(dir, dt);
                    _ritmo = 1f;
                }
            }
            else if (_mirar && _camara != null)
            {
                Vector3 hacia = _camara.position - transform.position; hacia.y = 0f;
                if (hacia.sqrMagnitude < distanciaMirar * distanciaMirar && hacia.sqrMagnitude > 0.01f) Girar(hacia, dt);
            }
            if (_usaClips) _anim.SetFloat(ParamVelocidad, _ritmo * velocidad, 0.15f, dt);
        }

        /// <summary>Otro NPC justo delante: se cede el paso por orden fijo y, tras 3 s, se sigue para no atascarse.</summary>
        bool EsperarTurno(Vector3 dir)
        {
            Vector3 pos = transform.position;
            foreach (var o in Todos)
                if (o != this && Delante(o.transform.position, pos, dir, 0.6f)
                    && (!o.Caminando || Todos.IndexOf(o) < Todos.IndexOf(this))) return true;
            return false;
        }

        /// <summary>Si el jugador está en el camino (a menos de 1.1 m por delante y antes del punto), se desvía hacia el lado contrario.</summary>
        Vector3 RodearJugador(Vector3 pos, Vector3 dir, float distanciaMeta)
        {
            if (_camara == null) return dir;
            Vector3 v = ObjetivosRuta.Pies(_camara.position) - pos;
            if (Mathf.Abs(v.y) > 1.2f) return dir;
            v.y = 0f;
            float d = v.magnitude;
            // Si su punto queda antes que el jugador, no lo rodea (si no, orbita alrededor sin llegar nunca).
            if (d > 1.1f || d < 0.01f || distanciaMeta < d || Vector3.Dot(v / d, dir) < 0f) return dir;
            Vector3 lado = Vector3.Cross(Vector3.up, dir);
            float signo = Vector3.Dot(v, lado) > 0f ? -1f : 1f;
            return (dir + lado * signo * 2f * (1f - d / 1.1f)).normalized;
        }

        static bool Delante(Vector3 otro, Vector3 pos, Vector3 dir, float distancia)
        {
            Vector3 v = otro - pos;
            if (Mathf.Abs(v.y) > 1.2f) return false;
            v.y = 0f;
            return v.sqrMagnitude < distancia * distancia && Vector3.Dot(v.normalized, dir) > 0.5f;
        }

        void Girar(Vector3 dir, float dt)
        {
            var obj = Quaternion.LookRotation(dir.normalized, Vector3.up) * Quaternion.Euler(0f, giroModelo, 0f);
            transform.rotation = Quaternion.RotateTowards(transform.rotation, obj, 240f * dt);
        }

        /// <summary>Altura del piso bajo el personaje (sigue gradas y rampas); si no lo encuentra, se acerca a la del punto.</summary>
        float Suelo(Vector3 pos, float yMeta)
        {
            // Desde poco más de un peldaño: así no "sube" a asientos ni mesas, pero sí sigue gradas y rampas.
            if (Physics.Raycast(pos + Vector3.up * 0.4f, Vector3.down, out var h, 1.6f, _capaSuelo, QueryTriggerInteraction.Ignore))
                return h.point.y;
            return Mathf.MoveTowards(pos.y, yMeta, velocidad * Time.deltaTime);
        }

        void LateUpdate()
        {
            if (_pose == null || (gestor != null && gestor.Pausada)) return;
            // SetHumanPose también recoloca la raíz: se guarda y restaura para que mande Update.
            Vector3 p = transform.position; Quaternion r = transform.rotation;
            _pose.GetHumanPose(ref _hp);

            float t = Time.time;
            _fase += Time.deltaTime * (_ritmo > 0f ? velocidad * 2.6f : 0f);
            float s = Mathf.Sin(_fase), c = Mathf.Cos(_fase), resp = Mathf.Sin(t * 1.6f + _inicioPos.x) * 0.02f;
            float paso = 0.35f * _ritmo;

            // Valores neutros medidos en estos avatares: muslo 0.55 y rodilla 1 = pierna vertical; brazo 0.25 = colgando recto.
            M("Left Arm Down-Up", -0.55f + resp); M("Right Arm Down-Up", -0.55f + resp);
            M("Left Arm Front-Back", 0.25f - s * paso * 0.7f); M("Right Arm Front-Back", 0.25f + s * paso * 0.7f);
            M("Left Forearm Stretch", 0.8f); M("Right Forearm Stretch", 0.8f);
            M("Left Upper Leg Front-Back", 0.55f + s * paso); M("Right Upper Leg Front-Back", 0.55f - s * paso);
            // La rodilla se dobla mientras la pierna avanza (cos > 0 = el muslo va hacia delante), no al ir hacia atrás.
            M("Left Lower Leg Stretch", 1f - Mathf.Max(0f, c) * paso * 1.6f);
            M("Right Lower Leg Stretch", 1f - Mathf.Max(0f, -c) * paso * 1.6f);
            M("Spine Front-Back", resp);

            // El cuerpo se fija en su postura de reposo (si se relee cada frame, se acumula y sale disparado).
            _hp.bodyPosition = _cuerpoPos; _hp.bodyRotation = _cuerpoRot;
            _pose.SetHumanPose(ref _hp);
            transform.SetPositionAndRotation(p, r);
            AlinearCuerpo();
        }

        /// <summary>Con animaciones reales (o la de la silla): gira la cabeza hacia el jugador cuando le habla y está cerca.</summary>
        void OnAnimatorIK(int capa)
        {
            float peso = 0f;
            if (_mirar && !Caminando && _camara != null)
            {
                Vector3 v = _camara.position - transform.position; v.y = 0f;
                if (v.sqrMagnitude < distanciaMirar * distanciaMirar) peso = 0.8f;
            }
            _pesoMirada = Mathf.MoveTowards(_pesoMirada, peso, Time.deltaTime * 2f);
            _anim.SetLookAtWeight(_pesoMirada, 0.15f, 0.8f, 1f, 0.6f);
            if (_camara != null) _anim.SetLookAtPosition(_camara.position);
        }

        /// <summary>
        /// En estos FBX el marco "humano" del avatar y el del hueso de la cadera no coinciden, y la pose puede quedar
        /// girada respecto a la raíz. Se mide hacia dónde apunta el pecho (con los hombros) y se gira la cadera para que
        /// mire hacia donde mira el NPC, con la pelvis sobre la raíz.
        /// </summary>
        void AlinearCuerpo()
        {
            Vector3 hombros = _hombroDer.position - _hombroIzq.position; hombros.y = 0f;
            if (hombros.sqrMagnitude < 1e-4f) return;
            Vector3 pecho = Vector3.Cross(hombros, Vector3.up);
            Vector3 deseado = transform.rotation * Quaternion.Euler(0f, -giroModelo, 0f) * Vector3.forward;
            float angulo = Vector3.SignedAngle(pecho, deseado, Vector3.up);
            _cadera.rotation = Quaternion.AngleAxis(angulo, Vector3.up) * _cadera.rotation;
            _cadera.position = transform.position + Vector3.up * _alturaCadera;
        }

        void M(string nombre, float valor)
        {
            if (_musculos.TryGetValue(nombre, out int i)) _hp.muscles[i] = valor;
        }
    }
}
