import cadquery as cq

W = 40.0          # overall width (X)

# Profile in the Y-Z plane (Y = front/back, Z = up/down).
# Shelf reference: front face at Y=0, top at Z=0, underside at Z=-18.5 (18 mm board + 0.5 clearance)
profile_pts = [
    (-18.0,  0.0),    # rear of over-lip flange underside (45 deg lead-in)
    (  0.0,  0.0),    # flange underside meets shelf front face
    (  0.0, -18.5),   # inner jaw, down the shelf front face
    (-14.0, -18.5),   # bottom lip, rearward along shelf underside
    (-14.0, -22.5),   # rear face of bottom lip
    ( 40.0, -22.5),   # flat bottom to the front lip
    ( 40.0, -6.0),    # front lip outer face
    ( 36.0, -6.0),    # front lip top
    ( 36.0, -18.5),   # front lip inner face down to cradle floor
    (  4.0, -18.5),   # cradle floor rearward to front wall
    (  4.0,  4.0),    # outer face of front wall
    (-20.0,  4.0),    # top of over-lip flange (20 mm reach)
    (-20.0,  2.0),    # rear face of flange
]

hook = (
    cq.Workplane("YZ")
    .polyline(profile_pts)
    .close()
    .extrude(W)                 # +X, 0..40
    .translate((-W / 2.0, 0, 0))  # centre on X
)

# Cradle side walls (4 mm), flush with the outer faces, sitting on the cradle floor
for x0 in (-20.0, 16.0):
    rib = (
        cq.Workplane("XY")
        .box(4.0, 33.0, 8.0)
        .translate((x0 + 2.0, 20.0, -14.5))
    )
    hook = hook.union(rib)

result = hook