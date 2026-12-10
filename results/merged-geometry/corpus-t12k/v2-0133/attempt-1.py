import cadquery as cq

# ---------------- parameters (mm) ----------------
BASE_R      = 46.0     # base radius -> 92 mm footprint
BASE_H      = 8.0      # total base height
FOOT_RECESS = 40.0     # underside relief radius (leaves a ring foot)
FOOT_H      = 3.0      # ring foot height / water escape gap
DISH_R      = 39.0     # drip tray radius
DISH_FLOOR  = 5.0      # z of the drip tray floor
TUBE_TOP    = 90.0     # overall height
TUBE_R_BOT  = 18.0
TUBE_R_TOP  = 16.0
BORE_R      = 12.5     # 25 mm bore
RIB_H       = 60.0
RIB_W       = 4.0
RIB_IN      = 11.5     # rib inner face radius (1 mm grip)
SLOT_W      = 7.0
SLOT_IN     = 37.0
SLOT_OUT    = 52.0

# ---------------- drip-tray base ----------------
base = cq.Workplane("XY").cylinder(BASE_H, BASE_R, centered=(True, True, False))
# underside relief -> stable ring foot, lets water run out underneath
base = base.cut(cq.Workplane("XY").workplane(offset=-1.0)
                .cylinder(FOOT_H + 1.0, FOOT_RECESS))
# shallow dish on top
base = base.cut(cq.Workplane("XY").workplane(offset=DISH_FLOOR)
                .cylinder(BASE_H - DISH_FLOOR + 1.0, DISH_R))

# ---------------- tapered socket tube (revolved profile) ----------------
prof = [
    (TUBE_R_BOT, DISH_FLOOR),
    (TUBE_R_TOP, TUBE_TOP - 1.0),
    (TUBE_R_TOP - 1.0, TUBE_TOP),
    (BORE_R + 1.3, TUBE_TOP),
    (BORE_R, TUBE_TOP - 1.5),
    (BORE_R, DISH_FLOOR),
]
tube = (cq.Workplane("XZ").polyline(prof).close()
        .revolve(360, (0, 0, 0), (0, 1, 0)))

part = base.union(tube)

# ---------------- grip ribs inside the bore ----------------
for ang in (90.0, 210.0, 330.0):
    rib = (cq.Workplane("XY")
           .box(2.0, RIB_W, RIB_H, centered=(False, True, False))
           .translate((RIB_IN, 0.0, DISH_FLOOR))
           .rotate((0, 0, 0), (0, 0, 1), ang))
    part = part.union(rib)

# ---------------- drain slots through the tray rim ----------------
for ang in (45.0, 135.0, 225.0, 315.0):
    slot = (cq.Workplane("XY")
            .box(SLOT_OUT - SLOT_IN, SLOT_W, 4.0, centered=(False, True, False))
            .translate((SLOT_IN, 0.0, DISH_FLOOR))
            .rotate((0, 0, 0), (0, 0, 1), ang))
    part = part.cut(slot)

result = part