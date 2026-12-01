"""
URBIS VR – Optimiza los NPC para Meta Quest (menos triángulos) y los reexporta a FBX.

Agrega un modificador Decimate "LOD_VR" (no destructivo) a las mallas pesadas de cada NPC:
cuerpo base de MakeHuman (casi todo queda bajo la ropa), zapatos, overol, chaleco y el modelo
del docente. NO toca pelo, cejas, pestañas ni ojos (son tarjetas con alfa: se romperían).

Uso:
  - Con interfaz: abrir blend/NPC_URBIS.blend → Scripting → Run Script.
  - Sin interfaz: blender -b blend/NPC_URBIS.blend --python scripts/optimizar_npcs.py
Variables: GUARDAR = True guarda el .blend con los modificadores; EXPORTAR = True reexporta los FBX.
Si se regenera un NPC con generar_npcs.py, volver a correr este script.
"""
import os
import bpy

GUARDAR = globals().get("GUARDAR", os.environ.get("NPC_GUARDAR", "1") == "1")
EXPORTAR = globals().get("EXPORTAR", os.environ.get("NPC_EXPORTAR", "1") == "1")
NOMBRE_MOD = "LOD_VR"

# (texto en el nombre de la malla, proporción a conservar). Lo que no coincide queda igual.
REGLAS = [
    ("_generic", 0.55),     # cuerpo base (proxy) ~17k -> ~9k
    ("shoes", 0.50),
    ("chaleco", 0.50),
    ("worksuit", 0.70),
    (".Joe", 0.70),         # docente (Teacher_Joe, una sola malla)
]
NO_TOCAR = ("eyebrow", "eyelash", "ponytail", "short0", "hair", "low-poly", "casco")

RAIZ = os.path.dirname(os.path.dirname(bpy.data.filepath))


def proporcion(nombre):
    n = nombre.lower()
    if any(k in n for k in NO_TOCAR):
        return None
    for clave, r in REGLAS:
        if clave.lower() in n:
            return r
    return None


def tris(ob):
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    t = sum(len(p.vertices) - 2 for p in me.polygons)
    ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    return t


def optimizar(rig):
    antes = despues = 0
    for ob in rig.children:
        if ob.type != 'MESH' or ob.name.endswith('.body'):
            continue
        r = proporcion(ob.name)
        mod = ob.modifiers.get(NOMBRE_MOD)
        if mod:                      # triángulos originales = sin el modificador
            mod.show_viewport = False
        t0 = tris(ob)
        if mod:
            mod.show_viewport = True
        if r is None:
            if mod:
                ob.modifiers.remove(mod)
        else:
            if not mod:
                mod = ob.modifiers.new(NOMBRE_MOD, 'DECIMATE')
                # primero en la pila: se reduce la malla en reposo y los pesos del esqueleto se conservan
                with bpy.context.temp_override(object=ob):
                    bpy.ops.object.modifier_move_to_index(modifier=NOMBRE_MOD, index=0)
            mod.decimate_type = 'COLLAPSE'
            mod.ratio = r
            mod.use_collapse_triangulate = False
        t1 = tris(ob)
        antes += t0
        despues += t1
        print(f"   {ob.name}: {t0} -> {t1}" + (f"  (x{r})" if r else ""))
    return antes, despues


if __name__ == "__main__":
    g = {"__name__": "lib"}
    ruta_gen = os.path.join(RAIZ, "scripts", "generar_npcs.py")
    exec(compile(open(ruta_gen, encoding="utf-8").read(), ruta_gen, "exec"), g)
    carpeta = os.path.join(RAIZ, "export", "NPC")
    total0 = total1 = 0
    rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE' and o.name.startswith("NPC_")]
    for rig in sorted(rigs, key=lambda o: o.name):
        print("==", rig.name)
        a, d = optimizar(rig)
        total0 += a
        total1 += d
        print(f"   TOTAL {a} -> {d}")
        if EXPORTAR:
            print("   FBX:", g["exportar_fbx"](rig, carpeta))
    print(f"NPC: {total0} -> {total1} triángulos")
    if GUARDAR:
        bpy.ops.wm.save_mainfile()
        print("Guardado:", bpy.data.filepath)
