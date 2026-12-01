"""
URBIS VR – Generador de NPC con MPFB (MakeHuman Plugin For Blender).

Requisitos (Blender 5.2):
  - Extensión MPFB 2.0.18+ instalada.
  - Paquete "makehuman_system_assets_cc0.zip" cargado en MPFB (Apply Assets → Load pack).

Uso: en Blender, pestaña Scripting → abrir este archivo → Run Script.
     (o vía Blender MCP: exec(open(ruta).read()))

Cada NPC corresponde a la tabla "3. Personajes (NPC)" de 01_Guion/Guion_URBIS_VR_v0.1.md.
Edad en MakeHuman: 0.1875 ≈ 11 años, 0.47 ≈ 23 años, 0.5 = 25 años, 1.0 = 90 años.
Ojo: por debajo de ~0.45 el cuerpo toma proporciones adolescentes.
Fenotipo: MakeHuman solo ofrece mezcla asian/caucasian/african; es una aproximación
gruesa de la población ecuatoriana (mestiza, indígena, afroecuatoriana, montubia).
Validar la apariencia con estudiantes de perfiles diversos (ver guion, sección de pendientes).
"""
import math
import os
import bpy


def _raiz_04_blender():
    """Carpeta 04_Blender, calculada desde este script o desde el .blend abierto
    (blend/NPC_URBIS.blend). Así el proyecto funciona en cualquier ubicación."""
    f = globals().get("__file__")
    if f and os.path.isfile(f):
        return os.path.dirname(os.path.dirname(os.path.abspath(f)))
    if bpy.data.filepath:
        return os.path.dirname(os.path.dirname(bpy.data.filepath))
    raise RuntimeError("Ejecuta el script desde su archivo o guarda el .blend en 04_Blender/blend/")


RAIZ = _raiz_04_blender()
from bl_ext.user_default.mpfb.services.humanservice import HumanService as H

RIG = "mixamo_unity"  # esqueleto compatible con Unity Humanoid y animaciones de Mixamo
SEPARACION_X = 1.2    # metros entre NPC en la escena de trabajo

