import cadquery as cq

# ------------------------------------------------------------------
# Dashboard air-vent phone holder  (mm)
#   Natural / in-use orientation:
#     X = width, Y = forward out of the vent, Z = up
#   Vent louver assumed: ~3 mm thick, ~13 mm deep, ~8 mm vertical gaps
# ------------------------------------------------------------------

def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0)
            .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)))

# ---------------- 1) front plate that lands on the vent face --------
plate = box(-20, 20, 0, 6, -14, 14).edges().fillet(2.0)

# ---------------- 2) spring fingers with rear hooks -----------------
# profile in the (Y,Z) plane for one upper finger:
#   body sits in the 8 mm gap above the louver (Z 3.5..5.5)
#   hook hangs down behind the louver's rear edge (Y = -13)
#   "ski nose" ramp lets it ride over the louver on push-in
prof = [(2, 5.5), (-17, 5.5), (-17, 2.2), (-15.5, 0.0),
        (-13.5, 0.0), (-13.5, 3.5), (2, 3.5)]

def finger(pts, x0, w=5.0):
    return cq.Workplane("YZ").polyline(pts).close().extrude(w).translate((x0, 0, 0))

upper = finger(prof, 8.5).union(finger(prof, -13.5))
claws = upper.union(upper.mirror("XY"))          # duplicate below the louver

# ---------------- 3) neck between clip and cradle -------------------
neck = box(-10, 10, 5, 19, -9, 9)

# ---------------- 4) phone cradle -----------------------------------
tilt = 6.0                                        # cradle leans back 6 deg
back  = box(-42, 42, 0, 5, 0, 86)                 # backrest
shelf = box(-42, 42, 5, 21, 0, 6)                 # bottom shelf
lip   = box(-42, 42, 17, 21, 0, 15)               # anti-slip front lip
tabL  = box(-42, -39, 5, 17, 0, 22)               # side grips (78 mm gap)
tabR  = box(39, 42, 5, 17, 0, 22)

cradle = (back.union(shelf).union(lip).union(tabL).union(tabR)
          .rotate((0, 0, 0), (1, 0, 0), tilt)
          .translate((0, 17.5, -14)))

# ---------------- assemble ------------------------------------------
result = plate.union(claws).union(neck).union(cradle)