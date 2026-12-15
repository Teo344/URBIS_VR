using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using UnityEngine.XR.Interaction.Toolkit.Interactables;
using UnityEngine.XR.Interaction.Toolkit.UI;
using URBIS.Incendio;
using URBIS.Menus;
using URBIS.Sesion;

namespace URBIS.HUD.Editor
{
    /// <summary>
    /// URBIS ▸ HUD ▸ Construir prefab: genera Assets/URBIS/HUD/HUD_Urbis.prefab según los bocetos aprobados.
    /// URBIS ▸ HUD ▸ Configurar escena: coloca el HUD, el menú, los objetivos de ruta y las acciones de G402.
    /// Se puede volver a ejecutar: reemplaza lo que creó antes (los objetos llevan el prefijo de este constructor).
    /// </summary>
    public static class ConstructorHUD
    {
        const string RutaPrefab = "Assets/URBIS/HUD/HUD_Urbis.prefab";
        const string RutaArte = "Assets/URBIS/HUD/Arte/";
        const string RutaArteMenu = "Assets/URBIS/Menus/Arte/";
        const string RutaMapa = "Assets/URBIS/HUD/Minimapa/Mapa_Piso4.png";
        const string RutaFlujo = "Assets/URBIS/Sesion/Datos/Flujo_G402.json";
        const string CapaAcciones = "AccionesURBIS";

        static Font _fuente;
        static Sprite _redondo;
        static Font Fuente => _fuente ??= Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");

        // ================================================================== prefab

        [MenuItem("URBIS/HUD/Construir prefab")]
        public static void ConstruirPrefab()
        {
            PrepararSprites();
            _redondo = Cargar<Sprite>(RutaArteMenu + "FormaRedonda.png");

            var raiz = new GameObject("HUD_Urbis");
            var hud = raiz.AddComponent<HudUrbis>();
            var mini = raiz.AddComponent<Minimapa>();
            mini.mapa = Cargar<Texture>(RutaMapa);
            mini.spritePunto = _redondo;

            ConstruirVista(raiz.transform, hud, mini);
            ConstruirDecision(raiz.transform, hud);
            ConstruirMuneca(raiz.transform, mini);
            ConstruirMapaCompleto(raiz.transform, mini);

            hud.iconoFuego = Cargar<Sprite>(RutaArteMenu + "IconoFuego.png");
            hud.iconoAlarma = Cargar<Sprite>(RutaArte + "IconoAlarma.png");

            Directory.CreateDirectory(Path.GetDirectoryName(RutaPrefab));
            PrefabUtility.SaveAsPrefabAsset(raiz, RutaPrefab);
            Object.DestroyImmediate(raiz);
            Debug.Log("[ConstructorHUD] Prefab creado: " + RutaPrefab);
        }

        static void ConstruirVista(Transform padre, HudUrbis hud, Minimapa mini)
        {
            var lienzo = Lienzo("Lienzo_Vista", padre, 1, LienzoAdaptable.ModoVR.Vista, new Vector2(1000, 620), 0.0015f, 1.6f);
            var vista = (RectTransform)lienzo.transform;
            hud.raizVista = Nodo("Contenido", vista).gameObject;
            var c = Estirar((RectTransform)hud.raizVista.transform);

            // 8 · Estado
            var estado = Nodo("Estado", c);
            Anclar(estado, new Vector2(0, 1), new Vector2(0, 1), new Vector2(28, -24));
            Vertical(estado, 8, TextAnchor.UpperLeft); Ajustar(estado);
            var chip = Nodo("Modo", estado);
            Fondo(chip, EstiloUrbis.Superficie, 20);
            Horizontal(chip, new RectOffset(12, 16, 9, 9), 10); Ajustar(chip);
            var punto = Nodo("Punto", chip); Fondo(punto, EstiloUrbis.Primario, 5); Fijo(punto, 10, 10);
            hud.estadoTexto = Texto(chip, "Texto", "Aprendizaje · Mesa contigua", 15, EstiloUrbis.Texto, FontStyle.Bold);
            var chip2 = Nodo("Ayuda", estado);
            Fondo(chip2, new Color(0.937f, 0.957f, 0.929f, 0.92f), 20);
            Horizontal(chip2, new RectOffset(14, 14, 9, 9), 8); Ajustar(chip2);
            hud.ayudaTexto = Texto(chip2, "Texto", "Pausa: Esc · Mapa: M", 14, EstiloUrbis.TextoSecundario);

            // 2 · Aviso
            var aviso = Nodo("Aviso", c);
            Anclar(aviso, new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(0, -24));
            Fondo(aviso, Color.white, 18);
            Horizontal(aviso, new RectOffset(12, 22, 12, 12), 14); Ajustar(aviso);
            var caja = Nodo("Icono", aviso); Fondo(caja, EstiloUrbis.AlertaFondo, 14); Fijo(caja, 48, 48);
            var ico = Nodo("Imagen", caja); Centro(ico, 28, 28);
            hud.avisoIcono = Icono(ico, Cargar<Sprite>(RutaArteMenu + "IconoFuego.png"), EstiloUrbis.Alerta);
            var colA = Nodo("Textos", aviso); Vertical(colA, 2, TextAnchor.MiddleLeft);
            hud.avisoTitulo = Texto(colA, "Titulo", "Humo junto a una mesa", 19, EstiloUrbis.Alerta, FontStyle.Bold);
            hud.avisoDetalle = Texto(colA, "Detalle", "La salida sigue libre", 15, EstiloUrbis.TextoSecundario);
            hud.aviso = aviso.gameObject;

            // 5 · Indicador
            var ind = Nodo("Indicador", c);
            Anclar(ind, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-480, 40));
            Fondo(ind, new Color(1, 1, 1, 0.95f), 20);
            Horizontal(ind, new RectOffset(10, 18, 10, 10), 10); Ajustar(ind);
            var circ = Nodo("Circulo", ind); Fondo(circ, EstiloUrbis.Texto, 20); Fijo(circ, 40, 40);
            var flecha = Nodo("Flecha", circ); Centro(flecha, 22, 22);
            Icono(flecha, Cargar<Sprite>(RutaArteMenu + "IconoFlecha.png"), Color.white);
            hud.indicador = ind; hud.indicadorFlecha = flecha;
            hud.indicadorTexto = Texto(ind, "Texto", "Puerta de G402 a tu izquierda", 15, EstiloUrbis.Texto, FontStyle.Bold);

