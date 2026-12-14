"""
URBIS VR – Generador de NPC_06_Estudiante a partir del pipeline MakeHuman/MPFB existente.

Crea NPC_06_Estudiante clonando la malla/esqueleto mixamo_unity de NPC_02_Companero_Mochila
en 04_Blender/blend/NPC_URBIS.blend, aplica sus texturas propias (camiseta blanca manga larga
texturizada, pantalón cargo gris-azulado, tenis blancos, pelo negro y piel mestiza cálida) y
modela/pesa los accesorios 3D al esqueleto:
  - Mascarilla negra anatómica (KN95/quirúrgica) con elásticos detrás de las orejas -> mixamorig:Head
  - Mochila negra escolar + tirantes acolchados pegados al torso -> mixamorig:Spine2 / Spine1 / Shoulders
  - Bolsillos cargo laterales en los muslos -> mixamorig:LeftUpLeg / RightUpLeg

Uso:
  blender --background 04_Blender/blend/NPC_URBIS.blend --python 04_Blender/scripts/crear_npc_06.py
Variables opcionales de entorno:
  NPC06_BLEND_OUT : ruta donde guardar el .blend actualizado (por defecto sobrescribe el abierto)
  NPC06_FBX_DIR   : carpeta donde exportar NPC_06_Estudiante.fbx (por defecto 04_Blender/export/NPC)
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

NOMBRE_BASE = "NPC_02_Companero_Mochila"
NOMBRE_NUEVO = "NPC_06_Estudiante"
POS_X = 6.0  # índice 5 * 1.2 m (a la derecha de NPC_05_Brigadista en x=4.8 m)

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR_TEX = os.path.join(RAIZ, "texturas", NOMBRE_NUEVO)
BLEND_OUT = os.environ.get("NPC06_BLEND_OUT", bpy.data.filepath)
FBX_DIR = os.environ.get("NPC06_FBX_DIR", os.path.join(RAIZ, "export", "NPC"))


def _borrar_existente(nombre):
    objs = [o for o in bpy.data.objects if o.name == nombre or o.name.startswith(nombre + ".")]
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    for m in [m for m in bpy.data.materials if m.name.startswith(nombre + ".") or m.name.startswith("MAT_NPC06_")]:
        bpy.data.materials.remove(m, do_unlink=True)


def _mat_tex(nombre, ruta_img, roughness=0.75, metallic=0.0, use_alpha=False, alpha_clip=False):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25 if roughness > 0.6 else 0.45

    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(ruta_img, check_existing=True)
    try:
        img.pack()
    except Exception:
        pass
    tex.image = img

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if use_alpha:
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        if hasattr(m, "blend_method"):
            m.blend_method = 'CLIP' if alpha_clip else 'BLEND'
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def _mat_solid(nombre, rgb, roughness=0.82, metallic=0.0):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
    m.diffuse_color = (*rgb, 1.0)
    return m


def _vincular_armature(ob, rig):
    ob.parent = rig
    ob.matrix_parent_inverse = rig.matrix_world.inverted()
    mod = ob.modifiers.new("Armature", 'ARMATURE')
    mod.object = rig


def _clonar_base():
    base_rig = bpy.data.objects[NOMBRE_BASE]
    coll = bpy.context.scene.collection

    # Clonar armature en el origen (0,0,0) para construir accesorios limpios en coords locales
    rig = base_rig.copy()
    rig.data = base_rig.data.copy()
    rig.name = NOMBRE_NUEVO
    rig.data.name = NOMBRE_NUEVO
    rig.location = Vector((0.0, 0.0, 0.0))
    rig.rotation_euler = (0.0, 0.0, 0.0)
    coll.objects.link(rig)

    mapa_hijos = {}
    for ch in base_rig.children:
        if ch.type != 'MESH' or ch.name.endswith('.body'):
            continue
        sufijo = ch.name[len(NOMBRE_BASE) + 1:]
        if sufijo.startswith(NOMBRE_BASE + "."):
            sufijo = sufijo[len(NOMBRE_BASE) + 1:]
        nuevo = ch.copy()
        nuevo.data = ch.data.copy()
        nuevo.name = f"{NOMBRE_NUEVO}.{sufijo}"
        nuevo.data.name = f"{NOMBRE_NUEVO}.{sufijo}"
        coll.objects.link(nuevo)
        nuevo.parent = rig
        # Conservar la transformación relativa exacta respecto al rig base
        rel = base_rig.matrix_world.inverted() @ ch.matrix_world
        nuevo.matrix_parent_inverse = Matrix.Identity(4)
        nuevo.matrix_basis = rel
        for mod in nuevo.modifiers:
            if mod.type == 'ARMATURE':
                mod.object = rig
        mapa_hijos[sufijo] = nuevo

    bpy.context.view_layer.update()
    return rig, mapa_hijos


def _asignar_materiales_base(hijos):
    m_piel = _mat_tex(f"{NOMBRE_NUEVO}.piel", os.path.join(DIR_TEX, "npc06_piel_diffuse.png"), roughness=0.62)
    m_ropa = _mat_tex(f"{NOMBRE_NUEVO}.ropa", os.path.join(DIR_TEX, "npc06_ropa_diffuse.png"), roughness=0.86)
    m_tenis = _mat_tex(f"{NOMBRE_NUEVO}.tenis", os.path.join(DIR_TEX, "npc06_tenis_diffuse.png"), roughness=0.48)
    m_pelo = _mat_tex(f"{NOMBRE_NUEVO}.pelo", os.path.join(DIR_TEX, "npc06_pelo_diffuse.png"), roughness=0.72, use_alpha=True)
    m_ojos = _mat_tex(f"{NOMBRE_NUEVO}.ojos", os.path.join(DIR_TEX, "npc06_ojos.png"), roughness=0.10)
    m_cejas = _mat_tex(f"{NOMBRE_NUEVO}.cejas", os.path.join(DIR_TEX, "npc06_cejas.png"), roughness=0.80, use_alpha=True)
    m_pest = _mat_tex(f"{NOMBRE_NUEVO}.pestanas", os.path.join(DIR_TEX, "npc06_pestanas.png"), roughness=0.80, use_alpha=True)

    asignacion = {
        "male_generic": m_piel,
        "male_casualsuit02": m_ropa,
        "shoes01": m_tenis,
        "short02": m_pelo,
        "low-poly": m_ojos,
        "eyebrow001": m_cejas,
        "eyelashes02": m_pest,
    }
    for sufijo, mat in asignacion.items():
        ob = hijos.get(sufijo)
        if not ob:
            continue
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        for p in ob.data.polygons:
            p.material_index = 0
            p.use_smooth = True


def _eval_obj(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    return ob.evaluated_get(dg)


def _proyectar_superficie(ob_eval, pt_world, fallback_pt=None):
    """Proyecta un punto en coords mundo sobre la malla evaluada y devuelve (pos_mundo, normal_mundo)."""
    mw = ob_eval.matrix_world
    inv = mw.inverted()
    hit, loc, norm, _ = ob_eval.closest_point_on_mesh(inv @ pt_world)
    if not hit:
        return (fallback_pt or pt_world), Vector((0, -1, 0))
    p_w = mw @ loc
    n_w = (mw.to_3x3() @ norm).normalized()
    return p_w, n_w


def _agregar_tubo_curva(bm, puntos, radio=0.0022, segs=8):
    """Agrega un tubo continuo siguiendo una polilínea 3D en bmesh."""
    anillos = []
    n = len(puntos)
    for i, p in enumerate(puntos):
        if i == 0:
            t = (puntos[1] - puntos[0]).normalized()
        elif i == n - 1:
            t = (puntos[-1] - puntos[-2]).normalized()
        else:
            t = (puntos[i + 1] - puntos[i - 1]).normalized()
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        u = t.cross(ref).normalized()
        v = t.cross(u).normalized()
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            co = p + (u * math.cos(ang) + v * math.sin(ang)) * radio
            ring.append(bm.verts.new(co))
        anillos.append(ring)
    for i in range(n - 1):
        r0, r1 = anillos[i], anillos[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))


def _raycast_superficie(ob_eval, origin_world, dir_world, dist=0.5):
    """Lanza un rayo en coords mundo contra la malla evaluada y devuelve (hit, pos_mundo, normal_mundo)."""
    mw = ob_eval.matrix_world
    inv = mw.inverted()
    orig_l = inv @ origin_world
    dir_l = (inv.to_3x3() @ dir_world).normalized()
    hit, loc, norm, _ = ob_eval.ray_cast(orig_l, dir_l, distance=dist)
    if not hit:
        return False, origin_world, -dir_world.normalized()
    p_w = mw @ loc
    n_w = (mw.to_3x3() @ norm).normalized()
    return True, p_w, n_w


def _suavizar_curva(pts, iteraciones=2):
    """Subdivisión de Chaikin manteniendo extremos fijos para tirantes y elásticos suaves."""
    cur = list(pts)
    for _ in range(iteraciones):
        nxt = [cur[0]]
        for i in range(len(cur) - 1):
            p0, p1 = cur[i], cur[i + 1]
            nxt.append(p0.lerp(p1, 0.25))
            nxt.append(p0.lerp(p1, 0.75))
        nxt.append(cur[-1])
        cur = nxt
    return cur


def agregar_mascarilla(rig, body_ob):
    """Mascarilla negra anatómica KN95/quirúrgica con raycast radial al rostro y elásticos curvos."""
    body_eval = _eval_obj(body_ob)
    bm = bmesh.new()

    # Raycast radial alrededor del centro de la cabeza (0, -0.068, z) para cubrir nariz, boca, mentón y ambas mejillas
    head_cy = -0.068
    nu, nv = 20, 12
    grid = []
    for iv in range(nv + 1):
        v = iv / nv  # 0 = mentón inferior .. 1 = puente nasal superior
        row = []
        for iu in range(nu + 1):
            u = -1.0 + 2.0 * iu / nu
            au = abs(u)
            # Curva superior tipo KN95: sube en el puente nasal (z=1.662) y baja a las mejillas (z=1.638) despejando ojos
            z_top = 1.662 - 0.024 * (au ** 1.35)
            # Curva inferior: envuelve bajo el mentón (z=1.546) y sube hacia la mandíbula (z=1.584)
            z_bot = 1.546 + 0.038 * (au ** 1.45)
            z = z_bot + v * (z_top - z_bot)

            # Ángulo radial horizontal (más ancho en mejillas, ligeramente más cerrado en mentón/puente)
            ang_max = math.radians(58.0 * (0.88 + 0.12 * math.sin(v * math.pi)))
            ang = u * ang_max
            out_dir = Vector((math.sin(ang), -math.cos(ang), 0.0)).normalized()
            center_z = Vector((0.0, head_cy, z))
            origin = center_z + out_dir * 0.22
            hit, p_surf, _ = _raycast_superficie(body_eval, origin, -out_dir, dist=0.26)
            if not hit:
                p_surf, _ = _proyectar_superficie(body_eval, center_z + out_dir * 0.085)

            # Forma KN95: perfil frontal elegante con arista vertical suave central y 2 pliegues sutiles
            pico_centro = max(0.0, 1.0 - au * 1.10) ** 1.35
            seno_v = math.sin(v * math.pi)
            pliegue = 0.0018 * math.sin(v * 3.0 * math.pi) * (1.0 - 0.35 * au)
            off_rad = 0.0065 + 0.0135 * pico_centro * seno_v + pliegue
            # Suavizar transición en borde del mentón para sellar limpio bajo la barbilla
            if v < 0.12:
                off_rad *= (0.55 + 0.45 * (v / 0.12))
            co = p_surf + out_dir * off_rad
            row.append(bm.verts.new(co))
        grid.append(row)

    # Suavizado ligero interior para tela tensa y natural (sin tocar borde)
    bmesh.ops.smooth_vert(bm, verts=[grid[iv][iu] for iv in range(1, nv) for iu in range(1, nu)],
                          factor=0.35, use_axis_x=True, use_axis_y=True, use_axis_z=True)

    for iv in range(nv):
        for iu in range(nu):
            bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))

    # Elásticos negros suaves ceñidos desde los costados de la mascarilla hasta detrás de las orejas
    for sx in (-1.0, 1.0):
        idx_u = 0 if sx < 0 else nu
        p_sup = grid[nv - 1][idx_u].co.copy()
        p_inf = grid[1][idx_u].co.copy()
        ctrl = [
            p_sup,
            Vector((sx * 0.072, -0.092, 1.644)),
            Vector((sx * 0.079, -0.060, 1.662)),
            Vector((sx * 0.081, -0.032, 1.666)),
            Vector((sx * 0.080, -0.022, 1.648)),
            Vector((sx * 0.077, -0.032, 1.625)),
            Vector((sx * 0.072, -0.068, 1.608)),
            p_inf,
        ]
        curva = _suavizar_curva(ctrl, iteraciones=2)
        _agregar_tubo_curva(bm, curva, radio=0.0016, segs=6)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"{NOMBRE_NUEVO}.mascarilla")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True

    mat_masc = _mat_solid("MAT_NPC06_Mascarilla", (0.014, 0.015, 0.018), roughness=0.88)
    me.materials.append(mat_masc)

    ob = bpy.data.objects.new(f"{NOMBRE_NUEVO}.mascarilla", me)
    bpy.context.scene.collection.objects.link(ob)
    vg = ob.vertex_groups.new(name="mixamorig:Head")
    vg.add(list(range(len(me.vertices))), 1.0, 'REPLACE')
    sol = ob.modifiers.new("Grosor", 'SOLIDIFY')
    sol.thickness = 0.0024
    sol.offset = 0.0
    _vincular_armature(ob, rig)
    return ob


def _superelipsoide(bm, cx, cy, cz, rx, ry, rz, e_xy=0.38, e_z=0.38, taper_top=0.84, flat_front_y=True,
                    u_segs=20, v_segs=14, mat_idx=0):
    """Crea una bolsa/mochila orgánica redondeada sin escalones ni esquinas cuadradas."""
    def spow(val, p):
        return math.copysign(abs(val) ** p, val) if abs(val) > 1e-8 else 0.0

    verts_prev = set(bm.verts)
    faces_prev = set(bm.faces)
    res = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0)
    for v in res["verts"]:
        ux, uy, uz = v.co.x, v.co.y, v.co.z
        # Mapear esfera unitaria a superelipsoide suave
        r_xy = math.hypot(ux, uy)
        if r_xy > 1e-6:
            cx_a, sy_a = ux / r_xy, uy / r_xy
            phi = math.asin(max(-1.0, min(1.0, uz)))
            cphi = math.cos(phi)
            sx = spow(cphi, e_z) * spow(cx_a, e_xy)
            sy = spow(cphi, e_z) * spow(sy_a, e_xy)
            sz = spow(math.sin(phi), e_z)
        else:
            sx, sy, sz = 0.0, 0.0, spow(uz, e_z)
        # Adelgazamiento superior típico de mochila escolar + respaldo más plano contra la espalda (-Y)
        z_norm = (sz + 1.0) * 0.5  # 0 abajo .. 1 arriba
        tf = 1.0 + (taper_top - 1.0) * (z_norm ** 1.5)
        if flat_front_y and sy < 0.0:
            sy *= 0.65
        # Ligera caída redondeada en hombros superiores de la mochila
        if z_norm > 0.72:
            top_round = 1.0 - 0.14 * ((z_norm - 0.72) / 0.28) ** 2
            tf *= top_round
        v.co = Vector((cx + sx * rx * tf, cy + sy * ry, cz + sz * rz))

    for f in set(bm.faces) - faces_prev:
        f.material_index = mat_idx
    return set(bm.verts) - verts_prev


def agregar_mochila(rig, suit_ob):
    """Mochila negra escolar orgánica y redondeada + tirantes acolchados suaves ceñidos al torso."""
    suit_eval = _eval_obj(suit_ob)
    bm = bmesh.new()

    mat_negro = _mat_solid("MAT_NPC06_Mochila_Negro", (0.015, 0.016, 0.019), roughness=0.84)
    mat_detalle = _mat_solid("MAT_NPC06_Mochila_Detalle", (0.028, 0.030, 0.035), roughness=0.76)
    mat_cierre = _mat_solid("MAT_NPC06_Mochila_Cierre", (0.11, 0.115, 0.125), roughness=0.38, metallic=0.60)

    # 1) Cuerpo principal orgánico (espalda y_back ~ +0.088 -> respaldo en +0.086, frente en +0.232)
    _superelipsoide(bm, 0.0, 0.142, 1.255, rx=0.160, ry=0.090, rz=0.215,
                    e_xy=0.36, e_z=0.38, taper_top=0.80, flat_front_y=True, u_segs=22, v_segs=14, mat_idx=0)

    # 2) Bolsillo frontal inferior redondeado (sobresale limpiamente en +Y)
    _superelipsoide(bm, 0.0, 0.212, 1.168, rx=0.132, ry=0.044, rz=0.112,
                    e_xy=0.38, e_z=0.40, taper_top=0.90, flat_front_y=True, u_segs=18, v_segs=10, mat_idx=1)

    # 3) Costuras/cierres arqueados discretos + tiradores metálicos
    caras_prev = set(bm.faces)
    cierre_sup = _suavizar_curva([
        Vector((-0.105, 0.185, 1.385)),
        Vector((-0.075, 0.215, 1.438)),
        Vector(( 0.000, 0.222, 1.452)),
        Vector(( 0.075, 0.215, 1.438)),
        Vector(( 0.105, 0.185, 1.385)),
    ], iteraciones=1)
    _agregar_tubo_curva(bm, cierre_sup, radio=0.0032, segs=6)
    cierre_bol = _suavizar_curva([
        Vector((-0.110, 0.232, 1.238)),
        Vector((-0.055, 0.250, 1.255)),
        Vector(( 0.000, 0.254, 1.258)),
        Vector(( 0.055, 0.250, 1.255)),
        Vector(( 0.110, 0.232, 1.238)),
    ], iteraciones=1)
    _agregar_tubo_curva(bm, cierre_bol, radio=0.0032, segs=6)
    # Pequeños tiradores de cierre
    for xc, yc, zc in ((0.035, 0.225, 1.438), (-0.040, 0.256, 1.242)):
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r["verts"]:
            v.co = Vector((v.co.x * 0.009 + xc, v.co.y * 0.006 + yc, v.co.z * 0.024 + zc))
    for f in set(bm.faces) - caras_prev:
        f.material_index = 2

    # 4) Asa superior arqueada suave
    caras_prev = set(bm.faces)
    asa = _suavizar_curva([
        Vector((-0.052, 0.125, 1.452)),
        Vector((-0.042, 0.130, 1.494)),
        Vector(( 0.000, 0.132, 1.505)),
        Vector(( 0.042, 0.130, 1.494)),
        Vector(( 0.052, 0.125, 1.452)),
    ], iteraciones=1)
    _agregar_tubo_curva(bm, asa, radio=0.0085, segs=8)
    for f in set(bm.faces) - caras_prev:
        f.material_index = 0

    # 5) Tirantes acolchados izquierdo y derecho suavizados y ceñidos exactamente sobre la camiseta
    for sx in (-1.0, 1.0):
        # Puntos de control alrededor del hombro -> pecho -> bajo axila -> mochila
        ctrl_pts = [
            Vector((sx * 0.088,  0.105, 1.438)),  # anclaje espalda arriba
            Vector((sx * 0.110,  0.055, 1.515)),  # sube al hombro desde atrás
            Vector((sx * 0.120, -0.005, 1.538)),  # cima del hombro (pegado sin pico)
            Vector((sx * 0.126, -0.075, 1.505)),  # bajada clavícula
            Vector((sx * 0.130, -0.145, 1.430)),  # pecho superior (bien visible de frente)
            Vector((sx * 0.135, -0.175, 1.345)),  # pecho medio
            Vector((sx * 0.142, -0.172, 1.265)),  # pecho bajo
            Vector((sx * 0.158, -0.135, 1.195)),  # curva suave hacia el costado
            Vector((sx * 0.175, -0.055, 1.148)),  # cinta bajo la axila
            Vector((sx * 0.172,  0.030, 1.122)),  # costado trasero
            Vector((sx * 0.135,  0.115, 1.105)),  # anclaje inferior mochila
        ]
        suaves = _suavizar_curva(ctrl_pts, iteraciones=2)
        n_wp = len(suaves)
        centros, normales, anchos, grosores = [], [], [], []
        for i, p_raw in enumerate(suaves):
            t_frac = i / max(1, n_wp - 1)
            # Ancho acolchado de 5.2 cm sobre hombro/pecho, reduciendo a cinta de 2.8 cm bajo el brazo
            if t_frac < 0.62:
                w_s = 0.052
                th_s = 0.011
            else:
                k_t = min(1.0, (t_frac - 0.62) / 0.20)
                w_s = 0.052 * (1.0 - k_t) + 0.028 * k_t
                th_s = 0.011 * (1.0 - k_t) + 0.0065 * k_t

            if 0.05 < t_frac < 0.94:
                # Raycast desde p_raw hacia el eje central del torso (sx*0.03, -0.02, p_raw.z - 0.02)
                eje = Vector((sx * 0.04, -0.02, min(p_raw.z, 1.44)))
                out_v = (p_raw - eje)
                if out_v.length < 1e-4:
                    out_v = Vector((sx, -1, 0))
                out_v.normalize()
                orig = eje + out_v * 0.34
                hit, ps, ns = _raycast_superficie(suit_eval, orig, -out_v, dist=0.38)
                if not hit:
                    ps, ns = _proyectar_superficie(suit_eval, p_raw)
                if ns.dot(out_v) < 0:
                    ns = -ns
                centros.append(ps + out_v * 0.004)
                normales.append((ns * 0.65 + out_v * 0.35).normalized())
            else:
                centros.append(p_raw)
                normales.append(Vector((sx * 0.35, 0.88, 0.15)).normalized())
            anchos.append(w_s)
            grosores.append(th_s)

        # Suavizado ligero de centros para evitar micro-ondulaciones de la malla de ropa
        for _ in range(2):
            for i in range(1, n_wp - 1):
                centros[i] = centros[i] * 0.5 + (centros[i - 1] + centros[i + 1]) * 0.25

        anillos = []
        for i in range(n_wp):
            if i == 0:
                tang = (centros[1] - centros[0]).normalized()
            elif i == n_wp - 1:
                tang = (centros[-1] - centros[-2]).normalized()
            else:
                tang = (centros[i + 1] - centros[i - 1]).normalized()
            nrm = normales[i]
            lat = tang.cross(nrm)
            if lat.length < 1e-4:
                lat = Vector((1, 0, 0))
            lat.normalize()
            nrm = lat.cross(tang).normalized()
            if nrm.dot(normales[i]) < 0:
                nrm = -nrm
            hw = anchos[i] / 2.0
            th = grosores[i]
            perfil = [
                (-hw, 0.0),
                (hw, 0.0),
                (hw * 0.90, th * 0.68),
                (0.0, th),
                (-hw * 0.90, th * 0.68),
            ]
            anillos.append([bm.verts.new(centros[i] + lat * dl + nrm * dn) for (dl, dn) in perfil])

        m_seg = len(anillos[0])
        for i in range(n_wp - 1):
            r0, r1 = anillos[i], anillos[i + 1]
            for k in range(m_seg):
                kn = (k + 1) % m_seg
                f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                f.material_index = 0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"{NOMBRE_NUEVO}.mochila")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat_negro)
    me.materials.append(mat_detalle)
    me.materials.append(mat_cierre)

    ob = bpy.data.objects.new(f"{NOMBRE_NUEVO}.mochila", me)
    bpy.context.scene.collection.objects.link(ob)

    vg_s2 = ob.vertex_groups.new(name="mixamorig:Spine2")
    vg_s1 = ob.vertex_groups.new(name="mixamorig:Spine1")
    vg_ls = ob.vertex_groups.new(name="mixamorig:LeftShoulder")
    vg_rs = ob.vertex_groups.new(name="mixamorig:RightShoulder")
    for v in me.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        if z > 1.42 and y < 0.08:
            w_sh = max(0.0, min(0.50, (z - 1.42) / 0.12 * 0.50))
            vg_s2.add([v.index], 1.0 - w_sh, 'REPLACE')
            if x >= 0:
                vg_ls.add([v.index], w_sh, 'REPLACE')
            else:
                vg_rs.add([v.index], w_sh, 'REPLACE')
        elif z < 1.18:
            w_s1 = max(0.0, min(0.45, (1.18 - z) / 0.16 * 0.45))
            vg_s2.add([v.index], 1.0 - w_s1, 'REPLACE')
            vg_s1.add([v.index], w_s1, 'REPLACE')
        else:
            vg_s2.add([v.index], 1.0, 'REPLACE')

    _vincular_armature(ob, rig)
    return ob


def agregar_bolsillos_cargo(rig, suit_ob):
    """Bolsillos cargo laterales con solapa en ambos muslos del pantalón gris-azulado."""
    suit_eval = _eval_obj(suit_ob)
    bm = bmesh.new()

    mat_cargo = _mat_solid("MAT_NPC06_Cargo_Gris", (0.210, 0.255, 0.325), roughness=0.88)
    mat_costura = _mat_solid("MAT_NPC06_Cargo_Solapa", (0.185, 0.228, 0.295), roughness=0.88)

    def _parche_cargo(sx, y0, y1, z0, z1, off_out, mat_idx):
        ny, nz = 4, 4
        in_grid, out_grid = [], []
        for iz in range(nz + 1):
            z = z0 + (z1 - z0) * iz / nz
            ri, ro = [], []
            for iy in range(ny + 1):
                y = y0 + (y1 - y0) * iy / ny
                origin = Vector((sx * 0.42, y, z))
                hit, ps, ns = _raycast_superficie(suit_eval, origin, Vector((-sx, 0, 0)), dist=0.40)
                if not hit:
                    ps, ns = _proyectar_superficie(suit_eval, origin)
                if ns.x * sx < 0:
                    ns = -ns
                bu = math.sin(math.pi * iy / ny) * math.sin(math.pi * iz / nz)
                ri.append(bm.verts.new(ps - ns * 0.002))
                ro.append(bm.verts.new(ps + ns * (off_out + 0.003 * bu)))
            in_grid.append(ri)
            out_grid.append(ro)

        for iz in range(nz):
            for iy in range(ny):
                f = bm.faces.new((out_grid[iz][iy], out_grid[iz][iy + 1], out_grid[iz + 1][iy + 1], out_grid[iz + 1][iy]))
                f.material_index = mat_idx
        for iy in range(ny):
            f1 = bm.faces.new((in_grid[0][iy], in_grid[0][iy + 1], out_grid[0][iy + 1], out_grid[0][iy]))
            f2 = bm.faces.new((out_grid[nz][iy], out_grid[nz][iy + 1], in_grid[nz][iy + 1], in_grid[nz][iy]))
            f1.material_index = f2.material_index = mat_idx
        for iz in range(nz):
            f1 = bm.faces.new((in_grid[iz][0], out_grid[iz][0], out_grid[iz + 1][0], in_grid[iz + 1][0]))
            f2 = bm.faces.new((out_grid[iz][ny], in_grid[iz][ny], in_grid[iz + 1][ny], out_grid[iz + 1][ny]))
            f1.material_index = f2.material_index = mat_idx

    verts_antes_der = 0
    for idx_lado, sx in enumerate((-1.0, 1.0)):
        if idx_lado == 1:
            bm.verts.ensure_lookup_table()
            verts_antes_der = len(bm.verts)
        _parche_cargo(sx, -0.104, 0.020, 0.650, 0.798, 0.0095, 0)
        _parche_cargo(sx, -0.107, 0.023, 0.764, 0.812, 0.0135, 1)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"{NOMBRE_NUEVO}.bolsillos_cargo")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat_cargo)
    me.materials.append(mat_costura)

    ob = bpy.data.objects.new(f"{NOMBRE_NUEVO}.bolsillos_cargo", me)
    bpy.context.scene.collection.objects.link(ob)

    vg_r = ob.vertex_groups.new(name="mixamorig:RightUpLeg")
    vg_l = ob.vertex_groups.new(name="mixamorig:LeftUpLeg")
    for v in me.vertices:
        if v.index < verts_antes_der:
            vg_r.add([v.index], 1.0, 'REPLACE')
        else:
            vg_l.add([v.index], 1.0, 'REPLACE')
    _vincular_armature(ob, rig)
    return ob


def exportar_fbx(rig, carpeta):
    os.makedirs(carpeta, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    loc = rig.location.copy()
    rot_z = rig.rotation_euler.z
    rig.location = (0.0, 0.0, 0.0)
    # Igual que generar_npcs.py: girar 180° solo al exportar para mirar a +Z en Unity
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
    bpy.context.view_layer.update()
    return ruta


def contar_tris(rig):
    dg = bpy.context.evaluated_depsgraph_get()
    total = 0
    for c in rig.children:
        if c.type != 'MESH' or c.name.endswith('.body'):
            continue
        me = c.evaluated_get(dg).to_mesh()
        t = sum(len(p.vertices) - 2 for p in me.polygons)
        c.evaluated_get(dg).to_mesh_clear()
        total += t
        print(f"  {c.name}: {t} tris")
    print(f"TOTAL {rig.name}: {total} tris")
    return total


def main():
    _borrar_existente(NOMBRE_NUEVO)
    rig, hijos = _clonar_base()
    _asignar_materiales_base(hijos)

    body_ob = hijos["male_generic"]
    suit_ob = hijos["male_casualsuit02"]

    agregar_mascarilla(rig, body_ob)
    agregar_mochila(rig, suit_ob)
    agregar_bolsillos_cargo(rig, suit_ob)

    # Mover a su posición en la fila de NPCs
    rig.location.x = POS_X
    bpy.context.view_layer.update()

    contar_tris(rig)
    fbx_path = exportar_fbx(rig, FBX_DIR)
    print("FBX ->", fbx_path)

    if BLEND_OUT:
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
        print("BLEND ->", BLEND_OUT)


if __name__ == "__main__":
    main()
