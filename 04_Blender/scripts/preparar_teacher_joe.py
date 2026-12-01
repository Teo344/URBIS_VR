"""
URBIS VR – NPC-4 Docente a partir de "Teacher_Joe".

Crédito (CC BY 4.0, obligatorio en créditos/manual del proyecto):
  This work is based on "Teacher_Joe"
  (https://sketchfab.com/3d-models/teacher-joe-c0ec31df2e004e73a3851f060b782a40)
  by Joe chakrapong (https://sketchfab.com/chakrapong) licensed under CC-BY-4.0
  (http://creativecommons.org/licenses/by/4.0/)

El modelo original no trae esqueleto y el auto-rigger de Mixamo lo rechaza, así que se
riggea aquí mismo con el esqueleto mixamo_unity de MPFB (mismos huesos que los demás NPC):

  1) preparar()  → importa el glTF, limpia la jerarquía, une piezas, escala a 1.70 m.
  2) riggear()   → copia el esqueleto de un NPC de MPFB (NPC_03) y mueve sus articulaciones
                   a la anatomía de Joe (calculada desde sus piezas: camisa, manos, pantalón,
                   zapatos, cabeza); calcula pesos en una copia remallada por vóxeles
                   (el modelo son piezas sueltas y el "bone heat" falla sobre él) y los
                   transfiere; ojos, boca, pelo y lentes van rígidos a la cabeza.
  3) exportar    → export/NPC/NPC_04_Docente.fbx (misma configuración que los otros NPC).

Requiere que NPC_03_Companero_Movilidad exista en la escena (generar_npcs.py).
Uso: Blender → Scripting → abrir este archivo → Run Script.
"""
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
GLTF = os.path.join(RAIZ, "referencias", "teacher_joe", "scene.gltf")
CARPETA_EXPORT = os.path.join(RAIZ, "export", "NPC")
RIG_BASE = "NPC_03_Companero_Movilidad"
NOMBRE = "NPC_04_Docente"
ALTURA = 1.70
POS_X = 3 * 1.2

# Índices de material tras unir las piezas del glTF (orden del archivo original)
MAT_OJOS, MAT_OJOS2, MAT_CABEZA, MAT_BOCA, MAT_MANOS = 0, 1, 2, 3, 4
MAT_PANTALON, MAT_ZAPATOS, MAT_CAMISA, MAT_PELO, MAT_LENTES = 5, 6, 7, 8, 9
RIGIDOS_CABEZA = (MAT_OJOS, MAT_OJOS2, MAT_BOCA, MAT_PELO, MAT_LENTES)


def _borrar(nombre):
    for o in [o for o in bpy.data.objects if o.name == nombre or o.name.startswith(nombre + ".")]:
        bpy.data.objects.remove(o, do_unlink=True)


