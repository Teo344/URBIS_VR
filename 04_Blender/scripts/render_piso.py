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
        if o.name == "Reservado_Oficinas_Bano":
            o.hide_render = False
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
else:
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.render.filepath = os.path.join(OUT, f"preview_piso_{mode}.png")
bpy.ops.render.render(write_still=True)
print("saved", sc.render.filepath)
