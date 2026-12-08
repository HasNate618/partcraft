import cadquery as cq

# Sofa-side LEGO brick caddy — open-top box
# Inner cavity: 150 x 100 x 60 mm (fits a good pile of loose bricks)
# Wall thickness 2.5 mm, floor 3 mm -> outer 155 x 105 x 63 mm

inner_l, inner_w, inner_h = 150.0, 100.0, 60.0
wall = 2.5
floor = 3.0
outer_l = inner_l + 2 * wall
outer_w = inner_w + 2 * wall
outer_h = inner_h + floor

box = (
    cq.Workplane("XY")
    .box(outer_l, outer_w, outer_h, centered=(True, True, False))
    # hollow out the open top
    .faces(">Z")
    .workplane()
    .rect(inner_l, inner_w)
    .cutBlind(-inner_h)
    # soften the outer vertical corners
    .edges("|Z")
    .fillet(4.0)
    # easy-to-grip chamfer around the top rim
    .edges(">Z")
    .chamfer(1.0)
)

result = box