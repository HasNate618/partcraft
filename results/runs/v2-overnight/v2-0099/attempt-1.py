import cadquery as cq

# Snap-on lid for a CR2032-style coin cell holder (generic ~20 mm bore holder).
# Assumed holder geometry: bore inner dia 20.0 mm, rim/ledge to snap under.
# Lid: 22 mm disc, 1.6 mm thick, snap skirt into the bore with a retention bead,
# plus a pry tab with a thumb bump for lifting with a thumbnail.

disc_r = 11.0        # lid disc radius (22 mm dia, overlaps holder rim)
disc_t = 1.6         # lid thickness
skirt_or = 9.8       # skirt outer radius -> 19.6 mm dia, fits 20 mm bore
skirt_ir = 8.6       # skirt inner radius (1.2 mm wall)
skirt_h = 2.5        # skirt depth below disc
bead_r = 10.2        # snap bead crest radius (0.4 mm protrusion)
bead_z1 = -1.5       # bead top (flat retention face)
bead_z2 = -1.9       # bead crest
bead_z3 = -2.1       # bead bottom (sloped lead-in)
cham_z = -2.5        # skirt bottom, chamfered lead-in

# Revolved lid body: disc + snap skirt with bead and lead-in chamfer
pts = [
    (0, disc_t), (disc_r, disc_t), (disc_r, 0), (skirt_or, 0),
    (skirt_or, bead_z1), (bead_r, bead_z2), (skirt_or, bead_z3),
    (skirt_or, -2.3), (9.4, cham_z), (skirt_ir, cham_z),
    (skirt_ir, 0), (0, 0),
]
body = cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 0, 1))

# Pry tab: 7 mm long, 6 mm wide, same thickness as disc, rounded tip
tab = (
    cq.Workplane("XY").center(12.5, 0).box(7, 6, disc_t, centered=(True, True, False))
    .edges("|Z").edges(">X").fillet(2.0)
)

# Thumbnail bump on the tab: rounded dome, trimmed flush with tab underside
bump = (
    cq.Workplane("XY").sphere(1.6).translate((14.5, 0, 1.0))
    .cut(cq.Workplane("XY").box(20, 20, 10, centered=(True, True, False)).translate((0, 0, -10)))
)

# Two flex slots through the skirt (perpendicular to the tab) so the bead can compress
slot1 = cq.Workplane("XY").center(0, 9.5).box(1.0, 3.0, 3.4, centered=(True, True, False)).translate((0, 0, -3.0))
slot2 = cq.Workplane("XY").center(0, -9.5).box(1.0, 3.0, 3.4, centered=(True, True, False)).translate((0, 0, -3.0))

result = body.union(tab).union(bump).cut(slot1).cut(slot2)