            // 6 · Retroalimentación
            var retro = Nodo("Retro", c);
            Anclar(retro, new Vector2(0.5f, 0), new Vector2(0.5f, 0), new Vector2(0, 132));
            retro.sizeDelta = new Vector2(620, 0);
            Fondo(retro, Color.white, 16);
            Horizontal(retro, new RectOffset(14, 18, 12, 12), 12);
            retro.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            var ok = Nodo("Circulo", retro); Fondo(ok, EstiloUrbis.Primario, 18); Fijo(ok, 36, 36);
            var okIco = Nodo("Icono", ok); Centro(okIco, 20, 20);
            Icono(okIco, Cargar<Sprite>(RutaArte + "IconoCheck.png"), Color.white);
            hud.retroTexto = Texto(retro, "Texto", "Ya reconoces la salida desde tu puesto.", 16, EstiloUrbis.Texto);
            Flexible(hud.retroTexto);
            hud.retro = retro.gameObject;

            // 1 · Subtítulos
            var sub = Nodo("Subtitulos", c);
            Anclar(sub, new Vector2(0.5f, 0), new Vector2(0.5f, 0), new Vector2(0, 28));
            sub.sizeDelta = new Vector2(760, 0);
            Fondo(sub, EstiloUrbis.SubtituloFondo, 18);
            Vertical(sub, 4, TextAnchor.MiddleCenter, new RectOffset(24, 24, 14, 14));
            sub.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            hud.subtituloSonido = Texto(sub, "Sonido", "[chisporroteo junto a la mesa]", 15, EstiloUrbis.Menta, FontStyle.Italic, TextAnchor.MiddleCenter);
            hud.subtituloLinea = Texto(sub, "Linea", "Compañera: ¿Ves ese humo junto al computador?", 21, Color.white, FontStyle.Normal, TextAnchor.MiddleCenter);
            hud.subtitulos = sub.gameObject;

            // Minimapa en la esquina inferior izquierda (solo PC): arriba a la izquierda va el estado,
            // a la derecha el panel de decisión y abajo al centro los subtítulos.
            var mp = Nodo("MinimapaPC", c);
            Anclar(mp, Vector2.zero, Vector2.zero, new Vector2(28, 28));
            mp.pivot = Vector2.zero;
            Vertical(mp, 8, TextAnchor.LowerLeft); Ajustar(mp);
            mini.esquina = WidgetMapa(mp, 196, 14f, true);
            var etiqueta = Nodo("Etiqueta", mp);
            Fondo(etiqueta, new Color(0.937f, 0.957f, 0.929f, 0.94f), 14);
            Horizontal(etiqueta, new RectOffset(12, 12, 6, 6), 0); Ajustar(etiqueta);
            Texto(etiqueta, "Texto", "M · ver mapa completo", 13, EstiloUrbis.Texto, FontStyle.Bold);
            hud.minimapaPC = mp.gameObject;
        }

        static void ConstruirDecision(Transform padre, HudUrbis hud)
        {
            var lienzo = Lienzo("Lienzo_Decision", padre, 2, LienzoAdaptable.ModoVR.Anclado, new Vector2(460, 640), 0.0014f, 1.3f);
            var la = lienzo.GetComponent<LienzoAdaptable>();
            la.alturaRelativa = -0.15f;

            var panel = Nodo("Panel", lienzo.transform);
            panel.anchorMin = panel.anchorMax = panel.pivot = new Vector2(1, 0.5f);
            panel.anchoredPosition = new Vector2(-40, 30);
            panel.sizeDelta = new Vector2(420, 0);
            Fondo(panel, EstiloUrbis.Superficie, 24);
            Vertical(panel, 14, TextAnchor.UpperLeft, new RectOffset(24, 24, 24, 24));
            panel.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            la.centrarEnVR = new[] { panel };

            hud.decisionEtiqueta = Texto(panel, "Etiqueta", "DECISIÓN · DAR LA ALARMA", 13, EstiloUrbis.Primario, FontStyle.Bold);
            hud.decisionConsigna = Texto(panel, "Consigna", "¿Qué haces primero?", 28, EstiloUrbis.Texto, FontStyle.Bold);

            var opciones = Nodo("Opciones", panel);
            Vertical(opciones, 10, TextAnchor.UpperLeft);
            hud.decisionOpciones = opciones;

            // Plantilla de opción
            var b = Nodo("PlantillaOpcion", opciones);
            var img = Fondo(b, Color.white, 16);
            img.raycastTarget = true;
            var boton = b.gameObject.AddComponent<Button>();
            boton.targetGraphic = img;
            var colores = boton.colors;
            colores.normalColor = Color.white;
            colores.highlightedColor = EstiloUrbis.MentaClara;
            colores.selectedColor = EstiloUrbis.MentaClara;
            colores.pressedColor = EstiloUrbis.Menta;
            colores.fadeDuration = 0.08f;
            boton.colors = colores;
            Horizontal(b, new RectOffset(16, 16, 10, 10), 12, TextAnchor.MiddleLeft);
            b.gameObject.AddComponent<LayoutElement>().minHeight = 56;
            var num = Nodo("Numero", b); Fondo(num, EstiloUrbis.MentaClara, 14); Fijo(num, 28, 28);
            var numT = Texto(num, "Texto", "1", 14, EstiloUrbis.PrimarioOscuro, FontStyle.Bold, TextAnchor.MiddleCenter);
            Estirar(numT.rectTransform);
            Object.DestroyImmediate(numT.GetComponent<LayoutElement>());
            var etiqueta = Texto(b, "Etiqueta", "Avisar al grupo y pedir que se dé la alarma", 16, EstiloUrbis.Texto, FontStyle.Bold);
            Flexible(etiqueta);
            hud.plantillaOpcion = boton;

            var pista = Nodo("Pista", panel);
            Fondo(pista, EstiloUrbis.MentaClara, 14);
            Horizontal(pista, new RectOffset(14, 14, 12, 12), 10, TextAnchor.UpperLeft);
            var pIco = Nodo("Icono", pista); Fijo(pIco, 20, 20);
            Icono(pIco, Cargar<Sprite>(RutaArte + "IconoPista.png"), EstiloUrbis.PrimarioOscuro);
            hud.decisionPistaTexto = Texto(pista, "Texto", "<b>Pista.</b> Avisa desde donde estás.", 14, EstiloUrbis.Texto);
            Flexible(hud.decisionPistaTexto);
            hud.decisionPista = pista.gameObject;

            hud.decisionAyuda = Texto(panel, "Ayuda", "Teclas 1 a 3 o clic", 13, EstiloUrbis.TextoSecundario);
            hud.panelDecision = panel.gameObject;
        }

