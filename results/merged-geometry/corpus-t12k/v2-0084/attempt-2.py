import cadquery as cq

# ---------------- dimensions (mm) ----------------
L, W          = 120.0, 70.0   # overall length (front->back) and width
WEDGE_L       = 30.0          # wedge insertion depth at the rear
WEDGE_W       = 50.0          # wedge tip width  -> fits the 50 mm cushion gap
WALL, FLOOR   = 4.0, 4.0
H_WALL, H_LIP = 12.0, 20.0    # side/back wall height, raised front lip height
TRAY_L        = L - WEDGE_L   # 90 mm deep tray portion

# ---------------- base plate, full footprint ----------------
base = cq.Workplane("XY").box(W, L, FLOOR, centered=(True, False, False))

# thickness taper: 4 mm at Y=TRAY_L -> 1 mm at the tip, top surface only
slope = (cq.Workplane("YZ")
         .polyline([(TRAY_L, FLOOR), (L, 1.0), (L, 30.0), (TRAY_L, 30.0)])
         .close().extrude(60, both=True))
base = base.cut(slope)

# width taper: 70 mm at Y=TRAY_L -> 50 mm at the tip
for s in (1, -1):
    cut = (cq.Workplane("XY")
           .polyline([(TRAY_L, s*W/2), (L, s*WEDGE_W/2),
                      (L, s*60.0), (TRAY_L, s*60.0)])
           .close().extrude(30, both=True))
    base = base.cut(cut)

# ---------------- walls ----------------
walls = cq.Workplane("XY").box(W, TRAY_L, H_WALL, centered=(True, False, False))
part = base.union(walls)

# ---------------- tray cavity ----------------
cavity = (cq.Workplane("XY")
          .box(W - 2*WALL, TRAY_L - 2*WALL, 30.0, centered=(True, False, False))
          .translate((0, WALL, FLOOR)))
part = part.cut(cavity)

# ---------------- 20 mm raised front lip ----------------
lip = cq.Workplane("XY").box(W, WALL, H_LIP, centered=(True, False, False))
part = part.union(lip)

# ---------------- soften the form ----------------
# vertical corners: outer body corners r=6, everything vertical gets a radius
part = part.edges("|Z").fillet(5.0)

# top edge of the 20 mm front lip (rounded for comfort)
lip_top = part.edges(cq.selectors.BoxSelector((-40, -5, 19.4), (40, 10, 20.6)))
part = part.fillet(lip_top, 2.5)

# top edges of the 12 mm side / back walls
wall_top = part.edges(cq.selectors.BoxSelector((-40, -5, 11.4), (40, 95, 12.6)))
part = part.fillet(wall_top, 1.5)

result = part