NPCS = [
    {   # NPC-1 · Compañera junto a la regleta, se sorprende con el humo
        "name": "NPC_01_Companera",
        "phenotype": {"gender": 0.0, "age": 0.47, "muscle": 0.5, "weight": 0.5, "height": 0.50,
                      "race": {"asian": 0.45, "caucasian": 0.40, "african": 0.15}},
        "proxy": "female_generic/female_generic.proxy",
        "skin": "young_asian_female/young_asian_female.mhmat",
        "eyebrows": "eyebrow010/eyebrow010.mhclo",
        "eyelashes": "eyelashes01/eyelashes01.mhclo",
        "hair": "ponytail01/ponytail01.mhclo",
        "clothes": ["female_casualsuit01/female_casualsuit01.mhclo", "shoes02/shoes02.mhclo"],
    },
    {   # NPC-2 · Compañero que quiere volver por su mochila (D6). No ridiculizar.
        "name": "NPC_02_Companero_Mochila",
        "phenotype": {"gender": 1.0, "age": 0.47, "muscle": 0.55, "weight": 0.5, "height": 0.55,
                      "race": {"asian": 0.10, "caucasian": 0.20, "african": 0.70}},
        "proxy": "male_generic/male_generic.proxy",
        "skin": "young_african_male/young_african_male.mhmat",
        "eyebrows": "eyebrow001/eyebrow001.mhclo",
        "eyelashes": "eyelashes02/eyelashes02.mhclo",
        "hair": "short02/short02.mhclo",
        "clothes": ["male_casualsuit02/male_casualsuit02.mhclo", "shoes01/shoes01.mhclo"],
    },
    {   # NPC-3 · Compañero con movilidad reducida (silla de ruedas/muletas = objeto aparte MOB_)
        "name": "NPC_03_Companero_Movilidad",
        "phenotype": {"gender": 1.0, "age": 0.47, "muscle": 0.5, "weight": 0.5, "height": 0.45,
                      "race": {"asian": 0.60, "caucasian": 0.30, "african": 0.10}},
        "proxy": "male_generic/male_generic.proxy",
        "skin": "young_asian_male/young_asian_male.mhmat",
        "eyebrows": "eyebrow003/eyebrow003.mhclo",
        "eyelashes": "eyelashes02/eyelashes02.mhclo",
        "hair": "short01/short01.mhclo",
        "clothes": ["male_casualsuit03/male_casualsuit03.mhclo", "shoes03/shoes03.mhclo"],
    },
    {   # NPC-4 · Docente / técnica de laboratorio (opcional). No es quien "salva" a todos.
        # INACTIVA: reemplazada por Teacher_Joe (Sketchfab, CC BY 4.0) → ver scripts/preparar_teacher_joe.py
        "activo": False,
        "name": "NPC_04_Docente",
        "phenotype": {"gender": 0.0, "age": 0.63, "muscle": 0.5, "weight": 0.55, "height": 0.48,
                      "race": {"asian": 0.40, "caucasian": 0.50, "african": 0.10}},
        "proxy": "female_generic/female_generic.proxy",
        "skin": "middleage_caucasian_female/middleage_caucasian_female.mhmat",
        "eyebrows": "eyebrow011/eyebrow011.mhclo",
        "eyelashes": "eyelashes03/eyelashes03.mhclo",
        "hair": "bob01/bob01.mhclo",
        "clothes": ["female_elegantsuit01/female_elegantsuit01.mhclo", "shoes04/shoes04.mhclo"],
    },
    {   # NPC-5 · Brigadista en el punto de encuentro (recibe el reporte de D8).
        # Mujer, ~32 años: equilibra el género del elenco (NPC-4 docente es masculino, Teacher_Joe).
        # Chaleco reflectivo y casco se agregan con agregar_equipo_brigada().
        "name": "NPC_05_Brigadista",
        "phenotype": {"gender": 0.0, "age": 0.55, "muscle": 0.6, "weight": 0.5, "height": 0.55,
                      "race": {"asian": 0.45, "caucasian": 0.45, "african": 0.10}},
        "proxy": "female_generic/female_generic.proxy",
        "skin": "young_caucasian_female2/young_caucasian_female2.mhmat",
        "eyebrows": "eyebrow009/eyebrow009.mhclo",
        "eyelashes": "eyelashes01/eyelashes01.mhclo",
        "hair": "ponytail01/ponytail01.mhclo",   # recogido: reglamentario con casco
        "clothes": ["male_worksuit01/male_worksuit01.mhclo", "shoes05/shoes05.mhclo"],
    },
]


def borrar_npc(nombre):
    for o in [o for o in bpy.data.objects if o.name == nombre or o.name.startswith(nombre + ".")]:
        bpy.data.objects.remove(o, do_unlink=True)


def crear_npc(cfg, indice):
    borrar_npc(cfg["name"])
    info = H._create_default_human_info_dict()
    fen = {"proportions": 0.5, "cupsize": 0.5, "firmness": 0.5}
    fen.update(cfg["phenotype"])
    info.update({
        "name": cfg["name"],
        "phenotype": fen,
        "rig": RIG,
        "proxy": cfg["proxy"],
        "eyes": "low-poly/low-poly.mhclo",
        "eyebrows": cfg["eyebrows"],
        "eyelashes": cfg["eyelashes"],
        "hair": cfg["hair"],
        "clothes": cfg["clothes"],
        "skin_mhmat": cfg["skin"],
        "skin_material_type": "MAKESKIN",
        "eyes_material_type": "MAKESKIN",
    })
    ajustes = H.get_default_deserialization_settings()
    # detailed_helpers debe ser True: MPFB usa los grupos "joint-*" de los helpers para
    # ajustar el esqueleto al cuerpo. Con False el rig queda genérico y desplazado ~0.75 m.
    ajustes.update({"subdiv_levels": 0, "mask_helpers": True, "detailed_helpers": True})
    basemesh = H.deserialize_from_dict(info, ajustes)
    rig = basemesh.parent or basemesh
    for extra in cfg.get("extras", []):   # se construyen con el rig en el origen
        extra(rig)
    rig.location.x = indice * SEPARACION_X
    return rig


# ---------------------------------------------------------------- equipo de brigada
def _material(nombre, rgb, rugosidad, metalico=0.0, emision=0.0):
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rugosidad
    bsdf.inputs["Metallic"].default_value = metalico
    if emision:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
        bsdf.inputs["Emission Strength"].default_value = emision
    return m


