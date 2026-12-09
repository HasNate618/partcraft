import cadquery as cq

# ---------------- parameters (mm) ----------------
plate_w = 64.0     # across the wall
plate_d = 24.0     # along the cable
plate_t = 4.0
plate_r = 4.0

n_ch    = 3        # cable channels
ch_w    = 10.0     # channel width
fin_t   = 2.0      # fin thickness
fin_len = 20.0     # fin length along the cable
fin_h   = 16.0     # straight fin height above plate

lip_d = 1.8        # snap lip reach into channel  -> entrance gap = 10 - 2*1.8 = 6.4
lip_h = 2.0        # lip rise (>= lip_d so underside is >45 deg -> self supporting)

screw_d = 4.5      # M4 clearance
cs_d    = 8.0      # countersink head dia
cs_h    = (cs_d - screw_d) / 2.0   # 90 deg included
screw_x = 25.5

total_w = n_ch * ch_w + (n_ch + 1) * fin_t   # 38

# ---------------- base plate ----------------
plate = (cq.Workplane("XY")
         .box(plate_w, plate_d, plate_t, centered=(True, True, False))
         .edges("|Z").fillet(plate_r))

# ---------------- fins with snap lips ----------------
def make_fin(cx):
    hw = fin_t / 2.0
    z0 = plate_t
    z1 = plate_t + fin_h
    z2 = plate_t + fin_h + lip_h
    pts = [(cx - hw, z0),
           (cx + hw, z0),
           (cx + hw, z1),
           (cx + hw + lip_d, z2),
           (cx - hw - lip_d, z2),
           (cx - hw, z1)]
    return (cq.Workplane("XZ", origin=(0, fin_len / 2.0, 0))
            .polyline(pts).close().extrude(fin_len))

first_c = -total_w / 2.0 + fin_t / 2.0
centers = [first_c + i * (fin_t + ch_w) for i in range(n_ch + 1)]

part = plate
for cx in centers:
    part = part.union(make_fin(cx))

# ---------------- screw holes + countersinks ----------------
for x in (-screw_x, screw_x):
    hole = (cq.Workplane("XY", origin=(x, 0, -1.0))
            .circle(screw_d / 2.0).extrude(plate_t + 2.0))
    part = part.cut(hole)
    cs = (cq.Workplane("XY", origin=(x, 0, plate_t))
          .circle(cs_d / 2.0)
          .workplane(offset=-cs_h)
          .circle(screw_d / 2.0)
          .loft())
    part = part.cut(cs)

result = part.clean()