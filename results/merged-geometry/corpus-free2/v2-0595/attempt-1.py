import cadquery as cq

# ---- parameters (mm) -------------------------------------------------------
W      = 40.0     # width along the monitor's top edge (X)
GAP    = 14.0     # nominal top-edge thickness it straddles
WF     = 2.5      # front plate thickness
WR     = 3.0      # rear wall thickness
LEG    = 18.0     # how far the legs hang down the monitor
TRAY_H = 11.0     # height of the cable tray above the monitor edge
TY0    = -WF      # tray front face  = front plate outer face
TY1    = 19.0     # tray back face
GR     = 3.75     # cable groove radius  (Ø7.5)
NECK   = 3.1      # half width of the snap opening
GRY    = [3.75, 12.75]          # groove centres in Y
GRZ    = TRAY_H - GR            # 7.25  (rim flush with tray top)


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=(False, False, False))
            .translate((x0, y0, z0)))


def prism_x(pts, x0, x1):
    """triangle/quad in the YZ plane, extruded along +X"""
    return (cq.Workplane("YZ")
            .polyline(pts).close()
            .extrude(x1 - x0)
            .translate((x0, 0, 0)))


def cyl_x(radius, y, z, length):
    s = cq.Solid.makeCylinder(radius, length,
                              cq.Vector(-length / 2.0, 0, 0),
                              cq.Vector(1, 0, 0))
    return cq.Workplane("XY").add(s).translate((0, y, z))


# ---- body ------------------------------------------------------------------
body = box(-W/2, W/2, TY0, TY1, 0, TRAY_H)                 # tray / top block
body = body.union(box(-W/2, W/2, TY0, 0.0, -LEG, 0))        # front plate
body = body.union(box(-W/2, W/2, GAP, GAP + WR, -LEG, 0))   # rear wall

# ---- mouth that swallows the monitor's top edge ----------------------------
body = body.cut(box(-W/2 - 1, W/2 + 1, 0.0, GAP, -LEG - 1, 0.0))

# entry flares at the bottom of both legs
body = body.cut(prism_x([(0.0, -LEG), (0.0, -LEG + 2.5), (-WF, -LEG)], -W/2 - 1, W/2 + 1))
body = body.cut(prism_x([(GAP, -LEG), (GAP, -LEG + 2.5), (GAP + 2.5, -LEG)], -W/2 - 1, W/2 + 1))

# ---- cable grooves ---------------------------------------------------------
for yc in GRY:
    body = body.cut(cyl_x(GR, yc, GRZ, W + 2))                                  # dish
    body = body.cut(box(-W/2 - 1, W/2 + 1, yc - NECK, yc + NECK, GRZ, TRAY_H + 1))  # snap neck

# 45 deg self-supporting chamfer on the cantilevered back edge of the tray
body = body.cut(prism_x([(GAP + WR, 0.0), (TY1, 0.0), (TY1, 2.0)], -W/2 - 1, W/2 + 1))

# ---- grip rib on the front plate (1 mm interference on a 14 mm edge) -------
body = body.union(cyl_x(1.0, 0.0, -12.0, W))

# ---- soften the edges that touch the monitor -------------------------------
result = body.clean()