        static void ConstruirMuneca(Transform padre, Minimapa mini)
        {
            var lienzo = Lienzo("Lienzo_Muneca", padre, 3, LienzoAdaptable.ModoVR.Muneca, new Vector2(240, 240), 0.0005f, 0f);
            var la = lienzo.GetComponent<LienzoAdaptable>();
            la.soloVR = true;
            var cont = Nodo("Contenido", lienzo.transform);
            Centro(cont, 236, 236);
            mini.muneca = WidgetMapa(cont, 220, 12f, true);
        }

        static void ConstruirMapaCompleto(Transform padre, Minimapa mini)
        {
            var lienzo = Lienzo("Lienzo_Mapa", padre, 5, LienzoAdaptable.ModoVR.Anclado, new Vector2(1040, 700), 0.0012f, 1.4f);
            // Expand: el panel (1000×660) cabe entero también en ventanas muy anchas o bajas.
            lienzo.GetComponent<LienzoAdaptable>().expandirPC = true;
            var raiz = Nodo("MapaCompleto", lienzo.transform);
            Estirar(raiz);
            var velo = Nodo("Velo", raiz); Estirar(velo);
            var iv = velo.gameObject.AddComponent<Image>(); iv.color = new Color(0.094f, 0.212f, 0.161f, 0.55f);

            var panel = Nodo("Panel", raiz);
            Centro(panel, 1000, 660);
            Fondo(panel, EstiloUrbis.Fondo, 24).raycastTarget = true;
            lienzo.GetComponent<LienzoAdaptable>().centrarEnVR = new[] { panel };

            var mapa = Nodo("Mapa", panel);
            mapa.anchorMin = mapa.anchorMax = mapa.pivot = new Vector2(0, 0.5f);
            mapa.anchoredPosition = new Vector2(30, 0);
            mapa.sizeDelta = new Vector2(600, 600);
            mini.completo = WidgetMapa(mapa, 600, mini.ladoMundo, false);

            var col = Nodo("Leyenda", panel);
            col.anchorMin = new Vector2(0, 0); col.anchorMax = new Vector2(1, 1);
            col.offsetMin = new Vector2(660, 30); col.offsetMax = new Vector2(-30, -30);
            Vertical(col, 14, TextAnchor.UpperLeft);
            Texto(col, "Etiqueta", "HUD · MAPA COMPLETO", 13, EstiloUrbis.Primario, FontStyle.Bold);
            Texto(col, "Titulo", "Piso 4 · Bloque G", 30, EstiloUrbis.Texto, FontStyle.Bold);
            Texto(col, "Texto", "La simulación está en pausa mientras consultas el mapa. El norte queda arriba.", 15, EstiloUrbis.TextoSecundario);
            Texto(col, "Leyenda1", "▲  Estás aquí y hacia dónde miras", 15, EstiloUrbis.Texto);
            Texto(col, "Leyenda2", "•••  Ruta hasta el siguiente objetivo (Aprendizaje)", 15, EstiloUrbis.Texto);
            Texto(col, "Leyenda3", "○  Siguiente objetivo (Aprendizaje)", 15, EstiloUrbis.Texto);

            var cerrar = Nodo("Cerrar", col);
            var ic = Fondo(cerrar, EstiloUrbis.Primario, 24); ic.raycastTarget = true;
            var bc = cerrar.gameObject.AddComponent<Button>(); bc.targetGraphic = ic;
            Horizontal(cerrar, new RectOffset(24, 24, 14, 14), 0, TextAnchor.MiddleCenter);
            cerrar.gameObject.AddComponent<LayoutElement>().minHeight = 52;
            Texto(cerrar, "Texto", "Volver a la simulación", 17, Color.white, FontStyle.Bold, TextAnchor.MiddleCenter);
            UnityEventTools.AddPersistentListener(bc.onClick, mini.Cerrar);

            mini.panelCompleto = raiz.gameObject;
        }

