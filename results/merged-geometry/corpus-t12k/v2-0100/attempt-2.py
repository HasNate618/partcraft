import cadquery as cq

L   = 130.0     # length along the tub edge (X)
T   = 3.0       # wall thickness
YO0 = -3.0      # outer face of the outer wall / lip
YI0 = 0.0       # inner face of the outer wall (contacts the rim's outer face)
YI1 = 54.0      # inner face of the tub-side wall
YO1 = 57.0      # outer face of the tub-side wall  -> overall width 60
HT  = 16.0      # top of the walls (z = 0 is the seat that rests on the rim)
LIP = -20.0     # lip hangs 20 mm down over the rim
FHI = 8.0       # tray floor top at the outer (high) end
FLO = 4.5       # tray floor top at the tub-side (low) end


def as_solid(x):
    if isinstance(x, cq.Workplane):
        x = x.val()
    sl = x.Solids()
    return sl[0] if len(sl) == 1 else x


# ---------------- outer silhouette: drawn in YZ, extruded along X ----------------
prof = (
    cq.Workplane("YZ")
      .moveTo(YO0, HT)                              # top outer corner
      .lineTo(YO1, HT)                              # across the top of the walls
      .lineTo(YO1, 0.0)                             # tub-side end
      .lineTo(YI0, 0.0)                             # seat / underside
      .lineTo(YI0, LIP)                             # lip inner face, 20 mm against the rim
      .lineTo(-6.0, LIP)                            # lip bottom
      .threePointArc((-4.8, -14.0), (YO0, -8.0))    # curved, flared lip
      .close()
)
body = as_solid(prof.extrude(L))

# ---------------- hollow the sloped draining tray ----------------
cav = (
    cq.Workplane("YZ", origin=(T, 0, 0))
      .moveTo(YI0, FHI)
      .lineTo(YI1, FLO)
      .lineTo(YI1, HT + 2.0)
      .lineTo(YI0, HT + 2.0)
      .close()
      .extrude(L - 2.0 * T)
)
body = as_solid(body.cut(as_solid(cav)))

edges = body.Edges()

# ---------------- round the four vertical corners ----------------
for (cx, cy) in [(0, YO0), (L, YO0), (0, YO1), (L, YO1)]:
    sel = [
        e for e in edges
        if abs(e.Center().x - cx) < 0.6
        and abs(e.Center().y - cy) < 0.6
        and abs(e.tangentAt(0.5).z) > 0.9
    ]
    if sel:
        body = as_solid(body.fillet(4.0, sel))
        edges = body.Edges()

# ---------------- round the wall tops ----------------
sel = [e for e in edges if abs(e.Center().z - HT) < 0.01]
if sel:
    body = as_solid(body.fillet(1.2, sel))
    edges = body.Edges()

# ---------------- soften the lip in the bottom edges ----------------
sel = [e for e in edges if abs(e.Center().z - LIP) < 0.05]
if sel:
    body = as_solid(body.fillet(1.0, sel))
    edges = body.Edges()

# ---------------- five 5 mm drain holes at the low end ----------------
for x in [20.0, 42.5, 65.0, 87.5, 110.0]:
    hole = cq.Workplane("XY").center(x, 49.0).circle(2.5).extrude(30.0)
    body = as_solid(body.cut(as_solid(hole)))

result = body