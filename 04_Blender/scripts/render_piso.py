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
def planta(cx, cy, escala, rx, ry):
    ocultar_techos()
    cam = sc.camera; cam.data.type = 'ORTHO'; cam.data.ortho_scale = escala
    cam.location = (cx, cy, 4.5); cam.rotation_euler = (0, 0, 0)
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
VISTAS_M = {  # en metros directos (para Planta 4 y 4 pisos)
    "hall_sur":        ((16.15, 23.2, 1.65), (16.15, 17.8, 1.25), 16, (1280, 720)),
    "hall_norte":      ((22.5, 36.4, 1.65), (18.0, 41.8, 1.25), 16, (1280, 720)),
    "gradas_se":       ((25.2, 21.4, 1.60), (33.5, 20.6, 1.35), 16, (1280, 720)),
    "pozo_4pisos":     ((13.4, 24.4, 10.65), (24.5, 35.5, 5.20), 16, (1280, 720)),
    "exterior_4pisos": ((48.0, -8.0, 24.0), (16.5, 21.0, 5.5), 26, (1400, 950)),
}
if mode == "top":
    planta(16.0, 21.0, 47.0, 1200, 1560)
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
