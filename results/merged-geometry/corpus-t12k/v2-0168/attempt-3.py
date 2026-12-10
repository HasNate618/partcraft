import cadquery as cq

# ---------------- parameters ----------------
OD       = 65.0          # outer diameter of the spool
R        = OD / 2.0      # 32.5 outer radius
THK      = 12.0          # spool thickness (spool axis = Z)
GROOVE_W = 5.0           # cable groove width, measured along the axis
GROOVE_D = 4.0           # cable groove radial depth
HOLE_D   = 6.0           # centre hole diameter
SLOT_W   = 3.0           # radial slot width (rim -> centre hole)
EAR_H    = 8.0           # retaining ear height above the face
EAR_IN   = 10.0          # ear projection inward from the rim
EAR_W    = 12.0          # ear width (tangential)

# ---------------- spool body ----------------
result = cq.Workplane("XY").cylinder(THK, R)

# cable groove around the rim: 5 mm wide (axial), 4 mm deep (radial), centred on mid-thickness
groove = (
    cq.Workplane("XY")
    .circle(R + 1.0)
    .circle(R - GROOVE_D)
    .extrude(GROOVE_W / 2.0, both=True)
)
result = result.cut(groove)

# centre hole
result = result.cut(
    cq.Workplane("XY").circle(HOLE_D / 2.0).extrude(THK, both=True)
)

# 3 mm slot from the rim to the centre hole (gets crossed by outside, so cut oversize)
slot_len = R - HOLE_D / 2.0 + 6.0
slot = (
    cq.Workplane("XY")
    .center(R - slot_len / 2.0 + 6.0, 0)
    .rect(slot_len, SLOT_W)
    .extrude(THK, both=True)
)
result = result.cut(slot)

# ---------------- retaining ears ----------------
# Two ears, diametrically opposite, set at 90 deg to the slot so the slit stays clear.
# Each: 8 mm tall above the top face, reaching 10 mm inward from the outer rim,
# trimmed to the spool outline and rounded on its vertical corners.
ear_r_in  = R - EAR_IN                       # 22.5 inner radius of ear
ear_cyl   = cq.Workplane("XY").workplane(offset=-1.0).circle(R).extrude(THK + 2 * EAR_H)

for ang in (90.0, 270.0):
    box = (
        cq.Workplane("XY")
        .workplane(offset=THK / 2.0)
        .center((ear_r_in + R) / 2.0, 0)
        .rect(EAR_IN, EAR_W)
        .extrude(EAR_H)
    )
    # round the two inner (inboard) vertical corners only, so no sliver is left
    # between a fillet and the 65 mm outer surface
    box = box.edges("|Z").edges(cq.selectors.NearestToPointSelector((ear_r_in, 0, THK / 2.0))).fillet(3.0)
    # stay inside the 65 mm outline
    box = box.intersect(ear_cyl)
    box = box.rotate((0, 0, 0), (0, 0, 1), ang)
    result = result.union(box)

result = result.clean()