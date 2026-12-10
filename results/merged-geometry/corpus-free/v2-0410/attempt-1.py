import cadquery as cq
import math

# ---- overall parameters (mm) ------------------------------------------------
W_BASE   = 112.0     # base width  (X)
D_BASE   = 82.0      # base depth  (Y, 0 = front edge)
T_BASE   = 6.0       # base thickness
R_CORNER = 8.0       # base corner radius

W_LIP    = 100.0     # front lip width
LIP_Y0   = 8.0       # lip front face
LIP_Y1   = 16.0      # lip back face (card stops here)
LIP_TOP  = 20.0      # lip height

LEAN     = 20.0      # card lean from vertical (deg)
W_WALL   = 106.0     # back wall width
T_WALL   = 8.0       # back wall thickness
H_WALL   = 120.0     # back wall height
Y_FRONT  = 19.0      # wall front face at z = T_BASE

ta = math.tan(math.radians(LEAN))
hb = T_WALL / math.cos(math.radians(LEAN))   # horizontal offset front->back face

def fy(z):
    """y of the wall's front face at height z"""
    return Y_FRONT + (z - T_BASE) * ta

# ---- base plate -------------------------------------------------------------
base = (cq.Workplane("XY")
        .box(W_BASE, D_BASE, T_BASE, centered=(True, False, False))
        .edges("|Z").fillet(R_CORNER))

# ---- front lip (keeps the card from sliding forward) ------------------------
lip = (cq.Workplane("XY")
       .box(W_LIP, LIP_Y1 - LIP_Y0, LIP_TOP, centered=(True, False, False))
       .translate((0, LIP_Y0, 0))
       .edges(">Z").fillet(2.0))

# ---- leaning back wall (card rests flat against it) -------------------------
pts = [
    (fy(0.0), 0.0),
    (fy(0.0) + hb, 0.0),
    (fy(H_WALL) + hb, H_WALL),
    (fy(H_WALL), H_WALL),
]
wall = (cq.Workplane("YZ")
        .polyline(pts).close()
        .extrude(W_WALL)
        .translate((-W_WALL / 2.0, 0, 0))
        .edges(">Z").fillet(1.5))

# ---- combine ----------------------------------------------------------------
result = base.union(lip).union(wall).clean()