        /// <summary>Máscara redondeada + imagen del piso + puntos de ruta + objetivo + jugador.</summary>
        static Minimapa.VistaMapa WidgetMapa(RectTransform padre, float lado, float metros, bool gira)
        {
            var marco = Nodo("Marco", padre);
            Fijo(marco, lado + 8, lado + 8);
            Fondo(marco, Color.white, gira ? 30 : 24);
            var mascara = Nodo("Mascara", marco);
            Centro(mascara, lado, lado);
            var im = Fondo(mascara, EstiloUrbis.Fondo, gira ? 26 : 20);
            mascara.gameObject.AddComponent<Mask>().showMaskGraphic = true;
            im.raycastTarget = false;

            var contenido = Nodo("Contenido", mascara);
            var raw = Nodo("Piso", contenido); Estirar(raw);
            var ri = raw.gameObject.AddComponent<RawImage>(); ri.texture = Cargar<Texture>(RutaMapa); ri.raycastTarget = false;

            var objetivo = Nodo("Objetivo", contenido);
            objetivo.sizeDelta = Vector2.one * (gira ? 22 : 26);
            Icono(objetivo, Cargar<Sprite>(RutaArte + "IconoObjetivo.png"), EstiloUrbis.Primario);

            var jugador = Nodo("Jugador", gira ? mascara : contenido);
            jugador.sizeDelta = Vector2.one * (gira ? 30 : 28);
            jugador.anchorMin = jugador.anchorMax = new Vector2(0.5f, 0.5f);
            Icono(jugador, Cargar<Sprite>(RutaArte + "IconoJugador.png"), EstiloUrbis.Texto);
            var sombra = jugador.gameObject.AddComponent<Outline>(); sombra.effectColor = Color.white; sombra.effectDistance = new Vector2(1.5f, 1.5f);

            return new Minimapa.VistaMapa { mascara = mascara, contenido = contenido, jugador = jugador, marcaObjetivo = objetivo, metrosVisibles = metros, giraConJugador = gira, tamanoPunto = gira ? 7 : 8 };
        }

        // ================================================================== escena

        [MenuItem("URBIS/HUD/Configurar escena")]
        public static void ConfigurarEscena()
        {
            if (!File.Exists(RutaPrefab)) ConstruirPrefab();
            var gestor = Object.FindAnyObjectByType<GestorSesion>();
            if (gestor == null) { Debug.LogError("[ConstructorHUD] Falta el objeto Sesion con GestorSesion."); return; }
            _redondo = Cargar<Sprite>(RutaArteMenu + "FormaRedonda.png");

            // Objetivos y ruta
            var obj = gestor.GetComponent<ObjetivosRuta>() ?? Undo.AddComponent<ObjetivosRuta>(gestor.gameObject);
            obj.gestor = gestor;
            ConfigurarObjetivos(obj, gestor);

            // HUD
            var viejo = GameObject.Find("HUD_Urbis");
            if (viejo != null) Undo.DestroyObjectImmediate(viejo);
            var hudGo = (GameObject)PrefabUtility.InstantiatePrefab(Cargar<GameObject>(RutaPrefab));
            Undo.RegisterCreatedObjectUndo(hudGo, "HUD");
            var hud = hudGo.GetComponent<HudUrbis>();
            hud.gestor = gestor; hud.objetivos = obj; hud.foco = gestor.foco; hud.alarma = gestor.alarma;
            var mini = hudGo.GetComponent<Minimapa>();
            mini.gestor = gestor; mini.objetivos = obj;
            PrefabUtility.RecordPrefabInstancePropertyModifications(hud);
            PrefabUtility.RecordPrefabInstancePropertyModifications(mini);

            // Menú
            ConfigurarMenu(gestor);

            // Acciones de G402
            ConfigurarAcciones(gestor);
            ConfigurarTutorialYContraste();

            var es = Object.FindAnyObjectByType<EventSystem>();
            var modulo = es != null ? es.GetComponent<XRUIInputModule>() : null;
            if (modulo != null)
            {
                var so = new SerializedObject(modulo);
                so.FindProperty("m_EnableMouseInput").boolValue = true;
                so.ApplyModifiedProperties();
            }

            EditorSceneManager.MarkSceneDirty(gestor.gameObject.scene);
            Debug.Log("[ConstructorHUD] Escena configurada.");
        }

        static void ConfigurarObjetivos(ObjetivosRuta obj, GestorSesion gestor)
        {
            var nav = new Dictionary<string, Transform>();
            // Puntos_Ruta: nodos colocados en Unity que corrigen o amplían los del FBX y sobreviven a su reimportación.
            foreach (var raiz in new[] { "Puntos_Ruta", "LAB_Piso_Edificio" })
            {
                var r = GameObject.Find(raiz);
                if (r == null) continue;
                foreach (var t in r.GetComponentsInChildren<Transform>(true))
                    if (t.name.StartsWith("Nav_") && !nav.ContainsKey(t.name)) nav[t.name] = t;
            }

            obj.ruta.Clear();
            var json = JObject.Parse(File.ReadAllText(RutaFlujo));
            foreach (var n in json["ruta_modelo"] ?? new JArray())
                if (nav.TryGetValue((string)n, out var t)) obj.ruta.Add(t);
                else Debug.LogWarning("[ConstructorHUD] No se encontró el nodo " + n);

            Transform N(string n) => nav.TryGetValue(n, out var t) ? t : null;
            Transform foco = gestor.foco != null ? gestor.foco.transform : null;
            obj.objetivos = new List<ObjetivosRuta.Objetivo>
            {
                new ObjetivosRuta.Objetivo { estado = "C00", punto = N("Nav_G402_Puerta_Interior"), nombre = "Puerta de G402" },
                new ObjetivosRuta.Objetivo { estado = "C01", punto = foco, nombre = "Humo", mostrarRuta = false },
                new ObjetivosRuta.Objetivo { estado = "C02", punto = N("Nav_G402_Puerta_Interior"), nombre = "Puerta" },
                new ObjetivosRuta.Objetivo { estado = "C03", punto = N("Nav_G402_Puerta_Interior"), nombre = "Salida" },
                new ObjetivosRuta.Objetivo { estado = "C04", punto = foco, nombre = "Fuego", mostrarRuta = false },
                new ObjetivosRuta.Objetivo { estado = "C05", punto = N("Nav_G402_Puerta_Interior"), nombre = "Salida" },
                new ObjetivosRuta.Objetivo { estado = "C06", punto = N("Nav_G402_Puerta_Pasillo"), nombre = "Umbral de la puerta" },
                new ObjetivosRuta.Objetivo { estado = "C07", punto = N("Nav_Pasillo_06"), nombre = "Pasillo hacia G-400" },
                new ObjetivosRuta.Objetivo { estado = "C08", punto = N("Nav_Hall_Sur_G400"), nombre = "Galería sur" },
                new ObjetivosRuta.Objetivo { estado = "C09", punto = N("Nav_Punto_Reunion"), nombre = "Punto de encuentro" },
            };
            EditorUtility.SetDirty(obj);
        }

