"""
Piso de aulas del Bloque G (G401-G406) + Galerías de Planta 4 (pozo central, H-400 y salidas) - Generador Blender / bpy (v4)
Unidades: metros. Ejes Blender: X = este, Y = norte, Z arriba.
Uso dentro de Blender:  blender --background --python build_piso.py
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

    def box(self, center, size, m, rot_x=0.0, rot_z=0.0, rot_y=0.0):
        cx, cy, cz = center
        sx, sy, sz = size
        mi = self._mi(m)
        res = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = res["verts"]
        mtx = (Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(rot_z, 4, 'Z') @
               Matrix.Rotation(rot_x, 4, 'X') @ Matrix.Rotation(rot_y, 4, 'Y') @ Matrix.Diagonal((sx, sy, sz, 1)))
        bmesh.ops.transform(self.bm, matrix=mtx, verts=verts)
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = mi

    def box_shear_xz(self, center, size, m, slope_xz=0.0):
        """Caja con extremos X verticales y caras superior/inferior inclinadas (dz/dx = slope_xz)."""
        cx, cy, cz = center
        sx, sy, sz = size
        mi = self._mi(m)
        res = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = res["verts"]
        sh = Matrix.Identity(4)
        sh[2][0] = slope_xz
        mtx = Matrix.Translation((cx, cy, cz)) @ sh @ Matrix.Diagonal((sx, sy, sz, 1))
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

    def beam(self, p0, p1, w, h, m):
        """Viga rectangular entre dos puntos 3D p0 y p1 (ancho w, alto h)."""
        a, b_ = Vector(p0), Vector(p1)
        d = b_ - a
        L = d.length
        if L < 1e-4:
            return
        dx = d / L
        ref = Vector((0, 1, 0)) if abs(dx.z) > 0.95 else Vector((0, 0, 1))
        dy = ref.cross(dx).normalized()
        dz = dx.cross(dy).normalized()
        mid = (a + b_) * 0.5
        rot = Matrix(((dx.x, dy.x, dz.x, 0), (dx.y, dy.y, dz.y, 0), (dx.z, dy.z, dz.z, 0), (0, 0, 0, 1)))
        mi = self._mi(m)
        res = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = res["verts"]
        mtx = Matrix.Translation(mid) @ rot @ Matrix.Diagonal((L, w, h, 1))
        bmesh.ops.transform(self.bm, matrix=mtx, verts=verts)
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = mi

    def tri_glass(self, p0, p1, p2, m, thick=0.012):
        """Paño triangular de vidrio con espesor real (visible desde ambos lados en Blender y Unity)."""
        a, b_, c = Vector(p0), Vector(p1), Vector(p2)
        n = (b_ - a).cross(c - a)
        if n.length < 1e-6:
            return
        n = n.normalized() * (thick * 0.5)
        mi = self._mi(m)
        va0 = self.bm.verts.new(a + n); vb0 = self.bm.verts.new(b_ + n); vc0 = self.bm.verts.new(c + n)
        va1 = self.bm.verts.new(a - n); vb1 = self.bm.verts.new(b_ - n); vc1 = self.bm.verts.new(c - n)
        for vs in ((va0, vb0, vc0), (va1, vc1, vb1)):
            try:
                f = self.bm.faces.new(vs)
                f.material_index = mi
            except ValueError:
                pass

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
    # Optimizado para VR: base + bloque de teclas (24 tris). Antes 75 teclas sueltas = 912 tris por puesto.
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


# Puerta verde con marco (vano 0.95 x 2.10). bisagra=-1 -> bisagra en -X local; +1 -> en +X local.
# La hoja abre hacia -Y local (lado de apertura) con el ángulo indicado.
def puerta(mb, W=0.95, H=2.10, bisagra=-1, ang_deg=70, mat_=None, fr=0.06, prof=0.18, tirador=0.12):
    m_ = mat_ or M["puerta_verde"]
    for sx in (-1, 1):
        mb.box((sx*(W/2 + fr/2), 0, H/2), (fr, prof, H), m_)
    mb.box((0, 0, H + fr/2), (W + 2*fr, prof, fr), m_)
    leaf = 0.04
    ang = math.radians(ang_deg)
    h = bisagra
    px, py = h * W/2, -prof/2
    dx, dy = -h * math.cos(ang), -math.sin(ang)
    mb.box((px + dx*W/2, py + dy*W/2, H/2), (W, leaf, H - 0.01), m_, rot_z=h*ang)
    hx, hy = px + dx*(W - 0.08), py + dy*(W - 0.08)
    # manija a ambos lados de la hoja
    nx, ny = -dy, dx
    for s in (-1, 1):
        mb.box((hx + s*nx*0.035, hy + s*ny*0.035, 1.0), (tirador, 0.02, 0.02), M["aluminio"], rot_z=h*ang)
make_asset("SM_Puerta_Verde", lambda mb: puerta(mb, bisagra=-1))
make_asset("SM_Puerta_Verde_Der", lambda mb: puerta(mb, bisagra=1))

# Persiana enrollable (módulo de ventana 1.50 x 1.60), mirando a -X
def persiana(mb, W=1.50, H=1.60):
    mb.box((0, 0, H/2), (0.01, W, H), M["persiana"])
    mb.box((0.03, 0, H + 0.05), (0.08, W + 0.04, 0.10), M["pared_blanca"])   # cajón
    mb.box((-0.006, 0, 0.02), (0.02, W, 0.03), M["persiana"])                 # barra inferior
make_asset("SM_Persiana", persiana)

# ------------------------------------------------------------------ assets del baño (tamaño real)
M["ceramica"] = mat("M_CeramicaBlanca", (0.92, 0.92, 0.90), 0.08)
M["rojo"] = mat("M_RojoExtintor", (0.55, 0.02, 0.02), 0.25)
M["meson"] = mat("M_MesonGris", (0.35, 0.35, 0.36), 0.3)
M["azulejo"] = mat("M_AzulejoBano", (0.75, 0.80, 0.82), 0.2)
M["verde_senal"] = mat("M_VerdeSenalizacion", (0.02, 0.42, 0.12), 0.45)

ANCHO_PUERTA_BANO = 0.70
make_asset("SM_Puerta_Bano", lambda mb: puerta(mb, W=ANCHO_PUERTA_BANO, H=2.05, bisagra=-1, ang_deg=90, fr=0.05, prof=0.17, tirador=0.10))
make_asset("SM_Puerta_Bano_Der", lambda mb: puerta(mb, W=ANCHO_PUERTA_BANO, H=2.05, bisagra=1, ang_deg=90, fr=0.05, prof=0.17, tirador=0.10))

def lavamanos(mb, W=0.90, D=0.50):
    h = 0.85
    mb.box((0, -D/2, h - 0.02), (W, D, 0.04), M["meson"])                          # mesón
    mb.box((0, -0.01, h + 0.10), (W, 0.02, 0.20), M["meson"])                       # salpicadero
    mb.box((0, -D/2, (h - 0.04)/2), (W - 0.04, D - 0.05, h - 0.04), M["meson"])     # mueble base
    bw, bd = 0.46, 0.32
    mb.box((0, -0.05 - bd/2 - 0.03, h + 0.01), (bw, bd, 0.03), M["ceramica"])      # lavabo
    mb.box((0, -0.05 - bd/2 - 0.03, h + 0.026), (bw - 0.06, bd - 0.06, 0.004), M["pantalla"])
    mb.cyl((0, -0.06, h + 0.08), 0.012, 0.16, M["aluminio"], 10)                    # grifo
    mb.box((0, -0.10, h + 0.155), (0.02, 0.09, 0.02), M["aluminio"])
    mb.box((0, -0.01, 1.45), (W * 0.8, 0.01, 0.60), M["pantalla"])                  # espejo
make_asset("SM_Lavamanos", lavamanos)

def urinario(mb, W=0.37, D=0.36):
    mb.box((0, -0.06, 0.62), (W, 0.12, 0.10), M["ceramica"])
    mb.ellipsoid((0, -D/2, 0.45), (W, D, 0.40), M["ceramica"])
    mb.box((0, -0.03, 0.50), (W * 0.9, 0.06, 0.40), M["ceramica"])
    mb.cyl((0, -0.02, 0.95), 0.012, 0.30, M["aluminio"], 8)
make_asset("SM_Urinario", urinario)

def inodoro(mb):
    tw, td, L = 0.46, 0.18, 0.68
    mb.box((0, -td/2, 0.58), (tw, td, 0.36), M["ceramica"])
    mb.box((0, -td/2, 0.77), (tw + 0.01, td + 0.01, 0.025), M["ceramica"])
    mb.box((tw/2 - 0.04, -td - 0.002, 0.70), (0.04, 0.004, 0.015), M["aluminio"])
    by_ = -td - (L - td)/2 + 0.02
    mb.cyl((0, by_ + 0.03, 0.19), 0.12, 0.38, M["ceramica"], 18)
    mb.ellipsoid((0, by_, 0.36), (tw * 0.95, L - td, 0.12), M["ceramica"])
    mb.ellipsoid((0, by_, 0.425), (tw, L - td + 0.02, 0.03), M["ceramica"])
make_asset("SM_Inodoro", inodoro)

def extintor(mb):
    r = 0.085
    mb.cyl((0, -r, 0.24), r, 0.48, M["rojo"], 18)
    mb.ellipsoid((0, -r, 0.48), (2*r, 2*r, 0.10), M["rojo"])
    mb.cyl((0, -r, 0.56), 0.02, 0.06, M["metal_negro"], 10)
    mb.box((0, -r - 0.04, 0.60), (0.03, 0.10, 0.015), M["metal_negro"], rot_x=math.radians(-12))
    mb.box((0.03, -r, 0.62), (0.025, 0.02, 0.04), M["aluminio"])
    mb.cyl((0.075, -r - 0.05, 0.30), 0.011, 0.50, M["metal_negro"], 8)
    mb.box((0, -r*2 - 0.002, 0.26), (0.10, 0.004, 0.14), M["pared_blanca"])
make_asset("SM_Extintor", extintor)

def soporte_extintor(mb):
    mb.box((0, -0.01, 1.25), (0.06, 0.02, 0.30), M["metal_negro"])
    mb.box((0, -0.05, 1.02), (0.12, 0.08, 0.02), M["metal_negro"])
    mb.box((0, -0.04, 1.35), (0.20, 0.04, 0.03), M["metal_negro"])
    mb.box((0, -0.006, 1.85), (0.30, 0.012, 0.30), M["rojo"])
    mb.box((0, -0.013, 1.85), (0.22, 0.002, 0.05), M["pared_blanca"])
make_asset("SM_Soporte_Extintor", soporte_extintor)

# Flecha de evacuación pegada al piso (como en las fotos). Apunta hacia +Y (norte).
def flecha(mb, largo=0.45):
    k = largo / 18.0
    pts = [(12, 3), (20, 13), (14.5, 13), (14.5, 21), (9.5, 21), (9.5, 13), (4, 13)]
    mi = mb._mi(M["verde_senal"])
    bm = mb.bm
    vs = [bm.verts.new(((x - 12) * k, (12 - y) * k, 0.0015)) for x, y in pts]
    f = bm.faces.new(vs)
    res = bmesh.ops.extrude_face_region(bm, geom=[f])
    nv = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, 0.002), verts=nv)
    faces = list({fc for v in vs + nv for fc in v.link_faces})
    for fc in faces:
        fc.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)
make_asset("SM_Flecha_Evacuacion", flecha)

# ------------------------------------------------------------------ herramientas: vidrio, texto, letreros
def mat_vidrio(name, tint=(0.80, 0.90, 0.88), alpha=0.22):
    m = mat(name, tint, 0.03)
    b = m.node_tree.nodes["Principled BSDF"]
    for k, v in (("Transmission Weight", 1.0), ("Alpha", alpha), ("IOR", 1.5)):
        if k in b.inputs:
            b.inputs[k].default_value = v
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        m.blend_method = 'BLEND'
    m.diffuse_color = (*tint, alpha)
    return m

M["perfil_negro"] = mat("M_PerfilAluminioNegro", (0.012, 0.012, 0.013), 0.35, 0.6)
M["madera_clara"] = mat("M_MaderaRobleClaro", (0.50, 0.34, 0.15), 0.55)
M["vidrio"] = mat_vidrio("M_Vidrio")
M["vidrio_oscuro"] = mat_vidrio("M_VidrioOscuro", tint=(0.04, 0.06, 0.07), alpha=0.72)
M["antepecho_pozo"] = mat("M_AntepechoPozo", (0.83, 0.80, 0.74), 0.82)
M["azul_tacho"] = mat("M_AzulTacho", (0.04, 0.25, 0.65), 0.45)
M["acero_ascensor"] = mat("M_AceroAscensor", (0.72, 0.74, 0.76), 0.22, 0.90)
M["pared_dado"] = mat("M_ParedDadoAmarillo", (0.76, 0.65, 0.36), 0.38)
M["pared_alta"] = mat("M_ParedCremaAlta", (0.87, 0.85, 0.79), 0.85)
M["negro_brillante"] = mat("M_NegroBrillante", (0.015, 0.015, 0.018), 0.18, 0.15)
M["letrero"] = mat("M_LetreroBlanco", (0.90, 0.90, 0.88), 0.6)
M["zocalo_verde"] = mat("M_ZocaloVerde", (0.008, 0.05, 0.03), 0.4)
M["gris_claro"] = mat("M_PlasticoGrisClaro", (0.55, 0.56, 0.57), 0.5)
M["afiche"] = mat("M_Afiche", (0.10, 0.22, 0.45), 0.6)
M["verde_espe"] = mat("M_VerdeESPE", (0.02, 0.20, 0.07), 0.5)
M["azul_rampa"] = mat("M_AzulRampa", (0.04, 0.42, 0.78), 0.65)
M["concreto_vereda"] = mat("M_ConcretoVereda", (0.48, 0.48, 0.46), 0.88)
M["cesped"] = mat("M_CespedCampus", (0.09, 0.24, 0.04), 0.94)
M["cesped_claro"] = mat("M_CespedClaro", (0.14, 0.30, 0.05), 0.94)
M["tronco"] = mat("M_TroncoArbol", (0.16, 0.12, 0.08), 0.90)
M["follaje_1"] = mat("M_FollajeOscuro", (0.04, 0.13, 0.03), 0.85)
M["follaje_2"] = mat("M_FollajeMedio", (0.07, 0.19, 0.04), 0.85)
M["follaje_3"] = mat("M_FollajeClaro", (0.11, 0.25, 0.06), 0.85)

class Seg:
    """Tramo recto de tabique en planta: u = a lo largo (de a hacia b), v = normal hacia AFUERA, z = altura."""
    def __init__(self, a, b):
        self.a = Vector((a[0], a[1], 0.0))
        d = Vector((b[0], b[1], 0.0)) - self.a
        self.L = d.length
        self.d = d / self.L
        self.n = Vector((-self.d.y, self.d.x, 0.0))      # recorrido antihorario -> normal exterior
        self.ang = math.atan2(self.d.y, self.d.x)
    def p(self, u, v=0.0, z=0.0):
        return self.a + self.d * u + self.n * v + Vector((0, 0, z))
    def box(self, mb, u0, u1, z0, z1, m, v=0.0, dv=0.07, rot=0.0):
        mb.box(tuple(self.p((u0 + u1) / 2, v, (z0 + z1) / 2)), (u1 - u0, dv, z1 - z0), m, rot_z=self.ang, rot_y=rot)

def _closed(mb, faces):
    bmesh.ops.recalc_face_normals(mb.bm, faces=faces)

def vidrio_con_agujero(mb, seg, u0, u1, z0, z1, uc, zc, r, m, t=0.006, k=10):
    """Vidrio rectangular con perforación circular real (ventanilla para hablar)."""
    mi = mb._mi(m); bm = mb.bm
    esq = [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]
    B = []
    for i in range(4):
        (ua, za), (ub, zb) = esq[i], esq[(i + 1) % 4]
        for j in range(k):
            s = j / k
            B.append((ua + (ub - ua) * s, za + (zb - za) * s))
    C = [(uc + r * math.cos(math.atan2(z - zc, u - uc)), zc + r * math.sin(math.atan2(z - zc, u - uc))) for (u, z) in B]
    N = len(B)
    L = {}
    for key, pts, v in (("bf", B, t/2), ("cf", C, t/2), ("bb", B, -t/2), ("cb", C, -t/2)):
        L[key] = [bm.verts.new(seg.p(u, v, z)) for (u, z) in pts]
    faces = []
    for A, Bk in (("bf", "cf"), ("cb", "bb"), ("bb", "bf"), ("cf", "cb")):
        for i in range(N):
            j = (i + 1) % N
            f = bm.faces.new([L[A][i], L[A][j], L[Bk][j], L[Bk][i]]); f.material_index = mi
            faces.append(f)
    _closed(mb, faces)

def aro(mb, seg, uc, zc, r0, r1, t, m, v=0.0, N=32):
    """Anillo (marco de la ventanilla circular / círculo de letrero de prohibición)."""
    mi = mb._mi(m); bm = mb.bm
    L = {}
    for key, (r, vv) in {"of": (r1, v + t/2), "if": (r0, v + t/2), "ob": (r1, v - t/2), "ib": (r0, v - t/2)}.items():
        L[key] = [bm.verts.new(seg.p(uc + r * math.cos(2*math.pi*i/N), vv, zc + r * math.sin(2*math.pi*i/N))) for i in range(N)]
    faces = []
    for A, Bk in (("of", "if"), ("ib", "ob"), ("ob", "of"), ("if", "ib")):
        for i in range(N):
            j = (i + 1) % N
            f = bm.faces.new([L[A][i], L[A][j], L[Bk][j], L[Bk][i]]); f.material_index = mi
            faces.append(f)
    _closed(mb, faces)

def texto(mb, body, center, size, m, rot_z=0.0, extrude=0.0012):
    """Texto 3D (fuente de Blender) convertido a malla. Sin rot_z mira hacia -Y y se lee hacia +X."""
    cu = bpy.data.curves.new("tmp_txt", 'FONT')
    cu.body = body; cu.size = size; cu.extrude = extrude
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.space_line = 1.0
    ob = bpy.data.objects.new("tmp_txt", cu); scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    tmp = bmesh.new(); tmp.from_mesh(me)
    mtx = Matrix.Translation(center) @ Matrix.Rotation(rot_z, 4, 'Z') @ Matrix.Rotation(math.pi/2, 4, 'X')
    bmesh.ops.transform(tmp, matrix=mtx, verts=tmp.verts)
    mi = mb._mi(m)
    vmap = {v: mb.bm.verts.new(v.co) for v in tmp.verts}
    for f in tmp.faces:
        try:
            nf = mb.bm.faces.new([vmap[v] for v in f.verts]); nf.material_index = mi
        except ValueError:
            pass
    tmp.free(); bpy.data.meshes.remove(me)

def letrero_prohibido(mb, seg, uc, zc, v, titulo, icono="cigarrillo"):
    """Letrero A4 'PROHIBIDO ...' pegado a una cara (mira hacia +v)."""
    seg.box(mb, uc - 0.10, uc + 0.10, zc - 0.14, zc + 0.14, M["letrero"], v=v, dv=0.003)
    seg.box(mb, uc - 0.095, uc + 0.095, zc + 0.07, zc + 0.135, M["rojo"], v=v + 0.0025, dv=0.002)
    texto(mb, titulo, tuple(seg.p(uc, v + 0.0045, zc + 0.102)), 0.022, M["letrero"], rot_z=seg.ang + math.pi)
    cz = zc - 0.035
    if icono == "cigarrillo":
        seg.box(mb, uc - 0.045, uc + 0.035, cz - 0.006, cz + 0.006, M["plastico_negro"], v=v + 0.003, dv=0.002)
        seg.box(mb, uc + 0.036, uc + 0.048, cz - 0.006, cz + 0.006, M["rojo"], v=v + 0.003, dv=0.002)
    else:   # hamburguesa / comida
        seg.box(mb, uc - 0.035, uc + 0.035, cz + 0.004, cz + 0.020, M["plastico_negro"], v=v + 0.003, dv=0.002)
        seg.box(mb, uc - 0.035, uc + 0.035, cz - 0.020, cz - 0.004, M["plastico_negro"], v=v + 0.003, dv=0.002)
    aro(mb, seg, uc, cz, 0.058, 0.072, 0.002, M["rojo"], v=v + 0.0035)
    seg.box(mb, uc - 0.062, uc + 0.062, cz - 0.007, cz + 0.007, M["rojo"], v=v + 0.0045, dv=0.002, rot=math.radians(45))



# ---------- assets de la oficina (origen en la base, contra el muro, frente hacia -Y)
def hoja_oficina(mb, W=0.88, H=2.10, t=0.04):
    """Hoja de la puerta de la oficina. Origen = eje de bisagras; la hoja va hacia +X."""
    pn = M["perfil_negro"]
    for x0, x1 in ((0, 0.045), (W - 0.045, W)):
        mb.box(((x0 + x1)/2, 0, H/2), (x1 - x0, t, H), pn)
    for z0, z1 in ((0, 0.08), (0.98, 1.08), (H - 0.045, H)):
        mb.box((W/2, 0, (z0 + z1)/2), (W - 0.09, t, z1 - z0), pn)
    mb.box((W/2, 0, 0.53), (W - 0.09, 0.018, 0.90), M["madera_clara"])
    mb.box((W/2, 0, (1.08 + H - 0.045)/2), (W - 0.09, 0.006, H - 0.045 - 1.08), M["vidrio"])
    for s in (-1, 1):                                                                       # pomos
        mb.cyl((W - 0.07, s*(t/2 + 0.012), 1.03), 0.026, 0.024, M["aluminio"], 16, 'Y')
        mb.ellipsoid((W - 0.07, s*(t/2 + 0.045), 1.03), (0.058, 0.04, 0.058), M["aluminio"])
    for z in (0.25, 1.05, 1.85):                                                            # bisagras
        mb.box((0.0, 0, z), (0.012, t + 0.004, 0.10), M["aluminio"])
make_asset("SM_Puerta_Oficina_Hoja", hoja_oficina)

def gabinete_aereo(mb, W=1.30, D=0.35, H=0.60):
    """Gabinete aéreo: módulo izquierdo negro + 3 puertas de madera (como en la foto)."""
    mb.box((0, -(D - 0.02)/2, H/2), (W, D - 0.02, H), M["madera_clara"])
    wl = W * 0.24
    mb.box((-W/2 + wl/2, -D + 0.01, H/2), (wl - 0.004, 0.02, H - 0.006), M["plastico_negro"])
    mb.box((-W/2 + wl/2, -(D - 0.02)/2, H/2), (wl, D - 0.02, H + 0.002), M["plastico_negro"])
    dw = (W - wl) / 3
    for k in range(3):
        cx = -W/2 + wl + dw*k + dw/2
        mb.box((cx, -D + 0.01, H/2), (dw - 0.006, 0.02, H - 0.006), M["madera_clara"])
        mb.box((cx, -D - 0.008, 0.07), (0.11, 0.016, 0.014), M["aluminio"])
        mb.box((cx + 0.11, -D - 0.002, 0.04), (0.04, 0.004, 0.02), M["letrero"])          # etiqueta de inventario
make_asset("SM_Gabinete_Aereo", gabinete_aereo)

def archivador(mb, W=0.47, D=0.55, H=1.32):
    mb.box((0, -D/2, H/2), (W, D, H), M["madera_clara"])
    mb.box((-W/2 + 0.009, -D/2, H/2), (0.018, D + 0.002, H + 0.002), M["plastico_negro"])
    for k in range(4):
        z = 0.05 + k * (H - 0.06) / 4 + (H - 0.06) / 8
        mb.box((0, -D - 0.006, z), (W - 0.02, 0.012, (H - 0.06)/4 - 0.012), M["madera_clara"])
        mb.box((0, -D - 0.018, z + 0.08), (0.12, 0.014, 0.014), M["aluminio"])
make_asset("SM_Archivador", archivador)

def impresora(mb):
    mb.box((0, 0, 0.12), (0.42, 0.38, 0.24), M["gris_claro"])
    mb.box((0, -0.02, 0.245), (0.40, 0.30, 0.012), M["plastico_negro"])
    mb.box((0, -0.24, 0.06), (0.26, 0.12, 0.012), M["gris_claro"], rot_x=math.radians(-8))
    mb.box((0.15, -0.191, 0.20), (0.08, 0.004, 0.03), M["pantalla_on"])
make_asset("SM_Impresora", impresora)



# ================================================================== COLECCIONES
def coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    return c

C_ASSETS = coll("ASSETS (prototipos)")
C_PISO = coll("PISO")
C_MUROS = coll("Muros y puertas", C_PISO)
C_PASILLO = coll("Pasillo", C_PISO)
C_NAV = coll("Navegacion NPC (puntos para Unity)", C_PISO)

def registrar_assets():
    for n, me in assets.items():
        if n in bpy.data.objects:
            continue
        ob = bpy.data.objects.new(n, me)
        ob.location = (-4.0 - 2.0 * (len(C_ASSETS.objects) // 14), 1.0 + (len(C_ASSETS.objects) % 14) * 1.3, 0)
        C_ASSETS.objects.link(ob)
        try: ob.asset_mark()
        except Exception: pass

def mesh_from(name, fn):
    mb = MeshBuilder(name)
    fn(mb)
    return mb.build()

def shell(name, fn, col):
    ob = bpy.data.objects.new(name, mesh_from(name, fn))
    col.objects.link(ob)
    return ob

def put(asset, loc, rz=0.0, name=None, col=None, scale=None, parent=None):
    me = assets[asset] if isinstance(asset, str) else asset
    ob = bpy.data.objects.new(name or (asset if isinstance(asset, str) else me.name), me)
    ob.location = loc; ob.rotation_euler = (0, 0, rz)
    if scale: ob.scale = scale
    if parent: ob.parent = parent
    (col or C_PISO).objects.link(ob)
    return ob

def empty(name, loc, col=None, tipo='SINGLE_ARROW', size=0.4, rz=0.0):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_type = tipo; ob.empty_display_size = size
    ob.location = loc; ob.rotation_euler = (0, 0, rz)
    (col or C_NAV).objects.link(ob)
    return ob


# ================================================================== PLANO DIGITAL (plano_digital.json / .svg)
# Unidades del plano: px (origen arriba-izquierda, y hacia abajo, norte arriba).
# Escala elegida: 0.026 m/px -> el pasillo (153 px) mide ~4.0 m, igual que en la versión anterior.
# Ejes de muros = centro de los trazos del SVG. Blender: X = este, Y = norte.
S = 0.026
PX0, PY0 = 65.5, 816.5            # esquina SO del edificio (ejes de muro)
RH = 2.70
T = 0.15
def X(px): return (px - PX0) * S
def Y(py): return (PY0 - py) * S
def P(px, py): return (X(px), Y(py))

# ---------- muros (ejes) -------------------------------------------------------------
WALLS = {}
# Vanos con vidrio que dan al vacío en las plantas 1-3 (sin interiores ni exterior modelado).
# Cada entrada: (orientación 'h'|'v', u0, u1, coordenada del muro, z0, z1). Se cubren con cortinas oscuras.
CORTINAS = []
def add_wall(wid, a, b, ext=True):
    WALLS[wid] = dict(a=P(*a), b=P(*b), ops=[], ext=ext)

add_wall("N_oeste",     (65.5, 361.5), (625.5, 361.5))     # pasillo norte: exterior + sur de G406 / bodegas
add_wall("N_este",      (747.5, 361.5), (1050.5, 361.5))   # sur de G401 / norte de baños
add_wall("Oeste",       (65.5, 361.5), (65.5, 816.5))
add_wall("Este",        (1050.5, 361.5), (1050.5, 816.5))
add_wall("Sur",         (65.5, 816.5), (1050.5, 816.5))    # fachada sur (ventanas aulas inferiores)
add_wall("Pasillo_Sur", (65.5, 511.5), (1050.5, 511.5))    # pasillo / aulas inferiores
add_wall("G405_G404",   (320.5, 511.5), (320.5, 816.5))
add_wall("G404_G403",   (570.5, 511.5), (570.5, 816.5))
add_wall("G403_G402",   (805.5, 511.5), (805.5, 816.5))
add_wall("G406_Norte",  (330.5, 131.5), (625.5, 131.5))
add_wall("G406_Oeste",  (330.5, 131.5), (330.5, 361.5))
add_wall("Salida_Oeste", (625.5, 131.5), (625.5, 361.5))
add_wall("Salida_Este", (747.5, 131.5), (747.5, 361.5))
add_wall("G401_Norte",  (747.5, 131.5), (1042.5, 131.5))
add_wall("G401_Este",   (1042.5, 131.5), (1042.5, 361.5))
add_wall("Monster_Este", (170.5, 361.5), (170.5, 511.5))
add_wall("Bodegas_Sur", (170.5, 446.5), (480.5, 446.5))
add_wall("Bodega1_2",   (325.5, 361.5), (325.5, 446.5))
add_wall("Bodega2_Este", (480.5, 361.5), (480.5, 446.5))
add_wall("Banos_Oeste", (940.5, 361.5), (940.5, 511.5))
add_wall("Banos_Div",   (940.5, 436.5), (1050.5, 436.5))
add_wall("Pared_Pasillo", (891.0, 407.0), (891.0, 472.0))   # pared libre en medio del pasillo
WALLS["Pared_Pasillo"]["libre"] = True

def wall_info(wid):
    w = WALLS[wid]
    (ax, ay), (bx, by) = w["a"], w["b"]
    horiz = abs(ay - by) < 1e-6
    return horiz, (ay if horiz else ax)

# ---------- puertas (según "doors" del plano) ------------------------------------------
# El plano dibuja los arcos exagerados (80 px ≈ 2 m); se usan hojas reales (0.95 m aulas/bodegas/oficina,
# 0.70 m baños) con la bisagra en el extremo indicado del vano y el mismo sentido de apertura.
DIR = {"norte": (0, 1), "sur": (0, -1), "este": (1, 0), "oeste": (-1, 0)}
DOORS = []

def door(did, wid, gap, hinge, swing, W, base, ang, espacio_xy, rotulo, col):
    """gap: (p0, p1) en px a lo largo del muro. espacio_xy: centro (px) del espacio al que pertenece."""
    horiz, c = wall_info(wid)
    conv = X if horiz else Y
    g = sorted((conv(gap[0]), conv(gap[1])))
    if horiz:
        h_end, inward = (g[1], -1) if hinge == "este" else (g[0], 1)
    else:
        h_end, inward = (g[1], -1) if hinge == "norte" else (g[0], 1)
    hinge_u = h_end + inward * 0.15
    cu = hinge_u + inward * W/2
    WALLS[wid]["ops"].append((cu - W/2, cu + W/2, 0.0, (2.16 if W > 0.8 else 2.10), "puerta"))
    center = (cu, c) if horiz else (c, cu)
    hinge_dir = ((-inward, 0) if horiz else (0, -inward))
    sw = DIR[swing]
    a, b = -sw[0], -sw[1]                       # Y local = -apertura
    xl = (b, -a)
    lado = 1 if hinge_dir[0]*xl[0] + hinge_dir[1]*xl[1] > 0 else -1
    rz = math.atan2(-a, b)
    asset = base + ("_Der" if lado > 0 else "")
    # lado del pasillo = desde el centro del espacio hacia el muro
    ex, ey = P(*espacio_xy)
    if horiz:
        pas = (0, 1 if c > ey else -1)
    else:
        pas = (1 if c > ex else -1, 0)
    ob = put(asset, (center[0], center[1], 0), rz, f"Puerta_{did}", col)
    if base == "SM_Puerta_Verde" and ang != 70:
        pass
    d = dict(id=did, centro=center, pasillo=pas, W=W, rotulo=rotulo, wid=wid, obj=ob)
    DOORS.append(d)
    return d

# ---------- herramientas de muro --------------------------------------------------------
def build_wall(mb, w, m_):
    (ax, ay), (bx, by) = w["a"], w["b"]
    horiz = abs(ay - by) < 1e-6
    lo, hi = (min(ax, bx), max(ax, bx)) if horiz else (min(ay, by), max(ay, by))
    # esquinas sin caras coplanares: los muros E-O entran casi T/2 en el cruce, los N-S terminan justo antes
    # (evita manchas negras en el render y parpadeo en Unity)
    if not w.get("libre"):
        e = T/2 - 0.002
        if horiz: lo -= e; hi += e
        else:     lo += e; hi -= e
    c = ay if horiz else ax
    top = RH - (0.002 if horiz else 0.0)
    def B(u0, u1, z0, z1, mm=m_, t=T):
        z1 = min(z1, top)
        if u1 - u0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if horiz: mb.box(((u0+u1)/2, c, (z0+z1)/2), (u1-u0, t, z1-z0), mm)
        else:     mb.box((c, (u0+u1)/2, (z0+z1)/2), (t, u1-u0, z1-z0), mm)
    cur = lo
    for (o0, o1, z0, z1, kind) in sorted(w["ops"]):
        B(cur, o0, 0, RH); B(o0, o1, 0, z0); B(o0, o1, z1, RH)
        if kind == "ventana":
            f = 0.05
            B(o0, o1, z0, z0 + f, M["pared_blanca"], 0.09); B(o0, o1, z1 - f, z1, M["pared_blanca"], 0.09)
            B(o0, o0 + f, z0, z1, M["pared_blanca"], 0.09); B(o1 - f, o1, z0, z1, M["pared_blanca"], 0.09)
            B((o0+o1)/2 - 0.025, (o0+o1)/2 + 0.025, z0, z1, M["pared_blanca"], 0.09)
            B(o0 + f, o1 - f, z0 + f, z1 - f, M["vidrio"], 0.006)
        elif kind == "ventana_hall":
            f = 0.05
            B(o0, o1, z0, z0 + f, M["perfil_negro"], 0.09); B(o0, o1, z1 - f, z1, M["perfil_negro"], 0.09)
            B(o0, o0 + f, z0, z1, M["perfil_negro"], 0.09); B(o1 - f, o1, z0, z1, M["perfil_negro"], 0.09)
            n_m = max(1, round((o1 - o0) / 1.45))
            for k in range(1, n_m):
                um = o0 + k * (o1 - o0) / n_m
                B(um - 0.022, um + 0.022, z0, z1, M["perfil_negro"], 0.09)
            B(o0 + f, o1 - f, z0 + f, z1 - f, M["vidrio_oscuro"], 0.008)
            CORTINAS.append(("h" if horiz else "v", o0 + f, o1 - f, c, z0 + f, min(z1, top) - f))
        cur = o1
    B(cur, hi, 0, RH)

def rect_floor(mb, x0, y0, x1, y1, m="piso", juntas=True):
    mb.box(((x0+x1)/2, (y0+y1)/2, -0.01), (x1-x0, y1-y0, 0.02), M[m])
    if juntas:
        k = math.floor(x0 / 0.5) + 1
        while k * 0.5 < x1:
            mb.box((k*0.5, (y0+y1)/2, 0.0005), (0.006, y1-y0, 0.001), M["zocalo"]); k += 1
        k = math.floor(y0 / 0.5) + 1
        while k * 0.5 < y1:
            mb.box(((x0+x1)/2, k*0.5, 0.0005), (x1-x0, 0.006, 0.001), M["zocalo"]); k += 1

def rect_ceil(mb, x0, y0, x1, y1, grid=True):
    mb.box(((x0+x1)/2, (y0+y1)/2, RH + 0.01), (x1-x0, y1-y0, 0.02), M["cielo"])
    if grid:
        k = math.floor(x0 / 0.6) + 1
        while k * 0.6 < x1:
            mb.box((k*0.6, (y0+y1)/2, RH - 0.005), (0.024, y1-y0, 0.01), M["perfil"]); k += 1
        k = math.floor(y0 / 0.6) + 1
        while k * 0.6 < y1:
            mb.box(((x0+x1)/2, k*0.6, RH - 0.005), (x1-x0, 0.024, 0.01), M["perfil"]); k += 1

def interior(x0, y0, x1, y1):
    """rectángulo interior (caras de muro) a partir de ejes en px."""
    return X(x0) + T/2, Y(y1) + T/2, X(x1) - T/2, Y(y0) - T/2

def zocalo_perimetro(mb, ix0, iy0, ix1, iy1, m="zocalo", h=0.10):
    mb.box(((ix0+ix1)/2, iy0 + 0.006, h/2), (ix1-ix0, 0.012, h), M[m])
    mb.box(((ix0+ix1)/2, iy1 - 0.006, h/2), (ix1-ix0, 0.012, h), M[m])
    mb.box((ix0 + 0.006, (iy0+iy1)/2, h/2), (0.012, iy1-iy0, h), M[m])
    mb.box((ix1 - 0.006, (iy0+iy1)/2, h/2), (0.012, iy1-iy0, h), M[m])

LUCES = []          # (x, y, sx, sy, energía) para el render en Blender

def placa(mb, x, y, z, facing, txt, w=0.42, h=0.16, size=0.075):
    """Rótulo blanco con texto (código de aula, etc.) mirando hacia 'facing'."""
    rz = math.atan2(facing[1], facing[0]) + math.pi/2
    fx, fy = facing
    mb.box((x + fx*0.004, y + fy*0.004, z), (w + 0.03, 0.008, h + 0.03), M["gris_claro"], rot_z=rz)
    mb.box((x + fx*0.009, y + fy*0.009, z), (w, 0.004, h), M["letrero"], rot_z=rz)
    texto(mb, txt, (x + fx*0.0125, y + fy*0.0125, z), size, M["plastico_negro"], rot_z=rz)


# ================================================================== AULAS (mismo mobiliario y equipos; distribución adaptada al tamaño)
MESA_W, MESA_D = 2.40, 0.60
PUESTOS_POR_MESA = 3
PASO_PUESTO = MESA_W / PUESTOS_POR_MESA
PUERTA_W = 0.95
total_puestos = 0

AULAS = [   # ejes en px (x0, y0, x1, y1), frente = orientación hacia donde miran los estudiantes (N, E, O)
    dict(id="G405", ejes=(65.5, 511.5, 320.5, 816.5),  frente="N", muro="Pasillo_Sur", gap=(239, 319), hinge="este"),
    dict(id="G404", ejes=(320.5, 511.5, 570.5, 816.5), frente="N", muro="Pasillo_Sur", gap=(319, 399), hinge="oeste"),
    dict(id="G403", ejes=(570.5, 511.5, 805.5, 816.5), frente="N", muro="Pasillo_Sur", gap=(724, 804), hinge="este"),
    dict(id="G402", ejes=(805.5, 511.5, 1050.5, 816.5), frente="N", muro="Pasillo_Sur", gap=(804, 884), hinge="oeste"),
    dict(id="G406", ejes=(330.5, 131.5, 625.5, 361.5), frente="E", muro="N_oeste", gap=(544, 624), hinge="este"),
    dict(id="G401", ejes=(747.5, 131.5, 1042.5, 361.5), frente="O", muro="N_este", gap=(749, 829), hinge="oeste"),
]
MURO_FONDO = {"G405": "Sur", "G404": "Sur", "G403": "Sur", "G402": "Sur", "G406": "G406_Norte", "G401": "G401_Norte"}

def piso_aula_fn(RW, RL):
    def fn(mb):
        mb.box((RW/2, RL/2, -0.01), (RW, RL, 0.02), M["piso"])
        i = 1
        while i*0.5 < RW:
            mb.box((i*0.5, RL/2, 0.0005), (0.006, RL, 0.001), M["zocalo"]); i += 1
        j = 1
        while j*0.5 < RL:
            mb.box((RW/2, j*0.5, 0.0005), (RW, 0.006, 0.001), M["zocalo"]); j += 1
        mb.box((RW/2, (RL - 0.5)/2, 0.001), (0.5, RL - 0.5, 0.002), M["piso_franja"])
        for (x, y, sx, sy) in ((RW/2, 0.006, RW, 0.012), (RW/2, RL - 0.006, RW, 0.012),
                               (0.006, RL/2, 0.012, RL), (RW - 0.006, RL/2, 0.012, RL)):
            mb.box((x, y, 0.05), (sx, sy, 0.10), M["zocalo"])
    return fn

def cielo_aula_fn(RW, RL):
    def fn(mb):
        mb.box((RW/2, RL/2, RH + 0.01), (RW, RL, 0.02), M["cielo"])
        for i in range(int(RW/0.6) + 1):
            mb.box((i*0.6 + 0.2, RL/2, RH - 0.005), (0.024, RL, 0.01), M["perfil"])
        for j in range(int(RL/0.6) + 1):
            mb.box((RW/2, j*0.6 + 0.1, RH - 0.005), (RW, 0.024, 0.01), M["perfil"])
    return fn

def filas_para(RL):
    """Elige la distribución de filas que más puestos da sin invadir la zona del docente (1.85 m)."""
    mejor = None
    for y1, paso in ((1.0, 1.4), (0.85, 1.25)):
        n = int((RL - 1.85 - MESA_D - y1) / paso) + 1
        if mejor is None or n > mejor[0]:
            mejor = (n, y1, paso)
    return mejor

def build_aula(cfg):
    global total_puestos
    aid = cfg["id"]
    ix0, iy0, ix1, iy1 = interior(*cfg["ejes"])
    W_w, H_w = ix1 - ix0, iy1 - iy0
    fr = cfg["frente"]       # "N", "S", "E", "O" (hacia dónde miran los estudiantes)
    norte = fr == "N"
    lateral = fr in ("E", "O")
    RW, RL = (H_w, W_w) if lateral else (W_w, H_w)

    C_A = coll(f"AULA_{aid}", C_PISO)
    cs = {k: coll(f"{aid}_{k}", C_A) for k in ("Estructura", "Mobiliario", "Equipos", "Techo")}
    root = bpy.data.objects.new(f"AULA_{aid}", None)
    root.empty_display_type = 'PLAIN_AXES'; root.empty_display_size = 0.6
    if fr == "N":
        root.location = (ix0, iy0, 0); root.rotation_euler = (0, 0, 0)
    elif fr == "S":
        root.location = (ix1, iy1, 0); root.rotation_euler = (0, 0, math.pi)
    elif fr == "E":
        root.location = (ix0, iy1, 0); root.rotation_euler = (0, 0, -math.pi/2)
    else:  # "O"
        root.location = (ix1, iy0, 0); root.rotation_euler = (0, 0, math.pi/2)
    C_A.objects.link(root)

    def L2W_pt(lx, ly):
        if fr == "N": return (ix0 + lx, iy0 + ly)
        if fr == "S": return (ix1 - lx, iy1 - ly)
        if fr == "E": return (ix0 + ly, iy1 - lx)
        return (ix1 - ly, iy0 + lx)   # "O"

    def W2L_x(wx):
        return wx - ix0 if norte else ix1 - wx

    def p(me, loc, rz=0.0, c="Mobiliario", name=None, scale=None):
        return put(me, loc, rz, f"{aid}_{name}", cs[c], scale, root)

    # puerta (en el muro del pasillo, según el plano)
    cx = (cfg["ejes"][0] + cfg["ejes"][2]) / 2; cy = (cfg["ejes"][1] + cfg["ejes"][3]) / 2
    door_swing = "sur" if cfg["muro"] == "Pasillo_Sur" else "norte"
    d = door(aid, cfg["muro"], cfg["gap"], cfg["hinge"], door_swing, PUERTA_W, "SM_Puerta_Verde", 70,
             (cx, cy), aid, cs["Estructura"])

    # ventanas: aulas sur -> fachada sur con persianas; G406/G401 -> ventanales vidrio oscuro al hall Planta 4
    if not lateral:
        n_v = max(1, round((RW - 0.5) / 1.55)); paso_v = (RW - 0.5) / n_v
        for k in range(n_v):
            l0, l1 = 0.25 + k*paso_v + 0.04, 0.25 + (k+1)*paso_v - 0.04
            w0, w1 = sorted((L2W_pt(l0, 0)[0], L2W_pt(l1, 0)[0]))
            WALLS[MURO_FONDO[aid]]["ops"].append((w0, w1, 0.9, 2.5, "ventana"))
            p("SM_Persiana", ((l0 + l1)/2, 0.02, 0.92), -math.pi/2, "Estructura", "Persiana", (1, (l1 - l0) / 1.50, 1))
    else:
        # Ventanales hacia la galería sur de Planta 4 (muro norte de G406 y G401, dejando pilar sólido junto a G-400)
        if fr == "E":  # G406: dejar pilar sólido en el extremo este junto a puerta G-400
            v_spans = ((ix0 + 0.35, ix0 + W_w*0.44), (ix0 + W_w*0.52, ix1 - 0.80))
        else:          # G401: dejar pilar sólido en el extremo oeste para rótulo LABORATORIOS G401-G406
            v_spans = ((ix0 + 0.80, ix0 + W_w*0.48), (ix0 + W_w*0.56, ix1 - 0.35))
        for v0, v1 in v_spans:
            WALLS[MURO_FONDO[aid]]["ops"].append((v0, v1, 0.95, 2.50, "ventana_hall"))

    p(mesh_from(f"{aid}_Piso", piso_aula_fn(RW, RL)), (0, 0, 0), c="Estructura", name="Piso")
    p(mesh_from(f"{aid}_CieloRaso", cielo_aula_fn(RW, RL)), (0, 0, 0), c="Techo", name="CieloRaso")
    nx, ny = max(2, round(RW / 2.2)), max(2, round(RL / 2.2))
    for i in range(nx):
        for j in range(ny):
            lx, ly = (i + 0.5) * RW / nx, (j + 0.5) * RL / ny
            p("SM_Luminaria_60x120", (lx, ly, RH), c="Techo", name="Luminaria")
            wx_l, wy_l = L2W_pt(lx, ly)
            LUCES.append((wx_l, wy_l, 0.6 if lateral else 1.2, 1.2 if lateral else 0.6, 70))

    # frente: pizarras, proyector, docente (lado libre = opuesto a la puerta)
    if not lateral:
        dc = W2L_x(d["centro"][0])
        puerta_izq = dc < RW / 2
        if puerta_izq:
            lib0, lib1 = dc + PUERTA_W/2 + 0.12, RW - 0.35
        else:
            lib0, lib1 = 0.35, dc - PUERTA_W/2 - 0.12
    else:
        # En G406 (E) la puerta está en esquina SE (lx=RW, derecha local) -> puerta_izq=False (docente a la izq./norte)
        # En G401 (O) la puerta está en esquina SO (lx=0, izquierda local) -> puerta_izq=True (docente a la der./norte)
        puerta_izq = (fr == "O")
        lib0, lib1 = (0.85, RW - 0.35) if puerta_izq else (0.35, RW - 0.85)

    piz_cx = (lib0 + lib1) / 2
    piz_s = min(1.0, (lib1 - lib0) / 3.66)
    for sgn, nm in ((-1, "Pizarra_A"), (1, "Pizarra_B")):
        p("SM_Pizarra_180x120", (piz_cx + sgn * 0.91 * piz_s, RL - 0.01, 0.95), math.pi, "Estructura", nm, (piz_s, 1, 1))
    p("SM_Proyector_Techo", (piz_cx, RL * 0.55, RH), c="Techo", name="Proyector")
    doc_cy = RL - 0.95
    doc_cx = RW - 1.42 if puerta_izq else 1.42
    p("SM_Mesa_180x60", (doc_cx, doc_cy, 0), math.pi, name="Mesa_Docente")
    p("SM_CPU_Torre", (RW - 0.20 if puerta_izq else 0.20, RL - 0.75, 0), math.pi, "Equipos", "CPU_Servidor")

    def estacion(x, y_front, tag, screen_on=False, flip=False):
        s = -1 if flip else 1
        rz = math.pi if flip else 0.0
        mon = "SM_Monitor_22_Encendido" if screen_on else "SM_Monitor_22"
        p(mon, (x - 0.05*s, y_front + s*0.40, 0.75), rz, "Equipos", f"Monitor_{tag}")
        p("SM_CPU_Torre", (x + 0.33*s, y_front + s*0.36, 0.75), rz, "Equipos", f"CPU_{tag}")
        p("SM_Teclado", (x - 0.05*s, y_front + s*0.14, 0.75), rz, "Equipos", f"Teclado_{tag}")
        p("SM_Mouse", (x + 0.22*s, y_front + s*0.14, 0.75), rz, "Equipos", f"Mouse_{tag}")
        p("SM_Silla", (x - 0.05*s, y_front - s*0.30, 0), rz, "Mobiliario", f"Silla_{tag}")

    n_f, y1, paso = filas_para(RL)
    cols = (("Izq", 0.01 + MESA_W/2), ("Der", RW - 0.01 - MESA_W/2))
    for r in range(n_f):
        yf = y1 + r * paso
        for lado, mx in cols:
            p("SM_Mesa_240x60", (mx, yf + MESA_D/2, 0), 0, name=f"Mesa_F{r+1}_{lado}")
            for k in range(PUESTOS_POR_MESA):
                centro = mx + (k - (PUESTOS_POR_MESA - 1)/2) * PASO_PUESTO
                estacion(centro - 0.06, yf, f"F{r+1}_{lado}_P{k+1}", screen_on=(r == 1 and lado == "Izq" and k == 1))
                total_puestos += 1
    estacion(doc_cx + 0.06, doc_cy + 0.30, "Docente", flip=True)
    cfg.update(RW=RW, RL=RL, filas=n_f, door=d, interior=(ix0, iy0, ix1, iy1))
    print(f"Aula {aid}: {RW:.2f} x {RL:.2f} m, {n_f} filas, {n_f*6} puestos")

for cfg in AULAS:
    build_aula(cfg)


# ================================================================== OFICINA MONSTER
C_MON = coll("OFICINA_MONSTER", C_PISO)
MON = interior(65.5, 361.5, 170.5, 511.5)
door("Oficina_Monster", "Monster_Este", (435, 500), "sur", "este", PUERTA_W, "SM_Puerta_Verde", 70,
     (118, 436), "OFICINA\nMONSTER", C_MON)
def monster_cascara(mb):
    rect_floor(mb, *MON); zocalo_perimetro(mb, *MON)
shell("Monster_Piso", monster_cascara, C_MON)
shell("Monster_Techo", lambda mb: rect_ceil(mb, *MON), C_MON)
mx0, my0, mx1, my1 = MON
put("SM_Luminaria_60x120", ((mx0+mx1)/2, (my0+my1)/2, RH), 0, "Monster_Luminaria", C_MON)
LUCES.append(((mx0+mx1)/2, (my0+my1)/2, 0.6, 1.2, 60))
yfm = my1 - 0.02 - 0.60                                                     # escritorio contra el muro norte
put("SM_Mesa_180x60", ((mx0+mx1)/2, yfm + 0.30, 0), 0, "Monster_Escritorio", C_MON)
for tag, xx in (("1", (mx0+mx1)/2 - 0.40), ("2", (mx0+mx1)/2 + 0.45)):
    put("SM_Monitor_22_Encendido" if tag == "1" else "SM_Monitor_22", (xx - 0.05, yfm + 0.40, 0.75), 0, f"Monster_Monitor_{tag}", C_MON)
    put("SM_Teclado", (xx - 0.05, yfm + 0.14, 0.75), 0, f"Monster_Teclado_{tag}", C_MON)
    put("SM_Mouse", (xx + 0.22, yfm + 0.14, 0.75), 0, f"Monster_Mouse_{tag}", C_MON)
    put("SM_Silla", (xx - 0.05, yfm - 0.32, 0), math.radians(6), f"Monster_Silla_{tag}", C_MON)
put("SM_CPU_Torre", (mx1 - 0.25, yfm + 0.36, 0), 0, "Monster_CPU", C_MON)
put("SM_Gabinete_Aereo", ((mx0+mx1)/2, my1 - 0.01, 1.55), 0, "Monster_Gabinete_Aereo", C_MON)
put("SM_Archivador", (mx0 + 0.01, my0 + 0.35, 0), math.pi/2, "Monster_Archivador_1", C_MON)
put("SM_Archivador", (mx0 + 0.01, my0 + 0.85, 0), math.pi/2, "Monster_Archivador_2", C_MON)
put("SM_Impresora", (mx0 + 0.29, my0 + 0.60, 1.32), math.pi/2, "Monster_Impresora", C_MON)


# ================================================================== BODEGAS 1 y 2
C_BOD = coll("BODEGAS", C_PISO)
BOD = {"Bodega_1": (interior(170.5, 361.5, 325.5, 446.5), (274, 324), "este", (248, 405)),
       "Bodega_2": (interior(325.5, 361.5, 480.5, 446.5), (324, 384), "oeste", (403, 405))}
for nombre, (R, gap, hinge, cxy) in BOD.items():
    door(nombre, "Bodegas_Sur", gap, hinge, "norte", PUERTA_W, "SM_Puerta_Verde", 70, cxy,
         nombre.replace("_", " ").upper(), C_BOD)
    shell(f"{nombre}_Piso", lambda mb, R=R: (rect_floor(mb, *R), zocalo_perimetro(mb, *R)), C_BOD)
    shell(f"{nombre}_Techo", lambda mb, R=R: rect_ceil(mb, *R), C_BOD)
    put("SM_Luminaria_60x120", ((R[0]+R[2])/2, (R[1]+R[3])/2, RH), math.pi/2, f"{nombre}_Luminaria", C_BOD)
    LUCES.append(((R[0]+R[2])/2, (R[1]+R[3])/2, 1.2, 0.6, 50))
# Bodega 1: archivo (archivadores al fondo) + sillas apiladas; la puerta queda libre al este
b0, c0, b1, c1 = BOD["Bodega_1"][0]
for k in range(4):
    put("SM_Archivador", (b0 + 0.30 + k*0.50, c1 - 0.01, 0), 0, f"Bodega_1_Archivador_{k+1}", C_BOD)
put("SM_Gabinete_Aereo", (b0 + 0.02, (c0+c1)/2 - 0.15, 1.40), math.pi/2, "Bodega_1_Gabinete", C_BOD)
for k in range(6):
    put("SM_Silla", (b0 + 0.35, c0 + 0.40, k*0.07), math.pi/2, f"Bodega_1_Silla_Apilada_{k+1}", C_BOD)
put("SM_Mesa_180x60", (b0 + 1.55, c0 + 0.35, 0), 0, "Bodega_1_Mesa", C_BOD)
for k in range(3):
    put("SM_CPU_Torre", (b0 + 0.95 + k*0.25, c0 + 0.35, 0.75), math.pi/2, f"Bodega_1_CPU_{k+1}", C_BOD)
# Bodega 2: equipos y mobiliario de repuesto; la puerta queda libre al oeste
b0, c0, b1, c1 = BOD["Bodega_2"][0]
put("SM_Mesa_240x60", (b1 - 1.25, c1 - 0.32, 0), 0, "Bodega_2_Mesa_1", C_BOD)
for k in range(4):
    put("SM_Monitor_22", (b1 - 2.25 + k*0.55, c1 - 0.32, 0.75), 0, f"Bodega_2_Monitor_{k+1}", C_BOD)
for k in range(5):
    put("SM_CPU_Torre", (b1 - 0.25, c0 + 0.30 + k*0.24, 0), math.pi/2, f"Bodega_2_CPU_{k+1}", C_BOD)
put("SM_Archivador", (b1 - 0.90, c0 + 0.01, 0), math.pi, "Bodega_2_Archivador", C_BOD)
for k in range(5):
    put("SM_Silla", (b1 - 1.45, c0 + 0.32, k*0.07), math.pi, f"Bodega_2_Silla_Apilada_{k+1}", C_BOD)


# ================================================================== BAÑOS (hombres arriba, mujeres abajo, según el plano)
C_BANO = coll("BANOS", C_PISO)
BH = interior(940.5, 361.5, 1050.5, 436.5)
BM = interior(940.5, 436.5, 1050.5, 511.5)
door("Bano_Hombres", "Banos_Oeste", (375, 435), "sur", "este", ANCHO_PUERTA_BANO, "SM_Puerta_Bano", 90,
     (995, 399), "BAÑO\nHOMBRES", C_BANO)
door("Bano_Mujeres", "Banos_Oeste", (435, 495), "norte", "este", ANCHO_PUERTA_BANO, "SM_Puerta_Bano", 90,
     (995, 474), "BAÑO\nMUJERES", C_BANO)
for nombre, R in (("Bano_Hombres", BH), ("Bano_Mujeres", BM)):
    def cas(mb, R=R):
        rect_floor(mb, *R, m="azulejo", juntas=False)
        x0, y0, x1, y1 = R
        for (x, y, sx, sy) in (((x0+x1)/2, y0 + 0.006, x1-x0, 0.012), ((x0+x1)/2, y1 - 0.006, x1-x0, 0.012),
                               (x0 + 0.006, (y0+y1)/2, 0.012, y1-y0), (x1 - 0.006, (y0+y1)/2, 0.012, y1-y0)):
            mb.box((x, y, 0.6), (sx, sy, 1.2), M["azulejo"])                # zócalo de azulejo
    shell(f"{nombre}_Piso", cas, C_BANO)
    shell(f"{nombre}_Techo", lambda mb, R=R: rect_ceil(mb, *R), C_BANO)
    put("SM_Luminaria_60x120", ((R[0]+R[2])/2 + 0.3, (R[1]+R[3])/2, RH), math.pi/2, f"{nombre}_Luminaria", C_BANO)
    LUCES.append(((R[0]+R[2])/2 + 0.3, (R[1]+R[3])/2, 0.6, 0.6, 45))
# hombres: lavamanos y urinario en el muro norte, inodoro contra el muro este
x0, y0, x1, y1 = BH
put("SM_Lavamanos", (x0 + 0.95, y1 - 0.012, 0), 0, "Bano_H_Lavamanos", C_BANO)
put("SM_Urinario", (x0 + 1.75, y1 - 0.012, 0), 0, "Bano_H_Urinario", C_BANO)
put("SM_Inodoro", (x1 - 0.012, (y0+y1)/2 + 0.10, 0), -math.pi/2, "Bano_H_Inodoro", C_BANO)
# mujeres: lavamanos en el muro sur, inodoro contra el muro este
x0, y0, x1, y1 = BM
put("SM_Lavamanos", (x0 + 1.05, y0 + 0.012, 0), math.pi, "Bano_M_Lavamanos", C_BANO)
put("SM_Inodoro", (x1 - 0.012, (y0+y1)/2 - 0.05, 0), -math.pi/2, "Bano_M_Inodoro", C_BANO)


# ================================================================== PARED DEL PASILLO + EXTINTOR (mira hacia la isla)
EXT_X = X(891.0) - T/2
EXT_Y = Y(440)
put("SM_Soporte_Extintor", (EXT_X, EXT_Y, 0), math.radians(-90), "Extintor_Soporte_Letrero", C_PASILLO)
put("SM_Extintor", (EXT_X - 0.012, EXT_Y, 1.02), math.radians(-90), "Extintor_Pasillo", C_PASILLO)


# ================================================================== PASILLO (piso, techo, franjas guía, flechas de evacuación, luces)
ISLA_PX = (573.0, 432.0, 722.0, 511.5)
PASILLO_RECTS_PX = [
    (170.5, 446.5, 573.0, 511.5),
    (722.0, 446.5, 940.5, 511.5),
    (480.5, 361.5, 573.0, 446.5),
    (722.0, 361.5, 940.5, 446.5),
    (573.0, 361.5, 722.0, 432.0),
    (625.5, 131.5, 747.5, 361.5),      # pasillo de salida
]
def rect_px(r):
    x0, y0, x1, y1 = r
    return X(x0), Y(y1), X(x1), Y(y0)
def pasillo_piso(mb):
    for r in PASILLO_RECTS_PX:
        rect_floor(mb, *rect_px(r))
    w = 0.5
    for (a, b) in (((480.5, 395), (935, 395)), ((175, 479), (540, 479)), ((527, 395), (527, 479)), ((686.5, 140), (686.5, 395))):
        (xa, ya), (xb, yb) = P(*a), P(*b)
        if abs(ya - yb) < 1e-6:
            mb.box(((xa+xb)/2, ya, 0.0012), (abs(xb-xa), w, 0.002), M["piso_franja"])
        else:
            mb.box((xa, (ya+yb)/2, 0.0015), (w, abs(yb-ya), 0.0022), M["piso_franja"])
shell("Pasillo_Piso", pasillo_piso, C_PASILLO)
def pasillo_techo(mb):
    for r in PASILLO_RECTS_PX:
        rect_ceil(mb, *rect_px(r))
shell("Pasillo_Techo", pasillo_techo, C_PASILLO)

FLECHAS = [(264, 480, 90), (449, 480, 90), (569, 397, 45), (624, 390, 45), (784, 430, 315),
           (844, 480, 270), (844, 393, 270), (714, 325, 0), (714, 280, 0), (714, 235, 0)]
for i, (fx, fy, hd) in enumerate(FLECHAS):
    put("SM_Flecha_Evacuacion", (X(fx), Y(fy), 0), -math.radians(hd), f"Flecha_Evacuacion_{i+1:02d}", C_PASILLO)

LUCES_PASILLO_PX = [(230, 479, 1), (330, 479, 1), (430, 479, 1), (527, 430, 0), (647, 397, 1), (770, 400, 1),
                    (770, 482, 1), (870, 440, 0), (686.5, 300, 0), (686.5, 190, 0)]
for (lx, ly, rot) in LUCES_PASILLO_PX:
    put("SM_Luminaria_60x120", (X(lx), Y(ly), RH), math.pi/2 if rot else 0.0, "Pasillo_Luminaria", C_PASILLO)
    LUCES.append((X(lx), Y(ly), 1.2 if rot else 0.6, 0.6 if rot else 1.2, 70))


# ================================================================== ISLA = OFICINA DEL LABORATORIO (pegada a la pared norte de G403)
# Mismo cubículo de aluminio negro, madera y vidrio de la versión anterior, ajustado al rectángulo "Isla" del plano.
C_OFI = coll("ISLA_OFICINA_LAB", C_PISO)
OF_X0, OF_X1 = X(ISLA_PX[0]), X(ISLA_PX[2])
OF_Y0, OF_Y1 = Y(511.5) + T/2, Y(ISLA_PX[1])
PF, PF_D = 0.05, 0.07
OF_IN = 0.04
CHAF = 0.45
Z_TR = 2.15
Z_FIJO = 1.15
Z_MOST = 1.06
PUERTA_OF_W = 0.95
XA, XB, YT = OF_X0 + OF_IN, OF_X1 - OF_IN, OF_Y1 - OF_IN
S_IZQ = Seg((XA, OF_Y0), (XA, YT - CHAF))
S_CHA = Seg((XA, YT - CHAF), (XA + CHAF, YT))
S_FRE = Seg((XA + CHAF, YT), (XB, YT))
S_DER = Seg((XB, YT), (XB, OF_Y0))
puerta_oficina = {}

def tabique(mb, seg, mods, nombre):
    tot = sum(m[0] for m in mods)
    b = [0.0]
    for m_ in mods:
        b.append(b[-1] + m_[0] * seg.L / tot)
    pn, md, vd = M["perfil_negro"], M["madera_clara"], M["vidrio"]
    seg.box(mb, 0, PF, 0, RH, pn); seg.box(mb, seg.L - PF, seg.L, 0, RH, pn)
    for i, (_, tipo, op) in enumerate(mods):
        u0, u1 = b[i], b[i + 1]
        if i > 0:
            seg.box(mb, u0 - PF/2, u0 + PF/2, 0, RH, pn)
        a = u0 + (PF if i == 0 else PF/2)
        c = u1 - (PF if i == len(mods) - 1 else PF/2)
        seg.box(mb, a, c, RH - PF, RH, pn)
        seg.box(mb, a, c, Z_TR - PF/2, Z_TR + PF/2, pn)
        seg.box(mb, a, c, Z_TR + PF/2, RH - PF, vd, dv=0.006)
        if tipo == "fijo":
            seg.box(mb, a, c, 0, 0.06, pn)
            seg.box(mb, a, c, 0.06, Z_FIJO - PF/2, md, dv=0.018)
            seg.box(mb, a, c, Z_FIJO - PF/2, Z_FIJO + PF/2, pn)
            seg.box(mb, a, c, Z_FIJO + PF/2, Z_TR - PF/2, vd, dv=0.006)
        elif tipo == "puerta":
            puerta_oficina.update(seg=seg, u0=a, u1=c, nombre=nombre)
        elif tipo == "mostrador":
            seg.box(mb, a, c, 0, 0.06, pn)
            seg.box(mb, a, c, 0.06, Z_MOST, md, dv=0.018)
            ua, ub = (u0 if i > 0 else 0.0), (u1 if i < len(mods) - 1 else seg.L)
            seg.box(mb, ua, ub, Z_MOST, Z_MOST + 0.04, md, v=0.08, dv=0.42)
            seg.box(mb, ua, ub, Z_MOST - 0.06, Z_MOST, md, v=0.285, dv=0.02)
            seg.box(mb, a, c, Z_MOST + 0.04, Z_MOST + 0.04 + PF, pn)
            g0, g1 = Z_MOST + 0.04 + PF, Z_TR - PF/2
            if op.get("ventanilla"):
                zc = 1.42; uc = (a + c) / 2; r = 0.10
                vidrio_con_agujero(mb, seg, a, c, g0, g1, uc, zc, r, vd)
                aro(mb, seg, uc, zc, r, r + 0.03, 0.03, pn)
            else:
                seg.box(mb, a, c, g0, g1, vd, dv=0.006)
            if op.get("letreros"):
                um = (a + c) / 2
                letrero_prohibido(mb, seg, um - 0.13, 0.72, 0.0115, "PROHIBIDO\nFUMAR", "cigarrillo")
                letrero_prohibido(mb, seg, um + 0.13, 0.72, 0.0115, "PROHIBIDO\nCOMER", "comida")

def oficina_tabiques(mb):
    lp = PUERTA_OF_W / (S_IZQ.L - PUERTA_OF_W)
    tabique(mb, S_IZQ, [(lp, "puerta", {}), (1.0, "fijo", {})], "izq")
    tabique(mb, S_CHA, [(1.0, "fijo", {})], "chaflan")
    tabique(mb, S_FRE, [(1.0, "mostrador", {"ventanilla": True}),
                        (1.0, "mostrador", {"ventanilla": True, "letreros": True}),
                        (1.0, "mostrador", {})], "frente")
    tabique(mb, S_DER, [(1.0, "fijo", {}), (1.0, "fijo", {})], "der")
shell("Isla_Tabiques_Vidrio", oficina_tabiques, C_OFI)

def oficina_cascara(mb):
    rect_floor(mb, OF_X0, OF_Y0 - T/2, OF_X1, OF_Y1)
    mb.box(((XA + XB)/2, OF_Y0 + 0.005, RH/2), (XB - XA, 0.01, RH), M["pared_blanca"])
    mb.box(((XA + XB)/2, OF_Y0 + 0.012, 0.05), (XB - XA, 0.012, 0.10), M["zocalo_verde"])
shell("Isla_Piso_Muro", oficina_cascara, C_OFI)
shell("Isla_Techo", lambda mb: rect_ceil(mb, OF_X0, OF_Y0 - T/2, OF_X1, OF_Y1), C_OFI)

sp = puerta_oficina["seg"]
hinge = sp.p(puerta_oficina["u0"] + 0.01, 0, 0.0)
put("SM_Puerta_Oficina_Hoja", tuple(hinge), sp.ang - math.radians(80), "Isla_Puerta_Hoja", C_OFI)   # abierta (paso del NPC)
Y_PUERTA_OF = sp.p((puerta_oficina["u0"] + puerta_oficina["u1"]) / 2).y

Y_FRENTE_MESA = YT - PF_D/2 - 0.02 - 0.60
put("SM_Mesa_180x60", (XA + 1.45, Y_FRENTE_MESA + 0.30, 0), 0, "Isla_Escritorio_1", C_OFI)
put("SM_Mesa_180x60", (XB - 0.72, Y_FRENTE_MESA + 0.30, 0), 0, "Isla_Escritorio_2", C_OFI, scale=(0.72, 1, 1))
def estacion_of(x, tag):
    yf = Y_FRENTE_MESA
    put("SM_Monitor_22_Encendido" if tag == "1" else "SM_Monitor_22", (x - 0.05, yf + 0.40, 0.75), 0, f"Isla_Monitor_{tag}", C_OFI)
    put("SM_CPU_Torre", (x + 0.33, yf + 0.36, 0.75), 0, f"Isla_CPU_{tag}", C_OFI)
    put("SM_Teclado", (x - 0.05, yf + 0.14, 0.75), 0, f"Isla_Teclado_{tag}", C_OFI)
    put("SM_Mouse", (x + 0.22, yf + 0.14, 0.75), 0, f"Isla_Mouse_{tag}", C_OFI)
    put("SM_Silla", (x - 0.05, yf - 0.30, 0), math.radians(8 if tag == "1" else -6), f"Isla_Silla_{tag}", C_OFI)
estacion_of(XA + 1.05, "1")
estacion_of(XA + 1.90, "2")
put("SM_Impresora", (XB - 0.45, Y_FRENTE_MESA + 0.32, 0.75), 0, "Isla_Impresora", C_OFI)
put("SM_Archivador", (XB - PF_D/2 - 0.26, OF_Y0 + 0.01, 0), math.pi, "Isla_Archivador", C_OFI)
put("SM_Gabinete_Aereo", (XA + 1.75, OF_Y0 + 0.01, 1.55), math.pi, "Isla_Gabinete_Aereo", C_OFI)
put("SM_Luminaria_60x120", ((OF_X0 + OF_X1)/2, (OF_Y0 + OF_Y1)/2, RH), math.pi/2, "Isla_Luminaria", C_OFI)
LUCES.append(((OF_X0 + OF_X1)/2, (OF_Y0 + OF_Y1)/2, 1.2, 0.6, 60))
print(f"Isla (oficina): {OF_X1-OF_X0:.2f} x {OF_Y1-OF_Y0:.2f} m")


# ================================================================== PUERTA DE SALIDA (muro norte del pasillo de salida)
C_SAL = coll("PUERTA_SALIDA", C_PISO)
PE, DE, Z_TRE = 0.06, 0.10, 2.25
Y_PE = Y(131.5)
YF = Y_PE + T/2
XS0, XS1 = X(625.5) + T/2, X(747.5) - T/2
W_HOJA_SAL = (XS1 - XS0 - 2*PE - 0.012) / 2
H_HOJA_SAL = Z_TRE - PE/2 - 0.015

def marco_salida(mb):
    pn = M["perfil_negro"]
    xm = (XS0 + XS1) / 2
    mb.box((XS0 + PE/2, Y_PE, RH/2), (PE, DE, RH), pn)
    mb.box((XS1 - PE/2, Y_PE, RH/2), (PE, DE, RH), pn)
    mb.box((xm, Y_PE, RH - PE/2), (XS1 - XS0, DE, PE), pn)
    mb.box((xm, Y_PE, Z_TRE), (XS1 - XS0, DE, PE), pn)
    mb.box((xm, Y_PE, (Z_TRE + RH)/2), (XS1 - XS0 - 2*PE, 0.006, RH - Z_TRE - PE), M["vidrio"])
    mb.box((xm, Y_PE, 0.005), (XS1 - XS0 - 2*PE, DE + 0.06, 0.01), M["aluminio"])
    zc = (Z_TRE + RH) / 2
    mb.box((xm, Y_PE - 0.006, zc), (0.40, 0.006, 0.22), M["gris_claro"])
    mb.box((xm, Y_PE - 0.010, zc), (0.36, 0.004, 0.18), M["letrero"])
    texto(mb, "G-400", (xm, Y_PE - 0.0125, zc - 0.015), 0.085, M["plastico_negro"])
    texto(mb, "BLOQUE G", (xm, Y_PE - 0.0125, zc + 0.058), 0.026, M["verde_espe"])
    mb.box((XS1 - PE - 0.05, Y_PE - DE/2 - 0.015, 1.25), (0.075, 0.03, 0.12), M["plastico_negro"])
    mb.box((XS1 - PE - 0.05, Y_PE - DE/2 - 0.031, 1.27), (0.04, 0.002, 0.04), M["gris_claro"])
shell("Salida_Marco", marco_salida, C_SAL)

def hoja_vidrio(mb, W=W_HOJA_SAL, H=H_HOJA_SAL, t=0.045, aviso=False):
    pn = M["perfil_negro"]
    for x0, x1 in ((0, 0.06), (W - 0.06, W)):
        mb.box(((x0 + x1)/2, 0, H/2), (x1 - x0, t, H), pn)
    mb.box((W/2, 0, 0.07), (W - 0.12, t, 0.14), pn)
    mb.box((W/2, 0, H - 0.035), (W - 0.12, t, 0.07), pn)
    mb.box((W/2, 0, (0.14 + H - 0.07)/2), (W - 0.12, 0.008, H - 0.21), M["vidrio"])
    for s in (-1, 1):
        mb.cyl((W - 0.11, s*(t/2 + 0.055), 1.05), 0.014, 0.60, M["aluminio"], 12)
        for z in (0.80, 1.30):
            mb.cyl((W - 0.11, s*(t/2 + 0.028), z), 0.008, 0.055, M["aluminio"], 8, 'Y')
    mb.cyl((W - 0.035, -t/2 - 0.004, 1.00), 0.012, 0.01, M["aluminio"], 12, 'Y')
    mb.box((0.25, -t/2 - 0.03, H - 0.06), (0.30, 0.05, 0.06), pn)
    if aviso:
        cx, cz, y = W/2, 1.60, -0.006
        mb.box((cx, y, cz), (0.48, 0.002, 0.34), M["letrero"])
        mb.box((cx, y - 0.0015, cz + 0.14), (0.44, 0.002, 0.03), M["verde_espe"])
        texto(mb, "ESPE", (cx - 0.17, y - 0.003, cz + 0.14), 0.022, M["letrero"])
        texto(mb, "PUERTA\nCERRADA", (cx, y - 0.0025, cz - 0.03), 0.085, M["plastico_negro"])
make_asset("SM_Puerta_Vidrio_Hoja", hoja_vidrio)
ME_HOJA_AVISO = mesh_from("Salida_Hoja_Aviso", lambda mb: hoja_vidrio(mb, aviso=True))
# hojas: bisagra oeste (izquierda, cerrada con aviso) y bisagra este (derecha, abierta hacia el pasillo = sur)
put(ME_HOJA_AVISO, (XS0 + PE + 0.004, Y_PE, 0.012), 0.0, "Salida_Hoja_Izq_Cerrada", C_SAL)
put("SM_Puerta_Vidrio_Hoja", (XS1 - PE - 0.004, Y_PE - DE/2 + 0.02, 0.012), math.radians(180 + 85),
    "Salida_Hoja_Der_Abierta", C_SAL)

def pasillo_salida_detalles(mb):
    y0, y1 = Y(361.5), Y_PE - T/2
    for x in (XS0 + 0.006, XS1 - 0.006):
        mb.box((x, (y0 + y1)/2, 0.05), (0.012, y1 - y0, 0.10), M["zocalo_verde"])
    mb.box((XS0 + 0.05, YF - 2.6, 1.30), (0.10, 0.15, 0.24), M["gris_claro"])
    mb.box((XS0 + 0.101, YF - 2.6, 1.34), (0.004, 0.10, 0.10), M["letrero"])
    for (x, y, z, w, h, s) in ((XS0 + 0.006, YF - 2.1, 1.70, 0.30, 0.22, 1),
                               (XS1 - 0.006, YF - 1.6, 1.75, 0.22, 0.30, -1),
                               (XS1 - 0.006, YF - 1.05, 1.75, 0.22, 0.30, -1),
                               (XS1 - 0.006, YF - 2.5, 1.55, 0.18, 0.18, -1)):
        mb.box((x, y, z), (0.008, w + 0.02, h + 0.02), M["perfil_negro"])
        mb.box((x + s*0.005, y, z), (0.004, w, h), M["afiche"])
        mb.box((x + s*0.008, y, z + h*0.32), (0.002, w*0.8, h*0.16), M["rojo"])
shell("Salida_Pasillo_Detalles", pasillo_salida_detalles, C_SAL)
print(f"Salida: vano {XS1-XS0:.2f} m, hojas {W_HOJA_SAL:.2f} x {H_HOJA_SAL:.2f} m")


# ================================================================== PLANTA 4 — GALERÍAS PERIMETRALES, POZO CENTRAL, H-400 Y SALIDAS
# Malla estructural 4 x 4 módulos de 6.0 m = 24.0 x 24.0 m, alineada con el muro oeste de G406 y la fachada norte de G-400.
# Pozo central abierto de 12.0 x 12.0 m (solo antepecho y columnas; sin tragaluz todavía). Salidas NO y SE con 4 gradas (sin nombres de bloque).
C_HALL = coll("PLANTA4_HALL", C_PISO)
BAY = 6.0
H_X0 = X(330.5)
H_X1 = H_X0 + 4 * BAY
H_Y0 = Y(131.5)
H_Y1 = H_Y0 + 4 * BAY
V_X0, V_X1 = H_X0 + BAY, H_X0 + 3 * BAY
V_Y0, V_Y1 = H_Y0 + BAY, H_Y0 + 3 * BAY
G400_CX = (XS0 + XS1) / 2
H400_CX = (H_X0 + H_X1) - G400_CX
W_H400 = XS1 - XS0
NW_Y0, NW_Y1 = H_Y1 - 6.00, H_Y1          # 6.00 m de ancho de gradas (ascensor abre E–O a la alcoba protruyente)
SE_Y0, SE_Y1 = H_Y0, H_Y0 + 6.00          # 6.00 m de ancho de gradas (ascensor abre E–O a la alcoba protruyente)
SW_D0, SW_D1 = H_Y0 + 1.4, H_Y0 + 3.2
NE_D0, NE_D1 = H_Y1 - 3.2, H_Y1 - 1.4

HALL_RECTS = [
    (H_X0, H_Y0, H_X1, V_Y0),      # Galería Sur
    (H_X0, V_Y1, H_X1, H_Y1),      # Galería Norte
    (H_X0, V_Y0, V_X0, V_Y1),      # Galería Oeste
    (V_X1, V_Y0, H_X1, V_Y1),      # Galería Este
]

def hall_piso(mb):
    for r in HALL_RECTS:
        rect_floor(mb, *r, juntas=False)
    # franja oscura perimetral junto a muros (como en las fotos 3-6)
    f_w = 0.28
    mb.box(((H_X0 + H_X1)/2, H_Y0 + 0.55, 0.0012), (H_X1 - H_X0 - 0.6, f_w, 0.002), M["piso_franja"])
    mb.box(((H_X0 + H_X1)/2, H_Y1 - 0.55, 0.0012), (H_X1 - H_X0 - 0.6, f_w, 0.002), M["piso_franja"])
    mb.box((H_X0 + 0.55, (H_Y0 + H_Y1)/2, 0.0012), (f_w, H_Y1 - H_Y0 - 0.6, 0.002), M["piso_franja"])
    mb.box((H_X1 - 0.55, (H_Y0 + H_Y1)/2, 0.0012), (f_w, H_Y1 - H_Y0 - 0.6, 0.002), M["piso_franja"])
shell("Planta4_Piso", hall_piso, C_HALL)

def hall_techo(mb):
    for r in HALL_RECTS:
        rect_ceil(mb, *r, grid=False)
shell("Planta4_Techo", hall_techo, C_HALL)

def hall_estructura(mb, con_puertas_pb=False, reg_cortinas=True):
    pn, pd, vd, vdo = M["perfil_negro"], M["pared"], M["vidrio"], M["vidrio_oscuro"]
    ap = M["antepecho_pozo"]

    # Columnas estructurales 4x4 (perímetro exterior + borde del pozo central)
    col_xs = [H_X0 + i * BAY for i in range(5)]
    col_ys = [H_Y0 + j * BAY for j in range(5)]
    for i, cx in enumerate(col_xs):
        for j, cy in enumerate(col_ys):
            if i == 2 and j == 2:
                continue
            mb.box((cx, cy, RH/2), (0.38, 0.38, RH), ap if (1 <= i <= 3 and 1 <= j <= 3) else pd)

    # El antepecho del pozo va en su propio objeto (Planta4_Pozo_Antepecho, más abajo): las plantas 1-3 lo
    # conservan y la planta 4 no, porque ahí el centro se cubre con piso para que el estudiante pueda cruzarlo.
    pt = 0.22

    # Franja de losa de entrepiso (z = RH .. RH + 0.30) para sellar juntas entre pisos
    SLAB = 0.30
    def losa_perimetro(x0, y0, x1, y1, m_=ap):
        mb.box(((x0+x1)/2, y0, RH + SLAB/2), (x1 - x0 + T, T, SLAB), m_)
        mb.box(((x0+x1)/2, y1, RH + SLAB/2), (x1 - x0 + T, T, SLAB), m_)
        mb.box((x0, (y0+y1)/2, RH + SLAB/2), (T, y1 - y0, SLAB), m_)
        mb.box((x1, (y0+y1)/2, RH + SLAB/2), (T, y1 - y0, SLAB), m_)
    losa_perimetro(H_X0, H_Y0, H_X1, H_Y1, pd)
    losa_perimetro(0.0, 0.0, X(1050.5), Y(361.5), pd)
    losa_perimetro(X(330.5), Y(361.5), X(1042.5), Y(131.5), pd)
    # Columnas también cubren el espesor de losa (RH .. RH + SLAB)
    for i, cx in enumerate(col_xs):
        for j, cy in enumerate(col_ys):
            if i == 2 and j == 2: continue
            mb.box((cx, cy, RH + SLAB/2), (0.38, 0.38, SLAB), ap if (1 <= i <= 3 and 1 <= j <= 3) else pd)

    def tramo_ventana_h(x0, x1, y, vidrio_mat=vd):
        if x1 - x0 < 0.2: return
        mb.box(((x0+x1)/2, y, 0.475), (x1-x0, T, 0.95), pd)
        mb.box(((x0+x1)/2, y, RH - 0.10), (x1-x0, T, 0.20), pd)
        mb.box(((x0+x1)/2, y, 0.975), (x1-x0, 0.08, 0.05), pn)
        mb.box(((x0+x1)/2, y, 2.475), (x1-x0, 0.08, 0.05), pn)
        n_m = max(1, round((x1 - x0) / 1.5))
        for k in range(n_m + 1):
            xm = x0 + k * (x1 - x0) / n_m
            mb.box((xm, y, 1.725), (0.045, 0.08, 1.50), pn)
        mb.box(((x0+x1)/2, y, 1.725), (x1-x0 - 0.05, 0.008, 1.45), vidrio_mat)
        if reg_cortinas:
            CORTINAS.append(("h", x0, x1, y, 1.0, 2.45))

    def tramo_ventana_v(y0, y1, x, vidrio_mat=vd):
        if y1 - y0 < 0.2: return
        mb.box((x, (y0+y1)/2, 0.475), (T, y1-y0, 0.95), pd)
        mb.box((x, (y0+y1)/2, RH - 0.10), (T, y1-y0, 0.20), pd)
        mb.box((x, (y0+y1)/2, 0.975), (0.08, y1-y0, 0.05), pn)
        mb.box((x, (y0+y1)/2, 2.475), (0.08, y1-y0, 0.05), pn)
        n_m = max(1, round((y1 - y0) / 1.5))
        for k in range(n_m + 1):
            ym = y0 + k * (y1 - y0) / n_m
            mb.box((x, ym, 1.725), (0.08, 0.045, 1.50), pn)
        mb.box((x, (y0+y1)/2, 1.725), (0.008, y1-y0 - 0.05, 1.45), vidrio_mat)
        if reg_cortinas:
            CORTINAS.append(("v", y0, y1, x, 1.0, 2.45))

    def puerta_doble_cerrada_v(y0, y1, x, abierta_dir=0):
        ym = (y0 + y1) / 2
        ac = M["acero_ascensor"]
        mb.box((x, y0 + 0.03, RH/2), (0.10, 0.06, RH), pn)
        mb.box((x, y1 - 0.03, RH/2), (0.10, 0.06, RH), pn)
        mb.box((x, ym, 0.015 if abierta_dir else 0.03), (0.10, y1 - y0, 0.03 if abierta_dir else 0.06), ac)
        mb.box((x, ym, 2.25), (0.10, y1 - y0, 0.06), pn)
        mb.box((x, ym, RH - 0.03), (0.10, y1 - y0, 0.06), pn)
        mb.box((x, ym, 2.47), (0.008, y1 - y0 - 0.12, 0.36), vd)               # montante superior de vidrio
        if abierta_dir:
            # Dos hojas de vidrio abiertas ~85° hacia afuera (abierta_dir = +1 -> +X, -1 -> -X)
            lw = (y1 - y0 - 0.14) / 2
            for (yh, s_y) in ((y0 + 0.06, +1), (y1 - 0.06, -1)):
                ang = math.radians(-s_y * 5.0 * abierta_dir)
                ux, uy = abierta_dir * math.cos(ang), math.sin(ang)
                cx_h = x + ux * (lw / 2 + 0.04)
                cy_h = yh + uy * (lw / 2 + 0.04)
                mb.box((x + ux*0.07, yh + uy*0.07, 1.11), (0.055, 0.045, 2.20), pn, rot_z=ang)
                mb.box((x + ux*(lw + 0.01), yh + uy*(lw + 0.01), 1.11), (0.055, 0.045, 2.20), pn, rot_z=ang)
                mb.box((cx_h, cy_h, 2.18), (lw, 0.045, 0.055), pn, rot_z=ang)
                mb.box((cx_h, cy_h, 0.05), (lw, 0.045, 0.08), pn, rot_z=ang)
                mb.box((cx_h, cy_h, 1.11), (lw - 0.11, 0.008, 2.06), vd, rot_z=ang)
                for off_y in (-0.04, 0.04):
                    mb.box((x + ux*(lw - 0.10), yh + uy*(lw - 0.10) + off_y, 1.05), (0.022, 0.022, 0.56), ac)
        else:
            mb.box((x, ym, 1.12), (0.045, 0.06, 2.20), pn)                     # parante central
            mb.box((x, ym, 1.12), (0.008, y1 - y0 - 0.12, 2.15), vd)           # vidrio claro de puerta de acceso
            for sx in (-0.045, 0.045):
                for sy in (-0.12, 0.12):
                    mb.box((x + sx, ym + sy, 1.05), (0.022, 0.022, 0.56), ac)  # tiradores verticales acero
        if reg_cortinas:
            CORTINAS.append(("v", y0 + 0.06, y1 - 0.06, x, 0.05, RH - 0.06))

    # Muro Sur extensión (al este de G401 hasta abertura de Alcoba SE en H_X1 - 2.06)
    tramo_ventana_h(X(1042.5) + T/2, H_X1 - 2.06, H_Y0, vd)

    # Muro Norte (abertura Alcoba NO en H_X0..H_X0+2.06 + ventanal panorámico NO + H-400 + ventanales oscuros)
    h_x0, h_x1 = H400_CX - W_H400/2, H400_CX + W_H400/2
    tramo_ventana_h(H_X0 + 2.06, H_X0 + BAY, H_Y1, vd)
    tramo_ventana_h(H_X0 + BAY, h_x0 - 0.35, H_Y1, vdo)
    mb.box((h_x0 - 0.175, H_Y1, RH/2), (0.35, T, RH), pd)
    mb.box((h_x1 + 0.175, H_Y1, RH/2), (0.35, T, RH), pd)
    tramo_ventana_h(h_x1 + 0.35, H_X1, H_Y1, vdo)
    # Puerta doble cerrada de H-400 (marco negro + vidrio oscuro + rótulo H-400)
    mb.box((h_x0 + 0.03, H_Y1, RH/2), (0.06, 0.10, RH), pn)
    mb.box((h_x1 - 0.03, H_Y1, RH/2), (0.06, 0.10, RH), pn)
    mb.box((H400_CX, H_Y1, 2.25), (W_H400, 0.10, 0.06), pn)
    mb.box((H400_CX, H_Y1, RH - 0.03), (W_H400, 0.10, 0.06), pn)
    mb.box((H400_CX, H_Y1, 1.12), (0.06, 0.045, 2.20), pn)
    mb.box((H400_CX, H_Y1, 1.12), (W_H400 - 0.12, 0.008, 2.15), vdo)
    mb.box((H400_CX, H_Y1, 2.47), (W_H400 - 0.12, 0.006, 0.36), vd)
    if reg_cortinas:
        CORTINAS.append(("h", h_x0 + 0.06, h_x1 - 0.06, H_Y1, 0.05, RH - 0.06))
    mb.box((H400_CX, H_Y1 - 0.055, 2.47), (0.38, 0.006, 0.20), M["letrero"])
    texto(mb, "H-400", (H400_CX, H_Y1 - 0.060, 2.47), 0.085, M["plastico_negro"])
    # Letrero "H  Aulas" y bote rojo junto a H-400 (foto 3)
    mb.box((H400_CX - 3.6, H_Y1 - 0.09, 2.25), (1.35, 0.02, 0.34), M["letrero"])
    mb.box((H400_CX - 4.05, H_Y1 - 0.102, 2.25), (0.36, 0.005, 0.30), M["verde_espe"])
    texto(mb, "H", (H400_CX - 4.05, H_Y1 - 0.108, 2.25), 0.16, M["letrero"])
    texto(mb, "AULAS", (H400_CX - 3.35, H_Y1 - 0.106, 2.25), 0.09, M["plastico_negro"])
    mb.box((h_x1 + 0.70, H_Y1 - 0.26, 0.38), (0.42, 0.34, 0.76), M["rojo"])

    # Fachada exterior de G-400 mirando hacia el norte (Galería Sur, fotos 6 y 7)
    mb.box((G400_CX, H_Y0 + 0.055, 2.47), (0.40, 0.006, 0.22), M["letrero"])
    texto(mb, "G-400", (G400_CX, H_Y0 + 0.060, 2.47), 0.085, M["plastico_negro"], rot_z=math.pi)
    placa(mb, XS1 + 0.45, H_Y0 + T/2, 2.00, (0, 1), "LABORATORIOS\nG401 - G406", w=0.56, h=0.34, size=0.048)

    # Muro Oeste (puerta doble SO solo en Planta 1; en Pisos 2-4 es ventana + ventanas panorámicas + muro baños NO 3.70 m + vano gradas NO)
    mb.box((H_X0, (H_Y0 + SW_D0)/2, RH/2), (T, SW_D0 - H_Y0, RH), pd)
    if con_puertas_pb:
        puerta_doble_cerrada_v(SW_D0, SW_D1, H_X0)
    else:
        tramo_ventana_v(SW_D0, SW_D1, H_X0, vd)
    mb.box((H_X0, (SW_D1 + V_Y0)/2, RH/2), (T, V_Y0 - SW_D1, RH), pd)
    tramo_ventana_v(V_Y0, V_Y1 - 3.70, H_X0, vd)
    mb.box((H_X0, V_Y1 - 1.85, RH/2), (T, 3.70, RH), pd)        # muro sólido frente a baños NO (3.70 m) y reciclaje

    # Muro Este (vano gradas SE + muro baños SE 3.70 m + ventanas panorámicas + puerta doble NE solo en Planta 1; en Pisos 2-4 es ventana)
    mb.box((H_X1, V_Y0 + 1.85, RH/2), (T, 3.70, RH), pd)        # muro sólido frente a baños SE (3.70 m) y reciclaje
    tramo_ventana_v(V_Y0 + 3.70, V_Y1, H_X1, vd)
    mb.box((H_X1, (V_Y1 + NE_D0)/2, RH/2), (T, NE_D0 - V_Y1, RH), pd)
    if con_puertas_pb:
        puerta_doble_cerrada_v(NE_D0, NE_D1, H_X1, abierta_dir=+1)
    else:
        tramo_ventana_v(NE_D0, NE_D1, H_X1, vd)
    mb.box((H_X1, (NE_D1 + H_Y1)/2, RH/2), (T, H_Y1 - NE_D1, RH), pd)

    # Estación de 3 tachos de reciclaje (verde, azul, negro) junto a cada acceso de gradas + letrero verde SALIDA
    def estacion_reciclaje(x_wall, y_c, dir_in):
        x_b = x_wall + dir_in * 0.22
        mb.box((x_b, y_c, 0.96), (0.04, 1.10, 0.28), M["pared_blanca"])       # cartel superior blanco
        for dy in (-0.54, 0.54):
            mb.box((x_b, y_c + dy, 0.56), (0.03, 0.03, 1.12), M["pared_blanca"])
        for dy, tm in ((-0.34, M["verde_senal"]), (0.0, M["azul_tacho"]), (0.34, M["plastico_negro"])):
            mb.box((x_b, y_c + dy, 0.36), (0.28, 0.26, 0.72), tm)
    estacion_reciclaje(H_X0 + T/2, V_Y1 - 0.82, +1)
    estacion_reciclaje(H_X1 - T/2, V_Y0 + 0.82, -1)

    # Bancas de madera bajo los ventanales panorámicos en el acceso a gradas (foto 1)
    def banca_galeria(xc, yc, rot_z=0.0):
        mb.box((xc, yc, 0.44), (1.45, 0.38, 0.04), M["madera_cerezo"], rot_z=rot_z)
        for sx in (-0.62, 0.62):
            lx = xc + sx * math.cos(rot_z)
            ly = yc + sx * math.sin(rot_z)
            mb.box((lx, ly, 0.21), (0.04, 0.34, 0.42), M["metal_negro"], rot_z=rot_z)
    banca_galeria(H_X1 - 3.1, H_Y0 + 0.42, 0.0)
    banca_galeria(H_X0 + 3.1, H_Y1 - 0.42, 0.0)

    for (x_borde, y0, y1, dir_x) in ((H_X0, NW_Y0, NW_Y1, -1), (H_X1, SE_Y0, SE_Y1, +1)):
        fx = -dir_x
        rz = math.atan2(0, fx) + math.pi/2
        xs = x_borde + fx * 0.12
        mb.box((xs, (y0+y1)/2, 2.40), (0.72, 0.015, 0.24), M["verde_senal"], rot_z=rz)
        texto(mb, "SALIDA", (xs + fx*0.012, (y0+y1)/2, 2.40), 0.11, M["letrero"], rot_z=rz)

shell("Planta4_Estructura", hall_estructura, C_HALL)

# Luminarias en las 4 galerías de Planta 4
HALL_LUCES = []
for lx in (H_X0 + 3.0, H_X0 + 9.0, H_X0 + 15.0, H_X0 + 21.0):
    HALL_LUCES.append((lx, H_Y0 + 3.0, 1))
    HALL_LUCES.append((lx, H_Y1 - 3.0, 1))
for ly in (V_Y0 + 3.0, V_Y0 + 9.0):
    HALL_LUCES.append((H_X0 + 3.0, ly, 0))
    HALL_LUCES.append((H_X1 - 3.0, ly, 0))
for (lx, ly, rot) in HALL_LUCES:
    put("SM_Luminaria_60x120", (lx, ly, RH), math.pi/2 if rot else 0.0, "Planta4_Luminaria", C_HALL)
    LUCES.append((lx, ly, 1.2 if rot else 0.6, 0.6 if rot else 1.2, 85))

# Mesas y sillas de estudio en las galerías Sur y Norte (fotos 3, 4 y 6)
for idx, tx in enumerate((H_X0 + 2.8, H_X0 + 4.9, H_X0 + 15.2, H_X0 + 17.5)):
    put("SM_Mesa_180x60", (tx, H_Y0 + 0.55, 0), 0.0, f"Planta4_Mesa_Sur_{idx+1}", C_HALL, scale=(0.82, 1.0, 1.0))
    put("SM_Silla", (tx, H_Y0 + 0.25, 0), 0.0, f"Planta4_Silla_Sur_{idx+1}", C_HALL)
for idx, tx in enumerate((H_X0 + 8.6, H_X0 + 10.6, H_X0 + 19.2, H_X0 + 21.4)):
    put("SM_Mesa_180x60", (tx, H_Y1 - 0.55, 0), math.pi, f"Planta4_Mesa_Norte_{idx+1}", C_HALL, scale=(0.82, 1.0, 1.0))
    put("SM_Silla", (tx, H_Y1 - 0.25, 0), math.pi, f"Planta4_Silla_Norte_{idx+1}", C_HALL)

# Flechas de evacuación en piso de Planta 4 (Galería Sur -> SE, Galería Norte -> NO)
FLECHAS_HALL = [
    (G400_CX, H_Y0 + 1.2, 0),
    (G400_CX + 0.45, H_Y0 + 2.6, 45),
] + [(G400_CX + 1.85 + k * 1.75, H_Y0 + 2.9, 90) for k in range(7)] + [
    (H_X1 - 0.65, (SE_Y0 + SE_Y1)/2, 90),
    (H400_CX, H_Y1 - 1.2, 180),
    (H400_CX - 0.45, H_Y1 - 2.6, 225),
] + [(H400_CX - 1.85 - k * 1.75, H_Y1 - 2.9, 270) for k in range(7)] + [
    (H_X0 + 0.65, (NW_Y0 + NW_Y1)/2, 270),
]
for i, (fx, fy, hd) in enumerate(FLECHAS_HALL):
    put("SM_Flecha_Evacuacion", (fx, fy, 0.001), -math.radians(hd), f"Flecha_Hall_{i+1:02d}", C_HALL)
print(f"Planta 4 Hall: {H_X1-H_X0:.2f} x {H_Y1-H_Y0:.2f} m | Pozo {V_X1-V_X0:.2f} x {V_Y1-V_Y0:.2f} m")


# ================================================================== RÓTULOS DE LAS PUERTAS (lado pasillo)
def rotulos(mb):
    for d in DOORS:
        cx, cy = d["centro"]
        fx, fy = d["pasillo"]
        txt = d["rotulo"]
        two = "\n" in txt
        placa(mb, cx + fx*T/2, cy + fy*T/2, 2.40, (fx, fy), txt,
              w=0.50 if two else 0.42, h=0.17 if two else 0.15, size=0.05 if two else 0.075)
shell("Rotulos_Puertas", rotulos, C_MUROS)

# ================================================================== MUROS (todos los ejes del plano, con vanos y ventanas)
def muros(mb):
    for wid, w in WALLS.items():
        if wid != "Pared_Pasillo":
            build_wall(mb, w, M["pared"])
shell("Muros", muros, C_MUROS)
shell("Pared_Pasillo", lambda mb: build_wall(mb, WALLS["Pared_Pasillo"], M["pared"]), C_MUROS)


# ================================================================== POZO: antepecho (solo plantas 1-3) y centro transitable (solo planta 4)
M["cortina"] = mat("M_CortinaOscura", (0.035, 0.040, 0.045), 0.92)

def pozo_antepecho(mb):
    """Antepecho perimetral de 1.10 m del pozo (plantas 2, 3 y 4; la planta 1 es un patio despejado)."""
    ap, pt, ph = M["antepecho_pozo"], 0.22, 1.10
    for y in (V_Y0 + pt/2, V_Y1 - pt/2):
        mb.box(((V_X0 + V_X1)/2, y, ph/2), (V_X1 - V_X0, pt, ph), ap)
    for x in (V_X0 + pt/2, V_X1 - pt/2):
        mb.box((x, (V_Y0 + V_Y1)/2, ph/2), (pt, V_Y1 - V_Y0 - 2*pt, ph), ap)
shell("Planta4_Pozo_Antepecho", pozo_antepecho, C_HALL)

def pozo_borde(mb):
    """Viga superior + borde de losa alrededor del pozo (todas las plantas)."""
    ap, pt, SLAB = M["antepecho_pozo"], 0.22, 0.30
    for y in (V_Y0 + pt/2, V_Y1 - pt/2):
        mb.box(((V_X0 + V_X1)/2, y, RH - 0.16), (V_X1 - V_X0, pt, 0.32), ap)
    for x in (V_X0 + pt/2, V_X1 - pt/2):
        mb.box((x, (V_Y0 + V_Y1)/2, RH - 0.16), (pt, V_Y1 - V_Y0 - 2*pt, 0.32), ap)
    x0, y0, x1, y1 = V_X0 + pt/2, V_Y0 + pt/2, V_X1 - pt/2, V_Y1 - pt/2
    mb.box(((x0+x1)/2, y0, RH + SLAB/2), (x1 - x0 + T, T, SLAB), ap)
    mb.box(((x0+x1)/2, y1, RH + SLAB/2), (x1 - x0 + T, T, SLAB), ap)
    mb.box((x0, (y0+y1)/2, RH + SLAB/2), (T, y1 - y0, SLAB), ap)
    mb.box((x1, (y0+y1)/2, RH + SLAB/2), (T, y1 - y0, SLAB), ap)
shell("Planta4_Pozo_Borde", pozo_borde, C_HALL)

# Planta 1 (planta baja): el fondo del pozo es un patio despejado con el mismo piso de baldosa blanca de las
# galerías. Solo se crea la malla; el objeto P1_Patio_Piso se agrega tras generar las copias (no va en la planta 4).
MALLA_PATIO = mesh_from("Patio_Piso", lambda mb: rect_floor(mb, V_X0, V_Y0, V_X1, V_Y1, juntas=False))

# Plantas 1-3: cortinas oscuras detrás de cada vidrio que da al vacío, del lado contrario a la galería
HALL_CX, HALL_CY = (H_X0 + H_X1) / 2, (H_Y0 + H_Y1) / 2
def cortinas(mb):
    for (o, u0, u1, c, z0, z1) in CORTINAS:
        if o == "h":
            s = 1 if c > HALL_CY else -1
            mb.box(((u0 + u1)/2, c + s*0.12, (z0 + z1)/2), (u1 - u0, 0.02, z1 - z0), M["cortina"])
        else:
            s = 1 if c > HALL_CX else -1
            mb.box((c + s*0.12, (u0 + u1)/2, (z0 + z1)/2), (0.02, u1 - u0, z1 - z0), M["cortina"])
shell("Cortinas_Pisos_Inferiores", cortinas, C_HALL)
print(f"Cortinas para plantas 1-3: {len(CORTINAS)} vanos")

SOLO_PLANTA4 = ()                                   # (nada exclusivo de la planta 4 por ahora)
SOLO_COPIAS = ("Cortinas_Pisos_Inferiores",)        # existe en las plantas 1-3; se quita de la planta 4 tras copiar

# ================================================================== PISOS INFERIORES (planta 4 arriba; plantas 1-3 debajo como copias livianas)
# Edificio real: las aulas G401-G406 están en la PLANTA 4 (último piso) y se evacua BAJANDO por las gradas.
# Por eso el piso detallado (donde empieza el estudiante) se sube a z = 9 m y debajo quedan las plantas 1-3
# como COPIAS LIVIANAS: solo lo que se ve desde las gradas o a través del pozo central (galerías y estructura).
# Los muebles de aulas, bodegas, isla y baños NO se copian (no se ven y costaban ~430k tris en Quest).
N_PISOS = 4
H_PISO = RH + 0.30          # 3.00 m piso a piso (2.70 m libre + 0.30 m losa de entrepiso)
Z_PLANTA4 = (N_PISOS - 1) * H_PISO   # 9.00 m: altura del piso detallado

# En las copias se conserva un objeto si es de las galerías (Planta4_*) o si es estructura.
ESTRUCTURA_COPIA = ("Piso", "Techo", "CieloRaso", "Muros", "Pared", "Puerta", "Estructura", "Salida",
                    "Flecha", "Extintor", "Ventana", "Vidrio", "Columna", "Antepecho", "Baranda")

# Interior del bloque G-400 (aulas, isla, bodegas, oficina Monster, baños, rótulos de puertas): no se ve desde
# las gradas ni desde el pozo, así que en las copias se omite completo.
INTERIOR_G400 = ("AULA_", "G40", "Isla_", "Bodega_", "Monster_", "Bano_", "Rotulos")

def va_en_copia(ob):
    if ob.type == 'EMPTY':
        return not ob.name.startswith(("Nav_", "NPC_", "AULA_"))   # navegación y NPC solo existen en la planta 4
    if ob.name.startswith(SOLO_PLANTA4):
        return False
    if ob.name.startswith(SOLO_COPIAS):
        return True
    if ob.name.startswith("Planta4_"):
        return True
    if ob.name.startswith(INTERIOR_G400):
        return False
    return any(k in ob.name for k in ESTRUCTURA_COPIA)

base_objs = list(C_PISO.all_objects)
for piso_idx in range(1, N_PISOS):                       # plantas 1, 2 y 3
    dz = (piso_idx - 1) * H_PISO
    C_UP = coll(f"PISO_{piso_idx:02d}", C_PISO)
    mapa = {}
    for ob in base_objs:
        if not va_en_copia(ob):
            continue
        nob = bpy.data.objects.new(f"P{piso_idx}_{ob.name}", ob.data)  # malla compartida (instancia liviana)
        nob.location = ob.location.copy()
        nob.rotation_euler = ob.rotation_euler.copy()
        nob.scale = ob.scale.copy()
        if ob.type == 'EMPTY':
            nob.empty_display_type = ob.empty_display_type
            nob.empty_display_size = ob.empty_display_size
        C_UP.objects.link(nob)
        mapa[ob] = nob
    for ob, nob in mapa.items():
        if ob.parent in mapa:
            nob.parent = mapa[ob.parent]
        else:
            nob.location.z += dz

# Planta 1 (planta baja): el centro es un patio despejado -> sin antepecho y con piso de baldosa (z = 0),
# y conserva las puertas dobles exteriores SO y NE (en pisos 2-4 esos vanos son ventanas) con cortina de altura completa.
p1_ante = bpy.data.objects.get("P1_Planta4_Pozo_Antepecho")
if p1_ante:
    bpy.data.objects.remove(p1_ante)
p1_est = bpy.data.objects.get("P1_Planta4_Estructura")
if p1_est:
    p1_est.data = mesh_from("P1_Planta4_Estructura", lambda mb: hall_estructura(mb, con_puertas_pb=True, reg_cortinas=False))
p1_cort = bpy.data.objects.get("P1_Cortinas_Pisos_Inferiores")
if p1_cort:
    def cortinas_p1(mb):
        for (o, u0, u1, c, z0, z1) in CORTINAS:
            # En Planta 1 las puertas dobles SO y NE quedan con vidrio transparente visible (sin cortina negra)
            if o == "v" and ((abs(u0 - SW_D0) < 0.05 and abs(c - H_X0) < 0.05) or (abs(u0 - NE_D0) < 0.05 and abs(c - H_X1) < 0.05)):
                continue
            if o == "h":
                s = 1 if c > HALL_CY else -1
                mb.box(((u0 + u1)/2, c + s*0.12, (z0 + z1)/2), (u1 - u0, 0.02, z1 - z0), M["cortina"])
            else:
                s = 1 if c > HALL_CX else -1
                mb.box((c + s*0.12, (u0 + u1)/2, (z0 + z1)/2), (0.02, u1 - u0, z1 - z0), M["cortina"])
    p1_cort.data = mesh_from("P1_Cortinas_Pisos_Inferiores", cortinas_p1)
bpy.data.collections["PISO_01"].objects.link(bpy.data.objects.new("P1_Patio_Piso", MALLA_PATIO))

# Antepecho del pozo y cortinas: existen en las plantas 1-3 pero no en la planta 4
for ob in [o for o in base_objs if o.name in SOLO_COPIAS]:
    base_objs.remove(ob)
    bpy.data.objects.remove(ob)

# El piso detallado sube a la planta 4 (solo los objetos raíz; los hijos se mueven con su padre)
for ob in base_objs:
    if ob.parent is None or ob.parent not in base_objs:
        ob.location.z += Z_PLANTA4

# ================================================================== GRADAS EN U (IDA Y VUELTA) + ALCOBA DEL ASCENSOR + CONEXIÓN ACRISTALADA (según 10 fotos reales)
C_GRADAS = coll("GRADAS_ENTRE_PISOS", C_PISO)

def caja_gradas(mb, x_borde, yc, dir_x):
    """
    Caja de escaleras en U de 4 pisos (z = 0, 3, 6, 9 m) + alcoba luminosa de ascensor en esquina:
    - 10 escalones por subtramo (20 por piso, contrahuella 15 cm, huella 27 cm) con baldosa bitono
      (centro blanco + franjas laterales gris-verde), perfil antideslizante negro y barredera verde escalonada.
    - Murete divisor central bitono con remate negro brillante y doble pasamanos de acero inoxidable envolvente.
    - Pasamanos de acero inoxidable en muros laterales, señalética 'BAJE/SUBA POR LA DERECHA' y 'VIA DE EVACUACION'.
    - Descansos intermedios (+1.50 m) con mampara acristalada completa (puerta doble con tiradores de acero)
      y vestíbulo luminoso detrás (referencia Centro de Posgrados / Bloque D).
    - Alcoba dedicada del ascensor al costado derecho (+v) con puertas dobles de acero inoxidable en nicho,
      botonera vertical negro/plata, aviso de no usar en incendio y dos ventanales panorámicos en esquina.
    """
    vy = -dir_x                         # dir_x=+1 (Este) -> derecha=-Y; dir_x=-1 (Oeste) -> derecha=+Y
    W_ST = 6.00                         # gradas extendidas a módulo completo (v: -3.00 .. +3.00 -> 2.87 m por tramo!)
    U_VEST = 1.35                       # vestíbulo amplio antes del primer escalón
    N_P = 10                            # 10 escalones por subtramo (20 por piso -> contrahuella 15 cm, foto 2)
    HUELLA = 0.28                       # 10 * 0.28 = 2.80 m
    CONTRA = H_PISO / (2 * N_P)         # 0.15 m exactos
    U_MID = U_VEST + N_P * HUELLA       # 4.15 m
    U_BACK = U_MID + 1.75               # 5.90 m (descanso intermedio amplio)
    U_LOBBY = U_BACK + 2.20             # 8.10 m (vestíbulo acristalado de referencia tras la mampara)
    H_TOT = N_PISOS * H_PISO            # 12.00 m
    V_PAR = 0.13                        # semiespesor del murete divisor central (0.26 m total)
    W_TR = W_ST/2 - V_PAR               # ancho de cada tramo = 2.87 m
    V_DER = V_PAR + W_TR/2              # +1.565 m (tramo derecho que sube)
    V_IZQ = -(V_PAR + W_TR/2)           # -1.565 m (tramo izquierdo que regresa / baja desde piso sup.)
    ANG_R = math.atan2(H_PISO/2, N_P * HUELLA)   # ángulo de rampa (~28.2°)
    L_R = math.hypot(N_P * HUELLA, H_PISO/2)

    # Alcoba y ducto del ascensor protruyentes (+2.00 m fuera de H_Y0 / H_Y1):
    # Puertas del ascensor orientadas en sentido E–O (eje X), abriendo directo hacia la alcoba (-u)!
    V_ASC_IN = W_ST / 2                 # +3.00 m (alineado exacto con H_Y0 / H_Y1)
    Z_DADO = 1.22                       # altura del zócalo pintado amarillo-beige (fotos 2-10)

    pd_d = M["pared_dado"]
    pd_a = M["pared_alta"]
    ac = M["acero_ascensor"]
    nb = M["negro_brillante"]
    pn = M["perfil_negro"]
    vd = M["vidrio"]

    def b(uc, vc, zc, su, sv, sz, mat_, tilt_u=0.0):
        wx = x_borde + dir_x * uc
        wy = yc + vy * vc
        mb.box((wx, wy, zc), (su, sv, sz), mat_, rot_y=-dir_x * tilt_u)

    def bs(uc, vc, zc, su, sv, sz, mat_, slope_u=0.0):
        """Caja cizallada a lo largo de la rampa: cortes verticales exactos en u, sin picos ni solapes."""
        wx = x_borde + dir_x * uc
        wy = yc + vy * vc
        mb.box_shear_xz((wx, wy, zc), (su, sv, sz), mat_, slope_xz=dir_x * slope_u)

    SLOPE_R = CONTRA / HUELLA           # pendiente exacta dz/du (0.15 / 0.28)

    def wall_bitono(uc, vc, zf, su, sv, h=RH):
        """Muro interior bitono ESPE: dado amarillo (0..1.22 m) + crema claro arriba (1.22..h)."""
        h_d = min(Z_DADO, h)
        b(uc, vc, zf + h_d/2, su, sv, h_d, pd_d)
        if h > h_d + 0.01:
            b(uc, vc, zf + (h_d + h)/2, su, sv, h - h_d, pd_a)

    # ---------- MUROS ENVOLVENTES DE LA CAJA DE GRADAS EXTENDIDA (6.00 m) + ALCOBA Y ASCENSOR PROTRUYENTES (PUERTAS E-O)
    # - Gradas extendidas al módulo completo (6.00 m, v = -3.00..+3.00, 2.87 m libres por tramo)
    # - Alcoba exterior protruyente (+2.00 m en +v: v = +3.00..+5.00, u = -2.06..+1.21) abierta a la galería (-v), ventanal en esquina y puerta verde exterior
    # - Ducto del ascensor protruyente (+2.00 m en +v: v = +3.00..+5.00, u = +1.21..+4.49) con puertas de acero en u = +1.21 abriendo en E–O hacia la alcoba (-u)!
    U_ALC0, U_ALC1 = -2.06, 1.21        # alcoba exterior (3.27 m en X, 2.00 m en Y)
    U_ASC_B0, U_ASC_B1 = 1.21, 4.49     # ducto del ascensor (3.28 m en X, 2.00 m en Y)
    V_EXT = V_ASC_IN + 2.00             # borde exterior de alcoba y ducto (+5.00 m -> 2.00 m fuera de H_Y0 / H_Y1)
    U_BANO_D0, U_BANO_D1 = U_BACK - 1.55, U_BACK - 0.15  # puerta cerrada de baños en el descanso intermedio (muro -W_ST/2)

    for f in range(N_PISOS):
        zf = f * H_PISO
        # Muro derecho de la grada (v = +W_ST/2 + T/2, separa gradas extendidas de alcoba/ascensor y exterior)
        wall_bitono(U_BACK/2, +W_ST/2 + T/2, zf, U_BACK + T, T, H_PISO)
        # Muro izquierdo de la grada (separa de Baños): sin solape coplanar en el vano U_BANO_D0..U_BANO_D1
        wall_bitono((U_BANO_D0 - T/2)/2, -W_ST/2 - T/2, zf, U_BANO_D0 + T/2, T, H_PISO)
        wall_bitono((U_BANO_D1 + U_BACK + T/2)/2, -W_ST/2 - T/2, zf, U_BACK - U_BANO_D1 + T/2, T, H_PISO)
        # En el tramo de la puerta de baños (U_BANO_D0..U_BANO_D1) sellamos el basamento inferior (f == 0)
        if f == 0:
            b((U_BANO_D0 + U_BANO_D1)/2, -W_ST/2 - T/2, 0.75, U_BANO_D1 - U_BANO_D0, T, 1.50, pd_d)

        # ---------- ALCOBA EXTERIOR PROTRUYENTE (u = U_ALC0..U_ALC1, v = V_ASC_IN..V_EXT) abierta a la galería (-v)
        b((U_ALC0 + U_ALC1)/2, (V_ASC_IN + V_EXT)/2, zf - 0.05, U_ALC1 - U_ALC0, V_EXT - V_ASC_IN, 0.10, M["piso"])
        b((U_ALC0 + U_ALC1)/2, (V_ASC_IN + V_EXT)/2, zf + RH + 0.075, U_ALC1 - U_ALC0, V_EXT - V_ASC_IN, 0.15, M["cielo"])
        # Costado exterior en u = U_ALC0 con ventanal panorámico en esquina
        b(U_ALC0 - T/2, (V_ASC_IN + V_EXT)/2, zf + 0.525, T, V_EXT - V_ASC_IN + T, 1.05, pd_d)
        b(U_ALC0 - T/2, (V_ASC_IN + V_EXT)/2, zf + RH - 0.08, T, V_EXT - V_ASC_IN + T, 0.16, pd_a)
        b(U_ALC0 - T/2, (V_ASC_IN + V_EXT)/2, zf + 1.075, 0.08, V_EXT - V_ASC_IN, 0.05, pn)
        b(U_ALC0 - T/2, (V_ASC_IN + V_EXT)/2, zf + 2.58, 0.08, V_EXT - V_ASC_IN, 0.05, pn)
        b(U_ALC0 - T/2, (V_ASC_IN + V_EXT)/2, zf + 1.82, 0.01, V_EXT - V_ASC_IN - 0.10, 1.48, vd)
        # Fachada exterior de la alcoba (v = V_EXT) con puerta verde cerrada + marcos laterales
        u_alc_c = (U_ALC0 + U_ALC1) / 2
        b(u_alc_c, V_EXT, zf + 1.075, 1.80, 0.06, 2.15, M["puerta_verde"])
        b(u_alc_c - 0.93, V_EXT, zf + 1.075, 0.06, 0.10, 2.15, pn)
        b(u_alc_c + 0.93, V_EXT, zf + 1.075, 0.06, 0.10, 2.15, pn)
        b((U_ALC0 - T/2 + U_ALC1)/2, V_EXT, zf + (2.15 + H_PISO)/2, U_ALC1 - U_ALC0 + T/2, T, H_PISO - 2.15, pd_a)
        b((U_ALC0 + u_alc_c - 0.96)/2, V_EXT, zf + 1.075, (u_alc_c - 0.96) - U_ALC0, T, 2.15, pd_d)
        b((u_alc_c + 0.96 + U_ALC1)/2, V_EXT, zf + 1.075, U_ALC1 - (u_alc_c + 0.96), T, 2.15, pd_d)

        # ---------- DUCTO Y PUERTAS DEL ASCENSOR PROTRUYENTE EN SENTIDO E–O (u = U_ASC_B0..U_ASC_B1, v = V_ASC_IN..V_EXT)
        # Puertas dobles de acero inoxidable en u = U_ASC_B0 mirando hacia -u (Oeste en SE, Este en NO -> acceso E–O desde la alcoba!)
        v_in = V_ASC_IN + T                 # +3.15 m (ras interior muro de gradas)
        v_out = V_EXT - T/2                 # +4.925 m (ras interior fachada exterior)
        v_dc = 4.10                         # centro del vano de puertas en v
        v_d0, v_d1 = v_dc - 0.58, v_dc + 0.58   # vano libre de 1.16 m de ancho en Y
        wall_bitono(U_ASC_B0 + 0.12, (v_in + v_d0)/2, zf, 0.24, v_d0 - v_in, H_PISO)    # jamba lado gradas (lleva botonera)
        wall_bitono(U_ASC_B0 + 0.12, (v_d1 + v_out)/2, zf, 0.24, v_out - v_d1, H_PISO)  # jamba lado exterior
        b(U_ASC_B0 + 0.12, v_dc, zf + (2.18 + H_PISO)/2, 0.24, v_d1 - v_d0, H_PISO - 2.18, pd_a)  # dintel
        # Puertas dobles de acero inoxidable + riel + umbral metálico mirando hacia -u (E–O)
        b(U_ASC_B0 + 0.16, v_dc, zf + 2.17, 0.05, 1.16, 0.04, pn)                        # riel superior
        b(U_ASC_B0 + 0.17, v_dc - 0.285, zf + 1.075, 0.02, 0.56, 2.15, ac)               # hoja izquierda
        b(U_ASC_B0 + 0.17, v_dc + 0.285, zf + 1.075, 0.02, 0.56, 2.15, ac)               # hoja derecha
        b(U_ASC_B0 + 0.156, v_dc, zf + 1.075, 0.008, 0.012, 2.15, nb)                    # junta central oscura
        b(U_ASC_B0 + 0.10, v_dc, zf + 0.002, 0.18, 1.16, 0.004, ac)                      # umbral metálico
        b(U_ASC_B0 + 0.10, v_dc, zf - 0.05, 0.22, 1.20, 0.10, M["piso"])
        # Botonera vertical negro/plata + aviso rojo 'NO USAR EN INCENDIO' mirando a -u en jamba lado gradas
        v_bot = (v_in + v_d0) / 2
        b(U_ASC_B0 - 0.012, v_bot, zf + 1.18, 0.02, 0.13, 0.62, nb)
        b(U_ASC_B0 - 0.024, v_bot, zf + 1.03, 0.008, 0.08, 0.22, ac)
        b(U_ASC_B0 - 0.024, v_bot, zf + 1.38, 0.008, 0.08, 0.12, M["rojo"])
        b(U_ASC_B0 - 0.014, v_bot, zf + 1.66, 0.01, 0.15, 0.20, M["letrero"])
        b(U_ASC_B0 - 0.022, v_bot, zf + 1.70, 0.006, 0.09, 0.09, M["rojo"])
        # Cerramiento sólido del ducto detrás de las puertas (u = U_ASC_B0..U_ASC_B1, v = V_ASC_IN..V_EXT)
        b(U_ASC_B1, (V_ASC_IN + V_EXT)/2, zf + H_PISO/2, T, V_EXT - V_ASC_IN + T, H_PISO, pd_a)             # fondo exterior del ducto
        b((U_ASC_B0 + U_ASC_B1 + T/2)/2, V_EXT, zf + H_PISO/2, U_ASC_B1 - U_ASC_B0 + T/2, T, H_PISO, pd_a)          # costado exterior del ducto

    # Techo superior de la torre de gradas extendida (6.00 m), alcoba y ducto del ascensor (z = 12.0 m)
    b(U_BACK/2, 0.0, H_TOT + 0.12, U_BACK + 2*T, W_ST + 2*T, 0.24, M["cielo"])
    b((U_ALC0 + U_ASC_B1)/2, (V_ASC_IN + V_EXT)/2, H_TOT + 0.12, U_ASC_B1 - U_ALC0 + 2*T, V_EXT - V_ASC_IN + 2*T, 0.24, M["cielo"])

    # ---------- BLOQUE DE BAÑOS JUNTO A LAS GRADAS (lado -v, ancho 3.70 m, puerta cerrada abriendo al descanso de gradas)
    W_BANO = 3.70
    VB0 = -W_ST/2 - W_BANO
    VB1 = -W_ST/2 - T
    # Basamento inferior z = 0 .. 1.40 m (bajo losa de piso del nivel 1 en z = 1.40..1.50 m, sin solape coplanar)
    b(U_BACK/2, (VB0 + VB1)/2, 0.70, U_BACK, W_BANO, 1.40, pd_d)
    # 3 niveles desfasados (z = 1.50, 4.50, 7.50 m): puerta cerrada en el muro compartido con gradas (v = -W_ST/2, u = U_BANO_D0..U_BANO_D1)
    for f in range(N_PISOS - 1):
        zm = f * H_PISO + H_PISO / 2.0
        b(U_BACK/2, (VB0 + VB1)/2, zm - 0.05, U_BACK, W_BANO, 0.10, M["piso"])
        b(U_BACK/2, (VB0 + VB1)/2, zm + RH + 0.15, U_BACK, W_BANO, 0.30, M["cielo"])
        # Muro exterior lateral (v = VB0) con ventana alta de ventilación
        b(U_BACK/2, VB0 - T/2, zm + 0.95, U_BACK + T, T, 1.90, pd_d)
        b(U_BACK/2, VB0 - T/2, zm + RH + 0.05, U_BACK + T, T, 0.50, pd_a)
        b(U_BACK/2, VB0 - T/2, zm + 2.20, U_BACK - 0.80, 0.012, 0.60, vd)
        b(U_BACK/2, VB0 - T/2, zm + 1.90, U_BACK - 0.76, 0.07, 0.04, pn)
        b(U_BACK/2, VB0 - T/2, zm + 2.50, U_BACK - 0.76, 0.07, 0.04, pn)
        # Muro posterior sólido en u = U_BACK (colinda con Auditorio D ampliado / Centro de Apoyo C)
        wall_bitono(U_BACK, (VB0 + VB1)/2, zm, T, W_BANO + T, H_PISO)
        # Puerta cerrada verde hacia el descanso intermedio de gradas (en v = -W_ST/2 - T/2, u = U_BANO_D0..U_BANO_D1)
        u_bd = (U_BANO_D0 + U_BANO_D1) / 2
        w_bd = U_BANO_D1 - U_BANO_D0
        b(u_bd, -W_ST/2 - T/2, zm + (2.15 + H_PISO)/2, w_bd, T, H_PISO - 2.15, pd_a)
        b(u_bd, -W_ST/2 - T/2, zm + 1.075, w_bd - 0.08, 0.06, 2.15, M["puerta_verde"])
        b(U_BANO_D0 + 0.025, -W_ST/2 - T/2, zm + 1.075, 0.05, 0.10, 2.15, pn)
        b(U_BANO_D1 - 0.025, -W_ST/2 - T/2, zm + 1.075, 0.05, 0.10, 2.15, pn)
        b(u_bd + 0.25, -W_ST/2 + 0.02, zm + 1.02, 0.09, 0.03, 0.025, ac)       # manija mirando al descanso
        b(u_bd, -W_ST/2 + 0.015, zm + 2.34, 0.36, 0.012, 0.14, M["letrero"])   # placa baños sobre puerta
        b(u_bd, -W_ST/2 + 0.022, zm + 2.34, 0.10, 0.006, 0.10, M["verde_espe"])
    # Sello superior sobre la última puerta (z = 10.50 .. 12.0 m) en el muro de gradas
    b((U_BANO_D0 + U_BANO_D1)/2, -W_ST/2 - T/2, (10.50 + H_TOT)/2, U_BANO_D1 - U_BANO_D0, T, H_TOT - 10.50, pd_a)
    # Techo del bloque de baños en z = 10.50 m
    b(U_BACK/2, (VB0 + VB1)/2, (N_PISOS - 1) * H_PISO + H_PISO/2 + 0.12, U_BACK + T, W_BANO + T, 0.24, M["cielo"])

    # ---------- VESTÍBULO DE CADA PISO (u = 0 .. U_VEST, sin solape coplanar con Planta4_Piso en u=0)
    for f in range(N_PISOS):
        zf = f * H_PISO
        b(U_VEST/2, 0.0, zf - 0.10, U_VEST, W_ST, 0.20, M["piso"])
        b(0.24, 0.0, zf + 0.002, 0.24, W_ST - 0.10, 0.004, M["piso_franja"])
        if f == 0:
            # Losa inferior bajo el primer piso sin solapar con vestíbulo
            b((U_VEST + U_BACK)/2, 0.0, -0.10, U_BACK - U_VEST, W_ST, 0.20, M["piso"])
            b(U_BACK + T/2, 0.0, 0.75, T, W_ST, 1.50, pd_a)
        if f == N_PISOS - 1:
            # Baranda de seguridad en el último piso (Planta 4) con remate negro y pasamanos inoxidable
            b(U_VEST, V_DER, zf + 0.48, 0.20, W_TR, 0.96, pd_d)
            b(U_VEST, V_DER, zf + 0.985, 0.24, W_TR + 0.04, 0.055, nb)
            b(U_VEST, 0.0, zf + 0.48, 0.24, 2*V_PAR, 0.96, pd_d)
            b(U_VEST, 0.0, zf + 0.985, 0.28, 2*V_PAR + 0.04, 0.055, nb)
            # Doble tubo inoxidable horizontal en la baranda superior
            for zh in (0.68, 0.90):
                b(U_VEST - 0.15, V_DER/2, zf + zh, 0.032, W_TR + 2*V_PAR, 0.032, ac)

    # ---------- HELPER: ESCALÓN BITONO + BARREDERA VERDE ESCALONADA (fotos 2, 5, 8, 9, 10)
    W_BORDE = 0.28                      # franja gris-verde a ambos lados del escalón (más ancho para tramos de 2.07 m)
    W_CENTRO = W_TR - 2 * W_BORDE       # centro baldosa clara (1.51 m)

    def escalon(uk, v_c, zk_top, nariz_sign, v_muro_ext):
        # Centro claro + 2 franjas laterales gris-verde
        b(uk, v_c, zk_top - CONTRA/2, HUELLA + 0.01, W_CENTRO, CONTRA, M["piso"])
        for s_b in (-1, 1):
            b(uk, v_c + s_b * (W_CENTRO/2 + W_BORDE/2), zk_top - CONTRA/2, HUELLA + 0.01, W_BORDE, CONTRA, M["piso_franja"])
        # Perfil antideslizante negro en el borde frontal del escalón
        b(uk + nariz_sign * (HUELLA/2 - 0.018), v_c, zk_top + 0.003, 0.036, W_TR - 0.01, 0.008, nb)
        # Barredera verde oscura escalonada contra el muro exterior (foto 2 y 10)
        b(uk, v_muro_ext, zk_top + 0.05, HUELLA + 0.02, 0.022, 0.10, M["zocalo_verde"])

    # ---------- 3 TRAMOS COMPLETOS EN U ENTRE LOS 4 PISOS (0->3, 3->6, 6->9 m)
    for f in range(N_PISOS - 1):
        zf = f * H_PISO
        zmid = zf + H_PISO / 2.0

        # --- Tramo 1 (derecha, sube de zf a zmid desde U_VEST hasta U_MID) ---
        for k in range(N_P):
            uk = U_VEST + (k + 0.5) * HUELLA
            zk_top = zf + (k + 1) * CONTRA
            escalon(uk, V_DER, zk_top, -1, W_ST/2 - 0.012)
        # Losa inclinada blanca debajo del tramo 1 (extremos verticales limpios, cubre esquinas inferiores de peldaños)
        bs((U_VEST + U_MID)/2, V_DER, (zf + zmid)/2 - 0.16, U_MID - U_VEST, W_TR, 0.24, M["pared_blanca"], slope_u=+SLOPE_R)
        # Nariz vertical del murete divisor central (u = U_VEST - 0.14 .. U_VEST) + remate negro horizontal
        b(U_VEST - 0.07, 0.0, zf + 0.47, 0.14, 2*V_PAR, 0.94, pd_d)
        b(U_VEST - 0.07, 0.0, zf + 0.97, 0.16, 2*V_PAR + 0.04, 0.06, nb)
        # Murete divisor central lado derecho (v = 0..+V_PAR) + remate negro brillante sin cruzar al tramo izquierdo
        bs((U_VEST + U_MID)/2, +V_PAR/2, (zf + zmid)/2 + 0.46, U_MID - U_VEST, V_PAR - 0.002, 0.96, pd_d, slope_u=+SLOPE_R)
        bs((U_VEST + U_MID)/2, (V_PAR + 0.02)/2, (zf + zmid)/2 + 0.97, U_MID - U_VEST, V_PAR + 0.02, 0.06, nb, slope_u=+SLOPE_R)
        # Doble pasamanos tubular de acero inoxidable envolvente en la nariz del murete (foto 2 y 9!)
        for zh in (0.64, 0.88):
            bs((U_VEST + U_MID)/2, +V_PAR + 0.055, (zf + zmid)/2 + zh, U_MID - U_VEST, 0.032, 0.032, ac, slope_u=+SLOPE_R)
            b(U_VEST - 0.095, +V_PAR + 0.055, zf + zh, 0.19, 0.032, 0.032, ac)          # retorno lateral hacia la nariz
            b(U_VEST - 0.095, -V_PAR - 0.055, zf + zh, 0.19, 0.032, 0.032, ac)
            b(U_VEST - 0.19, 0.0, zf + zh, 0.032, 2*V_PAR + 0.14, 0.032, ac)            # barra frontal en U
        # Dos platinas verticales de acero inoxidable en la nariz del murete (foto 2 y 9!)
        for sv_p in (-0.075, 0.075):
            b(U_VEST - 0.148, sv_p, zf + 0.47, 0.020, 0.045, 0.94, ac)
        # Pasamanos tubular de acero inoxidable en el muro derecho
        bs((U_VEST + U_MID)/2, W_ST/2 - 0.075, (zf + zmid)/2 + 0.92, U_MID - U_VEST, 0.036, 0.036, ac, slope_u=+SLOPE_R)
        for frac in (0.18, 0.50, 0.82):
            b(U_VEST + frac*(U_MID - U_VEST), W_ST/2 - 0.035, zf + frac*(H_PISO/2) + 0.90, 0.025, 0.07, 0.025, ac)

        # --- Descanso intermedio (u = U_MID .. U_BACK, z = zmid) abierto directo hacia Bloque D / Bloque C (sin puerta de vidrio en los 3 pisos) ---
        b((U_MID + U_BACK)/2, 0.0, zmid - 0.10, U_BACK - U_MID, W_ST, 0.20, M["piso"])
        b(U_BACK - 0.18, 0.0, zmid + 0.002, 0.22, W_ST - 0.10, 0.004, M["piso_franja"])
        # Remate vertical del murete divisor en el giro del descanso intermedio (u = U_MID .. U_MID + 0.14)
        b(U_MID + 0.07, 0.0, zmid + 0.47, 0.14, 2*V_PAR, 0.94, pd_d)
        b(U_MID + 0.07, 0.0, zmid + 0.97, 0.16, 2*V_PAR + 0.04, 0.06, nb)
        # Luz de emergencia blanca sobre la viga del paso abierto hacia Bloque D / Bloque C
        b(U_BACK - 0.08, 0.0, zmid + RH + 0.12, 0.08, 0.26, 0.11, M["pared_blanca"])
        # (Paso libre de 6.00 m en los 3 pisos hacia Bloque D / Bloque C sin mampara ni puerta de vidrio)

        # Cierre superior sobre el último descanso intermedio (z = 10.74 .. 12.00 m, sobre cubierta Bloque C/D sin solape)
        if f == N_PISOS - 2:
            z_top_l = zmid + H_PISO + 0.24
            if H_TOT > z_top_l:
                b(U_BACK, 0.0, (z_top_l + H_TOT)/2, T, W_ST, H_TOT - z_top_l, pd_a)

        # --- Tramo 2 (izquierda, regresa subiendo de zmid a zf+H_PISO desde U_MID hacia U_VEST) ---
        for k in range(N_P):
            uk = U_MID - (k + 0.5) * HUELLA
            zk_top = zmid + (k + 1) * CONTRA
            escalon(uk, V_IZQ, zk_top, +1, -W_ST/2 + 0.012)
        # Losa inclinada blanca debajo del tramo 2 (visible al frente izquierda en fotos 1, 2 y 9!)
        bs((U_VEST + U_MID)/2, V_IZQ, (zmid + zf + H_PISO)/2 - 0.16, U_MID - U_VEST, W_TR, 0.24, M["pared_blanca"], slope_u=-SLOPE_R)
        # Murete divisor lado izquierdo (v = -V_PAR..0) + remate negro + pasamanos inoxidable en rampa 2
        bs((U_VEST + U_MID)/2, -V_PAR/2, (zmid + zf + H_PISO)/2 + 0.46, U_MID - U_VEST, V_PAR - 0.002, 0.96, pd_d, slope_u=-SLOPE_R)
        bs((U_VEST + U_MID)/2, -(V_PAR + 0.02)/2, (zmid + zf + H_PISO)/2 + 0.97, U_MID - U_VEST, V_PAR + 0.02, 0.06, nb, slope_u=-SLOPE_R)
        for zh in (0.64, 0.88):
            bs((U_VEST + U_MID)/2, -V_PAR - 0.055, (zmid + zf + H_PISO)/2 + zh, U_MID - U_VEST, 0.032, 0.032, ac, slope_u=-SLOPE_R)
        # Pasamanos tubular de acero inoxidable en el muro izquierdo
        bs((U_VEST + U_MID)/2, -W_ST/2 + 0.075, (zmid + zf + H_PISO)/2 + 0.92, U_MID - U_VEST, 0.036, 0.036, ac, slope_u=-SLOPE_R)
        for frac in (0.18, 0.50, 0.82):
            b(U_MID - frac*(U_MID - U_VEST), -W_ST/2 + 0.035, zmid + frac*(H_PISO/2) + 0.90, 0.025, 0.07, 0.025, ac)
        # Señalética ESPE 'BAJE / SUBA POR LA DERECHA' a altura visual sobre el pasamanos izquierdo (fotos 5, 8 y 10)
        b(U_VEST + 0.85, -W_ST/2 + 0.015, zf + H_PISO + 1.05, 0.34, 0.012, 0.42, M["letrero"])
        b(U_VEST + 0.85, -W_ST/2 + 0.023, zf + H_PISO + 1.21, 0.30, 0.005, 0.07, M["verde_espe"])
        # Señal verde 'VIA DE EVACUACION' alta en la pared del murete mirando a quien baja (fotos 5 y 8)
        if f < N_PISOS - 2:
            b(U_VEST + 1.05, -V_PAR - 0.012, zf + H_PISO + 1.38, 0.22, 0.012, 0.34, M["verde_senal"])
            b(U_VEST + 1.05, -V_PAR - 0.020, zf + H_PISO + 1.42, 0.12, 0.005, 0.14, M["letrero"])

shell("Gradas_NO", lambda mb: caja_gradas(mb, H_X0, (NW_Y0 + NW_Y1)/2, -1), C_GRADAS)
shell("Gradas_SE", lambda mb: caja_gradas(mb, H_X1, (SE_Y0 + SE_Y1)/2, +1), C_GRADAS)
print(f"Edificio: {N_PISOS} pisos (Planta 4 en z={Z_PLANTA4:.1f} m) + 2 cajas de gradas en U (20 escalones/nivel) y alcobas de ascensor")


# ================================================================== BLOQUES ADYACENTES DEL PLANO GENERAL (Opción A Quest VR)
# - Bloque H (Norte de Planta 4, espejo 180° de G-400, 4 niveles en z = 0, 3, 6, 9 m, sin mobiliario interior)
# - Bloque D (Este tras Gradas_SE, 3 pisos desfasados z = 1.5, 4.5, 7.5 m + basamento 0..1.5 m, Auditorio D + aulas + oficinas)
# - Bloque C (Oeste tras Gradas_NO, 3 pisos desfasados z = 1.5, 4.5, 7.5 m + basamento 0..1.5 m, Centro/Unidad Apoyo + aulas)
# - Sin gradas metálicas de emergencia exteriores todavía (se dejan puertas de salida de emergencia cerradas al fondo)
C_EXT = coll("BLOQUES_H_C_D", C_PISO)

def _ventana_ext_h(mb, x0, x1, y, pd_=None, pn_=None, vd_=None):
    if x1 - x0 < 0.35:
        return
    pd_ = pd_ or M["pared"]; pn_ = pn_ or M["perfil_negro"]; vd_ = vd_ or M["vidrio"]
    mb.box(((x0+x1)/2, y, 0.475), (x1-x0, T, 0.95), pd_)
    mb.box(((x0+x1)/2, y, RH - 0.10), (x1-x0, T, 0.20), pd_)
    mb.box(((x0+x1)/2, y, 0.975), (x1-x0, 0.08, 0.05), pn_)
    mb.box(((x0+x1)/2, y, 2.475), (x1-x0, 0.08, 0.05), pn_)
    n_m = max(1, round((x1 - x0) / 1.8))
    for k in range(n_m + 1):
        xm = x0 + k * (x1 - x0) / n_m
        mb.box((xm, y, 1.725), (0.045, 0.08, 1.50), pn_)
    mb.box(((x0+x1)/2, y, 1.725), (x1-x0 - 0.05, 0.010, 1.45), vd_)

def _ventana_ext_v(mb, y0, y1, x, pd_=None, pn_=None, vd_=None):
    if y1 - y0 < 0.35:
        return
    pd_ = pd_ or M["pared"]; pn_ = pn_ or M["perfil_negro"]; vd_ = vd_ or M["vidrio"]
    mb.box((x, (y0+y1)/2, 0.475), (T, y1-y0, 0.95), pd_)
    mb.box((x, (y0+y1)/2, RH - 0.10), (T, y1-y0, 0.20), pd_)
    mb.box((x, (y0+y1)/2, 0.975), (0.08, y1-y0, 0.05), pn_)
    mb.box((x, (y0+y1)/2, 2.475), (0.08, y1-y0, 0.05), pn_)
    n_m = max(1, round((y1 - y0) / 1.8))
    for k in range(n_m + 1):
        ym = y0 + k * (y1 - y0) / n_m
        mb.box((x, ym, 1.725), (0.08, 0.045, 1.50), pn_)
    mb.box((x, (y0+y1)/2, 1.725), (0.010, y1-y0 - 0.05, 1.45), vd_)

def _puerta_cerrada_v(mb, x, yc, w=0.95, h=2.15, mat_hoja=None):
    mat_hoja = mat_hoja or M["puerta_verde"]
    mb.box((x, yc, h/2), (0.055, w, h), mat_hoja)
    mb.box((x, yc - w/2 - 0.025, h/2), (0.10, 0.05, h), M["perfil_negro"])
    mb.box((x, yc + w/2 + 0.025, h/2), (0.10, 0.05, h), M["perfil_negro"])
    mb.box((x, yc, h + 0.025), (0.10, w + 0.10, 0.05), M["perfil_negro"])
    mb.box((x, yc, (h + 0.05 + RH)/2), (T, w + 0.10, RH - h - 0.05), M["pared"])

def _puerta_cerrada_h(mb, xc, y, w=0.95, h=2.15, mat_hoja=None):
    mat_hoja = mat_hoja or M["puerta_verde"]
    mb.box((xc, y, h/2), (w, 0.055, h), mat_hoja)
    mb.box((xc - w/2 - 0.025, y, h/2), (0.05, 0.10, h), M["perfil_negro"])
    mb.box((xc + w/2 + 0.025, y, h/2), (0.05, 0.10, h), M["perfil_negro"])
    mb.box((xc, y, h + 0.025), (w + 0.10, 0.10, 0.05), M["perfil_negro"])
    mb.box((xc, y, (h + 0.05 + RH)/2), (w + 0.10, T, RH - h - 0.05), M["pared"])

def _muro_con_puerta_v(mb, x, y0, y1, yc, w=0.95):
    if yc - w/2 - 0.05 > y0:
        a, b_ = y0, yc - w/2 - 0.05
        mb.box((x, (a+b_)/2, RH/2), (T, b_-a, RH), M["pared"])
    if y1 > yc + w/2 + 0.05:
        a, b_ = yc + w/2 + 0.05, y1
        mb.box((x, (a+b_)/2, RH/2), (T, b_-a, RH), M["pared"])
    _puerta_cerrada_v(mb, x, yc, w=w)

def _muro_con_puerta_h(mb, x0, x1, y, xc, w=0.95):
    if xc - w/2 - 0.05 > x0:
        a, b_ = x0, xc - w/2 - 0.05
        mb.box(((a+b_)/2, y, RH/2), (b_-a, T, RH), M["pared"])
    if x1 > xc + w/2 + 0.05:
        a, b_ = xc + w/2 + 0.05, x1
        mb.box(((a+b_)/2, y, RH/2), (b_-a, T, RH), M["pared"])
    _puerta_cerrada_h(mb, xc, y, w=w)

def _flecha_piso(mb, x, y, rumbo_deg):
    """Flecha verde plana en el piso (16 tris) para rutas de evacuación en Bloques C y D."""
    rot = math.radians(-rumbo_deg)
    mb.box((x, y, 0.0025), (0.14, 0.42, 0.004), M["verde_senal"], rot_z=rot)
    # Punta triangular sencilla (dos cajas en V)
    rad = math.radians(90 - rumbo_deg)
    fx, fy = math.cos(rad), math.sin(rad)
    mb.box((x + fx*0.18, y + fy*0.18, 0.0028), (0.28, 0.14, 0.004), M["verde_senal"], rot_z=rot + math.radians(45))

# ---------- 1) BLOQUE H (H-400, espejo 180° de G-400 al Norte de Planta 4: Y = 41.81 .. 59.62 m)
# Espejo exacto alrededor del centro del hall (HALL_CX = 18.89, HALL_CY = 29.81):
#   x' = 2*HALL_CX - x = 37.78 - x,   y' = 2*HALL_CY - y = 59.62 - y
def _mx(x): return 2.0 * HALL_CX - x
def _my(y): return 2.0 * HALL_CY - y

def bloque_h_nivel(mb):
    pd, sl = M["pared"], 0.30
    # Dos rectángulos de la huella en T de H-400 (espejo exacto de G-400)
    hx_w0, hx_w1 = _mx(X(1042.5)), _mx(X(330.5))   # 12.38 .. 30.89 m (parte frontal junto a H-400)
    hy_f0, hy_f1 = H_Y1, _my(Y(361.5))             # 41.81 .. 47.79 m
    hx_b0, hx_b1 = _mx(X(1050.5)), _mx(X(65.5))    # 12.17 .. 37.78 m (cuerpo principal de 4 aulas + pasillo)
    hy_b0, hy_b1 = _my(Y(361.5)), _my(Y(816.5))    # 47.79 .. 59.62 m

    # Pisos y cielos rasos (sin solapar con el hall en Y = H_Y1)
    mb.box(((hx_w0+hx_w1)/2, (hy_f0+hy_f1)/2, -0.05), (hx_w1-hx_w0, hy_f1-hy_f0, 0.10), M["piso"])
    mb.box(((hx_b0+hx_b1)/2, (hy_b0+hy_b1)/2, -0.05), (hx_b1-hx_b0, hy_b1-hy_b0, 0.10), M["piso"])
    mb.box(((hx_w0+hx_w1)/2, (hy_f0+hy_f1)/2, RH + sl/2), (hx_w1-hx_w0, hy_f1-hy_f0, sl), M["cielo"])
    mb.box(((hx_b0+hx_b1)/2, (hy_b0+hy_b1)/2, RH + sl/2), (hx_b1-hx_b0, hy_b1-hy_b0, sl), M["cielo"])

    # Fajas de losa perimetral exterior (z = RH .. RH+0.30)
    for (xa, ya, xb, yb) in ((hx_w0, hy_f0, hx_w1, hy_f1), (hx_b0, hy_b0, hx_b1, hy_b1)):
        mb.box(((xa+xb)/2, yb, RH + sl/2), (xb-xa+T, T, sl), pd)
        mb.box((xa, (ya+yb)/2, RH + sl/2), (T, yb-ya, sl), pd)
        mb.box((xb, (ya+yb)/2, RH + sl/2), (T, yb-ya, sl), pd)
    mb.box(((hx_w1+hx_b1)/2, hy_b0, RH + sl/2), (hx_b1-hx_w1+T, T, sl), pd)

    # Muros exteriores con ventanales panorámicos
    _ventana_ext_h(mb, hx_b0 + 0.4, hx_b1 - 0.4, hy_b1)                      # fachada norte (4 aulas H)
    mb.box((hx_b0 + 0.2, hy_b1, RH/2), (0.4, T, RH), pd)
    mb.box((hx_b1 - 0.2, hy_b1, RH/2), (0.4, T, RH), pd)
    _ventana_ext_v(mb, hy_f0 + 0.4, hy_f1 - 0.4, hx_w0)                      # costado oeste frontal
    _ventana_ext_v(mb, hy_f0 + 0.4, hy_f1 - 0.4, hx_w1)                      # costado este frontal
    _ventana_ext_v(mb, hy_b0 + 0.4, hy_b1 - 0.4, hx_b0)                      # costado oeste trasero
    _ventana_ext_v(mb, hy_b0 + 0.4, hy_b1 - 0.4, hx_b1)                      # costado este trasero
    mb.box(((hx_w1+hx_b1)/2, hy_b0, RH/2), (hx_b1-hx_w1, T, RH), pd)         # cierre sur ala este (Oficina/Bodegas H)

    # Divisiones interiores clave (pasillo más amplio de 5.0 m + 6 aulas espejo reducidas con puertas cerradas)
    hy_pas_n = _my(Y(511.5)) + 1.10  # pasillo Bloque H ampliado (+1.10 m), aulas norte reducidas
    hx_sal0, hx_sal1 = _mx(X(747.5)) - 0.45, _mx(X(625.5)) + 0.45   # pasillo acceso H-400 más amplio (~4.0 m)
    mb.box((hx_sal0, (hy_f0 + hy_f1)/2, RH/2), (T, hy_f1 - hy_f0, RH), pd)
    mb.box((hx_sal1, (hy_f0 + hy_f1)/2, RH/2), (T, hy_f1 - hy_f0, RH), pd)
    _muro_con_puerta_h(mb, hx_w0, hx_sal0, hy_f1, hx_sal0 - 1.15)
    _muro_con_puerta_h(mb, hx_sal1, hx_w1, hy_f1, hx_sal1 + 1.15)
    # 4 aulas norte de Bloque H
    xs_h4 = [hx_b0, _mx(X(805.5)), _mx(X(570.5)), _mx(X(320.5)), hx_b1]
    for xi in xs_h4[1:-1]:
        mb.box((xi, (hy_pas_n + hy_b1)/2, RH/2), (T, hy_b1 - hy_pas_n, RH), pd)
    for k in range(4):
        xa, xb = xs_h4[k], xs_h4[k+1]
        _muro_con_puerta_h(mb, xa, xb, hy_pas_n, (xa+xb)/2)
    # Columnas perimetrales
    for cx in xs_h4:
        mb.box((cx, hy_b1, RH/2), (0.36, 0.36, RH), pd)
        mb.box((cx, hy_pas_n, RH/2), (0.32, 0.32, RH), pd)

ob_h_base = shell("Bloque_H_P1", bloque_h_nivel, C_EXT)
for f in range(1, N_PISOS):
    nh = bpy.data.objects.new(f"Bloque_H_P{f+1}", ob_h_base.data)
    nh.location.z = f * H_PISO
    C_EXT.objects.link(nh)
# Techo superior final de Bloque H en z = 12.0 m
def _techo_h(mb):
    hx_w0, hx_w1 = _mx(X(1042.5)), _mx(X(330.5))
    hy_f0, hy_f1 = H_Y1, _my(Y(361.5))
    hx_b0, hx_b1 = _mx(X(1050.5)), _mx(X(65.5))
    hy_b0, hy_b1 = _my(Y(361.5)), _my(Y(816.5))
    mb.box(((hx_w0+hx_w1)/2, (hy_f0+hy_f1)/2, N_PISOS*H_PISO + 0.10), (hx_w1-hx_w0+T, hy_f1-hy_f0+T, 0.20), M["cielo"])
    mb.box(((hx_b0+hx_b1)/2, (hy_b0+hy_b1)/2, N_PISOS*H_PISO + 0.10), (hx_b1-hx_b0+T, hy_b1-hy_b0+T, 0.20), M["cielo"])
shell("Bloque_H_Techo", _techo_h, C_EXT)


# ---------- 2) BLOQUE D (Este tras Gradas_SE, pisos desfasados z = 1.50, 4.50, 7.50 m)
# X = 36.79 .. 52.79 m (16.00 m: fila oeste 5.20 m + pasillo amplio 5.20 m + fila este 5.60 m)
# Y = -5.59 .. 31.81 m (37.40 m: Auditorio D al Norte + vestíbulo Gradas_SE/Baños + 4 tramos de aulas/oficinas al Sur)
XD0 = H_X1 + 5.90                 # 36.79 m (coincide exacto con U_BACK de Gradas_SE)
XD_CW0, XD_CW1 = XD0 + 5.20, XD0 + 10.40  # pasillo central amplio de 5.20 m (41.99 .. 47.19 m)
XD1 = XD0 + 16.00                 # 52.79 m
YD_N_AUD = SE_Y1 + 8.00           # 31.81 m (borde norte de Auditorio D)
YD_VEST1 = SE_Y1                  # 23.81 m (Auditorio D ampliado hasta el borde norte de Gradas_SE: 8.00 x 16.00 m!)
YD_VEST0 = SE_Y0                  # 19.41 m (borde sur de Gradas_SE -> pasillo transversal abierto de 4.40 m!)
YD_S = YD_VEST0 - 25.00           # -5.59 m (4 módulos de 6.25 m hacia el Sur)

def bloque_d_nivel(mb, con_puerta_acceso=False):
    pd, pd_a, pd_d, pn, vd, sl = M["pared"], M["pared_alta"], M["pared_dado"], M["perfil_negro"], M["vidrio"], 0.30
    ac = M["acero_ascensor"]
    # Losa de piso y cielo raso completo del nivel
    mb.box(((XD0+XD1)/2, (YD_S+YD_N_AUD)/2, -0.05), (XD1-XD0, YD_N_AUD-YD_S, 0.10), M["piso"])
    mb.box(((XD0+XD1)/2, (YD_S+YD_N_AUD)/2, RH + sl/2), (XD1-XD0, YD_N_AUD-YD_S, sl), M["cielo"])
    # Franjas oscuras del pasillo y vestíbulo (continuidad visual con el resto del campus)
    mb.box((XD_CW0 + 0.24, (YD_S + YD_VEST1)/2, 0.002), (0.20, YD_VEST1 - YD_S - 0.6, 0.004), M["piso_franja"])
    mb.box((XD_CW1 - 0.24, (YD_S + YD_VEST1)/2, 0.002), (0.20, YD_VEST1 - YD_S - 0.6, 0.004), M["piso_franja"])
    # Faja de losa perimetral (z = RH .. RH+0.30, sin solape coplanar con cielo interior)
    mb.box(((XD0+XD1)/2, YD_S - T/2, RH + sl/2), (XD1-XD0+T, T, sl), pd)
    mb.box(((XD0+XD1)/2, YD_N_AUD + T/2, RH + sl/2), (XD1-XD0+T, T, sl), pd)
    mb.box((XD1 + T/2, (YD_S+YD_N_AUD)/2, RH + sl/2), (T, YD_N_AUD-YD_S, sl), pd)
    mb.box((XD0 - T/2, (YD_S+YD_N_AUD)/2, RH + sl/2), (T, YD_N_AUD-YD_S, sl), pd)

    # Fachada Este (exterior, YD_S .. YD_N_AUD):
    # - Aulas al Sur con pilares exteriores acentuados en verde ESPE (foto 4)
    # - Pasillo abierto (YD_VEST0..YD_VEST1): en Piso 1 salida acristalada completa de piso a techo con puertas abiertas + rótulos (foto 2); en Pisos 2-3 ventanal panorámico con portal verde ESPE
    # - Auditorio D / Centro de Estudios de Posgrado al Norte: muro sólido blanco arquitectónico sin ventanas al Este (foto 4)
    bay_ys = [YD_S + k * 6.25 for k in range(5)]     # -7.19, -0.94, 5.31, 11.56, 17.81
    for k in range(4):
        _ventana_ext_v(mb, bay_ys[k] + 0.45, bay_ys[k+1] - 0.45, XD1)
        mb.box((XD1, bay_ys[k], RH/2), (0.38, 0.38, RH), pd)
        mb.box((XD1 + 0.20, bay_ys[k], H_PISO/2), (0.06, 0.40, H_PISO), M["verde_espe"])
    # Muro sólido blanco del Auditorio D / Posgrado al Este (foto 4)
    mb.box((XD1, (YD_VEST1 + YD_N_AUD)/2, RH/2), (T, YD_N_AUD - YD_VEST1, RH), M["pared_blanca"])
    # Pilares en los bordes del portal de entrada
    mb.box((XD1, YD_VEST0, RH/2), (0.42, 0.42, RH), pd)
    mb.box((XD1, YD_VEST1, RH/2), (0.42, 0.42, RH), pd)
    mb.box((XD1, YD_N_AUD, RH/2), (0.38, 0.38, RH), M["pared_blanca"])

    if con_puerta_acceso:
        # ---------- SALIDA ACRISTALADA DE PISO A TECHO CON PUERTAS ABIERTAS HACIA ADENTRO (Foto 2)
        yc_d = (YD_VEST0 + YD_VEST1) / 2            # 20.81 m
        y_s0, y_s1 = YD_VEST0 + 0.32, YD_VEST1 - 0.32   # 18.13 .. 23.49 m (mampara completa 5.36 m)
        y_d0, y_d1 = yc_d - 1.10, yc_d + 1.10       # vano central abierto de 2.20 m
        # Jamba izquierda/derecha, jambas del vano central, travesaño horizontal en z=2.20 y cabezal superior
        mb.box((XD1, y_s0 + 0.03, RH/2), (0.10, 0.06, RH), pn)
        mb.box((XD1, y_s1 - 0.03, RH/2), (0.10, 0.06, RH), pn)
        mb.box((XD1, y_d0, RH/2), (0.10, 0.06, RH), pn)
        mb.box((XD1, y_d1, RH/2), (0.10, 0.06, RH), pn)
        mb.box((XD1, yc_d, 2.20), (0.10, y_s1 - y_s0, 0.06), pn)
        mb.box((XD1, yc_d, RH - 0.03), (0.10, y_s1 - y_s0, 0.06), pn)
        # Riel inferior solo en paños fijos laterales (centro 2.20 m libre a ras de piso)
        mb.box((XD1, (y_s0 + y_d0)/2, 0.03), (0.10, y_d0 - y_s0, 0.06), pn)
        mb.box((XD1, (y_d1 + y_s1)/2, 0.03), (0.10, y_s1 - y_d1, 0.06), pn)
        # Paños de vidrio de piso a techo laterales + montante superior completo
        mb.box((XD1, (y_s0 + y_d0)/2, 1.12), (0.010, y_d0 - y_s0 - 0.08, 2.12), vd)
        mb.box((XD1, (y_d1 + y_s1)/2, 1.12), (0.010, y_s1 - y_d1 - 0.08, 2.12), vd)
        mb.box((XD1, yc_d, 2.44), (0.010, y_s1 - y_s0 - 0.08, 0.44), vd)
        # Dos hojas de vidrio abiertas ~85° hacia adentro del pasillo (-X) con barra antipánico horizontal negra (foto 2!)
        for (yh, ang_deg) in ((y_d0 + 0.04, 5.0), (y_d1 - 0.04, -5.0)):
            ang = math.radians(ang_deg)
            lw = 1.04
            cx_h = XD1 - 0.06 - (lw/2) * math.cos(ang)
            cy_h = yh + (lw/2) * math.sin(ang)
            ux, uy = -math.cos(ang), math.sin(ang)
            # Marco perimetral negro (vertical bisagra, vertical cierre, superior, inferior) + vidrio + barra horizontal
            mb.box((XD1 - 0.06 + ux*0.03, yh + uy*0.03, 1.08), (0.06, 0.05, 2.16), pn, rot_z=ang)
            mb.box((XD1 - 0.06 + ux*(lw - 0.03), yh + uy*(lw - 0.03), 1.08), (0.06, 0.05, 2.16), pn, rot_z=ang)
            mb.box((cx_h, cy_h, 2.13), (lw, 0.05, 0.06), pn, rot_z=ang)
            mb.box((cx_h, cy_h, 0.04), (lw, 0.05, 0.08), pn, rot_z=ang)
            mb.box((cx_h, cy_h, 1.09), (lw - 0.12, 0.010, 2.02), vd, rot_z=ang)
            mb.box((cx_h, cy_h, 1.02), (lw - 0.06, 0.11, 0.045), pn, rot_z=ang)
        # Rótulo interior "SALIDA DE EMERGENCIA" + placas "D" y "C" sobre el montante de vidrio (fotos 2 y 3)
        mb.box((XD1 - 0.028, yc_d, 2.44), (0.015, 0.90, 0.34), M["letrero"])
        mb.box((XD1 - 0.037, yc_d, 2.44), (0.005, 0.84, 0.28), M["verde_senal"])
        texto(mb, "SALIDA DE\nEMERGENCIA", (XD1 - 0.042, yc_d, 2.44), 0.075, M["letrero"], rot_z=-math.pi/2)
        for (yl, ltr) in ((yc_d - 0.68, "D"), (yc_d + 0.68, "C")):
            mb.box((XD1, yl, 2.45), (0.022, 0.42, 0.44), M["letrero"])
            texto(mb, ltr, (XD1 + 0.015, yl, 2.42), 0.24, M["plastico_negro"], rot_z=math.pi/2)
            texto(mb, ltr, (XD1 - 0.015, yl, 2.42), 0.24, M["plastico_negro"], rot_z=-math.pi/2)
        # Señal verde SALIDA en el pilar derecho interior (foto 2)
        mb.box((XD1 - 0.22, YD_VEST0 + 0.24, 2.15), (0.012, 0.22, 0.28), M["verde_senal"])
        mb.box((XD1 - 0.23, YD_VEST0 + 0.24, 2.18), (0.004, 0.12, 0.12), M["letrero"])
    else:
        _ventana_ext_v(mb, YD_VEST0 + 0.30, YD_VEST1 - 0.30, XD1)
        # Acento verde ESPE exterior en el antepecho y losa del portal de entrada (pisos 2-3, foto 4, sin solape con muro)
        mb.box((XD1 + T/2 + 0.045, (YD_VEST0 + YD_VEST1)/2, 0.475), (0.04, YD_VEST1 - YD_VEST0 - 0.44, 0.95), M["verde_espe"])
        mb.box((XD1 + T/2 + 0.045, (YD_VEST0 + YD_VEST1)/2, RH + sl/2), (0.04, YD_VEST1 - YD_VEST0 - 0.44, sl), M["verde_espe"])

    # Fachada Oeste (XD0): abierta frente a Gradas_SE (YD_VEST0..YD_VEST1 = 6.00 m); 4 módulos exteriores completos al Sur y Auditorio D al Norte
    for k in range(4):
        _ventana_ext_v(mb, bay_ys[k] + 0.45, bay_ys[k+1] - 0.45, XD0)
        mb.box((XD0, bay_ys[k], RH/2), (0.38, 0.38, RH), pd)
    _ventana_ext_v(mb, YD_VEST1 + 0.45, YD_N_AUD - 0.45, XD0)
    mb.box((XD0, YD_N_AUD, RH/2), (0.38, 0.38, RH), pd)

    # Fachada Norte (Auditorio D) con ventanas altas
    _ventana_ext_h(mb, XD0 + 0.5, XD1 - 0.5, YD_N_AUD)

    # Fachada Sur (extremo del pasillo: puerta doble cerrada de emergencia, sin gradas exteriores todavía)
    _ventana_ext_h(mb, XD0 + 0.45, XD_CW0 - 0.45, YD_S)
    _ventana_ext_h(mb, XD_CW1 + 0.45, XD1 - 0.45, YD_S)
    # Puerta doble cerrada de salida de emergencia en el fondo del pasillo amplio
    _muro_con_puerta_h(mb, XD_CW0, XD_CW1, YD_S, (XD_CW0 + XD_CW1)/2, w=2.20)

    # Auditorio D ampliado hasta YD_VEST1 (línea negra): muro divisorio con puerta doble cerrada desde el pasillo/vestíbulo
    mb.box(((XD0 + XD_CW0)/2, YD_VEST1, RH/2), (XD_CW0 - XD0, T, RH), pd)
    _muro_con_puerta_h(mb, XD_CW0, XD1, YD_VEST1, (XD_CW0 + XD_CW1)/2, w=2.00)
    # Cuarto marcado con X eliminado: queda pasillo abierto continuo desde Gradas_SE (XD0) hasta el ventanal N–S en XD1!
    # Franja perimetral en el nuevo tramo de pasillo este + detalles interiores del Piso 1 (Foto 1!)
    if con_puerta_acceso:
        # Franjas amplias gris-verde a ambos lados del pasillo transversal + cierre frente a la salida (fotos 1 y 2)
        mb.box(((XD0 + XD1 - 0.45)/2, YD_VEST0 + 0.48, 0.0025), (XD1 - 0.45 - XD0, 0.30, 0.004), M["piso_franja"])
        mb.box(((XD0 + XD1 - 0.45)/2, YD_VEST1 - 0.48, 0.0025), (XD1 - 0.45 - XD0, 0.30, 0.004), M["piso_franja"])
        mb.box((XD1 - 0.55, (YD_VEST0 + YD_VEST1)/2, 0.0025), (0.30, YD_VEST1 - YD_VEST0 - 0.66, 0.004), M["piso_franja"])
        # Revestimiento bitono ESPE (dado amarillo + crema alto + zócalo verde) en muros del pasillo de acceso
        def bitono_h(x0_, x1_, y_face, s_in):
            w_ = x1_ - x0_
            if w_ < 0.1: return
            xc_ = (x0_ + x1_) / 2
            mb.box((xc_, y_face + s_in*0.010, 0.61), (w_, 0.016, 1.22), pd_d)
            mb.box((xc_, y_face + s_in*0.010, (1.22 + RH)/2), (w_, 0.016, RH - 1.22), pd_a)
            mb.box((xc_, y_face + s_in*0.020, 0.05), (w_, 0.012, 0.10), M["zocalo_verde"])
        bitono_h(XD0 + 0.05, (XD_CW0 + XD_CW1)/2 - 1.06, YD_VEST1 - T/2, -1)
        bitono_h((XD_CW0 + XD_CW1)/2 + 1.06, XD1 - 0.25, YD_VEST1 - T/2, -1)
        bitono_h(XD0 + 0.05, XD_CW0 - 0.18, YD_VEST0 + T/2, +1)
        bitono_h(XD_CW1 + 0.18, XD1 - 0.25, YD_VEST0 + T/2, +1)
        # Cenefas / fajas bajas perimetrales del cielo raso + viga transversal con letrero SALIDA (foto 1)
        mb.box(((XD0 + XD1)/2, YD_VEST0 + 0.35, RH - 0.11), (XD1 - XD0, 0.70, 0.22), M["pared_blanca"])
        mb.box(((XD0 + XD1)/2, YD_VEST1 - 0.35, RH - 0.11), (XD1 - XD0, 0.70, 0.22), M["pared_blanca"])
        mb.box((XD1 - 2.60, (YD_VEST0 + YD_VEST1)/2, RH - 0.12), (0.34, YD_VEST1 - YD_VEST0, 0.24), M["pared_blanca"])
        mb.box((XD1 - 2.78, (YD_VEST0 + YD_VEST1)/2, RH - 0.14), (0.015, 0.62, 0.20), M["verde_senal"])
        texto(mb, "SALIDA", (XD1 - 2.792, (YD_VEST0 + YD_VEST1)/2, RH - 0.14), 0.095, M["letrero"], rot_z=-math.pi/2)
        # --- Lado izquierdo / Norte (YD_VEST1): reja metálica negra, cartelera, bancas y tacho verde (foto 1)
        y_n = YD_VEST1 - T/2 - 0.03
        # Reja metálica negra al inicio junto a gradas (X = 37.15 .. 38.45)
        mb.box((37.80, y_n - 0.04, 2.22), (1.30, 0.05, 0.05), pn)
        mb.box((37.80, y_n - 0.04, 0.04), (1.30, 0.05, 0.05), pn)
        for k in range(12):
            mb.box((37.18 + k * 0.112, y_n - 0.04, 1.13), (0.025, 0.04, 2.18), pn)
        # Cartelera acristalada con marco de aluminio y avisos (X = 39.10 .. 40.70)
        mb.box((39.90, y_n - 0.02, 1.66), (1.62, 0.04, 0.78), ac)
        mb.box((39.90, y_n - 0.042, 1.66), (1.52, 0.01, 0.68), M["letrero"])
        for ix in (-0.48, 0.0, 0.48):
            for iz in (-0.14, 0.14):
                mb.box((39.90 + ix, y_n - 0.050, 1.66 + iz), (0.34, 0.005, 0.22), M["afiche"] if iz > 0 else M["gris_claro"])
        # Bancas de espera lado Norte (bajo cartelera + cerca de la salida)
        for bx in (39.90, 48.90):
            mb.box((bx, y_n - 0.24, 0.44), (1.35, 0.40, 0.04), M["madera_cerezo"])
            for sx in (-0.56, 0.56):
                mb.box((bx + sx, y_n - 0.24, 0.21), (0.04, 0.36, 0.42), M["metal_negro"])
        # Tacho verde junto a columna izquierda
        mb.box((41.25, y_n - 0.22, 0.36), (0.34, 0.32, 0.72), M["verde_senal"])
        mb.box((41.25, y_n - 0.22, 0.74), (0.36, 0.34, 0.04), pn)
        # --- Lado derecho / Sur (YD_VEST0): 3 cuadros, banca 3 puestos + mesita, gabinete rojo y 2 máquinas expendedoras (foto 1)
        y_s = YD_VEST0 + T/2 + 0.03
        # 3 cuadros informativos en pared
        for idx_q, qx in enumerate((38.30, 39.15, 40.00)):
            mb.box((qx, y_s + 0.02, 1.66), (0.54, 0.02, 0.38), pn)
            q_mat = (M["verde_espe"], M["afiche"], M["verde_senal"])[idx_q]
            mb.box((qx, y_s + 0.032, 1.66), (0.48, 0.008, 0.32), q_mat)
        # Banca de 3 asientos crema + mesita negra frente a la banca
        mb.box((39.20, y_s + 0.26, 0.42), (1.85, 0.08, 0.06), M["metal_negro"])
        for sx in (-0.75, 0.75):
            mb.box((39.20 + sx, y_s + 0.26, 0.21), (0.05, 0.42, 0.42), M["metal_negro"])
        for sx in (-0.58, 0.0, 0.58):
            mb.box((39.20 + sx, y_s + 0.30, 0.46), (0.46, 0.42, 0.04), M["letrero"])
            mb.box((39.20 + sx, y_s + 0.12, 0.68), (0.46, 0.04, 0.40), M["letrero"])
        mb.box((38.65, y_s + 0.68, 0.72), (0.72, 0.44, 0.035), M["metal_negro"])
        for lx_ in (-0.31, 0.31):
            for ly_ in (-0.17, 0.17):
                mb.box((38.65 + lx_, y_s + 0.68 + ly_, 0.35), (0.03, 0.03, 0.70), M["metal_negro"])
        # Gabinete rojo contra incendios junto a la columna
        mb.box((41.32, y_s + 0.10, 1.44), (0.52, 0.18, 0.68), M["rojo"])
        mb.box((41.32, y_s + 0.195, 1.48), (0.34, 0.01, 0.36), vd)
        # 2 Máquinas expendedoras negras cerca de la salida (X = 48.35 y 49.40, foto 1!)
        for vx in (48.35, 49.40):
            mb.box((vx, y_s + 0.38, 0.94), (0.90, 0.72, 1.88), M["plastico_negro"])
            mb.box((vx - 0.08, y_s + 0.745, 1.15), (0.58, 0.015, 1.15), vd)
            mb.box((vx - 0.08, y_s + 0.730, 1.15), (0.54, 0.01, 1.10), M["pared_blanca"])
            for sz in (0.76, 1.00, 1.24, 1.48):
                mb.box((vx - 0.08, y_s + 0.738, sz), (0.52, 0.012, 0.03), M["gris_claro"])
            mb.box((vx + 0.29, y_s + 0.745, 1.10), (0.14, 0.015, 0.42), ac)
            mb.box((vx - 0.08, y_s + 0.745, 0.34), (0.56, 0.015, 0.24), M["negro_brillante"])
    else:
        mb.box(((XD_CW1 + XD1)/2, YD_VEST0 + 0.24, 0.002), (XD1 - XD_CW1 - 0.3, 0.20, 0.004), M["piso_franja"])
        mb.box(((XD_CW1 + XD1)/2, YD_VEST1 - 0.24, 0.002), (XD1 - XD_CW1 - 0.3, 0.20, 0.004), M["piso_franja"])

    # 4 Aulas grandes en fila Este (D-401, D-402, D-404 + aula junto a Auditorio)
    for k in range(4):
        ya, yb = bay_ys[k], bay_ys[k+1]
        mb.box(((XD_CW1 + XD1)/2, yb, RH/2), (XD1 - XD_CW1, T, RH), pd)
        _muro_con_puerta_v(mb, XD_CW1, ya, yb, yb - 1.15)
        mb.box((XD_CW1, ya, RH/2), (0.32, 0.32, RH), pd)

    # Oficinas + D-403 en fila Oeste (4 módulos al Sur del vestíbulo de Gradas_SE)
    for k in range(4):
        ya, yb = bay_ys[k], bay_ys[k+1]
        mb.box(((XD0 + XD_CW0)/2, yb, RH/2), (XD_CW0 - XD0, T, RH), pd)
        _muro_con_puerta_v(mb, XD_CW0, ya, yb, ya + 1.15)
        mb.box((XD_CW0, ya, RH/2), (0.32, 0.32, RH), pd)

    # Luminarias de pasillo amplio (doble línea en pasillo de 5.20 m + vestíbulo abierto hasta ventanal N-S)
    xc_cor = (XD_CW0 + XD_CW1) / 2
    for ly in (YD_S + 3.0, YD_S + 9.0, YD_S + 15.0, YD_S + 21.0, (YD_VEST0 + YD_VEST1)/2):
        mb.box((xc_cor - 1.15, ly, RH - 0.02), (0.60, 1.20, 0.04), M["luz"])
        mb.box((xc_cor + 1.15, ly, RH - 0.02), (0.60, 1.20, 0.04), M["luz"])
    mb.box((XD0 + 2.6, (YD_VEST0 + YD_VEST1)/2, RH - 0.02), (0.60, 1.20, 0.04), M["luz"])
    mb.box((XD_CW1 + 2.8, (YD_VEST0 + YD_VEST1)/2, RH - 0.02), (0.60, 1.20, 0.04), M["luz"])
    # Flechas: mitad sur apunta al Sur (180°), mitad norte apunta al Norte (0°) hacia Gradas_SE y gira al Oeste (270°)
    for fy in (YD_S + 2.8, YD_S + 7.2, YD_S + 11.5):
        _flecha_piso(mb, xc_cor, fy, 180)
    for fy in (YD_S + 16.0, YD_S + 20.5, YD_VEST0 + 0.8):
        _flecha_piso(mb, xc_cor, fy, 0)
    _flecha_piso(mb, XD0 + 3.0, (SE_Y0 + SE_Y1)/2, 270)

ob_d_n1 = shell("Bloque_D_N1", lambda mb: bloque_d_nivel(mb, con_puerta_acceso=True), C_EXT)
ob_d_n1.location.z = H_PISO / 2.0                 # z = 1.50 m (con puerta doble de vidrio al Este)
me_d_sup = mesh_from("Bloque_D_N_Sup", lambda mb: bloque_d_nivel(mb, con_puerta_acceso=False))
for f in range(1, N_PISOS - 1):                   # z = 4.50 m, z = 7.50 m (ventanal panorámico N–S)
    nd = bpy.data.objects.new(f"Bloque_D_N{f+1}", me_d_sup)
    nd.location.z = f * H_PISO + H_PISO / 2.0
    C_EXT.objects.link(nd)

def _basamento_y_techo_d(mb):
    # Basamento sólido en planta baja (z = 0.0 .. 1.40 m, bajo losa piso N1 en 1.40..1.50 m) para que no flote ni haga z-fighting
    mb.box(((XD0+XD1)/2, (YD_S+YD_N_AUD)/2, 0.70), (XD1-XD0, YD_N_AUD-YD_S, 1.40), M["pared_dado"])
    # Cubierta superior en z = 10.50 m
    mb.box(((XD0+XD1)/2, (YD_S+YD_N_AUD)/2, (N_PISOS-1)*H_PISO + H_PISO/2 + 0.12), (XD1-XD0+T, YD_N_AUD-YD_S+T, 0.24), M["cielo"])
shell("Bloque_D_Basamento_Techo", _basamento_y_techo_d, C_EXT)

def _bloque_d_salida_y_fachada(mb):
    """
    Exterior de la salida del Piso 1 de Bloque D (z = 1.50 m -> z = 0.00 m, Fotos 2, 3 y 4):
    - Andén superior con zona azul de accesibilidad + rampa azul con doble pasamanos de acero inoxidable (lado Norte)
      y gradas exteriores de hormigón (lado Sur) bajando al andén peatonal con rejillas de drenaje.
    - Portal vertical verde ESPE con letrero 'BLOQUE D' y fachada blanca sólida 'CENTRO DE ESTUDIOS DE POSGRADO'.
    """
    cv, az, ac, pn, ve, pb = M["concreto_vereda"], M["azul_rampa"], M["acero_ascensor"], M["perfil_negro"], M["verde_espe"], M["pared_blanca"]
    yc_d = (YD_VEST0 + YD_VEST1) / 2            # 20.81 m
    # 1) Andén superior exterior frente a las puertas (X = 52.79 .. 54.60, z = 0 .. 1.50 m)
    x_top0, x_top1 = XD1, XD1 + 1.80            # 52.79 .. 54.59 m
    mb.box(((x_top0 + x_top1)/2, yc_d, 0.75), (x_top1 - x_top0, YD_VEST1 - YD_VEST0, 1.50), cv)
    # Zona azul pintada en el umbral superior (foto 2 y 3)
    mb.box(((x_top0 + x_top1)/2, yc_d, 1.504), (1.50, 2.20, 0.008), az)
    # Símbolo blanco simplificado de silla de ruedas en el umbral superior
    mb.box(((x_top0 + x_top1)/2, yc_d, 1.510), (0.46, 0.46, 0.004), M["letrero"])
    mb.box(((x_top0 + x_top1)/2, yc_d, 1.513), (0.30, 0.30, 0.004), az)
    # 2) Rampa azul de accesibilidad (lado Norte = derecha mirando al edificio, Y = 21.50 .. 23.50 m, X = 54.59 .. 62.59 m)
    yr0, yr1 = YD_VEST1 - 2.30, YD_VEST1 - 0.30     # 21.51 .. 23.51 m (ancho 2.00 m)
    yr_c = (yr0 + yr1) / 2
    xr0, xr1 = x_top1, x_top1 + 8.00                # 54.59 .. 62.59 m (pendiente suave -1.50 / 8.00 = -0.1875)
    slope_r = -1.42 / (xr1 - xr0)                   # baja desde z = 1.50 hasta z = 0.08 (andén)
    # Base sólida escalonada bajo la rampa + losa inclinada continua superior
    for k in range(8):
        xk0 = xr0 + k * (xr1 - xr0) / 8.0
        xk1 = xr0 + (k + 1) * (xr1 - xr0) / 8.0
        zk = 1.50 + slope_r * ((xk0 + xk1)/2 - xr0) - 0.14
        if zk > 0.05:
            mb.box(((xk0 + xk1)/2, yr_c, zk/2), (xk1 - xk0 + 0.02, yr1 - yr0, zk), cv)
    mb.box_shear_xz(((xr0 + xr1)/2, yr_c, (1.50 + 0.08)/2 - 0.09), (xr1 - xr0, yr1 - yr0, 0.18), cv, slope_xz=slope_r)
    # Zona azul pintada al pie de la rampa (X = 62.59 .. 64.59, z = 0.084 m, foto 3!)
    xb0, xb1 = xr1, xr1 + 2.00
    mb.box(((xb0 + xb1)/2, yr_c, 0.042), (xb1 - xb0, yr1 - yr0, 0.084), cv)
    mb.box(((xb0 + xb1)/2, yr_c, 0.088), (1.92, 1.92, 0.008), az)
    # Emblema blanco de silla de ruedas en el pad azul inferior (foto 3)
    cx_w = (xb0 + xb1) / 2
    mb.box((cx_w + 0.12, yr_c, 0.094), (0.62, 0.62, 0.005), M["letrero"])
    mb.box((cx_w + 0.12, yr_c, 0.097), (0.42, 0.42, 0.005), az)
    mb.box((cx_w - 0.22, yr_c - 0.06, 0.095), (0.46, 0.10, 0.005), M["letrero"])
    mb.box((cx_w - 0.06, yr_c + 0.22, 0.095), (0.10, 0.44, 0.005), M["letrero"])
    mb.box((cx_w - 0.50, yr_c - 0.06, 0.095), (0.16, 0.16, 0.005), M["letrero"])
    # Doble pasamanos tubular de acero inoxidable a ambos lados de la rampa (foto 3!)
    for y_rail in (yr0 + 0.08, yr1 - 0.08):
        for dz_r in (0.66, 0.94):
            mb.beam((xr0 - 0.10, y_rail, 1.50 + dz_r), (xr1, y_rail, 0.08 + dz_r), 0.042, 0.042, ac)
            mb.beam((xr1, y_rail, 0.08 + dz_r), (xb1 - 0.10, y_rail, 0.08 + dz_r), 0.042, 0.042, ac)
        # Postes verticales de acero inoxidable con base metálica
        for fx in (0.0, 0.25, 0.50, 0.75, 1.0):
            px = xr0 + fx * (xr1 - xr0)
            pz = 1.50 + fx * (0.08 - 1.50)
            mb.cyl((px, y_rail, pz + 0.47), 0.024, 0.94, ac, 10)
            mb.cyl((px, y_rail, pz + 0.015), 0.055, 0.03, ac, 10)
        mb.cyl((xb1 - 0.12, y_rail, 0.08 + 0.47), 0.024, 0.94, ac, 10)
        mb.cyl((xb1 - 0.12, y_rail, 0.08 + 0.015), 0.055, 0.03, ac, 10)
    # 3) Gradas exteriores de hormigón al lado Sur (izquierda mirando al edificio, Y = 18.01 .. 21.31 m, foto 3!)
    ys0, ys1 = YD_VEST0 + 0.20, yr0 - 0.15          # 18.01 .. 21.36 m (ancho 3.35 m)
    ys_c = (ys0 + ys1) / 2
    n_ext = 9
    h_ext = (1.50 - 0.08) / n_ext
    t_ext = 0.34
    for k in range(n_ext):
        xk = x_top1 + (k + 0.5) * t_ext
        zk_top = 1.50 - (k + 1) * h_ext
        mb.box((xk, ys_c, zk_top / 2), (t_ext + 0.01, ys1 - ys0, zk_top), cv)
        mb.box((xk + t_ext/2 - 0.02, ys_c, zk_top + 0.004), (0.04, ys1 - ys0, 0.008), pn)
    # 4) Vereda peatonal exterior de hormigón + rejillas metálicas de drenaje a ambos costados (fotos 3, 4 y punto de encuentro)
    x_ver0, x_ver1 = x_top1 + n_ext * t_ext, 90.0       # recorre el césped completo hacia el Este hasta X = 90 m
    mb.box(((x_ver0 + x_ver1)/2, yc_d, 0.04), (x_ver1 - x_ver0, YD_VEST1 - YD_VEST0 - 0.20, 0.08), cv)
    for y_gr in (YD_VEST0 - 0.08, YD_VEST1 + 0.08):
        mb.box(((x_top1 + x_ver1)/2, y_gr, 0.045), (x_ver1 - x_top1, 0.26, 0.07), pn)
    # 5) Fachada exterior ESPE (Foto 4): portal vertical verde ESPE + rótulo 'BLOQUE D' + muro blanco Posgrado
    z_roof_d = (N_PISOS - 1) * H_PISO + H_PISO / 2 + 0.24   # 10.74 m
    for y_p in (YD_VEST0, YD_VEST1):
        mb.box((XD1 + 0.12, y_p, z_roof_d / 2), (0.24, 0.48, z_roof_d), ve)
    # Franja verde ESPE horizontal sobre las puertas de entrada (z = 4.20 .. 5.45 m) con letrero 'BLOQUE D'
    mb.box((XD1 + 0.09, yc_d, 4.82), (0.12, YD_VEST1 - YD_VEST0 - 0.44, 1.25), ve)
    mb.box((XD1 + 0.17, yc_d, 4.82), (0.04, 0.88, 0.88), M["azul_tacho"])
    mb.box((XD1 + 0.195, yc_d, 5.14), (0.01, 0.84, 0.20), M["rojo"])
    texto(mb, "BLOQUE", (XD1 + 0.205, yc_d, 5.14), 0.11, M["letrero"], rot_z=math.pi/2)
    texto(mb, "D", (XD1 + 0.205, yc_d, 4.72), 0.50, M["letrero"], rot_z=math.pi/2)
    # Fachada blanca arquitectónica exterior sobre el Auditorio D / Centro de Estudios de Posgrado (foto 4!)
    y_pos_c = (YD_VEST1 + 0.24 + YD_N_AUD) / 2
    mb.box((XD1 + 0.09, y_pos_c, z_roof_d / 2), (0.10, YD_N_AUD - (YD_VEST1 + 0.24), z_roof_d), pb)
    # Emblema + rótulo 'CENTRO DE ESTUDIOS DE POSGRADO' en la parte alta del muro blanco (foto 4)
    mb.box((XD1 + 0.15, y_pos_c, 9.65), (0.04, 0.62, 0.62), M["azul_tacho"], rot_x=math.radians(45))
    mb.box((XD1 + 0.175, y_pos_c, 9.65), (0.02, 0.34, 0.34), pb, rot_x=math.radians(45))
    texto(mb, "CENTRO DE ESTUDIOS\nDE POSGRADO", (XD1 + 0.16, y_pos_c, 8.65), 0.42, M["plastico_negro"], rot_z=math.pi/2, extrude=0.012)

shell("Bloque_D_Salida_Exterior", _bloque_d_salida_y_fachada, C_EXT)


# ---------- 2b) PUNTO SEGURO DE ENCUENTRO (Césped + Árboles del campus + Letrero oficial PUNTO DE ENCUENTRO, sin bici)
C_ENCUENTRO = coll("PUNTO_ENCUENTRO", C_PISO)

def _terreno_punto_encuentro(mb):
    # 1) Césped principal al Este de Bloque D extendido hasta el borde Norte de Bloque H (X = 52.79..94.0, Y = -14..60 m)
    mb.box(((XD1 + 94.0)/2, 23.0, -0.05), (94.0 - XD1, 74.0, 0.10), M["cesped"])
    # 2) Césped expandido al patio Noreste hasta la puerta abierta del Atrio (X = H_X1..XD1 = 30.89..52.79, Y = YD_N_AUD..47.79 m)
    hy_h_b0 = _my(Y(361.5))             # 47.79 m (borde sur cuerpo principal Bloque H)
    hx_h_b1 = _mx(X(65.5))              # 37.78 m (borde este cuerpo principal Bloque H)
    mb.box(((H_X1 + XD1)/2, (YD_N_AUD + hy_h_b0)/2, -0.05), (XD1 - H_X1, hy_h_b0 - YD_N_AUD, 0.10), M["cesped"])
    # 2b) Rincón exterior entre Baños SE (Y = 27.51) y Auditorio D (Y = 31.81, X = 30.89..36.79) sin hueco gris
    mb.box(((H_X1 + XD0)/2, (SE_Y1 + 3.70 + YD_N_AUD)/2, -0.05), (XD0 - H_X1, YD_N_AUD - (SE_Y1 + 3.70), 0.10), M["cesped"])
    # 3) Césped al Este del cuerpo principal de Bloque H (X = 37.78..52.79, Y = 47.79..60.0 m) para cerrar toda la esquina NE
    mb.box(((hx_h_b1 + XD1)/2, (hy_h_b0 + 60.0)/2, -0.05), (XD1 - hx_h_b1, 60.0 - hy_h_b0, 0.10), M["cesped"])
    # 4) Sendero peatonal de hormigón conectando la puerta abierta NE del Atrio (30.89, 39.51) con la vereda del Punto de Encuentro!
    y_ne_c = (NE_D0 + NE_D1) / 2        # 39.51 m
    x_join = 67.20                      # se une al Este del pad azul de la rampa (64.59 m), sin cruzar pasamanos!
    mb.box(((H_X1 + x_join)/2, y_ne_c, 0.035), (x_join - H_X1, 2.20, 0.07), M["concreto_vereda"])
    mb.box((x_join - 1.10, (YD_VEST1 + y_ne_c)/2, 0.035), (2.20, y_ne_c - YD_VEST1 + 1.10, 0.07), M["concreto_vereda"])
    # Tacho verde exterior junto al borde Norte del andén de salida (visible en la foto)
    mb.box((54.35, 24.45, 0.42), (0.55, 0.55, 0.84), M["verde_espe"])
    mb.box((54.35, 24.45, 0.86), (0.60, 0.60, 0.05), M["perfil_negro"])
shell("PuntoEncuentro_Cesped", _terreno_punto_encuentro, C_ENCUENTRO)

def _letrero_punto_encuentro(mb):
    """Letrero oficial verde/blanco 'PUNTO DE ENCUENTRO' sobre poste blanco (doble cara, sin bicicleta)."""
    px, py = 68.50, 14.40
    # Base de hormigón + poste metálico blanco
    mb.box((px, py, 0.08), (0.36, 0.36, 0.16), M["concreto_vereda"])
    mb.box((px, py, 1.18), (0.06, 0.06, 2.36), M["letrero"])
    # Tablero verde ISO doble cara (0.74 x 0.92 m) orientado a +60° (frente directo hacia la salida Bloque D y hacia la explanada!)
    ang = math.radians(60.0)
    ca, sa = math.cos(ang), math.sin(ang)
    def loc_s(du, dv, zc):
        return (px + du * ca - dv * sa, py + du * sa + dv * ca, zc)
    mb.box(loc_s(0.0, 0.0, 2.28), (0.74, 0.045, 0.92), M["letrero"], rot_z=ang)
    mb.box(loc_s(0.0, 0.0, 2.28), (0.68, 0.052, 0.86), M["verde_senal"], rot_z=ang)
    # En ambas caras: 4 flechas blancas hacia el centro + 3 siluetas de personas + texto 'PUNTO DE ENCUENTRO'
    for sgn in (-1, 1):
        dv = sgn * 0.030
        # 4 flechas en esquina apuntando hacia adentro
        for (cu, cz, r_arr) in ((-0.22, 2.55, 45), (0.22, 2.55, -45), (-0.22, 2.18, -45), (0.22, 2.18, 45)):
            mb.box(loc_s(cu, dv, cz), (0.14, 0.008, 0.032), M["letrero"], rot_z=ang, rot_y=math.radians(r_arr))
            mb.box(loc_s(cu + (-0.05 if cu < 0 else 0.05) * -0.5, dv, cz), (0.045, 0.008, 0.045), M["letrero"], rot_z=ang)
        # Pictograma central de grupo de personas (3 figuras blancas)
        for (fu, fz, fh) in ((-0.10, 2.34, 0.16), (0.0, 2.36, 0.20), (0.10, 2.34, 0.16)):
            mb.box(loc_s(fu, dv, fz + fh/2 + 0.055), (0.052, 0.008, 0.052), M["letrero"], rot_z=ang)
            mb.box(loc_s(fu, dv, fz), (0.068, 0.008, fh), M["letrero"], rot_z=ang)
        # Texto 'PUNTO DE ENCUENTRO' en la franja inferior
        t_rot = ang if sgn < 0 else ang + math.pi
        texto(mb, "PUNTO DE\nENCUENTRO", loc_s(0.0, dv + sgn*0.004, 1.98), 0.072, M["letrero"], rot_z=t_rot)
shell("PuntoEncuentro_Letrero", _letrero_punto_encuentro, C_ENCUENTRO)

# 3 especies de árboles low-poly instanciados (presupuesto Quest VR)
def _arbol_frondoso(mb):
    tr, f1, f2, f3 = M["tronco"], M["follaje_1"], M["follaje_2"], M["follaje_3"]
    mb.cyl((0.0, 0.0, 1.25), 0.22, 2.50, tr, 8)
    mb.beam((0.0, 0.0, 2.15), (0.85, 0.35, 3.35), 0.16, 0.16, tr)
    mb.beam((0.0, 0.0, 2.25), (-0.75, 0.55, 3.45), 0.15, 0.15, tr)
    mb.beam((0.0, 0.0, 2.10), (0.10, -0.85, 3.25), 0.15, 0.15, tr)
    for (cx, cy, cz, sx, sy, sz, fm) in (
        (0.0, 0.0, 4.30, 3.4, 3.2, 2.5, f1),
        (1.05, 0.45, 3.85, 2.4, 2.2, 1.9, f2),
        (-0.95, 0.60, 4.05, 2.3, 2.4, 2.0, f2),
        (0.15, -1.05, 3.75, 2.3, 2.1, 1.8, f1),
        (-0.50, -0.55, 4.75, 2.1, 2.0, 1.7, f3),
        (0.65, -0.25, 4.95, 2.0, 2.1, 1.7, f3),
        (0.0, 0.20, 5.45, 1.8, 1.8, 1.4, f3),
    ):
        mb.ellipsoid((cx, cy, cz), (sx, sy, sz), fm, u_segs=8, v_segs=6)

def _arbol_esbelto(mb):
    tr, f2, f3 = M["tronco"], M["follaje_2"], M["follaje_3"]
    mb.cyl((0.0, 0.0, 1.45), 0.13, 2.90, tr, 8)
    mb.beam((0.0, 0.0, 2.35), (0.45, 0.20, 3.55), 0.09, 0.09, tr)
    mb.beam((0.0, 0.0, 2.50), (-0.42, -0.25, 3.70), 0.09, 0.09, tr)
    mb.beam((0.0, 0.0, 2.65), (0.05, -0.35, 4.10), 0.08, 0.08, tr)
    for (cx, cy, cz, sx, sy, sz, fm) in (
        (0.0, 0.0, 3.75, 1.9, 1.8, 2.1, f2),
        (0.55, 0.25, 3.55, 1.4, 1.3, 1.6, f3),
        (-0.50, -0.25, 3.90, 1.5, 1.4, 1.7, f2),
        (0.10, -0.20, 4.85, 1.5, 1.4, 1.8, f3),
        (-0.15, 0.25, 5.45, 1.1, 1.1, 1.3, f3),
    ):
        mb.ellipsoid((cx, cy, cz), (sx, sy, sz), fm, u_segs=8, v_segs=6)

def _arbol_conifera(mb):
    tr, f1, f2 = M["tronco"], M["follaje_1"], M["follaje_2"]
    mb.cyl((0.0, 0.0, 2.20), 0.18, 4.40, tr, 8)
    for (cz, sx, sy, sz, fm) in (
        (3.00, 3.1, 3.0, 1.9, f1),
        (4.35, 2.6, 2.5, 1.8, f2),
        (5.60, 2.1, 2.1, 1.7, f1),
        (6.75, 1.5, 1.5, 1.6, f2),
        (7.75, 0.9, 0.9, 1.4, f2),
    ):
        mb.ellipsoid((0.0, 0.0, cz), (sx, sy, sz), fm, u_segs=8, v_segs=6)

ME_ARB_F = mesh_from("SM_Arbol_Frondoso", _arbol_frondoso)
ME_ARB_E = mesh_from("SM_Arbol_Esbelto", _arbol_esbelto)
ME_ARB_C = mesh_from("SM_Arbol_Conifera", _arbol_conifera)

ARBOLES_ENCUENTRO = [
    # (malla, x, y, rot_deg, escala, nombre) — composición fiel a la foto del punto seguro y foto 4
    (ME_ARB_F, 59.2, 13.8,  20, 1.15, "Arbol_BloqueD_Portal"),       # árbol frondoso junto a la entrada D
    (ME_ARB_E, 66.2, 12.6, -15, 0.96, "Arbol_PuntoEncuentro"),       # árbol esbelto junto al letrero (sin bici)
    (ME_ARB_F, 57.6, 28.4,  45, 0.66, "Arbol_Posgrado_Frente"),      # árbol mediano frente al muro blanco de Posgrado
    (ME_ARB_C, 58.6, 35.0,  10, 1.25, "Arbol_Posgrado_Norte"),       # conífera alta al costado Norte
    (ME_ARB_F, 73.2,  3.5, -30, 1.32, "Arbol_Explanada_Sur_01"),     # árbol grande en primer plano izquierdo de la foto
    (ME_ARB_F, 62.5,  2.2,  60, 1.08, "Arbol_Explanada_Sur_02"),
    (ME_ARB_C, 82.0, 27.0,  25, 1.22, "Arbol_Bosque_Este_01"),       # arboleda fondo derecha de la foto
    (ME_ARB_F, 85.8, 23.0, -40, 1.18, "Arbol_Bosque_Este_02"),
    (ME_ARB_F, 84.8, 16.2,  15, 1.26, "Arbol_Bosque_Este_03"),
    (ME_ARB_C, 87.8, 11.5,  50, 1.30, "Arbol_Bosque_Este_04"),
    (ME_ARB_C, 81.2, 32.2, -20, 1.15, "Arbol_Bosque_NE_01"),
    (ME_ARB_F, 75.5, 33.8,  35, 1.05, "Arbol_Bosque_NE_02"),
    (ME_ARB_F, 68.5, 33.0, -55, 0.95, "Arbol_Bosque_NE_03"),
    (ME_ARB_F, 44.5, 44.2,  30, 0.95, "Arbol_PatioNE_01"),           # vegetación en el césped expandido hacia la puerta NE
    (ME_ARB_E, 48.0, 35.0, -25, 0.90, "Arbol_PatioNE_02"),
]
for (me_a, ax, ay, arot, asc, aname) in ARBOLES_ENCUENTRO:
    ob_a = bpy.data.objects.new(aname, me_a)
    ob_a.location = (ax, ay, 0.0)
    ob_a.rotation_euler = (0.0, 0.0, math.radians(arot))
    ob_a.scale = (asc, asc, asc)
    C_ENCUENTRO.objects.link(ob_a)
empty("Nav_Punto_Encuentro", (68.50, 14.40, 0.0), tipo='SPHERE', size=0.6)
print(f"Punto Seguro de Encuentro: césped + letrero oficial + {len(ARBOLES_ENCUENTRO)} árboles instanciados (sin bici)")


# ---------- 3) BLOQUE C (Oeste tras Gradas_NO, pisos desfasados z = 1.50, 4.50, 7.50 m)
# X = -15.01 .. 0.99 m (16.00 m: fila oeste 5.60 m + pasillo amplio 5.20 m + fila este 5.20 m)
# Y = 27.81 .. 65.21 m (37.40 m: Centro/Unidad de Apoyo al Sur + vestíbulo Gradas_NO/Baños + aulas C405-C410 / 401-411 al Norte)
XC1 = H_X0 - 5.90                 # 0.99 m (coincide exacto con U_BACK de Gradas_NO)
XC_CW1, XC_CW0 = XC1 - 5.20, XC1 - 10.40  # pasillo central amplio de 5.20 m (-9.41 .. -4.21 m)
XC0 = XC1 - 16.00                 # -15.01 m
YC_S_AP = NW_Y0 - 8.00            # 27.81 m (borde sur de Centro/Unidad de Apoyo)
YC_VEST0 = NW_Y0                  # 35.81 m (Centro/Unidad de Apoyo ampliado hasta borde sur de Gradas_NO: 8.00 x 16.00 m!)
YC_VEST1 = NW_Y1                  # 40.21 m (borde norte de Gradas_NO -> pasillo transversal abierto de 4.40 m con ventana N-S!)
YC_N = YC_VEST1 + 25.00           # 65.21 m (4 módulos principales al Norte)

def bloque_c_nivel(mb):
    pd, pn, vd, sl = M["pared"], M["perfil_negro"], M["vidrio"], 0.30
    mb.box(((XC0+XC1)/2, (YC_S_AP+YC_N)/2, -0.05), (XC1-XC0, YC_N-YC_S_AP, 0.10), M["piso"])
    mb.box(((XC0+XC1)/2, (YC_S_AP+YC_N)/2, RH + sl/2), (XC1-XC0, YC_N-YC_S_AP, sl), M["cielo"])
    mb.box((XC_CW0 + 0.24, (YC_VEST0 + YC_N)/2, 0.002), (0.20, YC_N - YC_VEST0 - 0.6, 0.004), M["piso_franja"])
    mb.box((XC_CW1 - 0.24, (YC_VEST0 + YC_N)/2, 0.002), (0.20, YC_N - YC_VEST0 - 0.6, 0.004), M["piso_franja"])
    # Faja de losa perimetral (sin solape coplanar con cielo interior)
    mb.box(((XC0+XC1)/2, YC_S_AP - T/2, RH + sl/2), (XC1-XC0+T, T, sl), pd)
    mb.box(((XC0+XC1)/2, YC_N + T/2, RH + sl/2), (XC1-XC0+T, T, sl), pd)
    mb.box((XC0 - T/2, (YC_S_AP+YC_N)/2, RH + sl/2), (T, YC_N-YC_S_AP, sl), pd)
    mb.box((XC1 + T/2, (YC_S_AP+YC_N)/2, RH + sl/2), (T, YC_N-YC_S_AP, sl), pd)

    # Fachada Oeste (exterior, YC_S_AP .. YC_N: Oficinas + Aulas 411, 401, 403, 404)
    bay_ys_w = [YC_VEST1 + k * 6.25 for k in range(5)]  # 40.21, 46.46, 52.71, 58.96, 65.21
    for k in range(4):
        _ventana_ext_v(mb, bay_ys_w[k] + 0.45, bay_ys_w[k+1] - 0.45, XC0)
        mb.box((XC0, bay_ys_w[k], RH/2), (0.38, 0.38, RH), pd)
    _ventana_ext_v(mb, YC_VEST0 + 0.45, YC_VEST1 - 0.45, XC0)
    _ventana_ext_v(mb, YC_S_AP + 0.45, YC_VEST0 - 0.45, XC0)
    mb.box((XC0, YC_N, RH/2), (0.38, 0.38, RH), pd)
    mb.box((XC0, YC_S_AP, RH/2), (0.38, 0.38, RH), pd)

    # Fachada Este (XC1): abierta frente a Gradas_NO (YC_VEST0..YC_VEST1 = 6.00 m); 6 módulos exteriores completos al Norte y Centro Apoyo al Sur
    bay_ys_e = [YC_VEST1, YC_VEST1 + 4.9, YC_VEST1 + 8.4, YC_VEST1 + 12.4, YC_VEST1 + 16.6, YC_VEST1 + 20.9, YC_N]
    for k in range(len(bay_ys_e) - 1):
        _ventana_ext_v(mb, bay_ys_e[k] + 0.40, bay_ys_e[k+1] - 0.40, XC1)
        mb.box((XC1, bay_ys_e[k], RH/2), (0.36, 0.36, RH), pd)
    _ventana_ext_v(mb, YC_S_AP + 0.45, YC_VEST0 - 0.45, XC1)
    mb.box((XC1, YC_N, RH/2), (0.38, 0.38, RH), pd)
    mb.box((XC1, YC_S_AP, RH/2), (0.38, 0.38, RH), pd)

    # Fachada Sur (Centro de Apoyo / Unidad de Apoyo)
    _ventana_ext_h(mb, XC0 + 0.5, XC1 - 0.5, YC_S_AP)

    # Fachada Norte (extremo del pasillo: puerta doble cerrada de emergencia, sin gradas exteriores todavía)
    _ventana_ext_h(mb, XC0 + 0.45, XC_CW0 - 0.45, YC_N)
    _ventana_ext_h(mb, XC_CW1 + 0.45, XC1 - 0.45, YC_N)
    _muro_con_puerta_h(mb, XC_CW0, XC_CW1, YC_N, (XC_CW0 + XC_CW1)/2, w=2.20)

    # División Centro/Unidad de Apoyo + Oficinas al Sur (Y = YC_VEST0 = NW_Y0)
    mb.box(((XC_CW1 + XC1)/2, YC_VEST0, RH/2), (XC1 - XC_CW1, T, RH), pd)
    _muro_con_puerta_h(mb, XC0, XC_CW1, YC_VEST0, (XC_CW0 + XC_CW1)/2, w=1.80)
    mb.box(((XC0 + XC_CW0)/2, (YC_S_AP + YC_VEST0)/2, RH/2), (T, YC_VEST0 - YC_S_AP, RH), pd)
    # Cuarto Oeste frente al vestíbulo eliminado: pasillo transversal abierto hasta ventanal N-S en XC0!
    mb.box(((XC0 + XC_CW0)/2, YC_VEST0 + 0.24, 0.002), (XC_CW0 - XC0 - 0.3, 0.20, 0.004), M["piso_franja"])
    mb.box(((XC0 + XC_CW0)/2, YC_VEST1 - 0.24, 0.002), (XC_CW0 - XC0 - 0.3, 0.20, 0.004), M["piso_franja"])

    # 4 Aulas grandes en fila Oeste (Aula 411, Aula 401, Aula 403, Aula 404)
    for k in range(4):
        ya, yb = bay_ys_w[k], bay_ys_w[k+1]
        mb.box(((XC0 + XC_CW0)/2, ya, RH/2), (XC_CW0 - XC0, T, RH), pd)
        _muro_con_puerta_v(mb, XC_CW0, ya, yb, ya + 1.15)
        mb.box((XC_CW0, yb, RH/2), (0.32, 0.32, RH), pd)

    # 6 Salas en fila Este (C-410, Bodega, Aula 408, C-407, C-406, C-405)
    for k in range(len(bay_ys_e) - 1):
        ya, yb = bay_ys_e[k], bay_ys_e[k+1]
        mb.box(((XC_CW1 + XC1)/2, ya, RH/2), (XC1 - XC_CW1, T, RH), pd)
        _muro_con_puerta_v(mb, XC_CW1, ya, yb, yb - 1.05)
        mb.box((XC_CW1, yb, RH/2), (0.30, 0.30, RH), pd)

    # Luminarias de pasillo amplio (doble línea en pasillo de 5.20 m + pasillo transversal abierto hasta ventanal N-S)
    xc_cor = (XC_CW0 + XC_CW1) / 2
    for ly in ((YC_VEST0 + YC_VEST1)/2, YC_VEST1 + 4.0, YC_VEST1 + 10.0, YC_VEST1 + 16.0, YC_VEST1 + 22.0):
        mb.box((xc_cor - 1.15, ly, RH - 0.02), (0.60, 1.20, 0.04), M["luz"])
        mb.box((xc_cor + 1.15, ly, RH - 0.02), (0.60, 1.20, 0.04), M["luz"])
    mb.box((XC1 - 2.6, (YC_VEST0 + YC_VEST1)/2, RH - 0.02), (0.60, 1.20, 0.04), M["luz"])
    mb.box((XC0 + 2.8, (YC_VEST0 + YC_VEST1)/2, RH - 0.02), (0.60, 1.20, 0.04), M["luz"])
    for fy in (YC_VEST1 + 2.5, YC_VEST1 + 7.5, YC_VEST1 + 11.8):
        _flecha_piso(mb, xc_cor, fy, 180)
    for fy in (YC_VEST1 + 16.0, YC_VEST1 + 20.5, YC_N - 2.2):
        _flecha_piso(mb, xc_cor, fy, 0)
    _flecha_piso(mb, XC1 - 3.0, (NW_Y0 + NW_Y1)/2, 90)

ob_c_base = shell("Bloque_C_N1", bloque_c_nivel, C_EXT)
ob_c_base.location.z = H_PISO / 2.0               # z = 1.50 m
for f in range(1, N_PISOS - 1):                   # z = 4.50 m, z = 7.50 m
    nc = bpy.data.objects.new(f"Bloque_C_N{f+1}", ob_c_base.data)
    nc.location.z = f * H_PISO + H_PISO / 2.0
    C_EXT.objects.link(nc)

def _basamento_y_techo_c(mb):
    mb.box(((XC0+XC1)/2, (YC_S_AP+YC_N)/2, 0.70), (XC1-XC0, YC_N-YC_S_AP, 1.40), M["pared_dado"])
    mb.box(((XC0+XC1)/2, (YC_S_AP+YC_N)/2, (N_PISOS-1)*H_PISO + H_PISO/2 + 0.12), (XC1-XC0+T, YC_N-YC_S_AP+T, 0.24), M["cielo"])
shell("Bloque_C_Basamento_Techo", _basamento_y_techo_c, C_EXT)

print("Bloques adyacentes: Bloque H (4 niveles), Bloque D y Bloque C (3 niveles desfasados +1.5 m + basamento) y baños junto a gradas")

# ================================================================== TECHO DEL EDIFICIO + CLARABOYA PIRAMIDAL DEL ATRIO
# Cubierta superior sobre Planta 4 (Atrio + Bloque G) y claraboya piramidal de vidrio sobre el pozo 12×12 m
# (misma geometría de cubierta que ConstructorMejorasEdificio.cs / versión anterior).
C_TECHO = coll("TECHO_EDIFICIO", C_PISO)
M["vidrio_claraboya"] = mat_vidrio("M_VidrioClaraboya", tint=(0.78, 0.90, 0.95), alpha=0.22)

def cubierta_principal(mb):
    ap = M["antepecho_pozo"]
    z_c, h_c = N_PISOS * H_PISO - 0.11, 0.26          # z = 11.76 .. 12.02 m (sin solape coplanar con cielos/vigas)
    # 4 galerías del Atrio Central (deja libre el pozo central 12x12 m bajo la claraboya)
    for (x0, y0, x1, y1) in HALL_RECTS:
        mb.box(((x0 + x1)/2, (y0 + y1)/2, z_c), (x1 - x0, y1 - y0, h_c), ap)
    # Bloque G (cuerpo principal sur + bloque frontal G401/G406/salida)
    for (x0, y0, x1, y1) in ((0.0, 0.0, X(1050.5), Y(361.5)), (X(330.5), Y(361.5), X(1042.5), H_Y0)):
        mb.box(((x0 + x1)/2, (y0 + y1)/2, z_c), (x1 - x0 + T, y1 - y0 + T, h_c), ap)

def claraboya_patio(mb):
    ap, pn, vc = M["antepecho_pozo"], M["perfil_negro"], M["vidrio_claraboya"]
    rx0, rx1 = V_X0 - 0.19, V_X1 + 0.19              # 12.70 .. 25.08 m (exacto sobre anillo del pozo)
    ry0, ry1 = V_Y0 - 0.19, V_Y1 + 0.19              # 23.62 .. 36.00 m
    an = 0.38
    z0 = N_PISOS * H_PISO + 0.02                     # 12.02 m (asienta sobre cubierta principal)
    z1 = z0 + 0.35                                   # 12.37 m (bordillo perimetral de hormigón)
    # Bordillo perimetral sobre el pozo
    mb.box(((rx0 + rx1)/2, ry0 + an/2, (z0 + z1)/2), (rx1 - rx0, an, z1 - z0), ap)
    mb.box(((rx0 + rx1)/2, ry1 - an/2, (z0 + z1)/2), (rx1 - rx0, an, z1 - z0), ap)
    mb.box((rx0 + an/2, (ry0 + ry1)/2, (z0 + z1)/2), (an, ry1 - ry0 - 2*an, z1 - z0), ap)
    mb.box((rx1 - an/2, (ry0 + ry1)/2, (z0 + z1)/2), (an, ry1 - ry0 - 2*an, z1 - z0), ap)
    # Perfilería metálica piramidal (solera, 4 limatesas, 4 cabios por cara y 2 anillos de correas)
    base = [Vector((rx0, ry0, z1)), Vector((rx0, ry1, z1)), Vector((rx1, ry1, z1)), Vector((rx1, ry0, z1))]
    cima = Vector((HALL_CX, HALL_CY, z1 + 2.20))
    g = 0.09
    for i in range(4):
        p0, p1 = base[i], base[(i + 1) % 4]
        mb.beam(p0, p1, 0.14, 0.12, pn)              # solera perimetral
        mb.beam(p0, cima, g, g, pn)                  # limatesa de esquina
        for k in range(1, 5):                        # cabios intermedios
            mb.beam(p0.lerp(p1, k / 5.0), cima, g * 0.8, g * 0.8, pn)
        for k in range(1, 3):                        # correas horizontales
            t = k / 3.0
            mb.beam(p0.lerp(cima, t), p1.lerp(cima, t), g * 0.8, g * 0.8, pn)
    # 4 paños triangulares de vidrio de claraboya (doble cara con espesor real)
    cima_v = cima - Vector((0, 0, 0.02))
    for i in range(4):
        mb.tri_glass(base[i], base[(i + 1) % 4], cima_v, vc, thick=0.012)

shell("Techo_Cubierta_Principal", cubierta_principal, C_TECHO)
shell("Techo_Claraboya_Patio", claraboya_patio, C_TECHO)
print("Techo del edificio: cubierta superior (Atrio + Bloque G) y claraboya piramidal sobre el pozo 12×12 m")


# ================================================================== NAVEGACIÓN PARA EL NPC
NODOS = {}      # nombre -> (x, y, tipo)
ARISTAS = set()
def nodo(nombre, x, y, tipo):
    NODOS[nombre] = (round(x, 3), round(y, 3), tipo)
    empty(nombre, (x, y, Z_PLANTA4), tipo='SPHERE' if tipo == "pasillo" else 'SINGLE_ARROW', size=0.25 if tipo == "pasillo" else 0.4)
def arista(a, b):
    ARISTAS.add(tuple(sorted((a, b))))

PASILLO_NODOS_PX = {
    "Nav_Pasillo_01": (215, 479), "Nav_Pasillo_02": (300, 479), "Nav_Pasillo_03": (420, 479),
    "Nav_Pasillo_04": (527, 440), "Nav_Pasillo_05": (600, 397), "Nav_Pasillo_06": (686.5, 397),
    "Nav_Pasillo_07": (764, 420), "Nav_Pasillo_08": (850, 440), "Nav_Pasillo_09": (891, 384),
    "Nav_Pasillo_10": (891, 492), "Nav_Pasillo_11": (920, 440),
    "Nav_Salida_01": (686.5, 300), "Nav_Salida_02": (686.5, 200), "Nav_Salida_Puerta": (686.5, 150),
}
for n, (px, py) in PASILLO_NODOS_PX.items():
    nodo(n, X(px), Y(py), "pasillo")
nodo("Nav_Salida_Exterior", (XS0 + XS1)/2, YF + 1.0, "salida")
for a, b in (("01", "02"), ("02", "03"), ("03", "04"), ("04", "05"), ("05", "06"), ("06", "07"), ("07", "08"),
             ("08", "09"), ("08", "10"), ("09", "11"), ("10", "11")):
    arista(f"Nav_Pasillo_{a}", f"Nav_Pasillo_{b}")
for a, b in (("Nav_Pasillo_06", "Nav_Salida_01"), ("Nav_Salida_01", "Nav_Salida_02"),
             ("Nav_Salida_02", "Nav_Salida_Puerta"), ("Nav_Salida_Puerta", "Nav_Salida_Exterior")):
    arista(a, b)
CORR = [n for n in NODOS if n.startswith("Nav_Pasillo_")]
def mas_cercano(x, y):
    return min(CORR, key=lambda n: (NODOS[n][0] - x)**2 + (NODOS[n][1] - y)**2)

ESPACIOS = []
for d in DOORS:
    cx, cy = d["centro"]; fx, fy = d["pasillo"]
    na, ni = f"Nav_{d['id']}_Puerta_Pasillo", f"Nav_{d['id']}_Puerta_Interior"
    nodo(na, cx + fx*0.75, cy + fy*0.75, "puerta")
    nodo(ni, cx - fx*0.85, cy - fy*0.85, "puerta")
    arista(na, ni); arista(na, mas_cercano(cx + fx*0.75, cy + fy*0.75))
    d["nav"] = (na, ni)
# isla (puerta de vidrio al oeste)
nodo("Nav_Isla_Puerta_Pasillo", XA - 0.75, Y_PUERTA_OF, "puerta")
nodo("Nav_Isla_Puerta_Interior", XA + 0.55, Y_PUERTA_OF, "puerta")
nodo("Nav_Isla_Mostrador_Exterior", S_FRE.p(S_FRE.L / 3).x, YT + 0.75, "punto_interes")
arista("Nav_Isla_Puerta_Pasillo", "Nav_Isla_Puerta_Interior")
arista("Nav_Isla_Puerta_Pasillo", mas_cercano(XA - 0.75, Y_PUERTA_OF))
arista("Nav_Isla_Mostrador_Exterior", mas_cercano(S_FRE.p(S_FRE.L / 3).x, YT + 0.75))
# puntos dentro de las aulas (pasillo central y zona del docente)
for cfg in AULAS:
    ix0, iy0, ix1, iy1 = cfg["interior"]
    fr = cfg["frente"]
    cxw, cyw = (ix0 + ix1) / 2, (iy0 + iy1) / 2
    n1, n2 = f"Nav_{cfg['id']}_Pasillo_Central", f"Nav_{cfg['id']}_Frente_Docente"
    nodo(n1, cxw, cyw, "aula")
    if fr == "N":   nodo(n2, cxw, iy1 - 1.45, "aula")
    elif fr == "S": nodo(n2, cxw, iy0 + 1.45, "aula")
    elif fr == "E": nodo(n2, ix1 - 1.45, cyw, "aula")
    else:           nodo(n2, ix0 + 1.45, cyw, "aula")
    arista(n1, n2); arista(n2, cfg["door"]["nav"][1])

# nodos de navegación en las galerías de Planta 4 y salidas NO / SE
HALL_NODOS = {
    "Nav_Hall_Sur_G400":   (G400_CX, H_Y0 + 3.0, "pasillo"),
    "Nav_Hall_Sur_Mid":    (G400_CX + 6.5, H_Y0 + 3.0, "pasillo"),
    "Nav_Hall_SE_Esquina": (H_X1 - 3.0, H_Y0 + 2.6, "pasillo"),
    "Nav_Hall_SE_Salida":  (H_X1 + 1.8, (SE_Y0 + SE_Y1)/2, "salida"),
    "Nav_Hall_Este_Mid":   (H_X1 - 3.0, (V_Y0 + V_Y1)/2, "pasillo"),
    "Nav_Hall_NE_Esquina": (H_X1 - 3.0, H_Y1 - 3.0, "pasillo"),
    "Nav_Hall_Norte_H400": (H400_CX, H_Y1 - 3.0, "pasillo"),
    "Nav_Hall_Norte_Mid":  (H400_CX - 6.5, H_Y1 - 3.0, "pasillo"),
    "Nav_Hall_NO_Esquina": (H_X0 + 3.0, H_Y1 - 2.6, "pasillo"),
    "Nav_Hall_NO_Salida":  (H_X0 - 1.8, (NW_Y0 + NW_Y1)/2, "salida"),
    "Nav_Hall_Oeste_Mid":  (H_X0 + 3.0, (V_Y0 + V_Y1)/2, "pasillo"),
    "Nav_Hall_SO_Esquina": (H_X0 + 3.0, H_Y0 + 3.0, "pasillo"),
}
for hn, (hx, hy, ht) in HALL_NODOS.items():
    nodo(hn, hx, hy, ht)
for a, b in (
    ("Nav_Salida_Exterior", "Nav_Hall_Sur_G400"),
    ("Nav_Hall_Sur_G400", "Nav_Hall_Sur_Mid"),
    ("Nav_Hall_Sur_Mid", "Nav_Hall_SE_Esquina"),
    ("Nav_Hall_SE_Esquina", "Nav_Hall_SE_Salida"),
    ("Nav_Hall_SE_Esquina", "Nav_Hall_Este_Mid"),
    ("Nav_Hall_Este_Mid", "Nav_Hall_NE_Esquina"),
    ("Nav_Hall_NE_Esquina", "Nav_Hall_Norte_H400"),
    ("Nav_Hall_Norte_H400", "Nav_Hall_Norte_Mid"),
    ("Nav_Hall_Norte_Mid", "Nav_Hall_NO_Esquina"),
    ("Nav_Hall_NO_Esquina", "Nav_Hall_NO_Salida"),
    ("Nav_Hall_NO_Esquina", "Nav_Hall_Oeste_Mid"),
    ("Nav_Hall_Oeste_Mid", "Nav_Hall_SO_Esquina"),
    ("Nav_Hall_SO_Esquina", "Nav_Hall_Sur_G400"),
):
    arista(a, b)

empty("NPC_Spawn_01", (X(420), Y(479), Z_PLANTA4), tipo='CIRCLE', size=0.5)
empty("NPC_Spawn_02", (X(850), Y(440), Z_PLANTA4), tipo='CIRCLE', size=0.5)

# siguiente salto hacia las salidas de Planta 4 (BFS desde SE y NO) -> ruta de evacuación para el NPC
from collections import deque
vec = {n: [] for n in NODOS}
for a, b in ARISTAS:
    vec[a].append(b); vec[b].append(a)
sig = {"Nav_Hall_SE_Salida": None, "Nav_Hall_NO_Salida": None}
q = deque(["Nav_Hall_SE_Salida", "Nav_Hall_NO_Salida"])
while q:
    u = q.popleft()
    for v in vec[u]:
        if v not in sig:
            sig[v] = u; q.append(v)

def bounds_m(px):
    x0, y0, x1, y1 = interior(*px)
    return [round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3)]
ESPACIOS = [dict(id=c["id"], tipo="aula", interior_m=bounds_m(c["ejes"]), puerta=c["door"]["nav"][0],
                 filas=c["filas"], puestos=c["filas"] * 6) for c in AULAS]
for d in DOORS:
    if not any(e["id"] == d["id"] for e in ESPACIOS):
        ESPACIOS.append(dict(id=d["id"], tipo=d["id"].split("_")[0].lower(), puerta=d["nav"][0]))
ESPACIOS.append(dict(id="Isla_Oficina_Lab", tipo="oficina", interior_m=[round(OF_X0, 3), round(OF_Y0, 3), round(OF_X1, 3), round(OF_Y1, 3)],
                     puerta="Nav_Isla_Puerta_Pasillo", mostrador="Nav_Isla_Mostrador_Exterior"))
NAV_JSON = {
    "sistema": "Coordenadas de Blender en metros: X = este, Y = norte, Z = arriba. Los mismos puntos están como "
               "objetos vacíos (Empty) en el FBX/GLB, colección 'Navegacion NPC', con el mismo nombre.",
    "escala_plano_m_por_px": S,
    "nodos": {n: dict(x=v[0], y=v[1], z=Z_PLANTA4, tipo=v[2]) for n, v in sorted(NODOS.items())},
    "nota_alturas": "Los nodos están en la planta 4 (z = 9 m). Las plantas 1-3 son copias livianas sin navegación.",
    "aristas": sorted([list(a) for a in ARISTAS]),
    "evacuacion_siguiente_nodo": {n: sig.get(n) for n in sorted(NODOS)},
    "espacios": ESPACIOS,
    "spawn_npc": ["NPC_Spawn_01", "NPC_Spawn_02"],
    "flechas_evacuacion": [dict(nombre=f"Flecha_Evacuacion_{i+1:02d}", x=round(X(fx), 3), y=round(Y(fy), 3), rumbo_deg=hd)
                           for i, (fx, fy, hd) in enumerate(FLECHAS)] +
                          [dict(nombre=f"Flecha_Hall_{i+1:02d}", x=round(fx, 3), y=round(fy, 3), rumbo_deg=hd)
                           for i, (fx, fy, hd) in enumerate(FLECHAS_HALL)],
}
sin_ruta = [n for n in NODOS if n not in sig]
print("Nodos de navegación:", len(NODOS), "| aristas:", len(ARISTAS), "| sin ruta a la salida:", sin_ruta)

registrar_assets()


# ================================================================== LUCES Y CÁMARAS (solo Blender)
C_RENDER = coll("Render (no exportar)")
for (lx, ly, sx, sy, e) in LUCES:
    ld = bpy.data.lights.new("Luz_Panel", 'AREA'); ld.energy = e
    ld.shape = 'RECTANGLE'; ld.size = sx; ld.size_y = sy
    ob = bpy.data.objects.new("Luz_Panel", ld); ob.location = (lx, ly, Z_PLANTA4 + RH - 0.06)
    C_RENDER.objects.link(ob)
for f in range(N_PISOS):
    zf = f * H_PISO
    if f < N_PISOS - 1:                 # galerías de las plantas 1-3 (la planta 4 ya tiene sus luces arriba)
        for (lx, ly, rot) in HALL_LUCES:
            ld = bpy.data.lights.new(f"Luz_Hall_P{f+1}", 'AREA'); ld.energy = 85
            ld.shape = 'RECTANGLE'; ld.size = 1.2 if rot else 0.6; ld.size_y = 0.6 if rot else 1.2
            ob = bpy.data.objects.new(f"Luz_Hall_P{f+1}", ld); ob.location = (lx, ly, zf + RH - 0.06)
            C_RENDER.objects.link(ob)
    for (gx, gy, dx_) in ((H_X0, (NW_Y0 + NW_Y1)/2, -1), (H_X1, (SE_Y0 + SE_Y1)/2, +1)):
        for (du, dv, dz_, e_) in ((2.6, 0.0, RH - 0.10, 95),
                                  (0.85, 3.00 * (-dx_), RH - 0.12, 85),
                                  (6.8, 0.0, 1.50 + RH - 0.12, 95)):
            if dz_ + zf > N_PISOS * H_PISO - 0.2:
                continue
            ld = bpy.data.lights.new(f"Luz_Gradas_P{f+1}", 'AREA'); ld.energy = e_
            ld.shape = 'RECTANGLE'; ld.size = 1.4; ld.size_y = 1.4
            ob = bpy.data.objects.new(f"Luz_Gradas_P{f+1}", ld)
            ob.location = (gx + dx_ * du, gy + dv, zf + dz_)
            C_RENDER.objects.link(ob)
# Luces interiores para pasillos y vestíbulos de Bloques D y C (solo Blender, en niveles desfasados)
for f in range(N_PISOS - 1):
    zm = f * H_PISO + H_PISO / 2.0
    for (lx, ly, sx, sy, e_) in (
        (XD0 + 2.6, (YD_VEST0 + YD_VEST1)/2, 2.2, 3.2, 160),
        (XD_CW1 + 2.8, (YD_VEST0 + YD_VEST1)/2, 2.2, 3.2, 160),
        ((XD_CW0 + XD_CW1)/2, YD_S + 6.0, 2.6, 2.6, 150),
        ((XD_CW0 + XD_CW1)/2, YD_S + 14.0, 2.6, 2.6, 150),
        ((XD_CW0 + XD_CW1)/2, YD_S + 22.0, 2.6, 2.6, 150),
        (XC1 - 2.6, (YC_VEST0 + YC_VEST1)/2, 2.2, 3.2, 160),
        (XC0 + 2.8, (YC_VEST0 + YC_VEST1)/2, 2.2, 3.2, 160),
        ((XC_CW0 + XC_CW1)/2, YC_VEST1 + 5.0, 2.6, 2.6, 150),
        ((XC_CW0 + XC_CW1)/2, YC_VEST1 + 13.0, 2.6, 2.6, 150),
        ((XC_CW0 + XC_CW1)/2, YC_VEST1 + 21.0, 2.6, 2.6, 150),
    ):
        ld = bpy.data.lights.new(f"Luz_CD_N{f+1}", 'AREA'); ld.energy = e_
        ld.shape = 'RECTANGLE'; ld.size = sx; ld.size_y = sy
        ob = bpy.data.objects.new(f"Luz_CD_N{f+1}", ld); ob.location = (lx, ly, zm + RH - 0.08)
        C_RENDER.objects.link(ob)

cam_d = bpy.data.cameras.new("Camara"); cam_d.lens = 16
cam = bpy.data.objects.new("Camara_Pasillo", cam_d)
cam.location = (X(200), Y(479), Z_PLANTA4 + 1.7)
dv = Vector((X(686.5), Y(380), Z_PLANTA4 + 1.1)) - cam.location
cam.rotation_euler = dv.to_track_quat('-Z', 'Y').to_euler()
C_RENDER.objects.link(cam)
scene.camera = cam

world = bpy.data.worlds.new("Mundo"); world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.65, 0.7, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4
scene.world = world

# ================================================================== GUARDAR Y EXPORTAR
import json
with open(os.path.join(OUT, "navegacion_npc.json"), "w", encoding="utf-8") as fh:
    json.dump(NAV_JSON, fh, ensure_ascii=False, indent=2)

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
print(f"Piso {X(1050.5):.2f} x {Y(131.5):.2f} m | escala {S} m/px | aulas {len(AULAS)} | puestos {total_puestos} | objetos {len(piso_objs)}")
print("Puertas:", {d['id']: tuple(round(v, 2) for v in d['centro']) for d in DOORS})
