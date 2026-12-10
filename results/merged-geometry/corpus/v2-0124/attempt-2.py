import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
TRAY_D    = 140.0   # saucer outer diameter
BASE_T    = 4.0     # base plate thickness
WALL_T    = 3.0     # outer saucer wall thickness
WALL_H    = 16.0    # outer saucer wall height

RING_OD   = 100.0   # pot collar outer diameter
RING_H    = 40.0    # collar top height above tray bottom
IR_BOT    = 37.7    # collar bore radius at z = BASE_T
IR_TOP    = 44.3    # collar bore radius at collar top (follows pot taper)

PAD_D     = 14.0    # pot seat pad diameter
PAD_H     = 6.0     # pad height (pot base ends up 10 mm above tray floor)
PAD_R     = 27.0    # pad radial position
PAD_N     = 3

DRAIN_D   = 6.0     # drain hole diameter
DRAIN_Z   = 9.0     # drain hole centre height
DRAIN_R0  = 25.0    # drain hole start radius
DRAIN_R1  = 55.0    # drain hole end radius
DRAIN_N   = 6

FOOT_D    = 12.0    # rubber foot pocket diameter
FOOT_POCK = 1.6     # pocket depth
FOOT_R    = 57.0    # pocket pitch radius (mid-moat)

# ---- saucer tray: base plate + perimeter wall ----
tray = cq.Workplane("XY").circle(TRAY_D / 2.0).extrude(WALL_H)
cavity = (cq.Workplane("XY").workplane(offset=BASE_T)
          .circle(TRAY_D / 2.0 - WALL_T)
          .extrude(WALL_H))
tray = tray.cut(cavity)

# ---- anti-tip collar (starts 1 mm inside base plate for a clean fuse) ----
collar = (cq.Workplane("XY").workplane(offset=BASE_T - 1.0)
          .circle(RING_OD / 2.0)
          .extrude(RING_H - (BASE_T - 1.0)))
tray = tray.union(collar)

# ---- three raised seat pads so the pot never stands in water ----
pads = (cq.Workplane("XY").workplane(offset=BASE_T - 1.0)
        .polarArray(PAD_R, 0, 360, PAD_N)
        .circle(PAD_D / 2.0)
        .extrude(PAD_H + 1.0))
tray = tray.union(pads)

# ---- tapered bore matching a standard 10 cm terracotta pot ----
bore = cq.Workplane(obj=cq.Solid.makeCone(IR_BOT, IR_TOP, RING_H - BASE_T,
                                          cq.Vector(0, 0, BASE_T),
                                          cq.Vector(0, 0, 1)))
tray = tray.cut(bore)

# ---- radial drain holes through the collar wall into the saucer moat ----
drain = None
for i in range(DRAIN_N):
    ang = 30.0 + i * (360.0 / DRAIN_N)
    h = (cq.Workplane("YZ").center(0, DRAIN_Z)
         .circle(DRAIN_D / 2.0)
         .extrude((DRAIN_R1 - DRAIN_R0) / 2.0, both=True)
         .translate(((DRAIN_R0 + DRAIN_R1) / 2.0, 0, 0))
         .rotate((0, 0, 0), (0, 0, 1), ang))
    drain = h if drain is None else drain.union(h)
tray = tray.cut(drain)

# ---- pockets for self-adhesive rubber feet on the underside ----
feet = (cq.Workplane("XY")
        .polarArray(FOOT_R, 45, 360, 4)
        .circle(FOOT_D / 2.0)
        .extrude(FOOT_POCK))
tray = tray.cut(feet)

result = tray