import cadquery as cq

L   = 130.0     # length along the tub edge (X)
T   = 3.0       # wall thickness
YO0 = -3.0      # outer face of outer wall / lip
YI0 = 0.0       # inner face of outer wall
YI1 = 54.0      # inner face of inner (tub-side) wall
YO1 = 57.0      # outer face of inner wall   -> overall width 60
HT  = 16.0      # top of walls (z=0 is the tray underside that rests on the rim)
LIP = -20.0     # lip hangs 20 mm below the rim seat
FHI = 8.0       # tray floor top, outer (high) end
FLO = 4.5       # tray floor top, tub-side (low) end

# ---------- outer silhouette (profile drawn in the YZ plane, extruded along X) ----------
prof = (
    cq.Workplane("YZ")
      .moveTo(YO0, HT)        # top-outer corner
      .lineTo(YO1, HT)        # top-inner corner (across the top of the walls)
      .lineTo(YO1, 0.0)       # down the tub-side end
      .lineTo(YI0, 0.0)       # underside, resting on the rim
      .lineTo(YI0, LIP)       # lip inner face: 20 mm straight contact against the rim
      .lineTo(-6.0, LIP)      # lip bottom
      .threePointArc((-4.8, -14.0), (YO0, -8.0))   # curved, flared lip
      .close()
)
body = prof.extrude(L)

# ---------- hollow out the sloped draining tray (3 mm walls all round) ----------
cav = (
    cq.Workplane("YZ", origin=(T, 0, 0))
      .moveTo(YI0, FHI)
      .lineTo(YI1, FLO)
      .lineTo(YI1, HT + 2.0)
      .lineTo(YI0, HT + 2.0)
      .close()
      .extrude(L - 2.0 * T)
)
body = body.cut(cav)

# ---------- round the four vertical corners ----------
for (cx, cy) in [(0, YO0), (L, YO0), (0, YO1), (L, YO1)]:
    b = cq.Workplane("XY").box(1.0, 1.0, 60).translate((cx, cy, -2.0))
    es = body.edges(cq.selectors.BoxSelector((cx-1, cy-1, -26), (cx+1, cy+1, 22))).vals()
    if es:
        body = body.newObject(es).fillet(4.0).val()

# ---------- round the wall tops ----------
body = body.faces(">Z").edges().fillet(1.2)

# ---------- soften the lip's bottom edges ----------
body = body.faces("<Z").edges().fillet(1.0)

# ---------- five 5 mm drain holes near the low (tub-side) end ----------
for x in [20.0, 42.5, 65.0, 87.5, 110.0]:
    hole = (
        cq.Workplane("XY")
          .center(x, 49.0)
          .circle(2.5)
          .extrude(30.0)
    )
    body = body.cut(hole)

result = body