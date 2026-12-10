import cadquery as cq

# ---------------------------------------------------------------
# Wall / TV-back cable tidy: backplate carrying four snap-in clips
# Printed flat on its back (plate on the bed), no supports needed.
# ---------------------------------------------------------------

PLATE_L = 104.0
PLATE_W = 28.0
PLATE_T = 5.0
CLIP_T  = 7.0

# ---- back plate (flat back sits on the bed) -------------------
plate = (
    cq.Workplane("XY")
    .box(PLATE_L, PLATE_W, PLATE_T, centered=(True, True, False))
    .translate((0, 0, -PLATE_T))          # top face at z = 0
    .edges("|Z").fillet(8.0)
)

# ---- two screw holes: 5.5 through, 11 x 2.5 counterbore --------
plate = (
    plate
    .faces(">Z").workplane()
    .pushPoints([(-41.0, 0.0), (41.0, 0.0)])
    .cboreHole(5.5, 11.0, 2.5)
)

# ---- one C-clip -------------------------------------------------
def make_clip(x0, ri, wall, h, gap):
    """ri = bore radius, wall = radial wall, h = centre height above
       plate face, gap = mouth width (opens +Z, i.e. away from wall)."""
    ro = ri + wall
    outer = cq.Workplane("YZ", origin=(0, 0, h)).circle(ro).extrude(CLIP_T)
    inner = (
        cq.Workplane("YZ", origin=(0, 0, h))
        .circle(ri).extrude(CLIP_T * 3).translate((-CLIP_T, 0, 0))
    )
    ring = outer.cut(inner)
    # mouth slot: straight walls from the ring centre upward
    slot = (
        cq.Workplane("YZ", origin=(0, 0, h))
        .moveTo(-gap / 2, 0.0)
        .lineTo(gap / 2, 0.0)
        .lineTo(gap / 2, ro + 3.0)
        .lineTo(-gap / 2, ro + 3.0)
        .close()
        .extrude(CLIP_T * 3).translate((-CLIP_T, 0, 0))
    )
    ring = ring.cut(slot)
    return ring.translate((x0 - CLIP_T / 2, 0, 0))

# x0,  bore r, wall, centre height, mouth gap
CLIPS = [
    (-26.0, 3.5, 2.4, 4.5, 6.0),   # small  - HDMI / optical
    (-9.0,  5.0, 2.4, 6.0, 8.4),   # large  - power lead
    ( 9.0,  5.0, 2.4, 6.0, 8.4),   # large  - USB / mains
    ( 26.0, 3.5, 2.4, 4.5, 6.0),   # small  - aerial / thin
]

for c in CLIPS:
    plate = plate.union(make_clip(*c))

result = plate.clean()