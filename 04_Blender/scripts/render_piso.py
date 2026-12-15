import bpy, os, math
from mathutils import Vector
BLEND = os.environ.get("LAB_BLEND", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blend", "Piso_Edificio.blend"))
OUT = os.environ.get("LAB_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "previews", "piso"))
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=BLEND)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SAMPLES", 16)); sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = 0.3
mode = os.environ.get("MODE", "top")
S, PX0, PY0 = 0.026, 65.5, 816.5
def P(px, py, z): return ((px - PX0) * S, (PY0 - py) * S, z)
def ocultar_techos():
    for o in bpy.data.objects:
        n = o.name
        if any(k in n for k in ("Techo", "CieloRaso", "Luminaria", "Proyector")) or n.startswith("Luz_"):
            o.hide_render = True
def planta(cx, cy, escala, rx, ry, z_cam=14.0, clip_start=3.95):
    ocultar_techos()
    for o in bpy.data.objects:
        if o.name.startswith("SM_") and o.parent is None and o.location.x < 0.0:
            o.hide_render = True
        if o.type == 'MESH' and any(o.name.startswith(p) for p in ("Bloque_H_", "Bloque_D_", "Bloque_C_", "Gradas_")):
            # Quitar temporalmente caras de cielo raso (M_CieloRasoFibra) en memoria para que entre luz cenital en la planta
            me = o.data
            cielo_idxs = {i for i, m in enumerate(me.materials) if m and "CieloRaso" in m.name}
            if cielo_idxs:
                import bmesh
                bm = bmesh.new(); bm.from_mesh(me)
                del_f = [f for f in bm.faces if f.material_index in cielo_idxs and f.calc_center_median().z > 2.2]
                if del_f:
                    bmesh.ops.delete(bm, geom=del_f, context='FACES')
                    bm.to_mesh(me)
                bm.free()
    cam = sc.camera; cam.data.type = 'ORTHO'; cam.data.ortho_scale = escala
    cam.data.clip_start = clip_start; cam.data.clip_end = 40.0
    cam.location = (cx, cy, z_cam); cam.rotation_euler = (0, 0, 0)
    sc.render.resolution_x, sc.render.resolution_y = rx, ry
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.6
VISTAS = {   # (ubicación px, z), (objetivo px, z), lente, resolución
    "isla":        ((505, 372, 1.6), (660, 475, 1.05), 14, (1280, 960)),
    "salida":      ((686.5, 345, 1.6), (686.5, 131.5, 1.3), 18, (960, 1280)),
    "pasillo":     ((245, 470, 1.65), (900, 430, 1.1), 16, (1280, 720)),
    "pasillo_este": ((925, 392, 1.65), (560, 420, 1.1), 16, (1280, 720)),
    "aula":        ((560, 790, 1.7), (450, 540, 1.0), 16, (1280, 720)),
    "aula_sup":    ((620, 150, 1.7), (400, 330, 1.0), 16, (1280, 720)),
}
VISTAS_M = {  # en metros directos (Planta 4 en z=9 m; Planta 3 en z=6 m)
    "hall_sur":        ((16.15, 23.2, 10.65), (16.15, 17.8, 10.25), 16, (1280, 720)),
    "hall_norte":      ((22.5, 36.4, 10.65), (18.0, 41.8, 10.25), 16, (1280, 720)),
    "gradas_frente":          ((26.0, 20.8, 7.60), (35.5, 20.8, 7.30), 16, (1280, 720)),
    "ascensor":               ((29.25, 17.55, 7.55), (32.25, 16.65, 7.20), 16, (1280, 720)),
    "gradas_bajando":         ((31.7, 22.8, 10.55), (37.2, 22.6, 8.20), 16, (1280, 720)),
    "gradas_galeria":         ((23.0, 20.8, 7.65), (33.5, 20.8, 7.25), 16, (1280, 720)),
    "pozo_4pisos":            ((13.4, 24.4, 10.65), (24.5, 35.5, 5.20), 16, (1280, 720)),
    "claraboya":              ((13.4, 24.4, 10.65), (20.5, 31.5, 13.80), 14, (1280, 720)),
    "exterior_4pisos":        ((48.0, -8.0, 24.0), (16.5, 21.0, 5.5), 26, (1400, 950)),
    "campus_aerea":           ((78.0, -34.0, 52.0), (19.0, 30.0, 5.5), 26, (1440, 960)),
    "bloque_d_conexion":      ((37.4, 20.8, 9.15), (52.5, 20.8, 8.95), 16, (1280, 720)),
    "bloque_d_pasillo":       ((44.6, 1.0, 9.15), (44.6, 24.0, 8.95), 16, (1280, 720)),
    "bloque_c_pasillo":       ((-6.8, 56.0, 9.15), (-6.8, 35.0, 8.95), 16, (1280, 720)),
    "gradas_banos_vestibulo": ((35.4, 19.6, 9.15), (36.8, 24.2, 8.85), 16, (1280, 720)),
    "gradas_banos_exterior":  ((44.5, 39.5, 16.5), (34.0, 24.5, 5.5), 26, (1280, 720)),
    "fachada_ne":             ((51.5, 45.0, 12.0), (30.89, 36.5, 5.5), 28, (1280, 720)),
    "fachada_so":             ((-13.5, 14.5, 12.0), (6.89, 23.0, 5.5), 28, (1280, 720)),
    "bloque_d_acceso":        ((68.0, 20.8, 5.5), (52.79, 20.8, 4.5), 28, (1280, 720)),
    "bloque_d_pasillo_n1":    ((37.1, 20.8, 3.05), (53.5, 20.8, 2.75), 16, (1280, 720)),
    "bloque_d_salida_int":    ((47.5, 20.8, 3.05), (56.5, 20.8, 2.65), 16, (1280, 720)),
    "bloque_d_rampa_ext":     ((67.0, 21.8, 2.25), (52.5, 20.8, 2.60), 22, (1280, 720)),
    "bloque_d_fachada_ext":   ((82.0, 17.5, 4.50), (52.8, 17.5, 5.20), 24, (1280, 720)),
    "punto_encuentro_foto":   ((77.5, 6.2, 2.10), (61.5, 17.5, 3.00), 26, (1280, 720)),
    "punto_encuentro_salida": ((55.5, 20.2, 3.10), (70.0, 14.8, 1.80), 22, (1280, 720)),
    "patio_ne_puerta":        ((76.0, 48.0, 14.0), (42.0, 32.0, 4.0), 26, (1280, 720)),
    "puerta_ne_abierta":      ((38.5, 39.5, 2.20), (30.5, 39.5, 1.60), 24, (1280, 720)),
}
if mode == "top":
    planta(19.0, 30.0, 79.0, 1440, 1560, z_cam=14.0, clip_start=3.95)
elif mode == "planta_g400":
    planta(12.8, 9.2, 28.0, 1400, 1000)
elif mode == "planta_oeste":
    planta(P(300, 440, 0)[0], P(300, 440, 0)[1], 11.0, 1400, 1000)
elif mode == "planta_este":
    planta(P(840, 440, 0)[0], P(840, 440, 0)[1], 11.0, 1400, 1000)
elif mode in VISTAS_M:
    loc, tgt, lens, (rx, ry) = VISTAS_M[mode]
    cam = sc.camera; cam.data.type = 'PERSP'; cam.data.lens = lens
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = rx, ry
else:
    (lx, ly, lz), (tx, ty, tz), lens, (rx, ry) = VISTAS[mode]
    cam = sc.camera; cam.data.type = 'PERSP'; cam.data.lens = lens
    cam.location = P(lx, ly, lz)
    cam.rotation_euler = (Vector(P(tx, ty, tz)) - Vector(P(lx, ly, lz))).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = rx, ry
sc.render.filepath = os.path.join(OUT, f"preview_piso_{mode}.png")
bpy.ops.render.render(write_still=True)
print("saved", sc.render.filepath)
