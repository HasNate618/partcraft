import cadquery as cq

# ---------------- parameters (mm) ----------------
W       = 26.0      # width of the part along X  (= print height)
HY      = 4.5       # half thickness of the hook arm
R       = 17.0      # centreline radius of the U-bend
ZTURN   = -36.0     # Z where the U-bend starts
TIPTOP  = -12.0     # Z of the top end of the tip
PLATE_L = 56.0      # plate length along Y
PLATE_T = 6.0       # plate thickness along Z

RO = R + HY         # 21.5  outer radius of the bend
RI = R - HY         # 12.5  inner radius of the bend
XC = R              # 17.0  Y of the bend centre

# ---------------- hook arm (2D profile in YZ, extruded along X) ----------------
arm = (
    cq.Workplane("YZ")
    .moveTo(-HY, 0.0)
    .lineTo(-HY, ZTURN)
    .threePointArc((XC, ZTURN - RO), (XC + RO, ZTURN))     # outer bottom of the J
    .lineTo(XC + RO, TIPTOP)                               # outer face of the upturned tip
    .lineTo(XC + RI, TIPTOP)                               # top end of the tip
    .lineTo(XC + RI, ZTURN)                                # inner face of the tip
    .threePointArc((XC, ZTURN - RI), (XC - RI, ZTURN))     # the cradle
    .lineTo(HY, 0.0)
    .close()
    .extrude(W)
    .translate((-W / 2.0, 0, 0))
)

# ---------------- mounting plate (screws up into the desk underside) ----------------
plate = (
    cq.Workplane("XY")
    .box(W, PLATE_L, PLATE_T, centered=(True, True, False))
    .translate((0, 0, -PLATE_T))
)

part = arm.union(plate)

# ---------------- soften every rim / stress-relieve the stem-plate joint ----------------
part = part.edges("|X").fillet(1.5)

# ---------------- 2 x M4 countersunk mounting holes (heads flush on the underside) ----------------
for sy in (-19.0, 19.0):
    drill = cq.Solid.makeCylinder(2.25, 10.0, cq.Vector(0, sy, -8.0), cq.Vector(0, 0, 1))
    csk = cq.Solid.makeCone(5.5, 2.25, 3.25, cq.Vector(0, sy, -7.0), cq.Vector(0, 0, 1))
    part = part.cut(cq.Workplane(obj=drill)).cut(cq.Workplane(obj=csk))

result = part