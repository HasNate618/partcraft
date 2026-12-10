import cadquery as cq

# ---------------- parameters (mm) ----------------
W       = 216.0    # overall width  (Y)
D       = 200.0    # overall depth  (X)
H_FRONT = 22.0     # inclined top surface height at the front edge
H_BACK  = 88.0     # inclined top surface height at the back edge
LIP_D   = 14.0     # depth of the front lip
LIP_H   = 12.0     # lip height above the inclined surface
WALL    = 3.0      # shell thickness (top plate, sides, back wall)
RIB_T   = 4.0      # underside rib thickness
N_POCK  = 5        # number of hollow pockets under the top plate

SLOPE = (H_BACK - H_FRONT) / D
def ztop(x):
    return H_FRONT + SLOPE * x

# ---------------- outer wedge (side profile in XZ, extruded across Y) ----------------
lip_top = ztop(LIP_D) + LIP_H
outer_pts = [
    (0.0, 0.0),          # bottom front
    (D, 0.0),            # bottom back
    (D, H_BACK),         # back top
    (LIP_D, ztop(LIP_D)),# start of front lip (on the incline)
    (LIP_D, lip_top),    # top of lip
    (0.0, lip_top),      # front face
]
body = cq.Workplane("XZ").polyline(outer_pts).close().extrude(W / 2.0, both=True)

# ---------------- hollow underside: pockets + ribs ----------------
usable = W - 2.0 * WALL
pw = (usable - (N_POCK - 1) * RIB_T) / N_POCK
cav_pts = [
    (LIP_D, -1.0),
    (D - WALL, -1.0),
    (D - WALL, ztop(D - WALL) - WALL),
    (LIP_D, ztop(LIP_D) - WALL),
]

centers = []
for i in range(N_POCK):
    y0 = -usable / 2.0 + i * (pw + RIB_T)
    yc = y0 + pw / 2.0
    centers.append(yc)
    cutter = (cq.Workplane("XZ", origin=(0.0, yc, 0.0))
              .polyline(cav_pts).close()
              .extrude(pw / 2.0, both=True))
    body = body.cut(cutter)

# ---------------- ventilation slots through the top plate ----------------
for yc in centers:
    body = body.cut(cq.Workplane("XY", origin=(105.0, yc, 0.0)).box(120.0, 8.0, 220.0))

# ---------------- rear cable / airflow notch through the back wall ----------------
body = body.cut(cq.Workplane("XY", origin=(198.5, 0.0, 10.0)).box(12.0, 70.0, 20.0))

result = body