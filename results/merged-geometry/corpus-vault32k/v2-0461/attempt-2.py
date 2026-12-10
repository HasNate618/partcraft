import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
BASE_DIA = 100.0          # round base plate
BASE_T   = 8.0            # base plate thickness
DEPTH    = 90.0           # overall depth  (Y)
WIDTH    = 120.0          # overall width  (X)
CX       = -10.0          # X centre of base plate + cradle

SADDLE_DIA = 70.0         # cradle bore
WALL       = 8.0          # cradle wall thickness
R_IN       = SADDLE_DIA / 2.0      # 35
R_OUT      = R_IN + WALL           # 43
SADDLE_Z   = 90.0         # cradle axis height above the base
TILT       = 15.0         # cradle tilt (deg)
SADDLE_LEN = 60.0         # cradle length along its axis

TRAY_X0, TRAY_X1 = 25.0, 60.0      # tray block X span
TRAY_H   = 28.0           # tray block height
TRAY_W   = 25.0           # recess width
TRAY_D   = 15.0           # recess depth
TRAY_LEN = 72.0           # recess length (Y)

COL_Z   = 62.0            # column top (carved down to the cradle seat)
CARVE_R = R_OUT - 0.5     # 42.5 : seat radius -> 0.5 mm shrink fit on cradle

t = math.radians(TILT)

def to_world(shape):
    """cradle local frame (axis +Z, opening towards -Y) -> world position."""
    return (shape
            .rotate((0, 0, 0), (1, 0, 0), -(90.0 - TILT))
            .translate((CX, 0, SADDLE_Z)))

# ---------- 1. base plate : 100 dia disc, 8 thick, trimmed to 90 deep ----------
base = cq.Workplane("XY").center(CX, 0).circle(BASE_DIA / 2.0).extrude(BASE_T)
base = base.intersect(cq.Workplane("XY").box(400, DEPTH, 200))

# ---------- 2. bit tray block with 25 x 15 recess ----------
tray = (cq.Workplane("XY")
        .center((TRAY_X0 + TRAY_X1) / 2.0, 0)
        .rect(TRAY_X1 - TRAY_X0, DEPTH)
        .extrude(TRAY_H)
        .edges("|Z").fillet(5.0))
tray = tray.cut(cq.Workplane("XY")
                .center((TRAY_X0 + TRAY_X1) / 2.0, 0)
                .rect(TRAY_W, TRAY_LEN)
                .extrude(TRAY_H)
                .translate((0, 0, -TRAY_D)))

# ---------- 3. pedestal column, top carved to a cradle seat ----------
col = (cq.Workplane("XY").center(CX, 0).rect(60, 70)
       .workplane(offset=COL_Z).rect(36, 40)
       .loft(combine=True))
carve = to_world(cq.Workplane("XY").circle(CARVE_R).extrude(200).translate((0, 0, -100)))
col = col.cut(carve)

# ---------- 4. cradle saddle : 70 dia bore, 8 walls, tilted 15 deg ----------
L  = SADDLE_LEN
A  = cq.Workplane("XY").box(2 * R_OUT, R_OUT, L).translate((0, -R_OUT / 2.0, 0))
B  = cq.Workplane("XY").circle(R_OUT).extrude(L).translate((0, 0, -L / 2.0))
A2 = cq.Workplane("XY").box(2 * R_IN, R_OUT, L).translate((0, -R_OUT / 2.0, 0))
B2 = cq.Workplane("XY").circle(R_IN).extrude(L).translate((0, 0, -L / 2.0))
saddle = to_world(A.union(B).cut(A2.union(B2)))

# ---------- 5. one connected print ----------
result = base.union(tray).union(col).union(saddle).clean()