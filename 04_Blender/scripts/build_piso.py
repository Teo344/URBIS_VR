"""
Piso del edificio: 6 aulas idénticas (aula v2) + pasillo + salida - Generador Blender / bpy
Unidades: metros. Ejes Blender: Z arriba. La fila de estudiantes mira hacia +Y (pizarra).
Uso dentro de Blender:  blender --background --python build_lab.py
o abrir en el Text Editor de Blender y pulsar "Run Script".
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

OUT = os.environ.get("LAB_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "piso_export"))
os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.join(OUT, "assets_fbx"), exist_ok=True)

# ------------------------------------------------------------------ limpiar
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'

# ------------------------------------------------------------------ materiales
def mat(name, rgb, rough=0.5, metal=0.0, emit=None, emit_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    m.diffuse_color = (*rgb, 1)
    return m

M = {
    "madera_cerezo":  mat("M_MaderaCerezo", (0.20, 0.035, 0.015), 0.4),
    "metal_negro":    mat("M_MetalNegro", (0.02, 0.02, 0.02), 0.35, 0.8),
    "plastico_negro": mat("M_PlasticoNegro", (0.012, 0.012, 0.014), 0.4),
    "tapiz_negro":    mat("M_TapizNegro", (0.015, 0.015, 0.015), 0.85),
    "pantalla":       mat("M_Pantalla", (0.003, 0.004, 0.006), 0.08),
    "pantalla_on":    mat("M_PantallaEncendida", (0.05, 0.25, 0.55), 0.1, emit=(0.08, 0.35, 0.75), emit_strength=2.5),
    "etiqueta":       mat("M_EtiquetaAmarilla", (0.85, 0.75, 0.05), 0.6),
    "pared":          mat("M_ParedCrema", (0.66, 0.55, 0.33), 0.9),
    "pared_blanca":   mat("M_ParedBlanca", (0.82, 0.82, 0.78), 0.9),
    "piso":           mat("M_PisoBaldosaBlanca", (0.80, 0.80, 0.78), 0.25),
    "piso_franja":    mat("M_PisoBaldosaVerdeGris", (0.30, 0.36, 0.33), 0.3),
    "cielo":          mat("M_CieloRasoFibra", (0.85, 0.85, 0.83), 0.95),
    "perfil":         mat("M_PerfilT", (0.9, 0.9, 0.9), 0.4, 0.3),
    "luz":            mat("M_LuminariaEmisiva", (1, 1, 1), 0.3, emit=(1, 0.98, 0.94), emit_strength=6.0),
    "pizarra":        mat("M_PizarraBlanca", (0.92, 0.92, 0.92), 0.12),
    "aluminio":       mat("M_Aluminio", (0.7, 0.7, 0.72), 0.3, 1.0),
    "puerta_verde":   mat("M_PuertaVerde", (0.01, 0.12, 0.05), 0.35),
    "persiana":       mat("M_PersianaGris", (0.62, 0.64, 0.64), 0.9),
    "zocalo":         mat("M_Zocalo", (0.25, 0.25, 0.25), 0.6),
    "proyector":      mat("M_ProyectorBlanco", (0.8, 0.8, 0.8), 0.4),
}

# ------------------------------------------------------------------ constructor de mallas
class MeshBuilder:
    """Acumula primitivas (cajas, cilindros) con material por cara y genera 1 objeto."""
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []

    def _mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def box(self, center, size, m, rot_x=0.0, rot_z=0.0):
        cx, cy, cz = center
        sx, sy, sz = size
        mi = self._mi(m)
        res = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = res["verts"]
        mtx = (Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(rot_z, 4, 'Z') @
               Matrix.Rotation(rot_x, 4, 'X') @ Matrix.Diagonal((sx, sy, sz, 1)))
        bmesh.ops.transform(self.bm, matrix=mtx, verts=verts)
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = mi

    def cyl(self, center, radius, depth, m, segs=16, axis='Z'):
        mi = self._mi(m)
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=segs,
                                    radius1=radius, radius2=radius, depth=depth)
        verts = res["verts"]
        rot = Matrix.Identity(4)
        if axis == 'X': rot = Matrix.Rotation(math.pi/2, 4, 'Y')
        if axis == 'Y': rot = Matrix.Rotation(math.pi/2, 4, 'X')
        bmesh.ops.transform(self.bm, matrix=Matrix.Translation(center) @ rot, verts=verts)
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = mi

    def ellipsoid(self, center, size, m, u_segs=16, v_segs=10):
        mi = self._mi(m)
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=u_segs, v_segments=v_segs, radius=0.5)
        verts = res["verts"]
        bmesh.ops.transform(self.bm, matrix=Matrix.Translation(center) @ Matrix.Diagonal((*size, 1)), verts=verts)
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = mi

    def build(self):
        me = bpy.data.meshes.new(self.name)
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-5)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        # UV automáticas básicas (cubo) para poder texturizar después
        for p in me.polygons:
            p.use_smooth = False
        return me

# ------------------------------------------------------------------ ASSETS (origen en la base, frente hacia -Y)
assets = {}

def make_asset(name, fn):
    mb = MeshBuilder(name)
    fn(mb)
    me = mb.build()
    assets[name] = me
    return me


# Mesa de laboratorio (tablero cerezo, estructura metálica negra)
# W=1.80 -> mesa del docente | W=2.40 -> mesa de estudiantes (3 puestos de 0.80 m)
def mesa(mb, W=1.80, D=0.60, H=0.75):
    t = 0.03
    mb.box((0, 0, H - t/2), (W, D, t), M["madera_cerezo"])
    leg = 0.04
    xs = [sx * (W/2 - 0.06) for sx in (-1, 1)]
    if W > 2.0:
        xs.append(0.0)                       # bastidor central para mesas largas
    for x in xs:
        for sy in (-1, 1):
            mb.box((x, sy * (D/2 - 0.05), (H - t)/2), (leg, leg, H - t), M["metal_negro"])
        mb.box((x, 0, 0.10), (leg, D - 0.1, 0.03), M["metal_negro"])          # travesaño inferior lateral
        mb.box((x, 0, H - t - 0.04), (leg, D - 0.1, 0.05), M["metal_negro"])  # travesaño superior lateral
    mb.box((0, D/2 - 0.05, H - t - 0.04), (W - 0.12, 0.03, 0.05), M["metal_negro"])  # faldón posterior
    mb.box((0, D/2 - 0.05, 0.10), (W - 0.12, 0.03, 0.03), M["metal_negro"])         # barra pies
    # canaleta para cables bajo el tablero
    mb.box((0, D/2 - 0.12, H - t - 0.06), (W - 0.3, 0.08, 0.05), M["metal_negro"])
make_asset("SM_Mesa_180x60", mesa)
make_asset("SM_Mesa_240x60", lambda mb: mesa(mb, W=2.40))


# Silla apilable negra tapizada
def silla(mb):
    sh = 0.46
    mb.box((0, 0, sh - 0.03), (0.46, 0.44, 0.06), M["tapiz_negro"])              # asiento
    mb.box((0, -0.235, 0.74), (0.44, 0.04, 0.30), M["tapiz_negro"], rot_x=math.radians(-8))  # respaldo
    r = 0.011   # patas cuadradas (en VR no se distingue de un tubo y cuesta 12 tris en vez de 28)
    for sx in (-1, 1):
        x = sx * 0.21
        mb.box((x, 0.19, (sh - 0.06)/2), (2*r, 2*r, sh - 0.06), M["metal_negro"])  # pata delantera
        mb.box((x, -0.20, 0.44), (2*r, 2*r, 0.88), M["metal_negro"])               # pata/poste trasero
        mb.box((x, 0, 0.40), (0.02, 0.40, 0.02), M["metal_negro"])               # bastidor lateral
    mb.box((0, 0.19, 0.20), (0.42, 0.015, 0.015), M["metal_negro"])
make_asset("SM_Silla", silla)

# CPU torre (18 x 40 x 38 cm)
def cpu(mb):
    w, d, h = 0.18, 0.40, 0.38
    mb.box((0, 0, h/2 + 0.01), (w, d, h), M["plastico_negro"])
    for sx in (-1, 1):  # patitas
        for sy in (-1, 1):
            mb.box((sx*0.07, sy*0.17, 0.005), (0.03, 0.03, 0.01), M["metal_negro"])
    mb.box((0, -d/2 - 0.004, h/2 + 0.01), (w - 0.02, 0.008, h - 0.02), M["metal_negro"])   # frente
    mb.box((0.0, -d/2 - 0.01, h - 0.05), (0.016, 0.006, 0.016), M["aluminio"])             # botón encendido
    mb.box((0.0, -d/2 - 0.009, h - 0.10), (0.06, 0.003, 0.012), M["aluminio"])             # puertos USB
    mb.box((w/2 + 0.002, 0.10, h - 0.05), (0.003, 0.06, 0.03), M["etiqueta"])             # etiqueta inventario
make_asset("SM_CPU_Torre", cpu)

# Monitor 21.5" (pantalla mirando a -Y)
def monitor(mb):
    sw, sh_, th = 0.50, 0.30, 0.018
    cz = 0.12 + sh_/2
    mb.box((0, 0, cz), (sw, th, sh_), M["plastico_negro"])
    mb.box((0, -th/2 - 0.0005, cz + 0.005), (sw - 0.014, 0.002, sh_ - 0.03), M["pantalla"])
    mb.box((0, 0.03, 0.08), (0.04, 0.02, 0.15), M["plastico_negro"], rot_x=math.radians(10))  # cuello
    mb.box((0, 0.02, 0.006), (0.22, 0.16, 0.012), M["plastico_negro"])                         # base
make_asset("SM_Monitor_22", monitor)

def monitor_on(mb):
    monitor(mb)
    mb.box((0, -0.0105, 0.275), (0.48, 0.002, 0.265), M["pantalla_on"])
make_asset("SM_Monitor_22_Encendido", monitor_on)

# Teclado
def teclado(mb):
    # Optimizado para VR: base + bloque de teclas (24 tris). Antes 75 teclas sueltas = 912 tris x 114 teclados.
    mb.box((0, 0, 0.012), (0.44, 0.14, 0.018), M["plastico_negro"], rot_x=math.radians(-3))
    mb.box((0, 0.008, 0.026), (0.40, 0.118, 0.010), M["plastico_negro"], rot_x=math.radians(-3))
make_asset("SM_Teclado", teclado)

def mouse(mb):
    mb.ellipsoid((0, 0, 0.012), (0.062, 0.11, 0.035), M["plastico_negro"], u_segs=8, v_segs=5)  # 288 -> ~64 tris
make_asset("SM_Mouse", mouse)

# Pizarra blanca 1.80 x 1.20 con marco de aluminio y bandeja
def pizarra(mb, W=1.80, H=1.20):
    mb.box((0, 0, H/2), (W, 0.012, H), M["pizarra"])
    f = 0.025
    mb.box((0, -0.004, H - f/2 + 0.01), (W + 0.02, 0.022, f), M["aluminio"])
    mb.box((0, -0.004, f/2 - 0.01), (W + 0.02, 0.022, f), M["aluminio"])
    for sx in (-1, 1):
        mb.box((sx*(W/2 + 0.0), -0.004, H/2), (f, 0.022, H + 0.02), M["aluminio"])
    mb.box((0, -0.04, -0.01), (W * 0.9, 0.07, 0.015), M["aluminio"])  # bandeja
make_asset("SM_Pizarra_180x120", pizarra)

# Luminaria de empotrar 60x120 con rejilla
def luminaria(mb):
    mb.box((0, 0, -0.02), (0.60, 1.20, 0.04), M["perfil"])
    mb.box((0, 0, -0.041), (0.56, 1.16, 0.002), M["luz"])
    for i in range(1, 5):          # 4 lamas de rejilla (antes 19); el panel emisivo da el efecto
        y = -0.58 + i * 0.232
        mb.box((0, y, -0.045), (0.56, 0.004, 0.01), M["perfil"])
    mb.box((0, 0, -0.045), (0.006, 1.16, 0.012), M["perfil"])
make_asset("SM_Luminaria_60x120", luminaria)

# Proyector de techo con soporte (origen en el techo)
def proyector(mb):
    mb.cyl((0, 0, -0.01), 0.06, 0.02, M["proyector"], 16)
    mb.cyl((0, 0, -0.25), 0.02, 0.48, M["proyector"], 10)
    mb.box((0, 0, -0.52), (0.30, 0.24, 0.10), M["proyector"])
    mb.cyl((0, 0.125, -0.52), 0.035, 0.03, M["plastico_negro"], 16, 'Y')
make_asset("SM_Proyector_Techo", proyector)

# Puerta verde con marco (vano 0.95 x 2.10)
def puerta(mb, W=0.95, H=2.10):
    fr = 0.06
    for sx in (-1, 1):
        mb.box((sx*(W/2 + fr/2), 0, H/2), (fr, 0.18, H), M["puerta_verde"])
    mb.box((0, 0, H + fr/2), (W + 2*fr, 0.18, fr), M["puerta_verde"])
    # hoja entreabierta (abatida 70°) – pivote en el lado izquierdo
    leaf = 0.04
    ang = math.radians(70)
    px, py = -W/2, -0.09
    cx = px + math.cos(ang) * W/2
    cy = py - math.sin(ang) * W/2
    mb.box((cx, cy, H/2), (W, leaf, H - 0.01), M["puerta_verde"], rot_z=-ang)
    hx = px + math.cos(ang) * (W - 0.08)
    hy = py - math.sin(ang) * (W - 0.08)
    mb.box((hx, hy - 0.04, 1.0), (0.12, 0.02, 0.02), M["aluminio"], rot_z=-ang)
make_asset("SM_Puerta_Verde", puerta)

# Persiana enrollable (módulo de ventana 1.50 x 1.60), mirando a -X (pared derecha)
def persiana(mb, W=1.50, H=1.60):
    mb.box((0, 0, H/2), (0.01, W, H), M["persiana"])
    mb.box((0.03, 0, H + 0.05), (0.08, W + 0.04, 0.10), M["pared_blanca"])   # cajón
    mb.box((-0.006, 0, 0.02), (0.02, W, 0.03), M["persiana"])                 # barra inferior
make_asset("SM_Persiana", persiana)



# ================================================================== COLECCIONES
def coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    return c

C_ASSETS = coll("ASSETS (prototipos)")
C_PISO = coll("PISO")
C_PASILLO = coll("Pasillo y salida", C_PISO)
C_RESERV = coll("Reservado (oficinas - pendiente)", C_PISO)
C_NAV = coll("Navegacion (puntos para Unity)", C_PISO)

for i, (n, me) in enumerate(assets.items()):
    ob = bpy.data.objects.new(n, me)
    ob.location = (-4.0, 1.0 + i * 1.3, 0)
    C_ASSETS.objects.link(ob)
    try:
        ob.asset_mark()
    except Exception:
        pass

# ================================================================== PARÁMETROS DEL AULA (idénticos a la v2)
RH = 2.70
T = 0.15
MESA_W, MESA_D = 2.40, 0.60
PUESTOS_POR_MESA = 3
PASO_PUESTO = MESA_W / PUESTOS_POR_MESA
PASILLO_MURO = 0.01
PASILLO_CENTRAL = 1.50
RW = RL = round(2 * (PASILLO_MURO + MESA_W) + PASILLO_CENTRAL, 3)   # 6.32 m
N_FILAS = 3
Y_PRIMERA_FILA = 1.00
PASO_FILA = 1.40
PUERTA_W = 0.95
X_MESA_IZQ = PASILLO_MURO + MESA_W / 2
X_MESA_DER = RW - PASILLO_MURO - MESA_W / 2
DOCENTE_CY = RL - 0.95

# ================================================================== PARÁMETROS DEL PISO (según plano_blender.json)
# El plano está en unidades relativas. Escala: Aula 1 (5 unidades de ancho) = 1 celda de aula.
CELDA = RW + 2 * T                 # huella exterior de un aula (muro incluido) = 6.62 m
ESC = CELDA / 5.0                  # metros por unidad del plano ≈ 1.32
ANCHO_SALIDA = 2.0 * ESC           # pasillo de salida (plano x 10–12)
BANDA = 3.0 * ESC                  # franja central plano y 4.5–7.5 (pasillo + oficinas + baño)
W_PISO = 3 * CELDA + ANCHO_SALIDA  # ancho total del piso

# Ejes de Blender: X = derecha del plano, Y = -y del plano (arriba del plano = +Y). Fila inferior en Y=0.
Y_BANDA0 = CELDA
Y_BANDA1 = CELDA + BANDA
Y_FACHADA = Y_BANDA1 + CELDA       # fachada con la SALIDA

def mapx(px, plan_x0, plan_x1, world_x0, world_w=CELDA):
    """Convierte una x del plano a metros, proporcional dentro de un tramo del plano."""
    return world_x0 + (px - plan_x0) / (plan_x1 - plan_x0) * world_w

X_SALIDA0 = 2 * CELDA
X_SALIDA1 = 2 * CELDA + ANCHO_SALIDA

# fila superior (plano y 0–4.5): A1, A2 | salida | A3   -> rotadas 180° (frente/puerta hacia el pasillo, -Y)
# fila inferior (plano y 7.5–13): A4, A5, A6            -> sin rotar (frente/puerta hacia el pasillo, +Y)
AULAS = [
    dict(id="A1", fila="sup", x0=0.0,                          plan=(0, 5),     puerta=(3.7, 4.7)),
    dict(id="A2", fila="sup", x0=CELDA,                        plan=(5, 10),    puerta=(5.5, 6.8)),
    dict(id="A3", fila="sup", x0=X_SALIDA1,                    plan=(12, 18),   puerta=(12.7, 14.0)),
    dict(id="A4", fila="inf", x0=0.0,                          plan=(0, 5),     puerta=(3.7, 4.7)),
    dict(id="A5", fila="inf", x0=CELDA + ANCHO_SALIDA / 2,     plan=(5, 11.5),  puerta=(5.7, 6.9)),
    dict(id="A6", fila="inf", x0=W_PISO - CELDA,               plan=(11.5, 18), puerta=(13.0, 14.2)),
]

# Zonas reservadas (solo muros/piso; sin puertas porque el plano no las marca)
O1_X0, O1_X1 = 0.0, mapx(3.0, 0, 5, 0.0)
O2_X0, O2_X1 = mapx(9.5, 5, 10, CELDA), mapx(12.5, 12, 18, X_SALIDA1)
O2_Y0, O2_Y1 = Y_BANDA0, Y_BANDA0 + 1.4 * ESC
BA_X0, BA_X1 = mapx(14.5, 12, 18, X_SALIDA1), W_PISO

# ================================================================== MALLAS COMPARTIDAS DEL AULA
def mesh_from(name, fn):
    mb = MeshBuilder(name)
    fn(mb)
    return mb.build()

def piso_aula(mb):
    mb.box((RW/2, RL/2, -0.01), (RW, RL, 0.02), M["piso"])
    for i in range(1, int(RW/0.5) + 1):
        if i*0.5 < RW:
            mb.box((i*0.5, RL/2, 0.0005), (0.006, RL, 0.001), M["zocalo"])
    for j in range(1, int(RL/0.5) + 1):
        if j*0.5 < RL:
            mb.box((RW/2, j*0.5, 0.0005), (RW, 0.006, 0.001), M["zocalo"])
    mb.box((RW/2, (RL - 0.5)/2, 0.001), (0.5, RL - 0.5, 0.002), M["piso_franja"])
ME_PISO = mesh_from("Aula_Piso", piso_aula)

def cielo_aula(mb):
    mb.box((RW/2, RL/2, RH + 0.01), (RW, RL, 0.02), M["cielo"])
    for i in range(int(RW/0.6) + 1):
        mb.box((i*0.6 + 0.2, RL/2, RH - 0.005), (0.024, RL, 0.01), M["perfil"])
    for j in range(int(RL/0.6) + 1):
        mb.box((RW/2, j*0.6 + 0.1, RH - 0.005), (RW, 0.024, 0.01), M["perfil"])
ME_CIELO = mesh_from("Aula_CieloRaso", cielo_aula)

N_VENT = max(1, round((RL - 0.5) / 1.55))
PASO_VENT = (RL - 0.5) / N_VENT

def paredes_aula(dc):
    """Muros del aula con el vano de puerta centrado en x=dc (coordenada local) en la pared frontal."""
    def fn(mb):
        h = RH
        dx0, dx1, dh = dc - PUERTA_W/2, dc + PUERTA_W/2, 2.16
        mb.box((-T/2, RL/2, h/2), (T, RL + 2*T, h), M["pared"])                       # izquierda
        mb.box((RW + T/2, RL/2, 0.45), (T, RL + 2*T, 0.9), M["pared"])                # derecha (ventanas)
        mb.box((RW + T/2, RL/2, h - 0.1), (T, RL + 2*T, 0.2), M["pared"])
        for k in range(N_VENT + 1):
            mb.box((RW + T/2, 0.25 + k * PASO_VENT, 1.7), (T, 0.08, 1.6), M["pared_blanca"])
        mb.box((RW + T/2, (0.25 - T)/2, 1.7), (T, 0.25 + T, 1.6), M["pared"])      # cierres de esquina
        mb.box((RW + T/2, RL - 0.25 + (0.25 + T)/2, 1.7), (T, 0.25 + T, 1.6), M["pared"])
        mb.box((RW + T - 0.01, RL/2, 1.7), (0.02, RL, 1.6), M["pared_blanca"])        # cerramiento exterior
        mb.box((RW/2, -T/2, h/2), (RW + 2*T, T, h), M["pared"])                       # posterior (fachada)
        # frontal (hacia el pasillo) con vano de puerta
        mb.box((dx0/2, RL + T/2, h/2), (dx0, T, h), M["pared"])
        mb.box(((dx1 + RW)/2, RL + T/2, h/2), (RW - dx1, T, h), M["pared"])
        mb.box(((dx0 + dx1)/2, RL + T/2, (dh + h)/2), (dx1 - dx0, T, h - dh), M["pared"])
        mb.box((0.005, RL/2, 0.05), (0.01, RL, 0.10), M["zocalo"])
        mb.box((RW/2, 0.005, 0.05), (RW, 0.01, 0.10), M["zocalo"])
        mb.box((RW - 0.15, RL - 0.15, h/2), (0.3, 0.3, h), M["pared_blanca"])        # columna
    return fn

# ================================================================== CONSTRUCCIÓN DE UNA AULA
LUCES_X = (RW*0.2, RW*0.5, RW*0.8)
LUCES_Y = (RL*0.2, RL*0.5, RL*0.8)
total_puestos = 0
puntos_puerta = {}

def build_aula(cfg):
    global total_puestos
    aid, sup = cfg["id"], cfg["fila"] == "sup"
    x0 = cfg["x0"]; y0 = Y_BANDA1 if sup else 0.0
    px0, px1 = cfg["plan"]
    door_world_x = mapx(sum(cfg["puerta"]) / 2, px0, px1, x0)
    dc = (x0 + CELDA - T) - door_world_x if sup else door_world_x - (x0 + T)   # x local del centro de la puerta
    dc = min(max(dc, 0.60), RW - 0.85)                                         # sin chocar con muro ni columna
    puerta_izq = dc < RW / 2

    C_A = coll(f"AULA_{aid}", C_PISO)
    cs = {k: coll(f"{aid}_{k}", C_A) for k in ("Estructura", "Mobiliario", "Equipos", "Techo")}

    root = bpy.data.objects.new(f"AULA_{aid}", None)
    root.empty_display_type = 'PLAIN_AXES'; root.empty_display_size = 0.6
    if sup:
        root.location = (x0 + CELDA - T, y0 + CELDA - T, 0); root.rotation_euler = (0, 0, math.pi)
    else:
        root.location = (x0 + T, y0 + T, 0)
    C_A.objects.link(root)

    def put(me, loc, rz=0.0, c="Mobiliario", name=None, scale=None):
        me = assets[me] if isinstance(me, str) else me
        ob = bpy.data.objects.new(f"{aid}_{name}", me)
        ob.location = loc; ob.rotation_euler = (0, 0, rz)
        if scale: ob.scale = scale
        ob.parent = root
        cs[c].objects.link(ob)
        return ob

    # cáscara
    put(ME_PISO, (0, 0, 0), c="Estructura", name="Piso")
    put(mesh_from(f"{aid}_Paredes", paredes_aula(dc)), (0, 0, 0), c="Estructura", name="Paredes")
    put(ME_CIELO, (0, 0, 0), c="Techo", name="CieloRaso")
    for cx in LUCES_X:
        for cy in LUCES_Y:
            put("SM_Luminaria_60x120", (cx, cy, RH), c="Techo", name="Luminaria")
    for k in range(N_VENT):
        put("SM_Persiana", (RW - 0.02, 0.25 + k * PASO_VENT + PASO_VENT/2, 0.92), c="Estructura",
            name="Persiana", scale=(1, (PASO_VENT - 0.08) / 1.50, 1))

    # frente: puerta + pizarras + proyector + docente (el lado libre es el opuesto a la puerta)
    put("SM_Puerta_Verde", (dc, RL + T/2, 0), c="Estructura", name="Puerta")
    if puerta_izq:
        lib0, lib1 = dc + PUERTA_W/2 + 0.12, RW - 0.35
    else:
        lib0, lib1 = 0.12, dc - PUERTA_W/2 - 0.12
    piz_cx = (lib0 + lib1) / 2
    piz_s = min(1.0, (lib1 - lib0) / 3.66)
    for sgn, nm in ((-1, "Pizarra_A"), (1, "Pizarra_B")):
        put("SM_Pizarra_180x120", (piz_cx + sgn * 0.91 * piz_s, RL - 0.01, 0.95), math.pi, c="Estructura",
            name=nm, scale=(piz_s, 1, 1))
    put("SM_Proyector_Techo", (piz_cx, RL * 0.55, RH), c="Techo", name="Proyector")

    doc_cx = RW - 1.42 if puerta_izq else 1.42
    put("SM_Mesa_180x60", (doc_cx, DOCENTE_CY, 0), math.pi, name="Mesa_Docente")
    srv_x = RW - 0.20 if puerta_izq else 0.20
    put("SM_CPU_Torre", (srv_x, RL - 0.75, 0), math.pi, c="Equipos", name="CPU_Servidor")

    def estacion(x, y_front, tag, screen_on=False, flip=False):
        s = -1 if flip else 1
        rz = math.pi if flip else 0.0
        mon = "SM_Monitor_22_Encendido" if screen_on else "SM_Monitor_22"
        put(mon, (x - 0.05*s, y_front + s*0.40, 0.75), rz, "Equipos", f"Monitor_{tag}")
        put("SM_CPU_Torre", (x + 0.33*s, y_front + s*0.36, 0.75), rz, "Equipos", f"CPU_{tag}")
        put("SM_Teclado", (x - 0.05*s, y_front + s*0.14, 0.75), rz, "Equipos", f"Teclado_{tag}")
        put("SM_Mouse", (x + 0.22*s, y_front + s*0.14, 0.75), rz, "Equipos", f"Mouse_{tag}")
        put("SM_Silla", (x - 0.05*s, y_front - s*0.30, 0), rz, "Mobiliario", f"Silla_{tag}")

    for r in range(N_FILAS):
        yf = Y_PRIMERA_FILA + r * PASO_FILA
        for lado, cx in (("Izq", X_MESA_IZQ), ("Der", X_MESA_DER)):
            put("SM_Mesa_240x60", (cx, yf + MESA_D/2, 0), 0, name=f"Mesa_F{r+1}_{lado}")
            for p in range(PUESTOS_POR_MESA):
                centro = cx + (p - (PUESTOS_POR_MESA - 1)/2) * PASO_PUESTO
                estacion(centro - 0.06, yf, f"F{r+1}_{lado}_P{p+1}",
                         screen_on=(r == 1 and lado == "Izq" and p == 1))
                total_puestos += 1
    estacion(doc_cx + 0.06, DOCENTE_CY + 0.30, "Docente", flip=True)

    # punto de navegación en la puerta (lado pasillo), en coordenadas de mundo
    wy = (y0 + CELDA + 0.4) if not sup else (y0 - 0.4)
    nav = bpy.data.objects.new(f"Puerta_{aid}", None)
    nav.empty_display_type = 'SINGLE_ARROW'; nav.empty_display_size = 0.5
    nav.location = (door_world_x, wy, 0)
    C_NAV.objects.link(nav)
    puntos_puerta[aid] = (round(door_world_x, 2), round(wy, 2))

for cfg in AULAS:
    build_aula(cfg)

# ================================================================== PASILLO, SALIDA Y ZONAS RESERVADAS
def shell(name, fn, col):
    ob = bpy.data.objects.new(name, mesh_from(name, fn))
    col.objects.link(ob)
    return ob

def rect_floor(mb, x0, y0, x1, y1, m="piso"):
    mb.box(((x0+x1)/2, (y0+y1)/2, -0.01), (x1-x0, y1-y0, 0.02), M[m])

def rect_ceil(mb, x0, y0, x1, y1):
    mb.box(((x0+x1)/2, (y0+y1)/2, RH + 0.01), (x1-x0, y1-y0, 0.02), M["cielo"])

# zonas del pasillo (rectángulos sin superposición)
PASILLO_RECTS = [
    (O1_X1, Y_BANDA0, O2_X0, Y_BANDA1),
    (O2_X0, O2_Y1, O2_X1, Y_BANDA1),
    (O2_X1, Y_BANDA0, BA_X0, Y_BANDA1),
    (X_SALIDA0, Y_BANDA1, X_SALIDA1, Y_FACHADA),
]
def pasillo_piso(mb):
    for r in PASILLO_RECTS:
        rect_floor(mb, *r)
    # franja guía verde-gris por el eje del pasillo hasta la salida
    yc = (O2_Y1 + Y_BANDA1) / 2
    mb.box(((O1_X1 + BA_X0)/2, yc, 0.001), (BA_X0 - O1_X1 - 0.6, 0.5, 0.002), M["piso_franja"])
    y_ini = yc + 0.25
    mb.box(((X_SALIDA0 + X_SALIDA1)/2, (y_ini + Y_FACHADA - 0.8)/2, 0.001), (0.5, Y_FACHADA - 0.8 - y_ini, 0.002), M["piso_franja"])
shell("Pasillo_Piso", pasillo_piso, C_PASILLO)

def pasillo_techo(mb):
    for r in PASILLO_RECTS:
        rect_ceil(mb, *r)
shell("Pasillo_Techo", pasillo_techo, C_PASILLO)

# rellenos sólidos entre aulas de la fila inferior (el plano las dibuja más anchas que la fila superior)
def rellenos(mb):
    a5 = AULAS[4]["x0"]
    for xa, xb in ((CELDA, a5), (a5 + CELDA, W_PISO - CELDA)):
        if xb - xa > 0.01:
            mb.box(((xa+xb)/2, CELDA/2, RH/2), (xb-xa, CELDA, RH), M["pared"])
shell("Muros_Relleno", rellenos, C_PASILLO)

def reservado(mb):
    yb0, yb1 = Y_BANDA0, Y_BANDA1
    # Oficina 1
    rect_floor(mb, O1_X0, yb0, O1_X1, yb1, "zocalo"); rect_ceil(mb, O1_X0, yb0, O1_X1, yb1)
    mb.box((O1_X0 + T/2, (yb0+yb1)/2, RH/2), (T, yb1-yb0, RH), M["pared"])
    mb.box((O1_X1 - T/2, (yb0+yb1)/2, RH/2), (T, yb1-yb0, RH), M["pared"])
    # Oficina 2
    rect_floor(mb, O2_X0, O2_Y0, O2_X1, O2_Y1, "zocalo"); rect_ceil(mb, O2_X0, O2_Y0, O2_X1, O2_Y1)
    mb.box((O2_X0 + T/2, (O2_Y0+O2_Y1)/2, RH/2), (T, O2_Y1-O2_Y0, RH), M["pared"])
    mb.box((O2_X1 - T/2, (O2_Y0+O2_Y1)/2, RH/2), (T, O2_Y1-O2_Y0, RH), M["pared"])
    mb.box(((O2_X0+O2_X1)/2, O2_Y1 - T/2, RH/2), (O2_X1-O2_X0-2*T, T, RH), M["pared"])
    # Baño: solo el muro exterior derecho; el interior se construye en la sección BAÑO
    mb.box((BA_X1 - T/2, (yb0+yb1)/2, RH/2), (T, yb1-yb0, RH), M["pared"])
shell("Reservado_Oficinas", reservado, C_RESERV)

# zona de salida (franja verde en la fachada)
def zona_salida(mb):
    mb.box(((X_SALIDA0+X_SALIDA1)/2, Y_FACHADA - 0.4, 0.003), (ANCHO_SALIDA, 0.8, 0.004), M["puerta_verde"])
shell("Zona_Salida", zona_salida, C_PASILLO)
sal = bpy.data.objects.new("SALIDA_Edificio", None)
sal.empty_display_type = 'SINGLE_ARROW'; sal.empty_display_size = 1.0
sal.location = ((X_SALIDA0+X_SALIDA1)/2, Y_FACHADA, 0); sal.rotation_euler = (math.radians(-90), 0, 0)
C_NAV.objects.link(sal)

# luminarias del pasillo
LUCES_PASILLO = []
yc = (O2_Y1 + Y_BANDA1) / 2
x = O1_X1 + 1.2
while x < BA_X0 - 0.8:
    LUCES_PASILLO.append((x, yc)); x += 2.6
LUCES_PASILLO += [((X_SALIDA0+X_SALIDA1)/2, Y_BANDA1 + 1.8), ((X_SALIDA0+X_SALIDA1)/2, Y_BANDA1 + 4.6)]
for (lx, ly) in LUCES_PASILLO:
    ob = bpy.data.objects.new("Pasillo_Luminaria", assets["SM_Luminaria_60x120"])
    ob.location = (lx, ly, RH); ob.rotation_euler = (0, 0, math.pi/2 if ly < Y_BANDA1 else 0)
    C_PASILLO.objects.link(ob)


# ================================================================== BAÑO (según plano_bano.json)
# Escala uniforme: el ancho del plano (1120 u, ejes de muros) ocupa el ancho de la zona del baño en el piso.
# Origen del plano = eje del muro superior/izquierdo. El muro "superior" es el muro frontal del Aula 3.
C_BANO = coll("BANO", C_PISO)

# El baño llena TODO el espacio reservado en el piso: los ejes de muros del plano se ajustan a la zona
# (escala X y escala Y propias); los objetos (lavamanos, urinario, inodoro, puertas) conservan tamaño real.
S_B = (BA_X1 - BA_X0 - T) / 1120.0          # escala X (también tamaño real de los objetos) ~0.0033 m/u
BX0 = BA_X0 + T/2                           # eje muro izquierdo
BY0 = Y_BANDA1 + T/2                        # eje muro superior (= muro frontal del Aula 3)
Y_BANO_INF = Y_BANDA0 - T/2                 # eje muro inferior (= muro frontal del Aula 6)
S_BY = (BY0 - Y_BANO_INF) / 565.0           # escala Y de la distribución
def bx(x): return BX0 + x * S_B
def by(y): return BY0 - y * S_BY
ANCHO_PUERTA_BANO = 205 * S_B               # 0.68 m
Y_PB_INF = by(540)                          # bisagra abajo (y=540 del plano)
Y_PB_SUP = Y_PB_INF + ANCHO_PUERTA_BANO

M["ceramica"] = mat("M_CeramicaBlanca", (0.92, 0.92, 0.90), 0.08)
M["rojo"] = mat("M_RojoExtintor", (0.55, 0.02, 0.02), 0.25)
M["meson"] = mat("M_MesonGris", (0.35, 0.35, 0.36), 0.3)
M["azulejo"] = mat("M_AzulejoBano", (0.75, 0.80, 0.82), 0.2)

# ---------- assets del baño (origen en la base contra el muro, frente hacia -Y, como el resto de assets)
def puerta_bano(mb, W=ANCHO_PUERTA_BANO, H=2.05, ang_deg=90):
    """Marco + hoja. Vano sobre el eje X local; bisagra en x=-W/2; la hoja abre hacia -Y."""
    fr = 0.05
    for sx in (-1, 1):
        mb.box((sx*(W/2 + fr/2), 0, H/2), (fr, 0.17, H), M["puerta_verde"])
    mb.box((0, 0, H + fr/2), (W + 2*fr, 0.17, fr), M["puerta_verde"])
    ang = math.radians(ang_deg); leaf = 0.035
    px, py = -W/2, -0.085
    mb.box((px + math.cos(ang)*W/2, py - math.sin(ang)*W/2, H/2), (W, leaf, H - 0.01), M["puerta_verde"], rot_z=-ang)
    hx, hy = px + math.cos(ang)*(W - 0.07), py - math.sin(ang)*(W - 0.07)
    mb.box((hx, hy - 0.035, 1.0), (0.10, 0.02, 0.02), M["aluminio"], rot_z=-ang)
make_asset("SM_Puerta_Bano", puerta_bano)

def lavamanos(mb, W=414 * S_B, D=220 * S_B - T/2):
    h = 0.85
    mb.box((0, -D/2, h - 0.02), (W, D, 0.04), M["meson"])                          # mesón
    mb.box((0, -0.02, h + 0.10), (W, 0.02, 0.20), M["meson"])                       # salpicadero
    mb.box((0, -D/2, (h - 0.04)/2), (W - 0.04, D - 0.05, h - 0.04), M["meson"])     # mueble base
    bw, bd = 175 * S_B, 100 * S_B
    mb.box((0, -0.05 - bd/2 - 0.04, h + 0.01), (bw, bd, 0.03), M["ceramica"])      # lavabo
    mb.box((0, -0.05 - bd/2 - 0.04, h + 0.026), (bw - 0.06, bd - 0.06, 0.004), M["pantalla"])  # fondo
    mb.cyl((0, -0.06, h + 0.08), 0.012, 0.16, M["aluminio"], 10)                    # grifo
    mb.box((0, -0.10, h + 0.155), (0.02, 0.09, 0.02), M["aluminio"])
    mb.box((0, -0.01, 1.45), (W * 0.7, 0.01, 0.60), M["pantalla"])                  # espejo
make_asset("SM_Lavamanos", lavamanos)

def urinario(mb, W=112 * S_B, D=130 * S_B - T/2):
    mb.box((0, -0.06, 0.62), (W, 0.12, 0.10), M["ceramica"])
    mb.ellipsoid((0, -D/2, 0.45), (W, D, 0.40), M["ceramica"])
    mb.box((0, -0.03, 0.50), (W * 0.9, 0.06, 0.40), M["ceramica"])
    mb.cyl((0, -0.02, 0.95), 0.012, 0.30, M["aluminio"], 8)                         # tubo de descarga
make_asset("SM_Urinario", urinario)

def inodoro(mb):
    tw, td = 140 * S_B, 55 * S_B
    L = 205 * S_B
    mb.box((0, -td/2, 0.58), (tw, td, 0.36), M["ceramica"])                         # tanque
    mb.box((0, -td/2, 0.77), (tw + 0.01, td + 0.01, 0.025), M["ceramica"])          # tapa
    mb.box((tw/2 - 0.04, -td - 0.002, 0.70), (0.04, 0.004, 0.015), M["aluminio"])   # palanca
    by_ = -td - (L - td)/2 + 0.02
    mb.cyl((0, by_ + 0.03, 0.19), 0.12, 0.38, M["ceramica"], 18)                    # pie
    mb.ellipsoid((0, by_, 0.36), (tw * 0.95, L - td, 0.12), M["ceramica"])          # taza
    mb.ellipsoid((0, by_, 0.425), (tw, L - td + 0.02, 0.03), M["ceramica"])         # asiento
make_asset("SM_Inodoro", inodoro)

def extintor(mb):
    """Extintor PQS 10 lb: origen en la base del cilindro, apoyado contra el muro (frente -Y)."""
    r = 0.085
    mb.cyl((0, -r, 0.24), r, 0.48, M["rojo"], 18)
    mb.ellipsoid((0, -r, 0.48), (2*r, 2*r, 0.10), M["rojo"])
    mb.cyl((0, -r, 0.56), 0.02, 0.06, M["metal_negro"], 10)                          # válvula
    mb.box((0, -r - 0.04, 0.60), (0.03, 0.10, 0.015), M["metal_negro"], rot_x=math.radians(-12))  # palanca
    mb.box((0.03, -r, 0.62), (0.025, 0.02, 0.04), M["aluminio"])                    # manómetro
    mb.cyl((0.075, -r - 0.05, 0.30), 0.011, 0.50, M["metal_negro"], 8)              # manguera
    mb.box((0, -r*2 - 0.002, 0.26), (0.10, 0.004, 0.14), M["pared_blanca"])          # etiqueta
make_asset("SM_Extintor", extintor)

def soporte_extintor(mb):
    """Soporte de pared + letrero rojo 'EXTINTOR' (z: soporte a 1.0 m, letrero a 1.80 m)."""
    mb.box((0, -0.01, 1.25), (0.06, 0.02, 0.30), M["metal_negro"])
    mb.box((0, -0.05, 1.02), (0.12, 0.08, 0.02), M["metal_negro"])
    mb.box((0, -0.04, 1.35), (0.20, 0.04, 0.03), M["metal_negro"])
    mb.box((0, -0.006, 1.85), (0.30, 0.012, 0.30), M["rojo"])
    mb.box((0, -0.013, 1.85), (0.22, 0.002, 0.05), M["pared_blanca"])
make_asset("SM_Soporte_Extintor", soporte_extintor)

# prototipos nuevos también a la colección ASSETS
for n in ("SM_Puerta_Bano", "SM_Lavamanos", "SM_Urinario", "SM_Inodoro", "SM_Extintor", "SM_Soporte_Extintor"):
    ob = bpy.data.objects.new(n, assets[n])
    ob.location = (-4.0, 1.0 + len(C_ASSETS.objects) * 1.3, 0)
    C_ASSETS.objects.link(ob)
    try: ob.asset_mark()
    except Exception: pass

# ---------- cáscara del baño (muros según plano; superior = muro del Aula 3, derecha = muro exterior)
def bano_shell(mb):
    # piso y zócalo de azulejo (muro superior = Aula 3, inferior = Aula 6, derecho = muro exterior)
    rect_floor(mb, BA_X0, Y_BANDA0, BA_X1, Y_BANDA1, "azulejo")
    mb.box(((BA_X0 + BA_X1)/2, Y_BANDA1 - 0.006, 0.6), (BA_X1 - BA_X0, 0.012, 1.2), M["azulejo"])
    def vert(xc, ya, yb):   # ya > yb (mundo)
        mb.box((xc, (ya + yb)/2, RH/2), (T, ya - yb, RH), M["pared"])
    for xd in (0, 815):     # muro izquierdo (pasillo) y divisoria de la cabina, cada uno con su puerta
        vert(bx(xd), Y_BANDA1, Y_PB_SUP)
        vert(bx(xd), Y_PB_INF, Y_BANDA0)
        mb.box((bx(xd), (Y_PB_SUP + Y_PB_INF)/2, (2.10 + RH)/2), (T, ANCHO_PUERTA_BANO, RH - 2.10), M["pared"])
shell("Bano_Estructura", bano_shell, C_BANO)
def bano_techo(mb):
    rect_ceil(mb, BA_X0, Y_BANDA0, BA_X1, Y_BANDA1)
shell("Bano_Techo", bano_techo, C_BANO)

def put_b(asset, loc, rz=0.0, name=None):
    ob = bpy.data.objects.new(name, assets[asset]); ob.location = loc; ob.rotation_euler = (0, 0, rz)
    C_BANO.objects.link(ob); return ob

# puertas: bisagra abajo (y=540), abren hacia la derecha (+X), abiertas 90° como en el plano
y_pc = (Y_PB_SUP + Y_PB_INF) / 2
put_b("SM_Puerta_Bano", (bx(0), y_pc, 0), math.radians(90), "Bano_Puerta_1_Acceso")
put_b("SM_Puerta_Bano", (bx(815), y_pc, 0), math.radians(90), "Bano_Puerta_2_Cabina")
# objetos pegados a la pared superior (cara interior en Y_BANDA1), frente hacia -Y
put_b("SM_Lavamanos", (bx(108 + 414/2), Y_BANDA1, 0), 0, "Bano_Lavamanos")
put_b("SM_Urinario", (bx(610 + 112/2), Y_BANDA1, 0), 0, "Bano_Urinario")
put_b("SM_Inodoro", (bx(905 + 140/2), Y_BANDA1 - (35 - 14) * S_B, 0), 0, "Bano_Inodoro")
# luminarias
put_b("SM_Luminaria_60x120", (bx(407), by(282), RH), math.radians(90), "Bano_Luminaria")
put_b("SM_Luminaria_60x120", (bx(967), by(282), RH), 0, "Bano_Luminaria_Cabina")

# EXTINTOR: cara exterior del muro izquierdo (lado pasillo), tramo y 60–165, mirando al pasillo (-X)
EXT_X = BA_X0                      # cara del muro hacia el pasillo
EXT_Y = by((60 + 165) / 2)
put_b("SM_Soporte_Extintor", (EXT_X, EXT_Y, 0), math.radians(-90), "Extintor_Soporte_Letrero")
ext = put_b("SM_Extintor", (EXT_X - 0.012, EXT_Y, 1.02), math.radians(-90), "Extintor_Pasillo")
nav = bpy.data.objects.new("Punto_Extintor", None)
nav.empty_display_type = 'SPHERE'; nav.empty_display_size = 0.3
nav.location = (EXT_X - 0.6, EXT_Y, 0); C_NAV.objects.link(nav)
nav = bpy.data.objects.new("Puerta_Bano", None)
nav.empty_display_type = 'SINGLE_ARROW'; nav.empty_display_size = 0.5
nav.location = (BA_X0 - 0.4, y_pc, 0); C_NAV.objects.link(nav)
LUCES_BANO = [(bx(407), by(282)), (bx(967), by(282))]
print(f"Baño: interior {1120*S_B - T:.2f} x {565*S_BY - T:.2f} m | puertas {ANCHO_PUERTA_BANO:.2f} m | extintor en ({EXT_X:.2f}, {EXT_Y:.2f})")

# ================================================================== LUCES Y CÁMARAS (solo Blender)
C_RENDER = coll("Render (no exportar)")
def add_light(name, loc, energy, sx, sy):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy
    ld.shape = 'RECTANGLE'; ld.size = sx; ld.size_y = sy
    ob = bpy.data.objects.new(name, ld); ob.location = loc
    C_RENDER.objects.link(ob)
for cfg in AULAS:
    root = bpy.data.objects[f"AULA_{cfg['id']}"]
    for cx in LUCES_X:
        for cy in LUCES_Y:
            p = root.matrix_basis @ Vector((cx, cy, RH - 0.06))
            add_light("Luz_Panel", p, 70, 1.2, 0.6)
for (lx, ly) in LUCES_PASILLO:
    add_light("Luz_Pasillo", (lx, ly, RH - 0.06), 70, 0.6, 1.2)
for (lx, ly) in LUCES_BANO:
    add_light("Luz_Bano", (lx, ly, RH - 0.06), 50, 0.6, 0.6)

cam_d = bpy.data.cameras.new("Camara"); cam_d.lens = 16
cam = bpy.data.objects.new("Camara_Pasillo", cam_d)
cam.location = (O1_X1 + 0.6, (O2_Y1 + Y_BANDA1)/2, 1.7)
d = Vector(((X_SALIDA0+X_SALIDA1)/2 + 2.0, Y_BANDA1 + 1.5, 1.0)) - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
C_RENDER.objects.link(cam)
scene.camera = cam

world = bpy.data.worlds.new("Mundo"); world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.65, 0.7, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4
scene.world = world

# ================================================================== GUARDAR Y EXPORTAR
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Piso_Edificio.blend"))

def select_only(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

piso_objs = list(C_PISO.all_objects)
FBX_UNITY = dict(apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
                 bake_space_transform=True, object_types={'MESH', 'EMPTY'}, use_mesh_modifiers=True,
                 mesh_smooth_type='FACE', path_mode='COPY', embed_textures=False)
select_only(piso_objs)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "Piso_Edificio_Unity.fbx"), use_selection=True, **FBX_UNITY)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "Piso_Edificio.glb"), export_format='GLB', use_selection=True)

FBX_ASSET = dict(FBX_UNITY, object_types={'MESH'})
for ob in C_ASSETS.objects:
    saved = ob.location.copy(); ob.location = (0, 0, 0)
    select_only([ob])
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "assets_fbx", ob.name + ".fbx"), use_selection=True, **FBX_ASSET)
    ob.location = saved

print("OK ->", OUT)
print(f"Piso {W_PISO:.2f} x {Y_FACHADA:.2f} m | escala plano {ESC:.3f} m/u | aulas {len(AULAS)} | puestos {total_puestos} | objetos {len(piso_objs)}")
print("Puertas (x, y mundo):", puntos_puerta)
print(f"Pasillo: ancho banda {BANDA:.2f} m, junto a Oficina 2 {Y_BANDA1 - O2_Y1:.2f} m, salida {ANCHO_SALIDA:.2f} m")
