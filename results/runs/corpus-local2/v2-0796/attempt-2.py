import cadquery as cq

# ---------------- parameters (mm) ----------------
rail_h  = 70.0   # nominal rail height, straddled by the U (Y)
rail_d  = 45.0   # nominal rail depth from the post face (Z)
clr     = 1.0    # slip clearance per side
wall    = 6.0    # U wall thickness
fl_t    = 8.0    # flange (foot) thickness in Z
fl_out  = 20.0   # flange overhang past the leg in Y
width_x = 55.0   # clamp width along the rail (X)
scr_d   = 5.5    # M5 clearance hole
cb_d    = 10.0   # screw head counterbore
cb_dep  = 3.5
hole_x  = 16.0

iy = rail_h / 2 + clr      # 36  inner half height
iz = rail_d + clr          # 46  inner back face
oy = iy + wall             # 42  leg outer face
oz = iz + wall             # 52  web outer face
fy = oy + fl_out           # 62  flange outer edge

profile = [
    (-fy, 0.0), (-fy, fl_t), (-oy, fl_t), (-oy, oz),
    ( oy, oz), ( oy, fl_t), ( fy, fl_t), ( fy, 0.0),
    ( iy, 0.0), ( iy, iz), (-iy, iz), (-iy, 0.0),
]

# U-section is constant along the rail axis (X): draw the YZ profile, extrude in X
result = (
    cq.Workplane("YZ")
      .polyline(profile)
      .close()
      .extrude(width_x)
      .translate((-width_x / 2, 0, 0))
)


def edges_at(shape, y, z, tol=0.25):
    """Straight edges parallel to X located at (y, z)."""
    out = []
    for e in shape.val().Edges():
        c = e.Center()
        t = e.tangentAt(0.5)
        if abs(c.y - y) < tol and abs(c.z - z) < tol and abs(abs(t.x) - 1.0) < 1e-3:
            out.append(e)
    return out


# softening / reinforcing radii
for (y, z, r) in [
    ( iy,  iz, 2.5), (-iy,  iz, 2.5),     # inside corners of the U (rail corner relief)
    ( oy, fl_t, 4.0), (-oy, fl_t, 4.0),   # leg / flange root
    ( oy,  oz, 4.0), (-oy,  oz, 4.0),     # leg / web outer corner
    ( fy, fl_t, 3.0), (-fy, fl_t, 3.0),   # flange outer top corner
    ( fy, 0.0, 2.0),  (-fy, 0.0, 2.0),    # flange outer bottom corner
]:
    sel = edges_at(result, y, z)
    if sel:
        result = result.newObject(sel).fillet(r)

# two screw holes per foot, with counterbored heads, drilled toward the post
for sx in (-1, 1):
    for sy in (-1, 1):
        hx, hy = sx * hole_x, sy * (oy + fl_out / 2)
        result = result.cut(
            cq.Workplane("XY").center(hx, hy).circle(scr_d / 2)
            .extrude(fl_t + 2).translate((0, 0, -1))
        )
        result = result.cut(
            cq.Workplane("XY").center(hx, hy).circle(cb_d / 2)
            .extrude(cb_dep + 1).translate((0, 0, fl_t - cb_dep))
        )