        static void ConfigurarMenu(GestorSesion gestor)
        {
            var viejo = GameObject.Find("Lienzo_Menu");
            if (viejo != null) Undo.DestroyObjectImmediate(viejo);
            var lienzo = Lienzo("Lienzo_Menu", null, 10, LienzoAdaptable.ModoVR.Anclado, new Vector2(1200, 830), 0.0011f, 1.9f);
            Undo.RegisterCreatedObjectUndo(lienzo.gameObject, "Menu");
            var la = lienzo.GetComponent<LienzoAdaptable>();
            la.referenciaPC = new Vector2(1200, 830);
            la.expandirPC = true;
            la.alturaRelativa = -0.1f;
            var menuGo = (GameObject)PrefabUtility.InstantiatePrefab(Cargar<GameObject>("Assets/URBIS/Menus/MenuUrbis.prefab"), lienzo.transform);
            var menu = menuGo.GetComponent<MenuUrbis>();
            gestor.menu = menu;
            EditorUtility.SetDirty(gestor);
        }

        static void ConfigurarAcciones(GestorSesion gestor)
        {
            int capa = AsegurarCapa(CapaAcciones);
            // El jugador (capa Default) atraviesa estos colliders; los rayos y el apuntador sí los detectan.
            Physics.IgnoreLayerCollision(capa, 0, true);

            var padre = GameObject.Find("Interactivos");
            foreach (var n in new[] { "Accion_C00_SenalarPuerta", "Accion_EvacuarYa_PuertaG402", "Accion_C06_CruzarUmbral", "Accion_C01_PulsadorAlarma", "Accion_C06_Mochila" })
            {
                var v = GameObject.Find(n);
                if (v != null) Undo.DestroyObjectImmediate(v);
            }
            var puerta = GameObject.Find("LAB_Piso_Edificio/Puerta_G402");
            Vector3 centro = puerta != null ? new Vector3(puerta.transform.position.x, 10.05f, puerta.transform.position.z) : new Vector3(-19.83f, 10.05f, -7.93f);

            // C00 · Señalar la puerta (Seleccionar)
            var senalar = new GameObject("Accion_C00_SenalarPuerta");
            Undo.RegisterCreatedObjectUndo(senalar, "Accion");
            senalar.transform.SetParent(padre != null ? padre.transform : null, true);
            senalar.transform.position = centro;
            senalar.layer = capa;
            var box = senalar.AddComponent<BoxCollider>(); box.size = new Vector3(1.1f, 2.1f, 0.3f);
            senalar.AddComponent<XRSimpleInteractable>();
            var a0 = senalar.AddComponent<AccionCheckpoint>();
            a0.gestor = gestor; a0.estado = "C00"; a0.opcion = "ubicar"; a0.activacion = AccionCheckpoint.Activacion.Seleccionar;
            a0.etiqueta = "Señalar la puerta";
            a0.resaltado = MarcoResaltado(senalar.transform, new Vector2(1.0f, 2.05f));

            // Cruzar la puerta en C02–C05 = retirada anticipada
            var evacuar = Volumen("Accion_EvacuarYa_PuertaG402", padre, centro + new Vector3(0, 0, 0), new Vector3(1.2f, 2.4f, 0.4f), capa);
            var a1 = evacuar.AddComponent<AccionCheckpoint>();
            a1.gestor = gestor; a1.opcion = AccionCheckpoint.EvacuarYa; a1.estado = "*"; a1.activacion = AccionCheckpoint.Activacion.EntrarEnVolumen;

            // C06 · Cruzar el umbral hacia el pasillo = dejar las pertenencias y salir
            var umbral = Volumen("Accion_C06_CruzarUmbral", padre, centro + new Vector3(0, 0, -0.9f), new Vector3(1.6f, 2.4f, 0.6f), capa);
            var a2 = umbral.AddComponent<AccionCheckpoint>();
            a2.gestor = gestor; a2.estado = "C06"; a2.opcion = "dejar"; a2.activacion = AccionCheckpoint.Activacion.EntrarEnVolumen;
            a2.esperaMinima = 3f; // está a 0,9 m del volumen de evacuar_ya: sin espera, salir del aula elegía C06 sin verlo

            // C01 · Pulsador de alarma junto a la puerta (muro interior, z = -7.855) = avisar y dar la alarma
            var pulsador = Seleccionable("Accion_C01_PulsadorAlarma", padre, new Vector3(-20.62f, 10.4f, -7.83f), Quaternion.identity, new Vector3(0.2f, 0.2f, 0.1f), capa);
            const string rojo = "Assets/URBIS/Modelos/Materiales/M_Estrobo_Carcasa.mat";
            Pieza(pulsador.transform, Vector3.zero, new Vector3(0.12f, 0.12f, 0.05f), rojo);
            Pieza(pulsador.transform, new Vector3(0, 0, 0.026f), new Vector3(0.07f, 0.07f, 0.004f), "Assets/URBIS/Modelos/Materiales/M_Estrobo_Lente.mat");
            Pieza(pulsador.transform, new Vector3(0, 0, 0.03f), new Vector3(0.03f, 0.03f, 0.006f), rojo);
            var a3 = pulsador.AddComponent<AccionCheckpoint>();
            a3.gestor = gestor; a3.estado = "C01"; a3.opcion = "avisar"; a3.activacion = AccionCheckpoint.Activacion.Seleccionar;
            a3.etiqueta = "Activar el pulsador de alarma";
            a3.resaltado = MarcoResaltado(pulsador.transform, new Vector2(0.18f, 0.18f), 0.04f, 0.015f);

            // C06 · Mochila en el suelo junto a la mesa F4 (bajo el monitor), visible desde la puerta = volver por ella
            var mochila = Seleccionable("Accion_C06_Mochila", padre, new Vector3(-20.0f, 9.2f, -6.0f), Quaternion.Euler(0, 180f, 0), new Vector3(0.4f, 0.45f, 0.3f), capa);
            const string tela = "Assets/URBIS/Modelos/Materiales/M_Mochila.mat";
            Pieza(mochila.transform, Vector3.zero, new Vector3(0.32f, 0.4f, 0.18f), tela);
            Pieza(mochila.transform, new Vector3(0, -0.07f, 0.11f), new Vector3(0.24f, 0.17f, 0.05f), tela);
            Pieza(mochila.transform, new Vector3(0, 0.215f, 0), new Vector3(0.1f, 0.03f, 0.03f), tela);
            var a4 = mochila.AddComponent<AccionCheckpoint>();
            a4.gestor = gestor; a4.estado = "C06"; a4.opcion = "volver"; a4.activacion = AccionCheckpoint.Activacion.Seleccionar;
            a4.etiqueta = "Volver por la mochila";
            a4.resaltado = MarcoResaltado(mochila.transform, new Vector2(0.42f, 0.5f), 0.16f, 0.02f);
        }

