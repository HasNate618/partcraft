import cadquery as cq

L = 240.0          # length along X (roll axis) - reduced from 350 to fit the 250 mm bed
W = 120.0          # width along Y
H = 100.0          # overall height
BASE_T = 5.0
PLATE_T = 3.0

NOTCH_W = 40.0     # notch width (holds a ~40 mm roll core)
NOTCH_DEPTH = 60.0 # notch depth from the top of the plate
NOTCH_PITCH = 60.0 # spacing between the two notch centres (two rolls)

# ---------- base plate ----------
base = cq.Workplane("XY").box(L, W, BASE_T, centered=(True, True, False))

# ---------- two vertical side plates at the ends of the length ----------
plates = None
for sx in (-1, 1):
    p = (cq.Workplane("XY")
         .box(PLATE_T, W, H, centered=(True, True, False))
         .translate((sx * (L / 2 - PLATE_T / 2), 0, 0)))
    plates = p if plates is None else plates.union(p)

body = base.union(plates)

# ---------- two roll-cradle notches in each plate ----------
r = NOTCH_W / 2.0
z_bottom = H - NOTCH_DEPTH     # 40 mm
z_centre = z_bottom + r        # 60 mm -> roll axle height


def notch_cutter(yc, x_edge):
    prof = (cq.Workplane("YZ")
            .moveTo(yc - r, H + 10)
            .lineTo(yc - r, z_centre)
            .threePointArc((yc, z_bottom), (yc + r, z_centre))
            .lineTo(yc + r, H + 10)
            .close()
            .extrude(4 * PLATE_T))          # extrudes along +X
    return prof.translate((x_edge - PLATE_T, 0, 0))


for sx in (-1, 1):
    for yc in (-NOTCH_PITCH, NOTCH_PITCH):
        body = body.cut(notch_cutter(yc, sx * L / 2))

# ---------- light strengthening fillet at the plate / base junction ----------
def junction_edges(shape):
    return shape.edges().filter(
        lambda e: abs(e.Center().z - BASE_T) < 1e-6
        and abs(abs(e.Center().x) - (L / 2 - PLATE_T)) < 1e-6
    )

result = body
try:
    edges = junction_edges(body)
    if len(edges) > 0:
        filleted = body.fillet(1.5, edges)
        if filleted.isValid() and len(filleted.Solids()) == 1:
            result = filleted
except Exception:
    result = body