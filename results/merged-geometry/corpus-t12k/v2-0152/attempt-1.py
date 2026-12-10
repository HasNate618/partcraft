import cadquery as cq

# ---------------------------------------------------------------
# Door-paint guard for a keyhole / cylinder rose.
# Self-adhesive plate that surrounds the lock escutcheon.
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


def rounded_rect(w, h, r, z0, z1):
    """Rounded rectangle prism from z0 to z1, centred on the Z axis."""
    return (
        cq.Workplane("XY", origin=(0, 0, z0))
        .rect(w, h)
        .vertices()
        .fillet(r)
        .extrude(z1 - z0)
    )


# flat backing plate
base = rounded_rect(W, H, R, 0.0, T)

# perimeter bumper bead (ring) sitting on the plate
outer = rounded_rect(W, H, R, 0.0, BH)
inner = rounded_rect(W - 2 * BW, H - 2 * BW, R - BW, -1.0, BH + 1.0)
bead = outer.cut(inner)

part = base.union(bead)

# soften the bead: convex outer top edge and concave inner top edge
part = part.faces(">Z").edges().fillet(FR)

# central clearance aperture with lead-in chamfers on both faces
r0 = D_AP / 2.0
plug = (
    cq.Workplane("XZ")
    .moveTo(0.0, -1.0)
    .lineTo(r0 + CH, -1.0)
    .lineTo(r0 + CH, 0.0)
    .lineTo(r0, CH)
    .lineTo(r0, T - CH)
    .lineTo(r0 + CH, T)
    .lineTo(r0 + CH, T + 1.0)
    .lineTo(0.0, T + 1.0)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)
part = part.cut(plug)

result = part