        /// <summary>Tutorial de orientación (círculo en el suelo y panel en la pizarra) y contornos del alto contraste.</summary>
        [MenuItem("URBIS/HUD/Tutorial y alto contraste")]
        public static void ConfigurarTutorialYContraste()
        {
            var gestor = Object.FindAnyObjectByType<GestorSesion>();
            var hud = Object.FindAnyObjectByType<HudUrbis>();
            if (gestor == null || hud == null) { Debug.LogError("[ConstructorHUD] Faltan GestorSesion o HUD_Urbis: usa primero Configurar escena."); return; }
            int capa = AsegurarCapa(CapaAcciones);
            var padre = GameObject.Find("Interactivos");
            foreach (var n in new[] { "Tutorial_Orientacion", "Resaltado_Contraste" })
            {
                var v = GameObject.Find(n);
                if (v != null) Undo.DestroyObjectImmediate(v);
            }
            const string verde = "Assets/URBIS/HUD/Arte/M_Resaltado.mat";

            var raiz = new GameObject("Tutorial_Orientacion");
            Undo.RegisterCreatedObjectUndo(raiz, "Tutorial");
            raiz.transform.SetParent(padre != null ? padre.transform : null, true);
            var tutorial = raiz.AddComponent<TutorialOrientacion>();
            tutorial.gestor = gestor; tutorial.hud = hud; tutorial.minimapa = hud.GetComponent<Minimapa>();

            // Paso 2 · círculo verde en el pasillo central del aula, 2,4 m delante del punto de partida
            var marcador = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            marcador.name = "Tutorial_Marcador";
            Object.DestroyImmediate(marcador.GetComponent<Collider>());
            marcador.transform.SetParent(raiz.transform, false);
            marcador.transform.position = new Vector3(-22.6f, 9.01f, -5.9f);
            marcador.transform.localScale = new Vector3(0.9f, 0.005f, 0.9f);
            var rm = marcador.GetComponent<MeshRenderer>();
            rm.sharedMaterial = AssetDatabase.LoadAssetAtPath<Material>(verde);
            rm.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            tutorial.marcador = marcador;

            // Paso 3 · panel verde sobre la pizarra (z = -7.84), mirando al aula
            var panel = Seleccionable("Tutorial_Panel", raiz, new Vector3(-22.6f, 10.4f, -7.80f), Quaternion.identity, new Vector3(0.6f, 0.45f, 0.1f), capa);
            Pieza(panel.transform, Vector3.zero, new Vector3(0.5f, 0.35f, 0.02f), verde);
            var accion = panel.AddComponent<AccionCheckpoint>();
            accion.gestor = gestor; accion.sinGuion = true; accion.activacion = AccionCheckpoint.Activacion.Seleccionar;
            accion.etiqueta = "Señalar el panel";
            accion.resaltado = MarcoResaltado(panel.transform, new Vector2(0.6f, 0.45f), 0.03f, 0.02f);
            tutorial.objetivo = accion;
            marcador.SetActive(false); panel.SetActive(false);
            gestor.tutorial = tutorial;
            EditorUtility.SetDirty(gestor);

            // Alto contraste: salidas en verde, extintores en rojo, alarmas en ámbar
            var mat = AssetDatabase.LoadAssetAtPath<Material>(RutaArte + "M_Contraste.mat");
            if (mat == null)
            {
                mat = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
                mat.SetColor("_BaseColor", Color.white);
                AssetDatabase.CreateAsset(mat, RutaArte + "M_Contraste.mat");
            }
            var rc = new GameObject("Resaltado_Contraste").AddComponent<ResaltadoContraste>();
            Undo.RegisterCreatedObjectUndo(rc.gameObject, "Contraste");
            rc.gestor = gestor; rc.material = mat;
            var salida = new Color(0.2f, 1f, 0.45f); var extintor = new Color(1f, 0.15f, 0.15f); var alarma = new Color(1f, 0.75f, 0.1f);
            void Agregar(string ruta, Color c)
            {
                var go = GameObject.Find(ruta);
                if (go == null) { Debug.LogWarning("[ConstructorHUD] Contraste: no se encontró " + ruta); return; }
                rc.objetivos.Add(new ResaltadoContraste.Objetivo { objeto = go.transform, color = c });
            }
            Agregar("LAB_Piso_Edificio/Puerta_G402", salida);
            Agregar("Salida_Hoja_Der_Abierta", salida);
            Agregar("Salida_Hoja_Izq_Cerrada", salida);
            Agregar("Extintor_G402", extintor);
            Agregar("INT_Extintor_PQS", extintor);
            Agregar("Accion_C01_PulsadorAlarma", alarma);
            foreach (var e in new[] { "Estrobo_G402", "Estrobo_Pasillo", "Estrobo_Galeria_Sur", "Estrobo_Gradas_SE" })
                Agregar(e, alarma);
            EditorSceneManager.MarkSceneDirty(gestor.gameObject.scene);
        }

