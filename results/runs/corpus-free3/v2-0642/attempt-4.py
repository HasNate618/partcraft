import cadquery as cq

# ---- parameters -------------------------------------------------------
L       = 180.0     # strip length (X)
W       = 40.0      # strip width / channel length (Y)
base_t  = 3.0       # back plate (wall) thickness (Z)
ch_w    = 10.0      # channel bore width
ch_d    = 4.0       # channel depth
pitch   = 28.0      # channel pitch on centres
N       = 6         # number of channels
H       = base_t + ch_d          # 7 mm overall height
lip_in  = 1.0       # lip protrusion per side -> 8 mm opening
lip_h   = 2.0       # lip height
lip_ext = 0.5       # extra embedding of lip into the rib (solid union)
cham    = 0.6       # lead-in chamfer on lip inner top edge
r_bot   = 3.0       # channel bottom fillet -> half round trough
hole_d  = 4.0       # fixing holes
r_corner = 5.0      # plan corner radius

xs = [(i - (N - 1) / 2.0) * pitch for i in range(N)]   # -70 .. 70

# ---- blank: back plate + rib wall, rounded ends in plan --------------
body = (cq.Workplane("XY")
        .rect(L, W)
        .vertices().fillet(r_corner)
        .extrude(H))

# ---- six 10 x 4 half-round channels ---------------------------------
for xc in xs:
    slot = (cq.Workplane("XY")
            .box(ch_w, W, ch_d + 0.5, centered=(True, True, False))
            .translate((xc, 0, base_t))
            .edges("|Y").edges("<Z").fillet(r_bot))
    body = body.cut(slot)

# ---- snap lips leaving an 8 mm opening ------------------------------
for xc in xs:
    xl = xc - ch_w / 2.0      # left channel wall
    xr = xc + ch_w / 2.0      # right channel wall
    left = [(xl - lip_ext, H - lip_h),
            (xl + lip_in, H - lip_h),
            (xl + lip_in, H - cham),
            (xl + lip_in - cham, H),
            (xl - lip_ext, H)]
    right = [(xr - lip_in, H - lip_h),
             (xr + lip_ext, H - lip_h),
             (xr + lip_ext, H),
             (xr - lip_in + cham, H),
             (xr - lip_in, H - cham)]
    body = body.union(cq.Workplane("XZ").polyline(left).close().extrude(W / 2.0, both=True))
    body = body.union(cq.Workplane("XZ").polyline(right).close().extrude(W / 2.0, both=True))

# ---- two 4 mm fixing holes at the ends + screw head countersinks ----
for xh in (L / 2.0 - 7.5, -(L / 2.0 - 7.5)):
    cyl = cq.Solid.makeCylinder(hole_d / 2.0, H + 2.0,
                                cq.Vector(xh, 0, -1.0), cq.Vector(0, 0, 1))
    body = body.cut(cq.Workplane("XY").add(cyl))
    cs = cq.Solid.makeCone(hole_d / 2.0, 4.0, 1.6,
                           cq.Vector(xh, 0, H - 1.6), cq.Vector(0, 0, 1))
    body = body.cut(cq.Workplane("XY").add(cs))

result = body