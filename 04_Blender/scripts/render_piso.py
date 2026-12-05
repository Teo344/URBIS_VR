import bpy, os, math
OUT = os.environ.get("LAB_OUT", "/home/claude/piso_export")
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "Piso_Edificio.blend"))
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get("SAMPLES", 24)); sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = 0.3
mode = os.environ.get("MODE", "top")
if mode == "top":
    techo = [c for c in bpy.data.collections if c.name.endswith("_Techo")]
    for o in bpy.data.objects:
        if any(c in o.users_collection for c in techo) or o.name in ("Pasillo_Techo", "Bano_Techo") or o.name.startswith("Pasillo_Luminaria"):
            o.hide_render = True
        if o.name in ("Oficina_Techo", "Oficina_Luminaria"):
            o.hide_render = True
    # techo de zonas reservadas: dejarlo (se ven grises cerradas)
    cam = sc.camera
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 25.0
    cam.location = (11.25, 8.6, 3.5); cam.rotation_euler = (0, 0, 0)
    sc.render.resolution_x, sc.render.resolution_y = 1500, 1150
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.5
elif mode == "bano_planta":
    for o in bpy.data.objects:
        if o.name in ("Bano_Techo", "Pasillo_Techo") or o.name.startswith(("Bano_Luminaria", "Pasillo_Luminaria")):
            o.hide_render = True
    cam = sc.camera
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 5.6
    cam.location = (19.9, 8.6, 3.5); cam.rotation_euler = (0, 0, 0)
    sc.render.resolution_x, sc.render.resolution_y = 1200, 900
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.5
elif mode == "bano_pasillo":
    from mathutils import Vector
    cam = sc.camera; cam.data.lens = 18
    cam.location = (15.9, 9.9, 1.65)
    d = Vector((18.65, 8.0, 1.1)) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
elif mode == "bano_interior":
    from mathutils import Vector
    cam = sc.camera; cam.data.lens = 14
    cam.location = (19.05, 7.0, 1.75)
    d = Vector((20.4, 10.5, 0.6)) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
elif mode in ("oficina", "oficina_puerta", "salida", "oficina_planta"):
    from mathutils import Vector
    cams = {   # (ubicación, punto al que mira, lente)
        "oficina":        ((11.10, 10.05, 1.60), (14.20, 7.60, 1.15), 16),   # como la foto del mostrador
        "oficina_puerta": ((10.20, 7.30, 1.55), (13.40, 7.30, 1.25), 18),    # de frente a la puerta
        "salida":         ((14.56, 12.20, 1.60), (14.56, 17.21, 1.30), 18),  # pasillo hacia la puerta de salida
    }
    if mode == "oficina_planta":
        for o in bpy.data.objects:
            if o.name in ("Oficina_Techo", "Oficina_Luminaria", "Pasillo_Techo") or o.name.startswith("Pasillo_Luminaria"):
                o.hide_render = True
        cam = sc.camera
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = 6.0
        cam.location = (14.5, 8.0, 3.5); cam.rotation_euler = (0, 0, 0)
        sc.render.resolution_x, sc.render.resolution_y = 1200, 900
        sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.5
    else:
        loc, tgt, lens = cams[mode]
        cam = sc.camera; cam.data.lens = lens
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.resolution_x, sc.render.resolution_y = (960, 1280) if mode != "oficina" else (1280, 960)
else:
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.render.filepath = os.path.join(OUT, f"preview_piso_{mode}.png")
bpy.ops.render.render(write_still=True)
print("saved", sc.render.filepath)
