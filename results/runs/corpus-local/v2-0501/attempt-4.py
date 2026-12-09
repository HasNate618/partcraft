import cadquery as cq
from cadquery import Vector, Wire, Solid

# ------------------------------------------------------------------
# Dashboard air-vent phone holder  (mm)
#   in-use frame:  X = width, Y = forward out of the vent, Z = up
#   vent louver assumed: ~3 mm thick, ~13 mm deep, ~8 mm vertical gaps
# ------------------------------------------------------------------

def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0)
            .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)))

# ---------------- 1) front plate that lands on the vent face --------
plate = box(-20, 20, 0, 6, -14, 14).edges().fillet(2.0)

# ---------------- 2) spring fingers with rear hooks -----------------
# one upper finger, profile in the (Y,Z) plane:
#   body rides in the gap above the louver (Z 3.5 .. 5.5, 2 mm leaf)
#   hook drops behind the louver's rear edge (Y = -13)
#   ski-nose ramp lets it ride up over the louver while pushing in
prof = [(2, 5.5), (-17, 5.5), (-17, 2.2), (-15.5, 0.0),
        (-13.5, 0.0), (-13.5, 3.5), (2, 3.5)]

def finger(pts, x0, w=5.0):
    return cq.Workplane("YZ").polyline(pts).close().extrude(w).translate((x0, 0, 0))

upper = finger(prof, 8.5).union(finger(prof, -13.5))
claws = upper.union(upper.mirror("XY"))          # same pair below the louver

# ---------------- 3) tapered neck -----------------------------------
w1 = Wire.makePolygon([Vector(-14, 4, -13), Vector(14, 4, -13),
                       Vector(14, 4, 13), Vector(-14, 4, 13)], close=True)
w2 = Wire.makePolygon([Vector(-10, 19, -9), Vector(10, 19, -9),
                       Vector(10, 19, 9), Vector(-10, 19, 9)], close=True)
neck = cq.Workplane("XY").add(Solid.makeLoft([w1, w2], ruled=True))

# ---------------- 4) phone cradle -----------------------------------
tilt = 6.0                                        # backrest leans back 6 deg
back  = box(-42, 42, 0, 5, 0, 86).edges("|Z").fillet(2.0)
shelf = box(-42, 42, 5, 21, 0, 6)                 # bottom shelf
lip   = box(-42, 42, 17, 21, 0, 15)               # anti-slip front lip
tabL  = box(-42, -39, 5, 17, 0, 22)               # side grips (78 mm opening)
tabR  = box(39, 42, 5, 17, 0, 22)
win   = box(-30, 30, -6, 12, 26, 70).edges("|Z").fillet(8.0)   # airflow window

# lead-in chamfers on the side grips so the phone drops in easily
lead = (cq.Workplane("XZ").polyline([(39, 22), (45, 22), (39, 16)]).close().extrude(20)
        .union(cq.Workplane("XZ").polyline([(-39, 22), (-45, 22), (-39, 16)]).close().extrude(20))) \
    if False else None
leadL = cq.Workplane("XZ").polyline([(-39, 22), (-45, 22), (-39, 16)]).close().extrude(20)
leadR = cq.Workplane("XZ").polyline([(39, 22), (45, 22), (39, 16)]).close().extrude(20)

cradle = (back.union(shelf).union(lip).union(tabL).union(tabR)
          .cut(win).cut(leadL).cut(leadR)
          .rotate((0, 0, 0), (1, 0, 0), tilt)
          .translate((0, 17.5, -14)))

# ---------------- assemble ------------------------------------------
result = plate.union(claws).union(neck).union(cradle)