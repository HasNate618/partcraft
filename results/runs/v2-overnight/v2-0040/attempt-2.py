import cadquery as cq
import math

# ---- Spinning cord winder: base disc + rotating spool (modeled as one solid) ----
# Base disc: 45 mm dia, 4 mm thick
# Spool: 22 mm tall, two 40 mm flanges, 16 mm hub, 6 mm bore (M3 pivot screw)
# Pivot post on base: 5.8 mm dia (0.1 mm radial clearance in the 6 mm bore)
# Six retention fins: 3 mm thick, 4 mm tall, on top flange rim
# Cable slot: 12 mm wide, radial, through the top flange
# Finger tab: rounded tab with grip ridges, opposite the slot

base_d = 45.0
base_t = 4.0
spool_d = 40.0
flange_t = 3.0
spool_h = 22.0
hub_d = 16.0
bore_d = 6.0
post_d = 5.8
fin_t = 3.0
fin_h = 4.0
slot_w = 12.0

z0 = base_t                 # spool bottom = base top (z = 4)
z_flange_top = z0 + spool_h # top of top flange (z = 26)

# ---- Base disc + pivot post ----
base = cq.Workplane("XY").circle(base_d / 2).extrude(base_t)
post = cq.Workplane("XY", origin=(0, 0, z0)).circle(post_d / 2).extrude(spool_h)
base = base.union(post)

# ---- Spool: bottom flange, hub, top flange ----
spool = cq.Workplane("XY", origin=(0, 0, z0)).circle(spool_d / 2).extrude(flange_t)
spool = spool.union(
    cq.Workplane("XY", origin=(0, 0, z0)).circle(hub_d / 2).extrude(spool_h)
)
spool = spool.union(
    cq.Workplane("XY", origin=(0, 0, z_flange_top - flange_t)).circle(spool_d / 2).extrude(flange_t)
)

# ---- Six retention fins (3 mm thick) on top flange, offset 30 deg from slot ----
fins = None
for i in range(6):
    f = (
        cq.Workplane("XY", origin=(0, 0, z_flange_top))
        .center(13.5, 0)
        .rect(11.0, fin_t)
        .extrude(fin_h)
        .rotate((0, 0, 0), (0, 0, 1), 30 + 60 * i)
    )
    fins = f if fins is None else fins.union(f)
spool = spool.union(fins)

# ---- Finger tab (rounded, opposite the slot) with grip ridges ----
tab = (
    cq.Workplane("XY", origin=(0, 0, z_flange_top - flange_t))
    .center(-19, 0)
    .rect(6, 12)
    .extrude(flange_t)
)
tab = tab.union(
    cq.Workplane("XY", origin=(0, 0, z_flange_top - flange_t))
    .center(-22, 0)
    .circle(6)
    .extrude(flange_t)
)
for xr in (-17.5, -20.0, -22.5):
    tab = tab.union(
        cq.Workplane("XY", origin=(0, 0, z_flange_top))
        .center(xr, 0)
        .rect(1.4, 11)
        .extrude(1.0)
    )
spool = spool.union(tab)

# ---- 6 mm bore through the whole spool (M3 pivot screw clearance) ----
bore = cq.Workplane("XY", origin=(0, 0, z0 - 1)).circle(bore_d / 2).extrude(spool_h + 2)
spool = spool.cut(bore)

# ---- 12 mm wide cable slot through the top flange (hub edge to rim) ----
slot = (
    cq.Workplane("XY", origin=(0, 0, z_flange_top - flange_t - 0.5))
    .center(17.0, 0)
    .rect(21.0, slot_w)
    .extrude(flange_t + 1.0)
)
spool = spool.cut(slot)

# ---- Assemble: spool rests on base top, post sits inside bore with clearance ----
result = base.union(spool)