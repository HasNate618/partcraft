import cadquery as cq
import math

# ---------------- Dimensions (mm) ----------------
TOP_D   = 120.0   # pot outer diameter at top
BOT_D   = 95.0    # pot outer diameter at base
POT_H   = 130.0   # pot height
CHAMBER_D = 108.0 # planting chamber diameter (cylindrical upper section)
FLOOR_T = 6.0     # divider floor thickness
THROAT_D = 76.0   # chamber throat diameter at floor (funnel bottom)
CYL_Z   = 100.0   # z where 108 mm cylinder section begins (wall ~3 mm there)

CUP_H    = 45.0   # reservoir cup height
CUP_WALL = 3.0    # reservoir cup wall
CUP_BOT  = 3.0    # reservoir cup bottom thickness

DRAIN_D  = 5.0    # drainage hole diameter
DRAIN_BCD = 60.0  # drainage holes on 60 mm circle
WICK_D   = 3.0    # wick channel diameter
WICK_R   = 18.0   # wick channels at 18 mm radius, offset 45 deg from drains

# ---------------- Pot body ----------------
# Outer shell: truncated cone, 95 dia at z=0 -> 120 dia at z=130
pot = cq.Solid.makeCone(BOT_D/2, TOP_D/2, POT_H)

# Interior void: funnel from 76 dia at floor top (z=6) to 108 dia at z=100,
# then straight 108 mm cylinder chamber up through the top.
void_funnel = cq.Solid.makeCone(THROAT_D/2, CHAMBER_D/2, CYL_Z - FLOOR_T,
                                cq.Vector(0, 0, FLOOR_T))
void_cyl = cq.Solid.makeCone(CHAMBER_D/2, CHAMBER_D/2, POT_H - CYL_Z + 2,
                             cq.Vector(0, 0, CYL_Z))
pot = pot.cut(void_funnel).cut(void_cyl)

# Six 5 mm drainage holes on a 60 mm circle through the divider floor
for i in range(6):
    a = math.radians(i * 60)
    x = (DRAIN_BCD/2) * math.cos(a)
    y = (DRAIN_BCD/2) * math.sin(a)
    pot = pot.cut(cq.Solid.makeCylinder(DRAIN_D/2, FLOOR_T + 2,
                                        cq.Vector(x, y, -1)))

# Four 3 mm wick channels through the divider floor, offset 45 deg
for i in range(4):
    a = math.radians(45 + i * 90)
    x = WICK_R * math.cos(a)
    y = WICK_R * math.sin(a)
    pot = pot.cut(cq.Solid.makeCylinder(WICK_D/2, FLOOR_T + 2,
                                        cq.Vector(x, y, -1)))

# ---------------- Reservoir cup (separate part, sits underneath) ----------------
# 95 mm OD cylinder, 45 mm tall, z = -45 .. 0, open top, rim meets pot base.
cup = cq.Solid.makeCylinder(BOT_D/2, CUP_H, cq.Vector(0, 0, -CUP_H))
cup_cavity = cq.Solid.makeCylinder(BOT_D/2 - CUP_WALL, CUP_H - CUP_BOT + 1,
                                   cq.Vector(0, 0, -CUP_H + CUP_BOT))
cup = cup.cut(cup_cavity)

# ---------------- Assemble as one connected solid ----------------
result = cq.Workplane("XY").newObject([pot.fuse(cup)])