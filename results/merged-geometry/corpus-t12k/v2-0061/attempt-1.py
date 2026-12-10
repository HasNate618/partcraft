import cadquery as cq

# ---------------------------------------------------------------
# U-lock "rattle caddy":  a bag-mounted holster for a U-lock body
# Coordinate system:  X = across the lock body, Y = out of the bag
# wall, Z = up.  Printed standing on Z=0 (no supports needed).
# ---------------------------------------------------------------
W        = 160.0    # overall width
DEPTH    = 43.0     # overall depth (Y)
PLATE_T  = 6.0      # back plate thickness
PLATE_H  = 100.0    # back plate height
FLOOR_T  = 5.0      # cradle floor
CAV_X    = 150.0    # cradle pocket length  (fits body <= 150)
CAV_Y    = 34.0     # cradle pocket depth   (fits body <= 34 thick)
CAV_Z    = 48.0     # cradle pocket height  (fits body <= 46 tall)
SIDE_T   = 5.0      # side wall thickness
FRONT_T  = 3.0      # spring tongue thickness

front_y0 = PLATE_T + CAV_Y      # 40.0 inner face of the spring tongues
front_y1 = front_y0 + FRONT_T   # 43.0
z_floor  = FLOOR_T              # 5.0  pocket floor
z_top    = FLOOR_T + CAV_Z      # 53.0 pocket rim
tongue_top    = 60.0            # spring tongues stand above the rim
tongue_bottom = 25.0            # top of the solid lower front wall
tongue_w      = 22.0
tongue_cx     = 31.0            # -> tongues span x 20..42 and -42..-20
lip_tip_y     = 34.0            # detent barb tip (6 mm proud of inner face)
lip_tip_z     = 54.0

# ---- back plate -------------------------------------------------
plate = (cq.Workplane("XY").box(W, PLATE_T, PLATE_H)
         .translate((0, PLATE_T / 2, PLATE_H / 2)))

# ---- cradle floor ----------------------------------------------
floor = (cq.Workplane("XY").box(W, DEPTH, FLOOR_T)
         .translate((0, DEPTH / 2, FLOOR_T / 2)))

# ---- side walls ------------------------------------------------
side = (cq.Workplane("XY").box(SIDE_T, CAV_Y, CAV_Z)
        .translate((W / 2 - SIDE_T / 2, PLATE_T + CAV_Y / 2,
                    z_floor + CAV_Z / 2)))
body = plate.union(floor).union(side).union(side.mirror("YZ"))

# ---- solid lower front wall ------------------------------------
low = (cq.Workplane("XY").box(W, FRONT_T, tongue_bottom - FLOOR_T)
       .translate((0, front_y0 + FRONT_T / 2,
                   (tongue_bottom + FLOOR_T) / 2)))
body = body.union(low)

# ---- spring tongues with snap barb -----------------------------
# YZ profile: (Y, Z) pairs, extruded across X
prof = [(front_y0, FLOOR_T),          # inner face, bottom
        (front_y1, FLOOR_T),          # outer face, bottom
        (front_y1, tongue_top),       # outer face, top
        (front_y0, tongue_top),       # inner face, top
        (front_y0, 57.5),             # lead-in ramp start
        (lip_tip_y, lip_tip_z),       # barb tip
        (front_y0, 50.0)]             # retention ramp (self supporting)
tongue = (cq.Workplane("YZ").polyline(prof).close()
          .extrude(tongue_w / 2, both=True)
          .translate((tongue_cx, 0, 0)))
body = body.union(tongue).union(tongue.mirror("YZ"))

# ---- anti-rattle ribs on the back plate ------------------------
for xc in (-50.0, 0.0, 50.0):
    rib = (cq.Workplane("XY").box(3.0, 1.6, 40.0)
           .translate((xc, PLATE_T + 0.8, z_floor + 20.0)))
    body = body.union(rib)

# ---- 25 mm webbing slots through the back plate ----------------
for zc in (68.0, 88.0):
    slot = (cq.Workplane("XY").box(24.0, PLATE_T + 8.0, 8.0)
            .translate((0, PLATE_T / 2, zc)))
    body = body.cut(slot)

result = body.clean()