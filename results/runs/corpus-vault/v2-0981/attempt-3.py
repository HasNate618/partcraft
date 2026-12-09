import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
plate_l, plate_w, plate_t = 60.0, 40.0, 6.0     # base plate
hole_d, hole_x, hole_y = 4.5, 23.0, 13.0        # M4 mounting holes

rod_d      = 8.0                                # rod diameter
bore_r     = rod_d / 2 + 0.2                    # 4.2 clearance bore
sleeve_od  = 16.0
sleeve_r   = sleeve_od / 2.0                    # 8.0
sleeve_len = 33.0                               # along its own axis

ang  = math.radians(60.0)                       # rod angle above horizontal
dvec = cq.Vector(math.cos(ang), 0.0, math.sin(ang))   # axis direction
nvec = cq.Vector(-math.sin(ang), 0.0, math.cos(ang))  # normal to axis (in XZ)
origin = cq.Vector(0.0, 0.0, plate_t)           # sleeve axis start, at plate top

gusset_t  = 12.0                                # gusset thickness in Y
gx0, gx1  = -8.0, 13.0                          # gusset footprint on the plate
gtop_z    = plate_t + (gx1 - 0.0) * math.tan(ang)   # top vertex on the rod axis
ss_t      = 28.0                                # set-screw hole position along axis
ss_r      = 1.65                                # M4 tap drill

# ---------------- base plate ----------------
plate = (cq.Workplane("XY")
         .box(plate_l, plate_w, plate_t, centered=(True, True, False))
         .faces(">Z").workplane()
         .pushPoints([(hole_x, hole_y), (-hole_x, hole_y),
                      (hole_x, -hole_y), (-hole_x, -hole_y)])
         .hole(hole_d))

# ---------------- angled gusset (self-supporting 47 deg slope) ----------------
gusset = (cq.Workplane("XY")
          .polyline([(gx0, plate_t), (gx1, plate_t), (gx1, gtop_z)])
          .close()
          .extrude(gusset_t / 2.0, both=True)
          .rotate((0, 0, 0), (1, 0, 0), 90))

# ---------------- angled sleeve, axis at 60 deg from the plate ----------------
sleeve = (cq.Workplane("XY")
          .circle(sleeve_r)
          .extrude(sleeve_len)
          .rotate((0, 0, 0), (0, 1, 0), 90 - 60)   # +Z -> (sin30, 0, cos30)
          .translate(origin))

# rod bore, clear through the sleeve and slightly into the plate
bore = (cq.Workplane("XY")
        .circle(bore_r)
        .extrude(sleeve_len + 2.0)
        .rotate((0, 0, 0), (0, 1, 0), 30)
        .translate(origin))

# ---------------- cross set-screw hole (M4) ----------------
p_ss = origin + dvec * ss_t
ss_hole = cq.Workplane(obj=cq.Solid.makeCylinder(ss_r, 14.0,
                                                 p_ss + nvec * 14.0,
                                                 nvec * -1.0))

# ---------------- chamfered lead-in at the bore mouth ----------------
lead_in = cq.Workplane(obj=cq.Solid.makeCone(bore_r, bore_r + 1.2, 2.0,
                                             origin + dvec * (sleeve_len - 2.0), dvec))

result = plate.union(gusset).union(sleeve).cut(bore).cut(ss_hole).cut(lead_in)