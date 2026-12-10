import cadquery as cq

# ---- parameters (mm) ----
H      = 140.0   # upright height
DEPTH  = 110.0   # upright depth (front-to-back) = base depth in Y
UP_T   = 5.0     # upright thickness
BASE_L = 90.0    # base length from the plate face toward the books
BASE_T = 5.0     # base thickness
GUS    = 12.0    # gusset leg length
HOLE_D = 4.0     # screw clearance hole
CSK_D  = 8.0     # countersink head diameter
REC_D  = 1.0     # felt recess depth
RIM    = 5.0     # felt recess rim width

# ---- main L-body ----
upright = cq.Workplane("XY").box(UP_T, DEPTH, H, centered=(False, False, False))
base    = cq.Workplane("XY").box(BASE_L, DEPTH, BASE_T, centered=(False, False, False))

# ---- 12 mm triangular gusset in the inner corner, full depth ----
gusset = (cq.Workplane("XZ")
          .polyline([(UP_T, BASE_T), (UP_T + GUS, BASE_T), (UP_T, BASE_T + GUS)])
          .close()
          .extrude(-DEPTH))

part = base.union(upright).union(gusset)

# ---- felt recess in the underside (1 mm deep, 5 mm rim all round) ----
recess = (cq.Workplane("XY")
          .box(BASE_L - 2 * RIM, DEPTH - 2 * RIM, REC_D + 1.0, centered=(False, False, False))
          .translate((RIM, RIM, -1.0)))
part = part.cut(recess)

# ---- three countersunk screw holes through the base (heads flush on top) ----
pts = [(68.0, 20.0), (68.0, 55.0), (68.0, 90.0)]
csk_h = (CSK_D - HOLE_D) / 2.0          # countersink cone depth (90 deg included)
tools = []
for (px, py) in pts:
    tools.append(cq.Solid.makeCylinder(HOLE_D / 2.0, BASE_T + 1.0,
                                       cq.Vector(px, py, -0.5), cq.Vector(0, 0, 1)))
    tools.append(cq.Solid.makeCone(CSK_D / 2.0, HOLE_D / 2.0, csk_h,
                                   cq.Vector(px, py, BASE_T - csk_h), cq.Vector(0, 0, 1)))

tool = tools[0]
for t in tools[1:]:
    tool = tool.fuse(t)

part = part.cut(cq.Workplane("XY").newObject([tool]))

result = part