def _proxy_cuerpo(rig):
    return next(c for c in rig.children if c.type == 'MESH' and c.name.endswith("_generic"))


def _agregar_armature(ob, rig):
    ob.parent = rig
    ob.matrix_parent_inverse = rig.matrix_world.inverted()
    mod = ob.modifiers.new("Armature", 'ARMATURE')
    mod.object = rig


def _drapear_frente(bm, mw, alto_corte=0.02, ancho_columna=0.02):
    """Hace que la parte delantera (-Y) caiga como tela: 1) en cada corte horizontal la
    tela se tiende sobre la envolvente convexa (no entra entre los pechos); 2) cuelga
    recta hacia abajo desde el punto más saliente (no se pega bajo el busto)."""
    from collections import defaultdict
    inv = mw.inverted()
    pts = {v: mw @ v.co for v in bm.verts}
    ys = [p.y for p in pts.values()]
    y_medio = (min(ys) + max(ys)) / 2
    frente = [v for v, p in pts.items() if p.y < y_medio]
    # 1) envolvente convexa delantera por corte horizontal
    cortes = defaultdict(list)
    for v in frente:
        cortes[round(pts[v].z / alto_corte)].append(v)
    for vs in cortes.values():
        xy = sorted((pts[v].x, pts[v].y) for v in vs)
        for v in vs:
            x, y = pts[v].x, pts[v].y
            for (xa, ya) in xy:
                if xa > x:
                    break
                for (xb, yb) in xy:
                    if xb < x or xb - xa < 1e-4:
                        continue
                    y = min(y, ya + (yb - ya) * (x - xa) / (xb - xa))
            pts[v].y = y
    # 2) caída vertical: de arriba hacia abajo, la tela no retrocede hacia el cuerpo
    columnas = defaultdict(list)
    for v in frente:
        columnas[round(pts[v].x / ancho_columna)].append(v)
    for vs in columnas.values():
        y_min = None
        for v in sorted(vs, key=lambda v: -pts[v].z):
            y_min = pts[v].y if y_min is None else min(y_min, pts[v].y)
            pts[v].y = y_min
    for v in frente:
        v.co = inv @ pts[v]


