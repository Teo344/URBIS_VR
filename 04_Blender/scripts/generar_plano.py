import json, math, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import Polygon, Arc

S = 0.026
PX0, PY0 = 65.5, 816.5
T = 0.15
def X(px): return (px - PX0) * S
def Y(py): return (PY0 - py) * S

BAY = 6.0
H_X0, H_X1 = X(330.5), X(330.5) + 4*BAY     # 6.89 .. 30.89
H_Y0, H_Y1 = Y(131.5), Y(131.5) + 4*BAY     # 17.81 .. 41.81
V_X0, V_X1 = H_X0 + BAY, H_X0 + 3*BAY       # 12.89 .. 24.89
V_Y0, V_Y1 = H_Y0 + BAY, H_Y0 + 3*BAY       # 23.81 .. 35.81
HALL_CX, HALL_CY = (H_X0 + H_X1)/2, (H_Y0 + H_Y1)/2
G400_CX = (X(625.5) + X(747.5)) / 2
H400_CX = 2*HALL_CX - G400_CX
EXIT_W = X(747.5) - X(625.5) - T

def mx(x): return 2*HALL_CX - x
def my(y): return 2*HALL_CY - y

W_ST, W_BANO = 6.00, 3.70
U_VEST, U_MID, U_BACK = 1.35, 4.15, 5.90
U_ALC0, U_ALC1 = -2.06, 1.21
U_ASC_B0, U_ASC_B1 = 1.21, 4.49
U_BANO_D0, U_BANO_D1 = U_BACK - 1.55, U_BACK - 0.15
SE_Y0, SE_Y1 = H_Y0, H_Y0 + W_ST
NW_Y0, NW_Y1 = H_Y1 - W_ST, H_Y1

XD0, XD_CW0, XD_CW1, XD1 = H_X1 + U_BACK, H_X1 + U_BACK + 5.2, H_X1 + U_BACK + 10.4, H_X1 + U_BACK + 16.0
YD_S, YD_VEST0, YD_VEST1, YD_N_AUD = SE_Y0 - 25.0, SE_Y0, SE_Y1, SE_Y1 + 8.0

XC1, XC_CW1, XC_CW0, XC0 = H_X0 - U_BACK, H_X0 - U_BACK - 5.2, H_X0 - U_BACK - 10.4, H_X0 - U_BACK - 16.0
YC_S_AP, YC_VEST0, YC_VEST1, YC_N = NW_Y0 - 8.0, NW_Y0, NW_Y1, NW_Y1 + 25.0

fig, ax = plt.subplots(figsize=(16.5, 17.5), dpi=200)
fig.patch.set_facecolor("white")
ax.set_facecolor("white")

for gx in range(-18, 56, 2):
    ax.axvline(gx, color="#F1F5F9", lw=0.45, zorder=0)
for gy in range(-8, 68, 2):
    ax.axhline(gy, color="#F1F5F9", lw=0.45, zorder=0)

def wall(x0, y0, x1, y1, lw=2.2, col="#1F2933", z=4):
    ax.plot([x0, x1], [y0, y1], color=col, lw=lw, solid_capstyle="butt", zorder=z)

def win(x0, y0, x1, y1, lw=3.2):
    ax.plot([x0, x1], [y0, y1], color="#60A5FA", lw=lw, solid_capstyle="butt", zorder=5)

def arrow(x, y, deg, L=1.15, col="#15803D"):
    rad = math.radians(90 - deg)
    dx, dy = math.cos(rad)*L, math.sin(rad)*L
    ax.annotate("", xy=(x+dx*0.55, y+dy*0.55), xytext=(x-dx*0.45, y-dy*0.45),
                arrowprops=dict(arrowstyle="-|>,head_width=0.24,head_length=0.30", color=col, lw=1.6), zorder=6)

def rect(x0, y0, x1, y1, fc, ec="#1F2933", lw=1.6, z=1, ls="-"):
    ax.add_patch(patches.Rectangle((x0, y0), x1-x0, y1-y0, facecolor=fc, edgecolor=ec, lw=lw, ls=ls, zorder=z))

