import cadquery as cq
import math

# ---- GT2 16-tooth timing pulley ----
# GT2 belt: 2 mm pitch. Pulley pitch dia = pitch * N / pi
N = 16
pitch = 2.0
pd = pitch * N / math.pi          # 10.186 mm pitch diameter
pld = 0.254                       # GT2 pitch line differential
od = pd - 2 * pld                 # 9.678 mm outside (tooth tip) diameter
r_od = od / 2.0
tooth_depth = 0.762               # GT2 pulley groove depth
r_root = r_od - tooth_depth
groove_r = 0.6                    # rounded groove cutter radius
groove_cr = r_od + groove_r - tooth_depth  # cutter centre radius -> groove bottom at r_root

# ---- body / flanges / hub ----
body_w = 11.0                     # belt-seat body width
flange_t = 2.0                    # retaining flange thickness
flange_od = 12.0                  # flange stands ~1 mm above tooth tips
hub_d = 22.0                      # hub boss diameter
hub_len = 6.0                     # hub boss length (one side)
bore_d = 5.0
hole_d = 3.2                      # lightening holes
bcd = 14.0                        # bolt circle diameter
grub_d = 3.0                      # grub screw hole

total_len = body_w + hub_len

# main toothed body blank + flanges + hub boss
result = cq.Workplane("XY").circle(r_od).extrude(body_w)
result = result.union(cq.Workplane("XY").circle(flange_od / 2).extrude(flange_t))
result = result.union(
    cq.Workplane("XY", origin=(0, 0, body_w - flange_t)).circle(flange_od / 2).extrude(flange_t)
)
result = result.union(
    cq.Workplane("XY", origin=(0, 0, body_w)).circle(hub_d / 2).extrude(hub_len)
)

# ---- GT2 tooth grooves: 16 axial cylindrical cutters ----
pts = []
for i in range(N):
    a = math.radians(i * 360.0 / N)
    pts.append((groove_cr * math.cos(a), groove_cr * math.sin(a)))
# grooves cut only in the belt-seat region between the flanges, so the
# flanges stay intact discs and no thin sliver is left at the hub interface
groove_cuts = (
    cq.Workplane("XY", origin=(0, 0, flange_t))
    .pushPoints(pts)
    .circle(groove_r)
    .extrude(body_w - 2 * flange_t)
)
result = result.cut(groove_cuts)

# ---- 5 mm through bore ----
bore_cut = cq.Workplane("XY").circle(bore_d / 2).extrude(total_len)
result = result.cut(bore_cut)

# ---- four 3.2 mm lightening holes on 14 mm BCD, through the hub boss ----
lp = []
for i in range(4):
    a = math.radians(45 + i * 90)
    lp.append((bcd / 2 * math.cos(a), bcd / 2 * math.sin(a)))
light_cuts = (
    cq.Workplane("XY", origin=(0, 0, body_w))
    .pushPoints(lp)
    .circle(hole_d / 2)
    .extrude(hub_len)
)
result = result.cut(light_cuts)

# ---- 3 mm radial grub screw hole in hub, mid-hub height, between lightening holes ----
grub_cut = cq.Solid.makeCylinder(
    grub_d / 2, hub_d / 2 + 1.0, cq.Vector(0, 0, body_w + hub_len / 2), cq.Vector(1, 0, 0)
)
result = result.cut(cq.Workplane("XY").newObject([grub_cut]))

print("OD %.3f  root dia %.3f  total len %.1f" % (od, 2 * r_root, total_len))