        static GameObject Seleccionable(string nombre, GameObject padre, Vector3 pos, Quaternion rot, Vector3 tam, int capa)
        {
            var go = new GameObject(nombre);
            Undo.RegisterCreatedObjectUndo(go, "Accion");
            go.transform.SetParent(padre != null ? padre.transform : null, true);
            go.transform.SetPositionAndRotation(pos, rot);
            go.layer = capa;
            go.AddComponent<BoxCollider>().size = tam;
            go.AddComponent<XRSimpleInteractable>();
            return go;
        }

        /// <summary>Cubo visual sin collider (el collider del padre recibe el rayo).</summary>
        static void Pieza(Transform padre, Vector3 pos, Vector3 esc, string rutaMat)
        {
            var c = GameObject.CreatePrimitive(PrimitiveType.Cube);
            Object.DestroyImmediate(c.GetComponent<Collider>());
            c.transform.SetParent(padre, false);
            c.transform.localPosition = pos; c.transform.localScale = esc;
            var r = c.GetComponent<MeshRenderer>();
            r.sharedMaterial = AssetDatabase.LoadAssetAtPath<Material>(rutaMat);
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }

        static GameObject Volumen(string nombre, GameObject padre, Vector3 centro, Vector3 tam, int capa)
        {
            var go = new GameObject(nombre);
            Undo.RegisterCreatedObjectUndo(go, "Volumen");
            go.transform.SetParent(padre != null ? padre.transform : null, true);
            go.transform.position = centro;
            go.layer = capa;
            var b = go.AddComponent<BoxCollider>(); b.isTrigger = true; b.size = tam;
            return go;
        }

        /// <summary>Marco verde alrededor de la puerta (sin colliders) para el resaltado en Aprendizaje.</summary>
        static GameObject MarcoResaltado(Transform padre, Vector2 tam, float z = 0.16f, float g = 0.05f)
        {
            var raiz = new GameObject("Resaltado");
            raiz.transform.SetParent(padre, false);
            var mat = AssetDatabase.LoadAssetAtPath<Material>("Assets/URBIS/HUD/Arte/M_Resaltado.mat");
            if (mat == null)
            {
                var shader = Shader.Find("Universal Render Pipeline/Unlit") ?? Shader.Find("Unlit/Color");
                mat = new Material(shader);
                mat.SetColor("_BaseColor", EstiloUrbis.Resalte);
                mat.color = EstiloUrbis.Resalte;
                AssetDatabase.CreateAsset(mat, "Assets/URBIS/HUD/Arte/M_Resaltado.mat");
            }
            void Barra(string n, Vector3 pos, Vector3 esc)
            {
                var b = GameObject.CreatePrimitive(PrimitiveType.Cube);
                b.name = n;
                Object.DestroyImmediate(b.GetComponent<Collider>());
                b.transform.SetParent(raiz.transform, false);
                b.transform.localPosition = pos; b.transform.localScale = esc;
                b.GetComponent<MeshRenderer>().sharedMaterial = mat;
                b.GetComponent<MeshRenderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }
            Barra("Arriba", new Vector3(0, tam.y / 2, z), new Vector3(tam.x + g, g, g));
            Barra("Abajo", new Vector3(0, -tam.y / 2 + 0.02f, z), new Vector3(tam.x + g, g * 0.6f, g));
            Barra("Izquierda", new Vector3(-tam.x / 2, 0, z), new Vector3(g, tam.y, g));
            Barra("Derecha", new Vector3(tam.x / 2, 0, z), new Vector3(g, tam.y, g));
            raiz.SetActive(false);
            return raiz;
        }

        static int AsegurarCapa(string nombre)
        {
            int capa = LayerMask.NameToLayer(nombre);
            if (capa >= 0) return capa;
            var tm = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset")[0]);
            var capas = tm.FindProperty("layers");
            for (int i = 8; i < capas.arraySize; i++)
            {
                var p = capas.GetArrayElementAtIndex(i);
                if (string.IsNullOrEmpty(p.stringValue)) { p.stringValue = nombre; tm.ApplyModifiedProperties(); return i; }
            }
            Debug.LogWarning("[ConstructorHUD] No hay capas libres; se usa Default.");
            return 0;
        }

        // ================================================================== utilidades de UI

