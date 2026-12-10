import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 120.0, 40.0, 25.0      # overall envelope
deck = 20.0                      # working top surface
lip_w = 5.0                      # front lip width
lip_h = H - deck                 # 5 mm raised lip
gw, gd = 8.0, 10.0               # groove width / depth
gx = (45.0, 75.0, 105.0)         # groove centres -> 30 mm pitch
tray_w, tray_depth, rim = 30.0, 3.0, 4.0   # drip tray at the left end

# ---------------- main body + 5 mm raised front lip ----------------
body = cq.Workplane("XY").box(L, W, deck, centered=False)
lip = (cq.Workplane("XY").box(L, lip_w, lip_h, centered=False)
       .translate((0, 0, deck)))
result = body.union(lip)
result = result.faces(">Z").edges().fillet(1.5)          # soft lip top

# ---------------- three 8 mm grooves, 10 mm deep, 30 mm apart ----------------
for cx in gx:
    tool = (cq.Workplane("XY")
            .box(gw, W + 1.0 - lip_w, gd, centered=False)
            .translate((cx - gw / 2.0, lip_w, deck - gd)))
    tool = tool.faces("<Z").edges("|Y").fillet(2.0)       # rounded groove floor
    result = result.cut(tool)

# ---------------- 30 mm wide drip tray, 3 mm deep, at the left end ----------------
tray = (cq.Workplane("XY")
        .box(tray_w, W - lip_w - rim, tray_depth, centered=False)
        .translate((rim, lip_w, deck - tray_depth)))
tray = tray.edges("|Z").fillet(4.0)                       # rounded corners
tray = tray.faces("<Z").edges().fillet(1.5)               # filleted tray floor
result = result.cut(tray)

result = result.val()