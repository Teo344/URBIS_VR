"""
URBIS VR – Silla de ruedas (MOB_) + pose sentada de NPC-3.

Crédito (CC BY 4.0, obligatorio en créditos/manual del proyecto):
  This work is based on "Silla_de_ruedas_modelo"
  (https://sketchfab.com/3d-models/silla-de-ruedas-modelo-18bf39cdcab54b139e51d8bdfb00ca3f)
  by MrMike23 (https://sketchfab.com/MrMike23) licensed under CC-BY-4.0
  (http://creativecommons.org/licenses/by/4.0/)

Qué hace:
  1) preparar_silla(): importa el glTF, une las piezas en MOB_SillaRuedas (marco) y dos ruedas
     traseras separadas (MOB_SillaRuedas_RuedaIzq/Der, pivote en el eje → se pueden girar en
     Unity). Corrige el modelo: ruedas grandes al nivel del piso, ruedas simétricas, mirando a
     −Y, 1.0 m de alto (asiento ≈ 0.38 m, ruedas 24").
  2) pose_sentado(): sienta a NPC_03 en la silla (manos sobre los muslos) y guarda la pose
     como acción "NPC03_Sentado_SillaRuedas".
  3) exportar(): export/MOB_SillaRuedas.fbx y export/NPC/Anim_Sentado_SillaRuedas.fbx
     (clip para Unity: Rig → Humanoid, Avatar "Copy From Other" = el de NPC_03).

Requiere NPC_03_Companero_Movilidad en la escena (generar_npcs.py).
"""
import math
import os
import bpy
from mathutils import Matrix, Vector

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
GLTF = os.path.join(RAIZ, "referencias", "silla_de_ruedas_modelo", "scene.gltf")
NPC = "NPC_03_Companero_Movilidad"
SILLA = "MOB_SillaRuedas"
ACCION = "NPC03_Sentado_SillaRuedas"
ALTO_SILLA = 1.0
CADERA_EN_ASIENTO = Vector((0, 0.05, 0.47))   # articulación de cadera relativa a la silla


def _bbox(o):
    pts = [v.co for v in o.data.vertices]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return (mn + mx) / 2, mx - mn


def _unir(objs, nombre):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = nombre
    return ob


def preparar_silla():
    for n in (SILLA + "_RuedaIzq", SILLA + "_RuedaDer", SILLA):
        if n in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLTF)
    nuevos = [o for o in bpy.data.objects if o not in antes]
    mallas = [o for o in nuevos if o.type == 'MESH']
    for o in mallas:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    bpy.ops.object.select_all(action='DESELECT')
    for o in mallas:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mallas[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in nuevos:
        if o.type != 'MESH':
            bpy.data.objects.remove(o, do_unlink=True)

    # Ruedas traseras: piezas centradas en el buje (x≈-0.95, z≈1.15 en unidades del modelo)
    izq, der, marco = [], [], []
    for o in mallas:
        c, d = _bbox(o)
        es_rueda = abs(c.z - 1.15) < 0.05 and c.x < -0.8 and (d.x > 1.0 or (d.y > 0.25 and d.x < 0.2))
        (izq if c.y > 0 else der).append(o) if es_rueda else marco.append(o)
    rI, rD = _unir(izq, SILLA + "_RuedaIzq"), _unir(der, SILLA + "_RuedaDer")
    fr = _unir(marco, SILLA)

    piso = min(v.co.z for v in fr.data.vertices)
    for r in (rI, rD):                       # que las ruedas grandes toquen el piso
        c, d = _bbox(r)
        k = (c.z - piso) / (d.z / 2)
        r.data.transform(Matrix.Translation(c) @ Matrix.Scale(k, 4, Vector((1, 0, 1))) @ Matrix.Translation(-c))
    top = max(v.co.z for o in (fr, rI, rD) for v in o.data.vertices)
    G = (Matrix.Rotation(math.radians(-90), 4, 'Z') @ Matrix.Scale(ALTO_SILLA / (top - piso), 4)
         @ Matrix.Translation((0, 0, -piso)))
    for o in (fr, rI, rD):
        o.data.transform(G)
    c, _ = _bbox(fr)
    for o in (fr, rI, rD):
        o.data.transform(Matrix.Translation((-c.x, -c.y, 0)))
    centros = [_bbox(r)[0] for r in (rI, rD)]
    x = (abs(centros[0].x) + abs(centros[1].x)) / 2
    y = (centros[0].y + centros[1].y) / 2
    for r, c, sx in ((rI, centros[0], 1), (rD, centros[1], -1)):   # pivote en el eje, simétricas
        r.data.transform(Matrix.Translation(-c))
        r.location = (sx * x, y, c.z)
        r.parent = fr
    for o in (fr, rI, rD):
        for p in o.data.polygons:
            p.use_smooth = True
    return fr


def _apuntar(rig, n, d):
    bpy.context.view_layer.update()
    pb = rig.pose.bones["mixamorig:" + n]
    cur = pb.matrix.copy()
    h = cur.translation.copy()
    R = cur.col[1].xyz.normalized().rotation_difference(Vector(d).normalized()).to_matrix().to_4x4()
    pb.matrix = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ cur


def pose_sentado():
    rig = bpy.data.objects[NPC]
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    bpy.context.view_layer.update()
    pb = rig.pose.bones["mixamorig:Hips"]
    m = pb.matrix.copy()
    m.translation = CADERA_EN_ASIENTO
    pb.matrix = m
    for n, d in (("Spine", (0, 0.06, 1)), ("Spine1", (0, 0.04, 1)), ("Spine2", (0, 0.02, 1))):
        _apuntar(rig, n, d)
    for s, sx in (("Left", 1), ("Right", -1)):
        _apuntar(rig, s + "UpLeg", (sx * 0.10, -1, 0.12))     # muslos hacia adelante
        _apuntar(rig, s + "Leg", (sx * 0.02, -0.12, -1))      # piernas hacia abajo
        _apuntar(rig, s + "Foot", (sx * 0.05, -1, -0.35))
        _apuntar(rig, s + "Arm", (sx * 0.06, -0.12, -1))      # codos dentro de la silla
        _apuntar(rig, s + "ForeArm", (sx * -0.08, -1, -0.35))  # manos sobre los muslos
    bpy.context.view_layer.update()
    accion = bpy.data.actions.get(ACCION) or bpy.data.actions.new(ACCION)
    accion.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = accion
    for f in (1, 2):
        for pb in rig.pose.bones:
            pb.keyframe_insert("rotation_quaternion", frame=f)
            pb.keyframe_insert("location", frame=f)
    return rig


def _limpiar_pose(rig):
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)


