import cadquery as cq

# ---- overall dimensions (mm)
W, D, H = 200.0, 130.0, 110.0   # outer length (X), width (Y), body height
T, FT, R = 3.0, 4.0, 12.0       # wall thickness, floor thickness, corner radius
PT, PH = 10.0, 170.0            # handle plate thickness (X) and top height
IN_Y = D - 2 * T + 0.8          # plate / divider width (embeds 0.4mm into walls)

# ---- open-top body shell
outer = cq.Workplane("XY").rect(W, D).extrude(H).edges("|Z").fillet(R)

cavity = (cq.Workplane("XY").workplane(offset=FT)
          .rect(W - 2 * T, D - 2 * T)
          .extrude(H + 20)
          .edges("|Z").fillet(R - T))
body = outer.cut(cavity)

# ---- soften rim and bottom outer edge
body = body.edges(cq.selectors.BoxSelector((-W, -D, H - 0.4), (W, D, H + 0.4))).fillet(1.0)
body = body.edges(cq.selectors.BoxSelector((-W, -D, -0.4), (W, D, 0.4))).fillet(2.5)

# ---- central divider / carry handle plate
plate = cq.Workplane("XY").box(PT, IN_Y, PH, centered=(True, True, False))
plate = plate.edges(cq.selectors.BoxSelector((-PT, -D, PH - 0.4), (PT, D, PH + 0.4))).fillet(3.0)

# finger opening (stadium slot through the plate), top of grip at Z=147
grip = cq.Workplane("YZ", origin=(-20.0, 0.0, 134.0)).slot2D(70, 26).extrude(40.0)
plate = plate.cut(grip)

caddy = body.union(plate)

# ---- pocket dividers, one per side -> 4 tool pockets
for x in (-51.0, 51.0):
    div = (cq.Workplane("XY")
           .box(3.0, IN_Y, 70.0, centered=(True, True, False))
           .translate((x, 0.0, 0.0)))
    caddy = caddy.union(div)

# ---- floor drain holes (dirt / water falls through)
for x in (-74.75, -27.25, 27.25, 74.75):
    for y in (-40.0, 0.0, 40.0):
        caddy = caddy.cut(cq.Workplane("XY", origin=(x, y, -2.0)).circle(3.0).extrude(9.0))

result = caddy