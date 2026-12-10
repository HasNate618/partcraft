import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
PLATE_T = 10.0    # wall plate thickness (X)
WIDTH   = 44.0    # overall width of the hook (Z)
PLATE_H = 85.0    # wall plate height (Y)
ARM_T   = 14.0    # arm thickness (Y) - arm underside sits on the print bed
REACH   = 76.0    # reach from the wall face to the tip base (X)
LIP_T   = 12.0    # lip thickness (X)
LIP_TOP = 44.0    # height of the lip's top above the base (Y)
LEAN    = 12.0    # lip / end face back-lean (degrees, toward the wall)
F       = 4.0     # profile corner radius

t = math.tan(math.radians(LEAN))
x_out_top = REACH - LIP_TOP * t                       # outer face at the top
x_in_top  = x_out_top - LIP_T                         # inner face at the top
x_in_bot  = x_in_top + (LIP_TOP - ARM_T) * t          # inner face meets arm top

# ---------------- side profile of the hook ----------------
profile = (
    cq.Workplane("XY")
    .moveTo(0, 0)
    .lineTo(REACH, 0)                 # flat base: sits on the print bed
    .lineTo(x_out_top, LIP_TOP)       # end face, leaning back toward the wall
    .lineTo(x_in_top, LIP_TOP)        # lip top (fabric drape edge)
    .lineTo(x_in_bot, ARM_T)          # lip inner face
    .lineTo(PLATE_T, ARM_T)           # arm top surface
    .lineTo(PLATE_T, PLATE_H)         # plate front face
    .lineTo(0, PLATE_H)               # plate top
    .close()
)

part = profile.extrude(WIDTH).translate((0, 0, -WIDTH / 2))

# round every corner of the silhouette (profile corners -> edges parallel to Z)
part = part.fillet(F, part.edges("|Z"))

# ---------------- countersunk wall screw holes ----------------
for y in (32.0, 72.0):
    shank = cq.Solid.makeCylinder(2.3, 24.0, cq.Vector(-4.0, y, 0.0), cq.Vector(1, 0, 0))
    csk = cq.Solid.makeCone(4.5, 2.3, 2.2, cq.Vector(PLATE_T - 2.2, y, 0.0), cq.Vector(1, 0, 0))
    part = part.cut(shank.fuse(csk))

# ---------------- soften the lip top across its width ----------------
top_edges = part.edges().filter(
    lambda e: e.center().y > 38.0 and abs(e.center().z) > WIDTH / 2 - 2.0
)
if top_edges.size() > 0:
    part = part.fillet(1.5, top_edges)

result = part