def exportar(fr, rig):
    # Giro de 180° solo al exportar: en Unity la silla y el NPC miran a +Z (ver exportar_fbx en generar_npcs.py)
    silla_loc, silla_rot = fr.location.copy(), fr.rotation_euler.z
    fr.location = (0, 0, 0)
    fr.rotation_euler.z = silla_rot + math.pi
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in [fr] + list(fr.children):
        o.select_set(True)
    bpy.context.view_layer.objects.active = fr
    ruta_silla = os.path.join(RAIZ, "export", SILLA + ".fbx")
    bpy.ops.export_scene.fbx(filepath=ruta_silla, use_selection=True, object_types={'MESH'},
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS',
                             axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', bake_anim=False)
    fr.location = silla_loc
    fr.rotation_euler.z = silla_rot

    rig_loc, rig_rot = rig.location.copy(), rig.rotation_euler.z
    rig.location = (0, 0, 0)
    rig.rotation_euler.z = rig_rot + math.pi
    accion_previa = rig.animation_data.action if rig.animation_data else None
    if accion_previa is None:                      # permite reexportar sin volver a posar
        rig.animation_data_create()
        rig.animation_data.action = bpy.data.actions[ACCION]
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    ruta_anim = os.path.join(RAIZ, "export", "NPC", "Anim_Sentado_SillaRuedas.fbx")
    escena = bpy.context.scene
    rango = (escena.frame_start, escena.frame_end)
    escena.frame_start, escena.frame_end = 1, 2   # el clip es una pose: 2 cuadros
    bpy.ops.export_scene.fbx(filepath=ruta_anim, use_selection=True, object_types={'ARMATURE'},
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS',
                             axis_forward='-Z', axis_up='Y', use_armature_deform_only=True,
                             add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X',
                             bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
                             bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0)
    escena.frame_start, escena.frame_end = rango
    rig.location = rig_loc
    rig.rotation_euler.z = rig_rot
    if accion_previa is None:
        _limpiar_pose(rig)
    return ruta_silla, ruta_anim


if __name__ == "__main__":
    silla = preparar_silla()
    npc = pose_sentado()
    print("FBX:", exportar(silla, npc))
    _limpiar_pose(npc)                       # el NPC queda en T-pose; la pose vive en la acción
    silla.location = npc.location.copy()
