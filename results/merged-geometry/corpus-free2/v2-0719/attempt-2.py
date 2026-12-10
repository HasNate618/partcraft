import cadquery as cq

# ---------------------------------------------------------------
# Laptop plug keeper
#   x = 0 is the laptop's side face, x > 0 slides under the laptop
#   cable runs along -X, cable axis at z = 6.6 mm above the laptop base plane
# ---------------------------------------------------------------

# flat tongue that tucks under the laptop (thin, tape-mount optional)
pad = (cq.Workplane("XY")
       .box(26, 31, 1.2, centered=False)
       .translate((0, -15.5, 0))
       .edges("|Z").fillet(4.0))

# two arms reaching outboard, flanking the plug (plug is only 12.4 wide)
arms = None
for sy in (1, -1):
    a = (cq.Workplane("XY")
         .box(24, 5, 3.0, centered=False)
         .translate((-22, sy * 12.75 - 2.5, 0)))
    arms = a if arms is None else arms.union(a)

# outboard crossbar carrying the cable cradle
bar = (cq.Workplane("XY")
       .box(8, 31, 3.0, centered=False)
       .translate((-28, -15.5, 0))
       .edges("|Z").fillet(2.5))

# cradle block (channel is cut below)
cradle = (cq.Workplane("XY")
          .box(5, 5.9, 9.0, centered=False)
          .translate((-26, -2.95, 2.0)))

body = pad.union(arms).union(bar).union(cradle)

# cable seat: 5.0 dia channel, axis 6.6 mm above the laptop base plane
chan = (cq.Workplane("YZ", origin=(-30, 0, 0))
        .center(0, 6.6).circle(2.5).extrude(22))

# retention slot: 3.8 mm gap (snap lip over a 4 - 4.8 mm cable)
slot = (cq.Workplane("XY")
        .box(22, 3.8, 12, centered=False)
        .translate((-30, -1.9, 6.6)))

# lead-in funnel so the cable guides itself in
funnel = (cq.Workplane("YZ", origin=(-30, 0, 0))
          .polyline([(-1.9, 9.0), (-3.0, 11.3), (3.0, 11.3), (1.9, 9.0)])
          .close().extrude(22))

result = body.cut(chan).cut(slot).cut(funnel)