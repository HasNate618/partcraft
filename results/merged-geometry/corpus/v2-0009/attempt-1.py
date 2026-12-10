import cadquery as cq

# ---- Big-mug coaster -------------------------------------------------
OD = 122.0          # overall diameter (mm)
H = 10.0            # overall height / thickness
POCKET_D = 102.0    # well diameter -> 10 mm rim, fits mugs up to ~100 mm base
POCKET_DEPTH = 4.0  # well depth, catches condensation
GZ0, GZ1 = 4.0, 6.0 # decorative grip ring groove on the outside wall
GD = 1.2            # groove depth

R = OD / 2.0
r = POCKET_D / 2.0
ZF = H - POCKET_DEPTH   # well floor height (6 mm solid base under the mug)


def sel(x, z):
    return cq.selectors.NearestToPointSelector((x, 0.0, z))


# closed profile of revolution drawn in the XZ plane (x = radius, y = height)
prof = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    .lineTo(R, 0.0)                     # bottom face
    .lineTo(R, GZ0)                     # outer wall up to groove
    .lineTo(R - GD, (GZ0 + GZ1) / 2.0)  # V grip groove
    .lineTo(R, GZ1)
    .lineTo(R, H)                       # outer wall to rim
    .lineTo(r, H)                       # flat rim top
    .lineTo(r, ZF)                      # well wall
    .lineTo(0.0, ZF)                    # well floor
    .close()
)

# soften every exposed corner: bottom edge, rim edges, well edges
for (x, z), rad in [((R, 0.0), 2.0), ((R, H), 1.5), ((r, H), 1.2), ((r, ZF), 1.2)]:
    prof = prof.fillet(rad, [prof.vertices(sel(x, z)).val()])

result = prof.revolve(360.0, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))