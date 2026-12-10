import cadquery as cq

# ---------------------------------------------------------------- parameters (mm)
plate_l, plate_w, plate_t, plate_r = 160.0, 90.0, 5.0, 12.0

# rear "tuck tongue" that slides into the seat / back-cushion crease
tongue_t      = 3.0
tongue_w_back = 58.0
tongue_w_tip  = 40.0
tongue_len    = 70.0
tongue_r      = 12.0

# remote cradle (open at the front, walled at the back)
wall_t   = 7.0
wall_h   = 20.0
cav_w    = 54.0          # inner width  (fits remotes up to ~54 wide)
cav_half = cav_w / 2.0
cav_front = -55.0        # front opening
cav_back  =  48.0        # inner face of rear stop wall
wall_y_out = cav_half + wall_t          # 32
tray_x0, tray_x1 = cav_front, cav_back + wall_t   # -55 .. 55

# ---------------------------------------------------------------- base plate
plate = (
    cq.Workplane("XY")
    .box(plate_l, plate_w, plate_t, centered=(True, True, False))
    .edges("|Z")
    .fillet(plate_r)
)

# ---------------------------------------------------------------- tuck tongue (rear / +X)
x0 = plate_l / 2.0 - 8.0        # overlap into plate for a clean union
x1 = plate_l / 2.0 + tongue_len
tongue = (
    cq.Workplane("XY")
    .polyline([
        (x0, -tongue_w_back / 2),
        (x1, -tongue_w_tip / 2),
        (x1,  tongue_w_tip / 2),
        (x0,  tongue_w_back / 2),
    ])
    .close()
    .extrude(tongue_t)
    .edges(">X and |Z")
    .fillet(tongue_r)
)

# ---------------------------------------------------------------- cradle walls
tray_outer = (
    cq.Workplane("XY")
    .box(tray_x1 - tray_x0, 2 * wall_y_out, wall_h + 3.0, centered=(True, True, False))
    .translate(((tray_x0 + tray_x1) / 2.0, 0, plate_t - 3.0))
)
cavity = (
    cq.Workplane("XY")
    .box((cav_back - cav_front) + 10.0, cav_w, wall_h + 1.0, centered=True)
    .translate((((cav_front - 10.0) + cav_back) / 2.0, 0, plate_t + (wall_h + 1.0) / 2.0 - 0.5))
)
tray = tray_outer.cut(cavity)

# soften the vertical corners of the U-shaped walls
try:
    tray = tray.edges("|Z").fillet(2.0)
except Exception:
    pass
# round off the top rim
try:
    tray = tray.edges(">Z").fillet(1.4)
except Exception:
    pass

# ---------------------------------------------------------------- assemble
result = plate.union(tongue).union(tray).clean()