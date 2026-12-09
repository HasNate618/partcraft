import cadquery as cq

def rrect(w, h, r, z):
    x = w / 2.0 - r
    y = h / 2.0 - r
    k = r * 0.7071067811865476
    return (cq.Workplane("XY").workplane(offset=z)
            .moveTo(-x, -h / 2.0)
            .lineTo(x, -h / 2.0)
            .threePointArc((x + k, -y - k), (w / 2.0, -y))
            .lineTo(w / 2.0, y)
            .threePointArc((x + k, y + k), (x, h / 2.0))
            .lineTo(-x, h / 2.0)
            .threePointArc((-x - k, y + k), (-w / 2.0, y))
            .lineTo(-w / 2.0, -y)
            .threePointArc((-x - k, -y - k), (-x, -h / 2.0))
            .close())

# --- body: 2 mm walls, outer 280 x 180 (rim overhangs 10 mm) ---
body = rrect(280.0, 180.0, 5.0, 0.0).extrude(25.0)

# --- rim: 300 x 200 with R15 corners, top 4 mm thick, 45 deg self-supporting underside ---
flange = rrect(300.0, 200.0, 15.0, 11.0).extrude(14.0)
flange = flange.faces("<Z").edges().chamfer(10.0, 10.0)

tray = body.union(flange)

# --- 1.5 mm rounded lip on the rim edge ---
tray = tray.faces(">Z").edges().fillet(1.5)

# --- cavity: 2 mm floor, walls 2 mm ---
cavity = rrect(276.0, 176.0, 3.0, 2.0).extrude(30.0)
tray = tray.cut(cavity)

# --- soften the interior floor-to-wall junction (cleanability + print) ---
def at_floor(e):
    bb = e.BoundingBox()
    return abs(bb.zmin - 2.0) < 0.2 and abs(bb.zmax - 2.0) < 0.2

tray = tray.edges(at_floor).fillet(2.0)

# --- two 40 mm finger notches on the short sides ---
for s in (1, -1):
    cutter = (cq.Workplane("XY").workplane(offset=10.0)
              .center(s * 141.5, 0.0)
              .rect(27.0, 40.0)
              .extrude(20.0)
              .edges("|Z").fillet(6.0))
    tray = tray.cut(cutter)

result = tray