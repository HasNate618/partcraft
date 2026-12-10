import cadquery as cq

# ---------------------------------------------------------------
# Snap-on tea-towel clip for a round oven-door handle.
# Handle tube dia 22 mm.  Clip wraps ~240 deg, snaps on from the
# front, pinches the towel between its ribbed bore and the bar.
# Built as a constant cross-section prism, extruded along +Z =
# the handle axis, so it prints upright with no supports.
# ---------------------------------------------------------------

L   = 32.0      # length along the handle axis
ri  = 11.6      # bore radius  (dia 23.2 -> room for one cloth layer)
ro  = 14.8      # outer radius (3.2 mm wall)

# ---- main C body: tube minus the flared entry slot -------------
body = (
    cq.Workplane("XY").circle(ro).extrude(L)
    .cut(cq.Workplane("XY").circle(ri).extrude(L))
)

# slot: 20 mm clear at the bore surface, flaring outward at ~31 deg
# so the bar is guided in but the lip corners still retain it
slot_pts = [
    (5.88, 10.00),    # inner upper lip corner
    (15.0, 15.47),    # flare line
    (22.0, 15.47),
    (22.0, -15.47),
    (15.0, -15.47),
    (5.88, -10.00),   # inner lower lip corner
    (-2.0, -10.00),
    (-2.0, 10.00),
]
slot = (
    cq.Workplane("XY")
    .polyline(slot_pts).close()
    .extrude(L + 4)
    .translate((0, 0, -2))
)
body = body.cut(slot)

# ---- three axial grip ribs on the bore (bite the cloth) --------
for ang in (120.0, 180.0, 240.0):
    rib = (
        cq.Workplane("XY")
        .box(1.6, 3.0, L)          # x = radial, y = tangential, z = axial
        .translate((11.7, 0, L / 2.0))
        .rotate((0, 0, 0), (0, 0, 1), ang)
    )
    body = body.union(rib)

result = body