def agregar_chaleco(rig, holgura=0.04):
    """Chaleco reflectivo naranja: copia del torso del cuerpo, drapeado por delante (cae
    recto, sin marcar el busto) y desplazado hacia afuera. Hereda los pesos del esqueleto."""
    import bmesh
    prox = _proxy_cuerpo(rig)
    torso = {'mixamorig:Spine', 'mixamorig:Spine1', 'mixamorig:Spine2', 'mixamorig:LeftBreast',
             'mixamorig:RightBreast', 'mixamorig:LeftShoulder', 'mixamorig:RightShoulder', 'mixamorig:Hips'}
    nombres = {g.index: g.name for g in prox.vertex_groups}
    B = rig.data.bones
    z_cadera = (rig.matrix_world @ B['mixamorig:Hips'].head_local).z + 0.06
    z_cuello = (rig.matrix_world @ B['mixamorig:Neck'].head_local).z - 0.03

    ob = bpy.data.objects.new(rig.name + ".chaleco", prox.data.copy())
    bpy.context.collection.objects.link(ob)
    ob.matrix_world = prox.matrix_world
    for g in prox.vertex_groups:
        ob.vertex_groups.new(name=g.name)
    if ob.data.shape_keys:
        ob.shape_key_clear()
    mw = ob.matrix_world

    conservar = set()
    for v in ob.data.vertices:
        pesos = [(g.weight, nombres.get(g.group, '')) for g in v.groups]
        pesos = [p for p in pesos if p[1].startswith('mixamorig:')]
        if pesos and max(pesos)[1] in torso and z_cadera < (mw @ v.co).z < z_cuello:
            conservar.add(v.index)

    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(v.index in conservar for v in f.verts)], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    # quitar "islas" pequeñas y suavizar el borde dentado
    borde = [v for v in bm.verts if v.is_boundary]
    for _ in range(6):
        bmesh.ops.smooth_vert(bm, verts=borde, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    _drapear_frente(bm, mw)
    interior = [v for v in bm.verts if not v.is_boundary]
    for _ in range(10):
        bmesh.ops.smooth_vert(bm, verts=interior, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * holgura
    bm.to_mesh(ob.data)
    bm.free()

    me = ob.data
    me.materials.clear()
    me.materials.append(_material("MAT_Chaleco_Naranja", (1.0, 0.22, 0.0), 0.7, emision=0.15))
    me.materials.append(_material("MAT_Chaleco_Reflectivo", (0.8, 0.8, 0.8), 0.25, metalico=0.6))
    zs = [(mw @ v.co).z for v in me.vertices]
    z0, alto = min(zs), max(zs) - min(zs)
    franjas = [(z0 + 0.10 * alto, z0 + 0.10 * alto + 0.045),   # dos franjas bajo el pecho
               (z0 + 0.34 * alto, z0 + 0.34 * alto + 0.045)]
    for p in me.polygons:
        z = (mw @ p.center).z
        p.material_index = 1 if any(a <= z <= b for a, b in franjas) else 0
        p.use_smooth = True
    sol = ob.modifiers.new("Grosor", 'SOLIDIFY')
    sol.thickness = 0.006
    sol.offset = 1
    _agregar_armature(ob, rig)
    return ob


def _comprimir_pelo(rig, centro, sx, sy, sz, limite=0.88, transicion=0.035):
    """Simula el pelo aplastado por el casco: todo vértice del pelo que quede fuera del
    interior del casco (elipsoide centro/sx/sy/sz) se lleva hacia dentro. Bajo el borde
    del casco la compresión se atenúa en 'transicion' metros para no dejar un escalón."""
    import math
    cfg = next(c for c in NPCS if c["name"] == rig.name)
    nombre_pelo = os.path.splitext(os.path.basename(cfg["hair"]))[0]
    pelo = next((c for c in rig.children if c.type == 'MESH' and c.name.endswith("." + nombre_pelo)), None)
    if pelo is None:
        return
    mw, inv = pelo.matrix_world, pelo.matrix_world.inverted()
    for v in pelo.data.vertices:
        d = mw @ v.co - centro
        w = max(0.0, min(1.0, (d.z + transicion) / transicion))   # 0 bajo la transición, 1 desde el borde
        if w == 0.0:
            continue
        r = math.sqrt((d.x / sx) ** 2 + (d.y / sy) ** 2 + (max(d.z, 0.0) / sz) ** 2)
        if r <= limite:
            continue
        k = 1.0 - w * (1.0 - limite / r)
        d.x *= k
        d.y *= k
        if d.z > 0:
            d.z *= k
        v.co = inv @ (centro + d)


def agregar_casco(rig):
    """Casco blanco con visera, ajustado a la cabeza y pesado al hueso mixamorig:Head."""
    import bmesh
    from mathutils import Vector
    prox = _proxy_cuerpo(rig)
    gi = prox.vertex_groups['mixamorig:Head'].index
    pts = [prox.matrix_world @ v.co for v in prox.data.vertices
           if any(g.group == gi and g.weight > 0.6 for g in v.groups)]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    tam = mx - mn
    centro = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2 - 0.005, mx.z - tam.z * 0.42 + 0.015))

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1.0)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.001], context='VERTS')
    aristas = [e for e in bm.edges if all(abs(v.co.z) < 0.01 for v in e.verts)]
    nuevos = [g for g in bmesh.ops.extrude_edge_only(bm, edges=aristas)['geom'] if isinstance(g, bmesh.types.BMVert)]
    for v in nuevos:   # ala: visera más larga al frente (-Y)
        d = Vector((v.co.x, v.co.y, 0)).normalized()
        v.co += d * (0.28 if v.co.y < -0.3 else 0.08)
        v.co.z -= 0.02
    sx, sy, sz = tam.x / 2 * 1.24, tam.y / 2 * 1.20, tam.z * 0.66
    for v in bm.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz)) + centro
    _comprimir_pelo(rig, centro, sx, sy, sz)
    me = bpy.data.meshes.new(rig.name + ".casco")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(_material("MAT_Casco_Blanco", (0.92, 0.92, 0.9), 0.35))
    ob = bpy.data.objects.new(rig.name + ".casco", me)
    bpy.context.collection.objects.link(ob)
    vg = ob.vertex_groups.new(name="mixamorig:Head")
    vg.add(list(range(len(me.vertices))), 1.0, 'REPLACE')
    ob.modifiers.new("Grosor", 'SOLIDIFY').thickness = 0.008
    _agregar_armature(ob, rig)
    return ob


