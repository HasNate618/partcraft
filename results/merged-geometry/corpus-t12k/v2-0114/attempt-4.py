import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
L       = 240.0     # fore-aft length (Y)
W       = 165.0     # base plate width (X)
BASE_T  = 16.0      # base plate thickness
JAW_TOP = 150.0     # jaw height above floor
FLOOR_HW= 12.0      # half width of flat cradle floor
FLARE   = 15.0      # cradle wall flare, degrees from vertical
FLARE_TOP = 86.0    # height where flare becomes vertical wall
JAW_T   = 14.0      # jaw wall thickness

t = math.tan(math.radians(FLARE))
x_in_top = FLOOR_HW + (FLARE_TOP - BASE_T) * t     # inner face at top of flare
x_out    = x_in_top + JAW_T                        # jaw outer face

# ---------------- base plate ----------------
base = (cq.Workplane("XY")
        .box(W, L, BASE_T, centered=(True, True, False))
        .edges("|Z").fillet(20))

# roll-in ramp at the front bottom edge of the plate
ramp = (cq.Workplane("YZ")
        .polyline([(-L/2 - 1, -1), (-L/2 + 26, -1), (-L/2 - 1, BASE_T + 1)])
        .close().extrude(W, both=True))
base = base.cut(ramp)

# ---------------- the two jaws ----------------
jaw_pts = [
    (FLOOR_HW - (BASE_T - 8.0) * t, 8.0),   # inner, buried in base plate
    (x_in_top, FLARE_TOP),                  # top of flare
    (x_in_top, JAW_TOP),                    # inner top
    (x_out, JAW_TOP),                       # outer top
    (x_out, 8.0),                           # outer, buried in base plate
]
jaw_r = cq.Workplane("XZ").polyline(jaw_pts).close().extrude(L/2, both=True)
jaw_l = jaw_r.mirror("YZ")

part = base.union(jaw_r).union(jaw_l)

# ---------------- stiffening ribs on the outside of each jaw ----------------
def rib(yc):
    r = (cq.Workplane("XZ", origin=(0, yc, 0))
         .polyline([(x_out, 6), (78, 6), (x_out, 108)])
         .close().extrude(5, both=True))
    return r, r.mirror("YZ")

for yc in (-60.0, 0.0, 60.0):
    rr, rl = rib(yc)
    part = part.union(rr).union(rl)

# ---------------- rear stop wall (closes the slot at the back) ----------------
backwall = (cq.Workplane("XY")
            .box(2 * x_out, 16.0, JAW_TOP - BASE_T + 6, centered=(True, True, False))
            .translate((0, L/2 - 8.0, BASE_T)))
part = part.union(backwall)

# ---------------- front lead-in chamfer on the jaws ----------------
frontcut = (cq.Workplane("YZ")
            .polyline([(-L/2 - 1, 96), (-L/2 + 70, 152), (-L/2 - 1, 152)])
            .close().extrude(W, both=True))
part = part.cut(frontcut)

# ---------------- floor fixing holes (through + counterbore) ----------------
for sx in (1, -1):
    for sy in (1, -1):
        hole = (cq.Workplane("XY", origin=(sx * 68, sy * 100, 0))
                .circle(4.0).extrude(40))
        cb = (cq.Workplane("XY", origin=(sx * 68, sy * 100, BASE_T))
              .circle(7.5).extrude(-4))
        part = part.cut(hole).cut(cb)

result = part