def preparar():
    _borrar(NOMBRE)
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLTF)
    nuevos = [o for o in bpy.data.objects if o not in antes]
    nombres = [o.name for o in nuevos]            # join() elimina objetos: usar nombres
    mallas = [o for o in nuevos if o.type == 'MESH' and len(o.data.polygons) > 2]  # descarta plano suelto
    for o in mallas:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    bpy.ops.object.select_all(action='DESELECT')
    for o in mallas:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mallas[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    joe = bpy.context.view_layer.objects.active
    joe.name = joe.data.name = NOMBRE + ".Joe"
    for n in nombres:
        o = bpy.data.objects.get(n)
        if o is not None and o is not joe:
            bpy.data.objects.remove(o, do_unlink=True)
    vs = [v.co for v in joe.data.vertices]
    zmin, zmax = min(v.z for v in vs), max(v.z for v in vs)
    cx = (min(v.x for v in vs) + max(v.x for v in vs)) / 2
    cy = (min(v.y for v in vs) + max(v.y for v in vs)) / 2
    joe.data.transform(Matrix.Translation((-cx, -cy, -zmin)))
    joe.data.transform(Matrix.Scale(ALTURA / (zmax - zmin), 4))
    joe.location = (0, 0, 0)
    return joe


def _articulaciones(joe):
    me = joe.data

    def por_material(mi):
        s = set()
        for p in me.polygons:
            if p.material_index == mi:
                s.update(p.vertices)
        return [me.vertices[i].co.copy() for i in s]

    def centro(pts):
        return sum(pts, Vector()) / len(pts)

    def y_medio(pts):
        return (min(v.y for v in pts) + max(v.y for v in pts)) / 2

    camisa, manos, zapatos = por_material(MAT_CAMISA), por_material(MAT_MANOS), por_material(MAT_ZAPATOS)
    ty = y_medio([v for v in camisa if abs(v.z - 1.15) < 0.02 and abs(v.x) < 0.08])
    J = {'Hips': Vector((0, ty, 0.86)), 'Neck': Vector((0, 0.03, 1.405)),
         'Head': Vector((0, 0.005, 1.475)), 'HeadTop': Vector((0, -0.005, 1.65))}
    for k, t in {'Spine': 0.159, 'Spine1': 0.284, 'Spine2': 0.39}.items():
        J[k] = J['Hips'].lerp(J['Neck'], t)
        J[k].y = ty + 0.01
    for lado, s in (('Left', 1), ('Right', -1)):
        M = [v for v in manos if v.x * s > 0]
        muneca = centro([v for v in M if v.z > max(w.z for w in M) - 0.03])
        punta = centro([v for v in M if v.z < min(w.z for w in M) + 0.03])
        hombro = Vector((s * 0.165, ty, 1.355))
        codo = hombro.lerp(muneca, 0.52)
        codo.y += 0.015
        Z = [v for v in zapatos if v.x * s > 0]
        zx = (min(v.x for v in Z) + max(v.x for v in Z)) / 2
        y0, y1 = min(v.y for v in Z), max(v.y for v in Z)
        J.update({lado + 'Shoulder': Vector((s * 0.02, ty - 0.01, 1.33)), lado + 'Arm': hombro,
                  lado + 'ForeArm': codo, lado + 'Hand': muneca, lado + 'HandTip': punta,
                  lado + 'UpLeg': Vector((s * 0.09, ty, 0.86)), lado + 'Leg': Vector((s * 0.105, 0.0, 0.465)),
                  lado + 'Foot': Vector((zx, y1 - 0.30 * (y1 - y0), 0.09)),
                  lado + 'ToeBase': Vector((zx, y0 + 0.30 * (y1 - y0), 0.02)),
                  lado + 'ToeEnd': Vector((zx, y0 + 0.02, 0.02))})
    return J


def _crear_esqueleto(J):
    base = bpy.data.objects[RIG_BASE]
    rig = base.copy()
    rig.data = base.data.copy()
    rig.name = rig.data.name = NOMBRE
    rig.animation_data_clear()
    rig.location = (0, 0, 0)
    bpy.context.scene.collection.objects.link(rig)
    SB = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in rig.data.bones}
    P = lambda n: "mixamorig:" + n

    def semejanza(a, b, a2, b2):
        s = (b2 - a2).length / (b - a).length
        R = (b - a).rotation_difference(b2 - a2).to_matrix()
        return lambda p: a2 + R @ ((p - a) * s)

    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    eb = rig.data.edit_bones

    def poner(n, h, t):
        e = eb[P(n)]
        e.use_connect = False
        e.head, e.tail = h, t

    for a, b in [('Hips', 'Spine'), ('Spine', 'Spine1'), ('Spine1', 'Spine2'), ('Spine2', 'Neck'),
                 ('Neck', 'Head'), ('Head', 'HeadTop')]:
        poner(a, J[a], J[b])
    for s in ('Left', 'Right'):
        poner(s + 'Shoulder', J[s + 'Shoulder'], J[s + 'Arm'])
        poner(s + 'Arm', J[s + 'Arm'], J[s + 'ForeArm'])
        poner(s + 'ForeArm', J[s + 'ForeArm'], J[s + 'Hand'])
        poner(s + 'UpLeg', J[s + 'UpLeg'], J[s + 'Leg'])
        poner(s + 'Leg', J[s + 'Leg'], J[s + 'Foot'])
        poner(s + 'Foot', J[s + 'Foot'], J[s + 'ToeBase'])
        poner(s + 'ToeBase', J[s + 'ToeBase'], J[s + 'ToeEnd'])
        T = semejanza(SB[P(s + 'Hand')][0], SB[P(s + 'HandMiddle3')][1], J[s + 'Hand'], J[s + 'HandTip'])
        for n, (h, t) in SB.items():
            if n.startswith(P(s + 'Hand')):
                eb[n].use_connect = False
                eb[n].head, eb[n].tail = T(h), T(t)
    T = semejanza(SB[P('Head')][0], SB[P('Head')][1], J['Head'], J['HeadTop'])
    for n in ['Jaw', 'LeftEye', 'RightEye', 'LeftOrbicularisTop', 'RightOrbicularisTop',
              'LeftOrbicularisBottom', 'RightOrbicularisBottom']:
        eb[P(n)].use_connect = False
        eb[P(n)].head, eb[P(n)].tail = T(SB[P(n)][0]), T(SB[P(n)][1])
    T = semejanza(SB[P('Hips')][0], SB[P('Neck')][0], J['Hips'], J['Neck'])
    for n in ['LeftBreast', 'RightBreast', 'LeftButtock', 'RightButtock']:
        eb[P(n)].head, eb[P(n)].tail = T(SB[P(n)][0]), T(SB[P(n)][1])
    for n in ['Spine', 'Spine1', 'Spine2', 'Neck', 'Head']:
        eb[P(n)].use_connect = True
    for s in ('Left', 'Right'):
        for n in ['ForeArm', 'Hand', 'Leg', 'Foot', 'ToeBase']:
            eb[P(s + n)].use_connect = True
    bpy.ops.object.mode_set(mode='OBJECT')
    return rig