# ---- 1. CENTRAL ATRIUM + POZO
rect(H_X0, H_Y0, H_X1, H_Y1, "#F8FAFC", "#1F2933", lw=2.2, z=1)
rect(V_X0, V_Y0, V_X1, V_Y1, "#E2E8F0", "#334E68", lw=2.0, z=2)
ax.plot([V_X0, V_X1], [V_Y0, V_Y1], color="#94A3B8", lw=0.9, ls="--", zorder=2)
ax.plot([V_X0, V_X1], [V_Y1, V_Y0], color="#94A3B8", lw=0.9, ls="--", zorder=2)
ax.text(HALL_CX, HALL_CY, "ATRIO CENTRAL\nPOZO 12×12 m\n(Claraboya piramidal,\nP1 patio baldosa)",
        ha="center", va="center", fontsize=8.5, fontweight="bold", color="#334E68",
        bbox=dict(boxstyle="round,pad=0.3", fc="#F8FAFC", ec="#CBD5E1"), zorder=7)
for k in range(6):
    arrow(G400_CX + 1.8 + k*2.0, H_Y0 + 3.0, 90)
    arrow(H400_CX - 1.8 - k*2.0, H_Y1 - 3.0, 270)

# ---- 2. BLOQUE G (Sur, Planta 4 z=9m detallada: aulas, Isla, Bodegas, Monster, Baños, Extintor)
rect(0.0, 0.0, X(1050.5), Y(361.5), "#EFF6FF", "#1F2933", lw=2.2, z=1)
rect(X(330.5), Y(361.5), X(1042.5), H_Y0, "#FFFBEB", "#1F2933", lw=2.2, z=1)
# Espacios auxiliares Bloque G
rect(0.0, Y(511.5), X(170.5), Y(361.5), "#FAF6EE", "#1F2933", lw=1.4, z=2)              # Oficina Monster
rect(X(170.5), Y(446.5), X(325.5), Y(361.5), "#FAF6EE", "#1F2933", lw=1.4, z=2)         # Bodega 1
rect(X(325.5), Y(446.5), X(480.5), Y(361.5), "#FAF6EE", "#1F2933", lw=1.4, z=2)         # Bodega 2
rect(X(940.5), Y(436.5), X(1050.5), Y(361.5), "#E0F2FE", "#1F2933", lw=1.4, z=2)        # Baño H
rect(X(940.5), Y(511.5), X(1050.5), Y(436.5), "#E0F2FE", "#1F2933", lw=1.4, z=2)        # Baño M
# Pasillo + salida G-400
rect(X(625.5), Y(361.5), X(747.5), H_Y0, "#FFFFFF", "#1F2933", lw=1.4, z=2)
rect(X(170.5), Y(511.5), X(940.5), Y(446.5), "#FFFFFF", "none", z=2)
rect(X(480.5), Y(511.5), X(940.5), Y(361.5), "#FFFFFF", "none", z=2)
# Isla (Oficina Lab)
of_x0, of_x1, of_y0, of_y1 = X(572.5), X(722.5), Y(511.5) + T/2, Y(431.5)
ax.add_patch(Polygon([(of_x0, of_y0), (of_x0, of_y1-0.45), (of_x0+0.45, of_y1), (of_x1, of_y1), (of_x1, of_y0)],
                     closed=True, facecolor="#DCFCE7", edgecolor="#15803D", lw=1.6, zorder=4))
ax.text((of_x0+of_x1)/2, (of_y0+of_y1)/2, "Isla\n(Oficina)", ha="center", va="center", fontsize=6.2, fontweight="bold", color="#14532D", zorder=7)
# Muros divisiones aulas G402-G405
for xi in (X(320.5), X(570.5), X(805.5)):
    wall(xi, 0.0, xi, Y(511.5), lw=1.6)
wall(0.0, Y(511.5), X(1050.5), Y(511.5), lw=1.6)
wall(X(891.0), Y(472.0), X(891.0), Y(407.0), lw=1.4)  # murete extintor
ax.add_patch(patches.Circle((X(891.0) - 0.28, Y(440.0)), 0.25, facecolor="#DC2626", edgecolor="white", lw=0.7, zorder=7))
ax.text(X(891.0) - 0.65, Y(440.0), "Extintor", ha="right", va="center", fontsize=5.8, fontweight="bold", color="#B91C1C", zorder=7)
# Etiquetas aulas y salas auxiliares Bloque G
for lbl, cx, cy in (("G405", 3.3, 4.0), ("G404", 9.9, 4.0), ("G403", 16.2, 4.0), ("G402", 22.3, 4.0),
                    ("G406\n(4 filas → Este)", 10.7, 14.8), ("G401\n(4 filas ← Oeste)", 21.5, 14.8)):
    ax.text(cx, cy, lbl, ha="center", va="center", fontsize=7.2 if "\n" in lbl else 8.0, fontweight="bold", color="#1E3A8A", zorder=7)
