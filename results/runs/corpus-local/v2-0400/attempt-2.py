import cadquery as cq

# Side profile in the XZ plane.  X: 0 = front (trough side), grows toward the back.
# Z: up.  Units mm.
prof = [
    (0.0, 0.0),      # front bottom corner of base
    (110.0, 0.0),    # back bottom corner of base
    (110.0, 8.0),    # back top of base (rear stabiliser foot)
    (80.0, 8.0),     # back face of back wall
    (80.0, 108.0),   # top of back wall
    (68.4, 108.0),   # top land behind the inclined rest
    (28.0, 8.0),     # inclined tablet rest (68 deg from horizontal) down to base top
    (16.0, 8.0),     # trough floor (tablet bottom edge sits here)
    (16.0, 26.0),    # front lip, back face
    (4.0, 26.0),     # front lip top
    (4.0, 8.0),      # front lip, front face
    (0.0, 8.0),      # base top in front of lip
]

body = (
    cq.Workplane("XZ")
    .polyline(prof)
    .close()
    .extrude(110.0, both=True)          # 110 mm wide, centred on Y=0
)

# soften the outer profile edges (done before the internal cut-outs so the
# sharp corners of the lightening triangle cannot break the fillet)
body = body.edges("|Z").fillet(3.0)
body = body.edges("|Y").fillet(1.5)

# lightening triangle through the solid back wedge (leaves ~9 mm skins)
light = (
    cq.Workplane("XZ")
    .polyline([(40.9, 16.0), (71.0, 16.0), (74.4, 99.0)])
    .close()
    .extrude(200.0, both=True)
)
body = body.cut(light)

# shallow recesses on the underside for stick-on anti-slip rubber pads
for (fx, fy) in [(18, 37), (18, -37), (92, 37), (92, -37)]:
    body = body.cut(cq.Workplane("XY").center(fx, fy).circle(9.0).extrude(1.6))

result = body