def _pesos(joe, rig):
    """Pesos automáticos sobre una copia remallada (cerrada) y transferencia al modelo."""
    tmp = bpy.data.objects.new("TMP_JoeVoxel", joe.data.copy())
    bpy.context.scene.collection.objects.link(tmp)
    tmp.matrix_world = joe.matrix_world
    bpy.ops.object.select_all(action='DESELECT')
    tmp.select_set(True)
    bpy.context.view_layer.objects.active = tmp
    rm = tmp.modifiers.new("Remesh", 'REMESH')
    rm.mode, rm.voxel_size = 'VOXEL', 0.008
    bpy.ops.object.modifier_apply(modifier="Remesh")
    tmp.modifiers.new("Dec", 'DECIMATE').ratio = 0.35
    bpy.ops.object.modifier_apply(modifier="Dec")
    tmp.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')

    for g in tmp.vertex_groups:
        joe.vertex_groups.new(name=g.name)
    dt = joe.modifiers.new("DT", 'DATA_TRANSFER')
    dt.object, dt.use_vert_data = tmp, True
    dt.data_types_verts = {'VGROUP_WEIGHTS'}
    dt.vert_mapping = 'POLYINTERP_NEAREST'
    dt.layers_vgroup_select_src, dt.layers_vgroup_select_dst = 'ALL', 'NAME'
    bpy.ops.object.select_all(action='DESELECT')
    joe.select_set(True)
    bpy.context.view_layer.objects.active = joe
    bpy.ops.object.modifier_apply(modifier="DT")
    bpy.data.objects.remove(tmp, do_unlink=True)

    me, VG = joe.data, joe.vertex_groups
    G = lambda n: VG.get("mixamorig:" + n)
    rigidos = set()
    for p in me.polygons:
        if p.material_index in RIGIDOS_CABEZA:
            rigidos.update(p.vertices)
    for g in VG:
        g.remove(list(rigidos))
    G('Head').add(list(rigidos), 1.0, 'REPLACE')

    def fusionar(src, dst):
        gs, gd = G(src), G(dst)
        for v in me.vertices:
            w = next((e.weight for e in v.groups if e.group == gs.index), 0.0)
            if w > 0:
                cur = next((e.weight for e in v.groups if e.group == gd.index), 0.0)
                gd.add([v.index], min(1.0, cur + w), 'REPLACE')
        gs.remove([v.index for v in me.vertices])

    for n in ['Jaw', 'LeftEye', 'RightEye', 'LeftOrbicularisTop', 'RightOrbicularisTop',
              'LeftOrbicularisBottom', 'RightOrbicularisBottom']:
        fusionar(n, 'Head')
    for n in ['LeftBreast', 'RightBreast']:
        fusionar(n, 'Spine2')
    for n in ['LeftButtock', 'RightButtock']:
        fusionar(n, 'Hips')
    bpy.ops.object.vertex_group_normalize_all(lock_active=False)
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
    bpy.ops.object.vertex_group_clean(group_select_mode='ALL', limit=0.01)
    joe.parent = rig
    joe.matrix_parent_inverse = rig.matrix_world.inverted()
    joe.modifiers.new("Armature", 'ARMATURE').object = rig


def riggear(joe):
    rig = _crear_esqueleto(_articulaciones(joe))
    _pesos(joe, rig)
    return rig


def exportar(rig):
    g = {"__name__": "lib"}
    ruta_gen = os.path.join(RAIZ, "scripts", "generar_npcs.py")
    exec(compile(open(ruta_gen, encoding="utf-8").read(), ruta_gen, "exec"), g)
    return g["exportar_fbx"](rig, CARPETA_EXPORT)


if __name__ == "__main__":
    joe = preparar()
    rig = riggear(joe)
    print("FBX:", exportar(rig))
    rig.location.x = POS_X
