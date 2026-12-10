import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 120.0, 40.0, 25.0      # overall envelope
deck = 20.0                      # working top surface
lip_w = 5.0                      # lip width along the front
lip_h = H - deck                 # 5 mm raised lip
gw, gd = 8.0, 10.0               # groove width / depth
gx = (45.0, 75.0, 105.0)         # groove centres -> 30 mm pitch
tray_len, tray_depth = 30.0, 3.0 # drip tray at the left end

# ---------------- main body + raised front lip ----------------
body = cq.Workplane("XY").box(L, W, deck, centered=False)
lip = (cq.Workplane("XY").box(L, lip_w, lip_h, centered=False)
       .translate((0, 0, deck)))
result = body.union(lip)

# soften the lip's top edges
result = result.faces(">Z").edges().fillet(1.5)

# ---------------- three grooves, 8 wide, 10 deep, 30 apart ----------------
for cx in gx:
    tool = (cq.Workplane("XY")
            .box(gw, W + 1.0 - lip_w, gd, centered=False)
            .translate((cx - gw / 2.0, lip_w, deck - gd)))
    tool = tool.faces("<Z").edges("|Y").fillet(2.0)   # rounded groove bottom
    result = result.cut(tool)

# ---------------- 30 mm wide drip tray recessed 3 mm at one end ----------------
tray = (cq.Workplane("XY")
        .box(tray_len + 5.0, W + 1.0 - lip_w, tray_depth, centered=False)
        .translate((-5.0, lip_w, deck - tray_depth)))
tray = tray.edges("|Z").fillet(5.0)                  # rounded inner corners
tray = tray.faces("<Z").edges().fillet(1.5)          # filleted tray floor
result = result.cut(tray)

result = result.val()