import cadquery as cq

# ---------------- parameters (mm) ----------------
FLANGE_R = 21.0      # flange radius  -> OD 42
BARREL_R = 13.0      # winding barrel radius -> OD 26
FLARE_H  = 8.0       # 45 deg self-supporting flare height
BARREL_L = 12.0      # cylindrical barrel length
FLANGE_T = 2.5       # flange thickness

Z_BB = FLANGE_T + FLARE_H          # bottom of barrel   10.5
Z_BT = Z_BB + BARREL_L             # top of barrel      22.5
Z_FT = Z_BT + FLARE_H              # top flare ends     30.5
H    = Z_FT + FLANGE_T             # overall height     33.0

# ---------------- revolved spool body ----------------
prof = [
    (0.0,        0.0),
    (FLANGE_R,   0.0),
    (FLANGE_R,   FLANGE_T),
    (BARREL_R,   Z_BB),
    (BARREL_R,   Z_BT),
    (FLANGE_R,   Z_FT),
    (FLANGE_R,   H),
    (0.0,        H),
]

body = (
    cq.Workplane("XZ")
    .moveTo(*prof[0])
    .polyline(prof[1:])
    .close()
    .revolve(360.0, (0, 0, 0), (0, 1, 0))
)

# ---------------- soften the two outer rims ----------------
try:
    body = body.edges(cq.selectors.BoxSelector((-1, -1, -0.6), (1, 1, 0.6))).chamfer(0.6)
except Exception:
    pass
try:
    body = body.edges(cq.selectors.BoxSelector((-1, -1, H - 0.6), (1, 1, H + 0.6))).chamfer(0.6)
except Exception:
    pass

# ---------------- cable slots + earbud dish ----------------
def radial_cutter(r_in, r_out, width, z0, z1, ang):
    s = cq.Solid.makeBox(r_out - r_in, width, z1 - z0,
                         cq.Vector(r_in, -width / 2.0, z0))
    return cq.Workplane("XY").add(s).rotate((0, 0, 0), (0, 0, 1), ang)

cutters = [
    # bottom flange: cable trap for the plug end (runs up the lower flare)
    radial_cutter(13.0, 22.0, 3.0, -1.0, 6.0, 0.0),
    # top flange: wider trap for the earbud / Y-splitter end
    radial_cutter(13.0, 22.0, 4.0, H - 6.0, H + 1.0, 180.0),
    # shallow seat for the earbuds in the top face
    cq.Workplane("XY").add(
        cq.Solid.makeCylinder(11.0, 3.0, cq.Vector(0, 0, H - 1.5), cq.Vector(0, 0, 1))
    ),
]

for c in cutters:
    body = body.cut(c)

result = body.val()