for lbl, cx, cy in (("Oficina\nMonster", X(118), Y(436)), ("Bodega 1", X(248), Y(404)), ("Bodega 2", X(403), Y(404)),
                    ("Baño H", X(995), Y(399)), ("Baño M", X(995), Y(474))):
    ax.text(cx, cy, lbl, ha="center", va="center", fontsize=6.0, fontweight="bold", color="#334E68", zorder=7)
ax.text(G400_CX, H_Y0 - 0.55, "G-400", ha="center", va="center", fontsize=7.2, fontweight="bold",
        color="#0F172A", bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="#15803D", lw=0.8), zorder=8)
arrow(G400_CX, 14.8, 0, L=1.0)
arrow(G400_CX, H_Y0 + 1.2, 0, L=1.0)
ax.text(H_X0 + 3.0, HALL_CY, "Galería Oeste (6.0 m)", ha="center", va="center", rotation=90, fontsize=7.6, fontweight="bold", color="#64748B", zorder=5)
ax.text(H_X1 - 3.0, HALL_CY, "Galería Este (6.0 m)", ha="center", va="center", rotation=90, fontsize=7.6, fontweight="bold", color="#64748B", zorder=5)
ax.text(H400_CX, H_Y1 + 0.55, "H-400", ha="center", va="center", fontsize=7.2, fontweight="bold",
        color="#0F172A", bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="#334E68", lw=0.8), zorder=8)

# ---- 3. BLOQUE H (Norte, espejo 180° de G-400, 4 niveles arquitectura)
hx_w0, hx_w1 = mx(X(1042.5)), mx(X(330.5))
hy_f0, hy_f1 = H_Y1, my(Y(361.5))
hx_b0, hx_b1 = mx(X(1050.5)), mx(X(65.5))
hy_b0, hy_b1 = my(Y(361.5)), my(Y(816.5))
rect(hx_b0, hy_b0, hx_b1, hy_b1, "#F1F5F9", "#1F2933", lw=2.2, z=1)
rect(hx_w0, hy_f0, hx_w1, hy_f1, "#F1F5F9", "#1F2933", lw=2.2, z=1)
rect(mx(X(747.5)) - 0.45, hy_f0, mx(X(625.5)) + 0.45, hy_f1, "#FFFFFF", "#1F2933", lw=1.3, z=2)
hy_pn = my(Y(511.5)) + 1.10
wall(hx_b0, hy_pn, hx_b1, hy_pn, lw=1.5)
for xi in (mx(X(805.5)), mx(X(570.5)), mx(X(320.5))):
    wall(xi, hy_pn, xi, hy_b1, lw=1.5)
