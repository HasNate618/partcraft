import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
PW, PH, PT = 44.0, 60.0, 7.0        # wall plate: width X, height Z, thickness Y
PLATE_Z0 = 8.0                       # plate bottom Z
PLATE_ZC = PLATE_Z0 + PH / 2.0       # plate centre Z = 38
HW = 16.0                            # hook band width along X
CX, CZ = 40.0, 38.0                  # hook arc centre (Y, Z) - throat 40mm off wall
R_IN, R_OUT = 12.0, 24.0             # inner / outer radius of hook band
A0, A1 = -90.0, 70.0                 # arc sweep, degrees

am = math.radians((A0 + A1) / 2.0)
ae = math.radians(A1)
mid_out = (CX + R_OUT * math.cos(am), CZ + R_OUT * math.sin(am))
end_out = (CX + R_OUT * math.cos(ae), CZ + R_OUT * math.sin(ae))
end_in = (CX + R_IN * math.cos(ae), CZ + R_IN * math.sin(ae))
mid_in = (CX + R_IN * math.cos(am), CZ + R_IN * math.sin(am))

# ---------------- hook: arm + 160 deg crook, one closed profile ----------------
hook = (
    cq.Workplane("YZ")
    .moveTo(-1.0, 14.0)
    .lineTo(CX, 14.0)                      # underside of arm
    .threePointArc(mid_out, end_out)       # outer face of crook
    .lineTo(*end_in)                       # tip end cap
    .threePointArc(mid_in, (CX, 26.0))     # inner (throat) face
    .lineTo(-1.0, 26.0)                    # top of arm
    .close()
    .extrude(HW)
    .translate((-HW / 2.0, 0, 0))
)

# ---------------- wall plate ----------------
plate = (
    cq.Workplane("XY")
    .box(PW, PT, PH)
    .translate((0, PT / 2.0, PLATE_ZC))
    .edges("|Y")
    .fillet(6.0)
)

body = plate.union(hook)

# flatten the back face onto the wall plane y = 0
body = body.cut(
    cq.Workplane("XY").box(200, 100, 300).translate((0, -50, PLATE_ZC))
)

# ---------------- screw holes: 2x through + countersink ----------------
for zc in (PLATE_Z0 + 14.0, PLATE_Z0 + PH - 14.0):
    shank = cq.Solid.makeCylinder(
        2.25, 20.0, cq.Vector(0, -5.0, zc), cq.Vector(0, 1, 0)
    )
    csk = cq.Solid.makeCone(
        4.5, 2.25, 2.25, cq.Vector(0, PT, zc), cq.Vector(0, -1, 0)
    )
    body = body.cut(cq.Workplane(obj=shank)).cut(cq.Workplane(obj=csk))

result = body