CARPETA_TEXTURAS = os.path.join(RAIZ, "texturas")


def oscurecer_pelo(rig, factor=0.30, saturacion=0.75):
    """Crea una copia oscura de la textura del pelo (castaño oscuro) en 04_Blender/texturas
    y la asigna. Se modifica la imagen y no el material, porque el FBX solo lleva la textura."""
    import numpy as np
    cfg = next(c for c in NPCS if c["name"] == rig.name)
    nombre_pelo = os.path.splitext(os.path.basename(cfg["hair"]))[0]
    pelo = next(c for c in rig.children if c.type == 'MESH' and c.name.endswith("." + nombre_pelo))
    for slot in pelo.material_slots:
        for n in slot.material.node_tree.nodes:
            if n.type != 'TEX_IMAGE' or n.image is None:
                continue
            src = n.image
            nombre = os.path.splitext(os.path.basename(src.filepath))[0] + "_oscuro.png"
            ruta = os.path.join(CARPETA_TEXTURAS, nombre)
            if not os.path.exists(ruta):
                w, h = src.size
                px = np.empty(w * h * 4, dtype=np.float32)
                src.pixels.foreach_get(px)
                px = px.reshape(-1, 4)
                gris = px[:, :3].mean(axis=1, keepdims=True)
                px[:, :3] = (gris + (px[:, :3] - gris) * saturacion) * factor
                os.makedirs(CARPETA_TEXTURAS, exist_ok=True)
                img = bpy.data.images.new(nombre, w, h, alpha=True)
                img.pixels.foreach_set(px.ravel())
                img.filepath_raw = ruta
                img.file_format = 'PNG'
                img.save()
                bpy.data.images.remove(img)
            n.image = bpy.data.images.load(ruta, check_existing=True)


NPCS[4]["extras"] = [agregar_chaleco, agregar_casco, oscurecer_pelo]


def exportar_fbx(rig, carpeta):
    """Un FBX por NPC para Unity: armature + mallas visibles (sin la malla base '.body')."""
    import os
    os.makedirs(carpeta, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    loc = rig.location.copy()
    rot_z = rig.rotation_euler.z
    rig.location = (0, 0, 0)
    # MakeHuman mira hacia -Y en Blender, lo que en Unity queda mirando a -Z (de espaldas).
    # Se gira 180° solo durante la exportación para que en Unity mire a +Z (su "adelante").
    # Ojo: cambiar axis_forward NO sirve; Unity (Bake Axis Conversion) deshace ese cambio.
    rig.rotation_euler.z = rot_z + math.pi
    bpy.context.view_layer.update()
    rig.select_set(True)
    for c in rig.children:
        if c.type == 'MESH' and not c.name.endswith('.body'):
            c.select_set(True)
    bpy.context.view_layer.objects.active = rig
    ruta = os.path.join(carpeta, rig.name + ".fbx")
    bpy.ops.export_scene.fbx(
        filepath=ruta, use_selection=True, object_types={'ARMATURE', 'MESH'},
        apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y',
        use_mesh_modifiers=True, mesh_smooth_type='FACE', use_armature_deform_only=True,
        add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X', bake_anim=False,
        path_mode='COPY', embed_textures=True)
    rig.location = loc
    rig.rotation_euler.z = rot_z
    return ruta


# SOLO = None genera todos; SOLO = "NPC_05_Brigadista" regenera solo ese NPC.
# EXPORTAR = True exporta además cada NPC a 04_Blender/export/NPC/.
SOLO = globals().get("SOLO", None)
EXPORTAR = globals().get("EXPORTAR", False)
CARPETA_EXPORT = os.path.join(RAIZ, "export", "NPC")

if __name__ == "__main__":
    for i, cfg in enumerate(NPCS):
        if SOLO and cfg["name"] != SOLO:
            continue
        if not cfg.get("activo", True):
            continue
        r = crear_npc(cfg, i)
        print("Creado:", r.name)
        if EXPORTAR:
            print("  FBX:", exportar_fbx(r, CARPETA_EXPORT))