ax.text((hx_b0+hx_b1)/2, (hy_pn+hy_b1)/2, "BLOQUE H (H-400)\nEspejo 180° de G-400 · 4 niveles\n(Envolvente + aulas cerradas)",
        ha="center", va="center", fontsize=8.2, fontweight="bold", color="#334E68",
        bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#CBD5E1"), zorder=7)
arrow(H400_CX, H_Y1 - 1.2, 180, L=1.0)

# ---- 4. GRADAS EN U + ASCENSORES N-S (ROJO) + BAÑOS CERRADOS
def draw_core(x_borde, yc, dir_x, tag):
    vy = -dir_x
    def r_uv(u0, u1, v0, v1, fc, ec="#1F2933", lw=1.8, z=3):
        xs = sorted((x_borde + dir_x*u0, x_borde + dir_x*u1))
        ys = sorted((yc + vy*v0, yc + vy*v1))
        rect(xs[0], ys[0], xs[1], ys[1], fc, ec, lw=lw, z=z)
    def l_uv(u0, v0, u1, v1, **kw):
        ax.plot([x_borde + dir_x*u0, x_borde + dir_x*u1], [yc + vy*v0, yc + vy*v1], **kw)
    def p_uv(u, v):
        return (x_borde + dir_x*u, yc + vy*v)
    # Gradas
    r_uv(0.0, U_BACK, -W_ST/2, W_ST/2, "#DCFCE7", "#1F2933", lw=2.0, z=2)
    for k in range(11):
        uk = U_VEST + k*0.28
        l_uv(uk, -W_ST/2, uk, -0.13, color="#64748B", lw=0.65, zorder=3)
        l_uv(uk, 0.13, uk, W_ST/2, color="#64748B", lw=0.65, zorder=3)
    r_uv(U_VEST, U_MID, -0.13, 0.13, "#1F2933", "#1F2933", lw=0.5, z=4)
    l_uv(U_BACK, -W_ST/2 + 0.08, U_BACK, W_ST/2 - 0.08, color="#FFFFFF", lw=3.0, zorder=5)  # paso libre abierto sin puerta de vidrio
    tx, ty = p_uv(U_BACK/2, 0.0)
    ax.text(tx, ty, f"Gradas\n{tag}\n6.00 m", ha="center", va="center", fontsize=7.0, fontweight="bold",
            color="#14532D", bbox=dict(boxstyle="round,pad=0.14", fc="white", alpha=0.88, ec="none"), zorder=7)
    # Baños (3.70 m, puerta cerrada verde en el muro compartido con gradas en el descanso intermedio)
    r_uv(0.0, U_BACK, -W_ST/2 - W_BANO, -W_ST/2, "#E0F2FE", "#1F2933", lw=1.8, z=2)
    l_uv(U_BANO_D0, -W_ST/2, U_BANO_D1, -W_ST/2, color="#15803D", lw=4.0, zorder=7)
    bx, by = p_uv(U_BACK/2, -W_ST/2 - W_BANO/2)
    ax.text(bx, by, f"Baños {tag}\n(3.70 m · puerta\na gradas)", ha="center", va="center", fontsize=5.8, fontweight="bold", color="#075985", zorder=7)
    # Alcoba exterior protruyente (+2.00 m fuera del atrio, abierta a la galería y con puerta verde exterior)
    v1a = W_ST / 2
    v_ext = v1a + 2.00
    r_uv(U_ALC0, U_ALC1, v1a, v_ext, "#FEF9C3", "#1F2933", lw=1.8, z=3)
    l_uv(U_ALC0 + 0.08, v1a, 0.0 - 0.05, v1a, color="#FEF9C3", lw=3.2, zorder=5)       # paso abierto a galería
    l_uv(U_ALC0, v1a + 0.20, U_ALC0, v_ext - 0.20, color="#60A5FA", lw=3.2, zorder=6)  # ventana esquina
    u_ac = (U_ALC0 + U_ALC1) / 2
    l_uv(u_ac - 0.90, v_ext, u_ac + 0.90, v_ext, color="#15803D", lw=3.6, zorder=7)    # puerta verde exterior
    alx, aly = p_uv(u_ac, (v1a + v_ext)/2)
    ax.text(alx, aly, f"Alc\n{tag}", ha="center", va="center", fontsize=5.6, fontweight="bold", color="#854D0E", zorder=8)
    # Ducto del ascensor protruyente (+2.00 m fuera del atrio) con puertas E–O en ROJO abriendo hacia la alcoba (-u)
    r_uv(U_ASC_B0, U_ASC_B1, v1a, v_ext, "#E2E8F0", "#1F2933", lw=1.8, z=3)
    l_uv(U_ASC_B0, v1a, U_ASC_B1, v_ext, color="#64748B", lw=0.8, ls="--", zorder=4)
    l_uv(U_ASC_B0, v_ext, U_ASC_B1, v1a, color="#64748B", lw=0.8, ls="--", zorder=4)
    l_uv(U_ASC_B0, v1a + 0.52, U_ASC_B0, v1a + 1.68, color="#DC2626", lw=4.8, zorder=9)  # puertas ascensor E-O en ROJO
    ax_p, ay_p = p_uv((U_ASC_B0 + U_ASC_B1)/2, (v1a + v_ext)/2)
    ax.text(ax_p, ay_p, "ASC\nE-O", ha="center", va="center", fontsize=5.8, fontweight="bold", color="#991B1B", zorder=9)

draw_core(H_X1, (SE_Y0+SE_Y1)/2, +1, "SE")
draw_core(H_X0, (NW_Y0+NW_Y1)/2, -1, "NO")

# ---- 5. BLOQUE D (Este, 3 niveles desfasados z = 1.5, 4.5, 7.5 m + basamento)
rect(XD0, YD_S, XD1, YD_N_AUD, "#FEF3C7", "#1F2933", lw=2.2, z=1)
rect(XD_CW0, YD_S, XD_CW1, YD_VEST1, "#FFFFFF", "none", z=2)
# Pasillo transversal abierto completo desde Gradas_SE (XD0) hasta el ventanal N–S en XD1 (cuarto X eliminado)
rect(XD0, YD_VEST0, XD1, YD_VEST1, "#FFFFFF", "none", z=2)
win(XD1, YD_VEST0 + 0.3, XD1, YD_VEST1 - 0.3, lw=4.5)  # ventanal panorámico N–S
ax.text((XD_CW1 + XD1)/2, (YD_VEST0 + YD_VEST1)/2, "Pasillo abierto 6.00 m\n+ Ventana N–S →", ha="center", va="center",
        fontsize=6.6, fontweight="bold", color="#1D4ED8", zorder=7)
# Auditorio D ampliado hasta YD_VEST1 = SE_Y1 (8.00 x 16.00 m)
rect(XD0, YD_VEST1, XD1, YD_N_AUD, "#FDE68A", "#1F2933", lw=1.8, z=2)
wall((XD_CW0 + XD_CW1)/2 - 1.0, YD_VEST1, (XD_CW0 + XD_CW1)/2 + 1.0, YD_VEST1, lw=3.6, col="#15803D", z=6)
ax.text((XD0+XD1)/2, (YD_VEST1+YD_N_AUD)/2, "AUDITORIO D\n(ampliado 8.00 × 16.00 m)", ha="center", va="center",
        fontsize=8.4, fontweight="bold", color="#78350F", zorder=7)
# Divisiones aulas Este & oficinas Oeste (solo hasta YD_VEST0 = bay_d[4], dejando el pasillo abierto arriba!)
bay_d = [YD_S + k*6.25 for k in range(5)]
wall(XD_CW1, YD_S, XD_CW1, YD_VEST0, lw=1.6)
wall(XD_CW0, YD_S, XD_CW0, YD_VEST0, lw=1.6)
wall(XD_CW1, YD_VEST0, XD1, YD_VEST0, lw=1.6)
wall(XD0, YD_VEST0, XD_CW0, YD_VEST0, lw=1.6)
for yk in bay_d[1:-1]:
    wall(XD_CW1, yk, XD1, yk, lw=1.4)
    wall(XD0, yk, XD_CW0, yk, lw=1.4)
for lbl, y0, y1 in (("D-404", bay_d[0], bay_d[1]), ("D-402", bay_d[1], bay_d[2]),
                    ("D-401", bay_d[2], bay_d[3]), ("Aula", bay_d[3], bay_d[4])):
    ax.text((XD_CW1+XD1)/2, (y0+y1)/2, lbl, ha="center", va="center", fontsize=7.6, fontweight="bold", color="#78350F", zorder=7)
ax.text((XD0+XD_CW0)/2, (bay_d[0]+bay_d[1])/2, "D-403", ha="center", va="center", fontsize=7.6, fontweight="bold", color="#78350F", zorder=7)
ax.text((XD0+XD_CW0)/2, (bay_d[1]+bay_d[4])/2, "Oficinas /\nSalas Bloque D", ha="center", va="center", fontsize=7.5, color="#92400E", zorder=7)
ax.text((XD_CW0+XD_CW1)/2, (YD_S+YD_VEST0)/2, "BLOQUE D · Pasillo 5.20 m\n(pisos +1.5 m:\nz=1.5 / 4.5 / 7.5 m)", ha="center", va="center",
        rotation=90, fontsize=7.5, fontweight="bold", color="#92400E",
        bbox=dict(boxstyle="round,pad=0.18", fc="white", alpha=0.88, ec="#F59E0B"), zorder=8)
for fy in (YD_S+3.0, YD_S+8.5): arrow((XD_CW0+XD_CW1)/2, fy, 180, L=1.0)
for fy in (YD_S+15.5, YD_S+21.0): arrow((XD_CW0+XD_CW1)/2, fy, 0, L=1.0)
arrow(XD0+3.0, (SE_Y0+SE_Y1)/2, 270, L=1.1)
# Puerta de emergencia cerrada al sur (sin gradas exteriores todavía)
wall(XD_CW0 + 0.6, YD_S, XD_CW1 - 0.6, YD_S, lw=3.6, col="#15803D", z=6)

# ---- 6. BLOQUE C (Oeste, 3 niveles desfasados z = 1.5, 4.5, 7.5 m + basamento)
rect(XC0, YC_S_AP, XC1, YC_N, "#ECFDF5", "#1F2933", lw=2.2, z=1)
rect(XC_CW0, YC_VEST0, XC_CW1, YC_N, "#FFFFFF", "none", z=2)
# Pasillo transversal abierto completo desde Gradas_NO (XC1) hasta el ventanal N–S en XC0 (cuarto Oeste eliminado)
rect(XC0, YC_VEST0, XC1, YC_VEST1, "#FFFFFF", "none", z=2)
win(XC0, YC_VEST0 + 0.3, XC0, YC_VEST1 - 0.3, lw=4.5)  # ventanal panorámico N–S
ax.text((XC0 + XC_CW0)/2, (YC_VEST0 + YC_VEST1)/2, "← Pasillo abierto 6.00 m\n+ Ventana N–S", ha="center", va="center",
        fontsize=6.6, fontweight="bold", color="#1D4ED8", zorder=7)
# Centro / Unidad de Apoyo ampliado hasta YC_VEST0 = NW_Y0 (8.00 x 16.00 m)
rect(XC0, YC_S_AP, XC1, YC_VEST0, "#D1FAE5", "#1F2933", lw=1.8, z=2)
wall((XC_CW0 + XC_CW1)/2 - 0.9, YC_VEST0, (XC_CW0 + XC_CW1)/2 + 0.9, YC_VEST0, lw=3.6, col="#15803D", z=6)
ax.text((XC0+XC1)/2, (YC_S_AP+YC_VEST0)/2, "CENTRO / UNIDAD DE APOYO\n+ OFICINAS BLOQUE C\n(ampliado 8.00 × 16.00 m)",
        ha="center", va="center", fontsize=7.6, fontweight="bold", color="#065F46", zorder=7)
bay_cw = [YC_VEST1 + k*6.25 for k in range(5)]
bay_ce = [YC_VEST1, YC_VEST1+4.9, YC_VEST1+8.4, YC_VEST1+12.4, YC_VEST1+16.6, YC_VEST1+20.9, YC_N]
wall(XC_CW0, YC_VEST1, XC_CW0, YC_N, lw=1.6)
wall(XC_CW1, YC_VEST1, XC_CW1, YC_N, lw=1.6)
for yk in bay_cw[:-1]: wall(XC0, yk, XC_CW0, yk, lw=1.4)
for yk in bay_ce[:-1]: wall(XC_CW1, yk, XC1, yk, lw=1.4)
for lbl, y0, y1 in (("Aula 411", bay_cw[0], bay_cw[1]), ("Aula 401", bay_cw[1], bay_cw[2]),
                    ("Aula 403", bay_cw[2], bay_cw[3]), ("Aula 404", bay_cw[3], bay_cw[4])):
    ax.text((XC0+XC_CW0)/2, (y0+y1)/2, lbl, ha="center", va="center", fontsize=7.5, fontweight="bold", color="#065F46", zorder=7)
for lbl, y0, y1 in (("C-410", bay_ce[0], bay_ce[1]), ("Bodega", bay_ce[1], bay_ce[2]), ("Aula 408", bay_ce[2], bay_ce[3]),
                    ("C-407", bay_ce[3], bay_ce[4]), ("C-406", bay_ce[4], bay_ce[5]), ("C-405", bay_ce[5], bay_ce[6])):
    ax.text((XC_CW1+XC1)/2, (y0+y1)/2, lbl, ha="center", va="center", fontsize=7.0, fontweight="bold", color="#065F46", zorder=7)
ax.text((XC_CW0+XC_CW1)/2, (YC_VEST1+YC_N)/2, "BLOQUE C · Pasillo 5.20 m\n(pisos +1.5 m:\nz=1.5 / 4.5 / 7.5 m)", ha="center", va="center",
        rotation=90, fontsize=7.5, fontweight="bold", color="#065F46",
        bbox=dict(boxstyle="round,pad=0.18", fc="white", alpha=0.88, ec="#10B981"), zorder=8)
for fy in (YC_VEST1+3.0, YC_VEST1+9.0): arrow((XC_CW0+XC_CW1)/2, fy, 180, L=1.0)
for fy in (YC_VEST1+16.5, YC_VEST1+21.5): arrow((XC_CW0+XC_CW1)/2, fy, 0, L=1.0)
arrow(XC1-3.0, (NW_Y0+NW_Y1)/2, 90, L=1.1)
wall(XC_CW0 + 0.6, YC_N, XC_CW1 - 0.6, YC_N, lw=3.6, col="#15803D", z=6)

# ---- TÍTULO, LEYENDA, NORTE Y COTAS GENERALES
ax.text(-16.0, YC_N + 5.3, "URBIS VR · Plano Maestro del Edificio Completo (v8 · 5 Bloques)", fontsize=15.5, fontweight="bold", color="#0F172A", ha="left", va="top")
ax.text(-16.0, YC_N + 3.6, "Gradas extendidas 6.00 m · Ascensor protruyente con puertas E–O hacia alcoba · Baños 3.70 m · Auditorio D / Centro Apoyo C 8×16 m · Pasillos abiertos 6.00 m",
        fontsize=8.4, color="#475569", ha="left", va="top")

# Leyenda en esquina inferior izquierda libre (X = -15 .. -2, Y = 4 .. 22)
lx, ly = -15.0, 21.5
ax.text(lx, ly + 1.4, "LEYENDA GENERAL (v8)", fontsize=9.5, fontweight="bold", color="#0F172A")
leg = [
    ("Bloque G · Aulas detalladas (z = 9 m)", "#EFF6FF", "#1E40AF"),
    ("Bloque H · Espejo 4 pisos (arquitectura)", "#F1F5F9", "#334E68"),
    ("Bloque D · Pisos desfasados (+1.5 m)", "#FEF3C7", "#92400E"),
    ("Bloque C · Pisos desfasados (+1.5 m)", "#ECFDF5", "#065F46"),
    ("Gradas en U extendidas (6.00 m)", "#DCFCE7", "#14532D"),
    ("Baños junto a gradas (puertas cerradas)", "#E0F2FE", "#075985"),
    ("Puertas ascensor E–O hacia alcoba (rojo)", "#DC2626", "#DC2626"),
    ("Salida emergencia cerrada (sin gradas aún)", "#15803D", "#15803D"),
]
for i, (txt, fc, ec) in enumerate(leg):
    yy = ly - i * 1.9
    ax.add_patch(patches.Rectangle((lx, yy-0.55), 1.6, 1.1, facecolor=fc, edgecolor=ec, lw=1.4, zorder=6))
    ax.text(lx + 2.1, yy, txt, va="center", fontsize=7.8, color="#1E293B", zorder=6)

# Flecha Norte
ax.annotate("", xy=(-8.5, 4.8), xytext=(-8.5, 1.0),
            arrowprops=dict(arrowstyle="-|>,head_width=0.45,head_length=0.55", color="#0F172A", lw=2.2), zorder=6)
ax.text(-8.5, 5.2, "N", ha="center", va="bottom", fontsize=12, fontweight="bold", color="#0F172A")

# Cotas totales X e Y
ax.plot([XC0, XD1], [YD_S - 1.6, YD_S - 1.6], color="#475569", lw=1.1)
ax.text((XC0+XD1)/2, YD_S - 2.7, f"Ancho total del conjunto: {XD1-XC0:.2f} m (X: {XC0:.2f} .. {XD1:.2f} m)",
        ha="center", va="center", fontsize=8.8, color="#334155", family="monospace")
ax.plot([XD1+1.8, XD1+1.8], [YD_S, YC_N], color="#475569", lw=1.1)
ax.text(XD1+3.1, (YD_S+YC_N)/2, f"Largo total del conjunto: {YC_N-YD_S:.2f} m (Y: {YD_S:.2f} .. {YC_N:.2f} m)",
        ha="center", va="center", rotation=90, fontsize=8.8, color="#334155", family="monospace")

ax.set_xlim(XC0 - 2.5, XD1 + 4.8)
ax.set_ylim(YD_S - 4.2, YC_N + 6.5)
ax.set_aspect("equal")
ax.axis("off")
plt.tight_layout(pad=0.35)

ref_dir = r"04_Blender\referencias\plano_piso"
art_dir = r"C:\Users\carlo\.gemini\antigravity\brain\c75c5ca0-3642-4d2a-8a69-fedd4d69b2dd"
for p in (os.path.join(ref_dir, "plano_digital_v8.png"), os.path.join(ref_dir, "plano_digital.png"),
          os.path.join(art_dir, "plano_digital_v8.png")):
    fig.savefig(p, dpi=200, facecolor="white", bbox_inches="tight")
fig.savefig(os.path.join(ref_dir, "plano_digital_v8.svg"), facecolor="white", bbox_inches="tight")
fig.savefig(os.path.join(ref_dir, "plano_digital.svg"), facecolor="white", bbox_inches="tight")

spec = {
    "version": "v8_edificio_completo",
    "unidades": "metros (X = este, Y = norte, Z = arriba)",
    "bounds_globales_m": [round(XC0, 2), round(YD_S, 2), round(XD1, 2), round(YC_N, 2)],
    "triangulos_instanciados": 279962,
    "triangulos_unicos": 85380,
    "bloques": {
        "G_400": {"pisos_z": [0.0, 3.0, 6.0, 9.0], "bounds_x": [0.0, round(X(1050.5), 2)], "bounds_y": [0.0, round(H_Y0, 2)], "detalle": "Planta 4 completa (144 puestos)"},
        "Atrio_Central": {"pisos_z": [0.0, 3.0, 6.0, 9.0], "bounds_x": [round(H_X0, 2), round(H_X1, 2)], "bounds_y": [round(H_Y0, 2), round(H_Y1, 2)], "pozo": "12x12 m"},
        "H_400": {"pisos_z": [0.0, 3.0, 6.0, 9.0], "bounds_x": [round(hx_b0, 2), round(hx_b1, 2)], "bounds_y": [round(H_Y1, 2), round(hy_b1, 2)], "detalle": "Espejo 180 deg de G-400 (arquitectura liviana)"},
        "Bloque_D": {"pisos_z_desfasados": [1.5, 4.5, 7.5], "basamento_z": [0.0, 1.5], "bounds_x": [round(XD0, 2), round(XD1, 2)], "bounds_y": [round(YD_S, 2), round(YD_N_AUD, 2)], "auditorio_m": [8.0, 16.0], "pasillo_transversal_m": 6.0, "pasillo_transversal_ventana_ns": True, "gradas_emergencia_ext": False},
        "Bloque_C": {"pisos_z_desfasados": [1.5, 4.5, 7.5], "basamento_z": [0.0, 1.5], "bounds_x": [round(XC0, 2), round(XC1, 2)], "bounds_y": [round(YC_S_AP, 2), round(YC_N, 2)], "centro_apoyo_m": [8.0, 16.0], "pasillo_transversal_m": 6.0, "pasillo_transversal_ventana_ns": True, "gradas_emergencia_ext": False},
        "Nucleos_Gradas": {"ancho_gradas_m": W_ST, "ascensor_protruyente_m": 2.0, "ascensor_orientacion": "E-O (puertas abriendo hacia la alcoba)", "alcoba_protruyente_m": 2.0, "banos_ancho_m": W_BANO, "banos_puerta_en_descanso_gradas": True},
    },
}
for jp in (os.path.join(ref_dir, "plano_digital_v8.json"), os.path.join(ref_dir, "plano_digital.json")):
    with open(jp, "w", encoding="utf-8") as fh:
        json.dump(spec, fh, ensure_ascii=False, indent=2)
print("PLANO V8 OK")
