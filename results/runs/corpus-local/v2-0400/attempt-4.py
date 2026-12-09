import cadquery as cq

# ---------------------------------------------------------------------------
# Kitchen counter tablet stand (iPad).
# Side profile lives in the XZ plane:  X=0 is the FRONT (trough side) and X
# grows toward the BACK.  Z is up.  All dimensions in mm.
#
#   base        : 110 deep (X) x 110 wide (Y) x 8 thick
#   front lip   : 12 thick, top at Z=26, keeps the tablet from sliding forward
#   trough floor: X 16..28, tablet bottom edge drops in here
#   back rest   : plane inclined 68 deg from horizontal, from (28,8) to (68.4,108)
#   back wall   : X 68.4..80, up to Z=108
#   rear foot   : base continues back to X=110 for tip-over stability
# ---------------------------------------------------------------------------
prof = [
    (0.0, 0.0),      # front bottom corner of base
    (110.0, 0.0),    # back bottom corner of base
    (110.0, 8.0),    # back top of base  (rear stabiliser foot)
    (80.0, 8.0),     # back face of the back wall, at base top
    (80.0, 108.0),   # top of back wall
    (68.4, 108.0),   # top land behind the inclined rest
    (28.0, 8.0),     # inclined rest, down to base top level
    (16.0, 8.0),     # trough floor
    (16.0, 26.0),    # front lip, back face
    (4.0, 26.0),     # front lip top
    (4.0, 8.0),      # front lip, front face
    (0.0, 8.0),      # base top in front of the lip
]

body = (
    cq.Workplane("XZ")
    .polyline(prof)
    .close()
    .extrude(110.0, both=True)          # 110 mm wide, centred on Y = 0
)

# lightening triangle cut through the back wedge, leaves ~9 mm skins
light = (
    cq.Workplane("XZ")
    .polyline([(40.9, 16.0), (71.0, 16.0), (74.4, 99.0)])
    .close()
    .extrude(200.0, both=True)
)
body = body.cut(light)

# shallow recesses underneath for stick-on anti-slip rubber pads
for (fx, fy) in [(18, 37), (18, -37), (92, 37), (92, -37)]:
    body = body.cut(cq.Workplane("XY").center(fx, fy).circle(9.0).extrude(1.6))

# round the vertical corners of the outline
body = body.edges("|Z").fillet(3.0)

# soften the outer profile edges (skip the lightening hole's sharp corners)
sel = body.edges("|Y")
keep = []
for e in sel.vals():
    c = e.Center()
    if c.z < 10.0 or c.z > 100.0 or c.x < 30.0:
        keep.append(e)
body = sel.newObject(keep).chamfer(1.2)

result = body