        static Canvas Lienzo(string nombre, Transform padre, int orden, LienzoAdaptable.ModoVR modo, Vector2 tamVR, float escala, float distancia)
        {
            var go = new GameObject(nombre, typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster), typeof(TrackedDeviceGraphicRaycaster));
            if (padre != null) go.transform.SetParent(padre, false);
            var c = go.GetComponent<Canvas>(); c.renderMode = RenderMode.ScreenSpaceOverlay; c.sortingOrder = orden;
            var s = go.GetComponent<CanvasScaler>(); s.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize; s.referenceResolution = new Vector2(1280, 720); s.matchWidthOrHeight = 0.5f;
            go.GetComponent<TrackedDeviceGraphicRaycaster>().enabled = false;
            var la = go.AddComponent<LienzoAdaptable>();
            la.ordenPC = orden; la.modoVR = modo; la.tamanoVR = tamVR; la.escalaVR = escala; la.distancia = distancia;
            return c;
        }

        static RectTransform Nodo(string nombre, Transform padre)
        {
            var go = new GameObject(nombre, typeof(RectTransform));
            go.transform.SetParent(padre, false);
            return (RectTransform)go.transform;
        }

        static RectTransform Estirar(RectTransform rt)
        {
            rt.anchorMin = Vector2.zero; rt.anchorMax = Vector2.one; rt.offsetMin = rt.offsetMax = Vector2.zero;
            return rt;
        }

        static void Anclar(RectTransform rt, Vector2 min, Vector2 max, Vector2 pos)
        {
            rt.anchorMin = min; rt.anchorMax = max; rt.pivot = new Vector2(min.x, min.y == max.y ? min.y : 0.5f); rt.anchoredPosition = pos;
        }

        static void Centro(RectTransform rt, float w, float h)
        {
            rt.anchorMin = rt.anchorMax = rt.pivot = new Vector2(0.5f, 0.5f); rt.anchoredPosition = Vector2.zero; rt.sizeDelta = new Vector2(w, h);
        }

        static void Fijo(RectTransform rt, float w, float h)
        {
            rt.sizeDelta = new Vector2(w, h);
            var le = rt.gameObject.AddComponent<LayoutElement>();
            le.minWidth = le.preferredWidth = w; le.minHeight = le.preferredHeight = h;
        }

        /// <summary>Fondo redondeado (FormaRedonda en 9 cortes). El radio se ajusta con pixelsPerUnitMultiplier.</summary>
        static Image Fondo(RectTransform rt, Color color, float radio)
        {
            var img = rt.gameObject.AddComponent<Image>();
            img.sprite = _redondo; img.type = Image.Type.Sliced; img.color = color; img.raycastTarget = false;
            img.pixelsPerUnitMultiplier = Mathf.Max(0.1f, 33f / Mathf.Max(1f, radio));
            return img;
        }

        static Image Icono(RectTransform rt, Sprite sprite, Color color)
        {
            var img = rt.gameObject.AddComponent<Image>();
            img.sprite = sprite; img.color = color; img.preserveAspect = true; img.raycastTarget = false;
            return img;
        }

        static Text Texto(RectTransform padre, string nombre, string contenido, int tam, Color color, FontStyle estilo = FontStyle.Normal, TextAnchor alin = TextAnchor.MiddleLeft)
        {
            var rt = Nodo(nombre, padre);
            var t = rt.gameObject.AddComponent<Text>();
            t.font = Fuente; t.text = contenido; t.fontSize = tam; t.color = color; t.fontStyle = estilo; t.alignment = alin;
            t.supportRichText = true; t.raycastTarget = false; t.lineSpacing = 1.05f;
            t.horizontalOverflow = HorizontalWrapMode.Wrap; t.verticalOverflow = VerticalWrapMode.Overflow;
            rt.gameObject.AddComponent<LayoutElement>();
            return t;
        }

        static void Flexible(Text t)
        {
            var le = t.GetComponent<LayoutElement>() ?? t.gameObject.AddComponent<LayoutElement>();
            le.flexibleWidth = 1;
        }

        static void Vertical(RectTransform rt, float esp, TextAnchor alin, RectOffset pad = null)
        {
            var l = rt.gameObject.AddComponent<VerticalLayoutGroup>();
            l.spacing = esp; l.childAlignment = alin; l.padding = pad ?? new RectOffset();
            l.childControlWidth = true; l.childControlHeight = true; l.childForceExpandWidth = false; l.childForceExpandHeight = false;
            if (alin == TextAnchor.UpperLeft || alin == TextAnchor.MiddleCenter) l.childForceExpandWidth = rt.name == "Panel" || rt.name == "Opciones" || rt.name == "Subtitulos" || rt.name == "Leyenda";
        }

        static void Horizontal(RectTransform rt, RectOffset pad, float esp, TextAnchor alin = TextAnchor.MiddleLeft)
        {
            var l = rt.gameObject.AddComponent<HorizontalLayoutGroup>();
            l.padding = pad; l.spacing = esp; l.childAlignment = alin;
            l.childControlWidth = true; l.childControlHeight = true; l.childForceExpandWidth = false; l.childForceExpandHeight = false;
        }

        static void Ajustar(RectTransform rt)
        {
            var f = rt.gameObject.AddComponent<ContentSizeFitter>();
            f.horizontalFit = ContentSizeFitter.FitMode.PreferredSize; f.verticalFit = ContentSizeFitter.FitMode.PreferredSize;
        }

        static T Cargar<T>(string ruta) where T : Object
        {
            var a = AssetDatabase.LoadAssetAtPath<T>(ruta);
            if (a == null) Debug.LogWarning("[ConstructorHUD] No se encontró " + ruta);
            return a;
        }

        static void PrepararSprites()
        {
            foreach (var n in new[] { "IconoAlarma", "IconoCheck", "IconoPista", "IconoJugador", "IconoObjetivo" })
            {
                var ruta = RutaArte + n + ".png";
                var imp = AssetImporter.GetAtPath(ruta) as TextureImporter;
                if (imp == null || imp.textureType == TextureImporterType.Sprite) continue;
                imp.textureType = TextureImporterType.Sprite;
                imp.spriteImportMode = SpriteImportMode.Single;
                imp.alphaIsTransparency = true;
                imp.mipmapEnabled = false;
                imp.SaveAndReimport();
            }
            var mapa = AssetImporter.GetAtPath(RutaMapa) as TextureImporter;
            if (mapa != null && (mapa.mipmapEnabled || mapa.maxTextureSize < 1024))
            {
                mapa.mipmapEnabled = false; mapa.maxTextureSize = 1024; mapa.wrapMode = TextureWrapMode.Clamp;
                mapa.SaveAndReimport();
            }
        }
    }
}
