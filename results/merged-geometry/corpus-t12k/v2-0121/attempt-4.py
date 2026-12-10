import cadquery as cq

# ---------------- parameters (mm) ----------------
FLANGE_R = 21.0      # flange radius   -> OD 42
BARREL_R = 13.0      # winding barrel  -> OD 26
FLARE_H  = 8.0       # 45 deg self-supporting flare
BARREL_L = 12.0      # straight barrel length
FLANGE_T = 2.5       # flange thickness
CH       = 0.6       # rim chamfer

Z_BB = FLANGE_T + FLARE_H      # 10.5  bottom of barrel
Z_BT = Z_BB + BARREL_L         # 22.5  top of barrel
Z_FT = Z_BT + FLARE_H          # 30.5  underside of top flange
H    = Z_FT + FLANGE_T         # 33.0  overall height

def cyl(r, z0, h):
    return cq.Workplane("XY").add(
        cq.Solid.makeCylinder(r, h, cq.Vector(0, 0, z0), cq.Vector(0, 0, 1)))

def cone(r1, r2, z0, h):
    return cq.Workplane("XY").add(
        cq.Solid.makeCone(r1, r2, h, cq.Vector(0, 0, z0), cq.Vector(0, 0, 1)))

# ---------------- spool body (all self-supporting) ----------------
parts = [
    cone(FLANGE_R - CH, FLANGE_R, 0.0, CH),          # bottom rim chamfer
    cyl(FLANGE_R, CH, FLANGE_T - CH),                # bottom flange
    cone(FLANGE_R, BARREL_R, FLANGE_T, FLARE_H),     # lower flare
    cyl(BARREL_R, Z_BB, BARREL_L),                   # barrel
    cone(BARREL_R, FLANGE_R, Z_BT, FLARE_H),         # upper flare
    cyl(FLANGE_R, Z_FT, FLANGE_T - CH),              # top flange
    cone(FLANGE_R, FLANGE_R - CH, H - CH, CH),       # top rim chamfer
]

body = parts[0]
for p in parts[1:]:
    body = body.union(p)

# ---------------- cable traps + earbud seat ----------------
def radial_cutter(r_in, r_out, width, z0, z1, ang):
    s = cq.Solid.makeBox(r_out - r_in, width, z1 - z0,
                         cq.Vector(r_in, -width / 2.0, z0))
    return cq.Workplane("XY").add(s).rotate((0, 0, 0), (0, 0, 1), ang)

cutters = [
    radial_cutter(13.0, 22.0, 3.0, -1.0, 6.0, 0.0),        # bottom cable trap
    radial_cutter(13.0, 22.0, 4.0, H - 6.0, H + 1.0, 180.0),  # top cable trap
    cq.Workplane("XY").add(cq.Solid.makeCylinder(
        11.0, 3.0, cq.Vector(0, 0, H - 2.0), cq.Vector(0, 0, 1))),  # earbud seat
]

for c in cutters:
    body = body.cut(c)

result = body.val()
print("VOL", result.Volume(), "BBOX", result.BoundingBox().xlen,
      result.BoundingBox().ylen, result.BoundingBox().zlen)