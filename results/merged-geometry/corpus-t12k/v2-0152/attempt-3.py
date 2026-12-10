import cadquery as cq
from cadquery import Vector

# ---------------------------------------------------------------
# Door-paint guard for a keyhole / cylinder rose.
# Thin self-adhesive plate that surrounds the lock escutcheon.
# Kept deliberately thin (1.4 mm) inside the key-bow clearance
# envelope, with a raised rounded bumper bead only on the outer
# perimeter where dangling keys / keyrings hit the door.
# ---------------------------------------------------------------

W, H, R = 86.0, 100.0, 24.0     # outer outline (rounded rectangle)
T = 1.4                          # base plate thickness
BW, BH = 5.0, 2.4                # bumper bead width, overall height
D_AP = 54.0                      # clearance aperture (fits a 50 mm rose)
CH = 0.4                         # aperture lead-in chamfer
FR = 0.8                         # top edge fillet


def rounded_prism(w, h, r, z0, z1):
    """Rounded rectangle prism from z0 to z1, centred on the Z axis."""
    p = cq.Workplane("XY", origin=(0, 0, z0)).rect(w, h).extrude(z1 - z0)
    return p.edges("|Z").fillet(r)


# flat backing plate
base = rounded_prism(W, H, R, 0.0, T)

# perimeter bumper bead (ring) sitting on the plate
outer = rounded_prism(W, H, R, 0.0, BH)
inner = rounded_prism(W - 2 * BW, H - 2 * BW, R - BW, -1.0, BH + 1.0)
bead = outer.cut(inner)

part = base.union(bead)

# soften the bead: convex outer top edge and concave inner top edge
part = part.faces(">Z").edges().fillet(FR)

# central clearance aperture with lead-in chamfers on both faces
r0 = D_AP / 2.0
plug = (
    cq.Solid.makeCone(r0 + CH, r0, CH, Vector(0, 0, 0.0), Vector(0, 0, 1))
    .fuse(cq.Solid.makeCylinder(r0, T - 2 * CH, Vector(0, 0, CH), Vector(0, 0, 1)))
    .fuse(cq.Solid.makeCone(r0, r0 + CH, CH, Vector(0, 0, T - CH), Vector(0, 0, 1)))
    .fuse(cq.Solid.makeCylinder(r0 + CH, 1.0, Vector(0, 0, -1.0), Vector(0, 0, 1)))
    .fuse(cq.Solid.makeCylinder(r0 + CH, 1.0, Vector(0, 0, T), Vector(0, 0, 1)))
)
part = part.cut(plug)

result = part