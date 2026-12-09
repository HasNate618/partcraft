import cadquery as cq

# ------------------------------------------------------------------
# Desk-edge cable clip  (units: mm, installed orientation)
#   Z = 0  -> desk top surface,  desk body is at Y < 0
#   Y = 0  -> desk edge,         outside of desk is Y > 0
# ------------------------------------------------------------------
W        = 40.0      # width along the desk edge (X)
DEPTH    = 28.0      # how far the clamp reaches in over the desk
WALL_T   = 5.0       # outer wall thickness
PLATE_T  = 4.0       # plate thickness
JAW_MOUTH = 22.0     # jaw gap at the mouth  (desk slides in easily)
JAW_INNER = 19.8     # jaw gap at the far end (wedge grip, 20 mm desk)
TOP_DEPTH = 10.0     # top plate reach over the desk surface

R_OUT    = 6.0       # clip ring outer radius
R_IN     = 4.0       # cable channel radius (8 mm cable)
CLIP_W   = 8.0       # clip width along X
CLIP_Y   = 7.0       # ring centre, outside the desk edge
CLIP_Z   = -2.0      # ring centre, just below desk top level
CLIP_XS  = [-13.0, 0.0, 13.0]
OPEN_W   = 6.5       # snap opening width (cable squeezes past)


def block(x0, x1, y0, y1, z0, z1):
    """Axis aligned solid box."""
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0)
            .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)))


# ---------------- outer wall -------------------------------------
part = block(-W / 2, W / 2, 0.0, WALL_T, -25.0, PLATE_T)

# ---------------- top plate (rests on desk, contacts near the mouth)
part = part.union(block(-W / 2, W / 2, -TOP_DEPTH, 0.0, 0.0, PLATE_T))

# ---------------- bottom plate with wedge (grip) ------------------
part = part.union(block(-W / 2, W / 2, -DEPTH, 0.0, -25.0, -JAW_INNER))
# remove the wedge volume above the sloped inner face:
#   face runs from Z = -JAW_MOUTH at Y = 0  to  Z = -JAW_INNER at Y = -DEPTH
wedge = (cq.Workplane("YZ")
         .polyline([(0.0, -JAW_MOUTH), (0.0, -JAW_INNER), (-DEPTH, -JAW_INNER)])
         .close()
         .extrude(W)
         .translate((-W / 2, 0.0, 0.0)))
part = part.cut(wedge)

# ---------------- cable clips (rings merged into the wall) --------
for cx in CLIP_XS:
    ring = (cq.Workplane("XZ")
            .center(0, 0)
            .cylinder(CLIP_W, R_OUT, centered=True)
            .translate((cx, CLIP_Y, CLIP_Z)))
    # cylinder() on XZ plane extrudes along -Y, so rotate into an X axis ring
    ring = (cq.Workplane("YZ")
            .cylinder(CLIP_W, R_OUT)
            .translate((cx, CLIP_Y, CLIP_Z)))
    part = part.union(ring)

# ---------------- cable channels ---------------------------------
for cx in CLIP_XS:
    bore = (cq.Workplane("YZ")
            .cylinder(CLIP_W + 2, R_IN)
            .translate((cx - CLIP_W / 2 - 1, CLIP_Y, CLIP_Z)))
    part = part.cut(bore)

# ---------------- snap openings (top slots) ----------------------
for cx in CLIP_XS:
    slot = block(cx - CLIP_W / 2 - 0.5, cx + CLIP_W / 2 + 0.5,
                 CLIP_Y - OPEN_W / 2, CLIP_Y + OPEN_W / 2,
                 CLIP_Z, CLIP_Z + 12.0)
    part = part.cut(slot)

result = part