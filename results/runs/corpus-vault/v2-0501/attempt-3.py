import cadquery as cq
import math

# ------------------------------------------------------------------
# Car air-vent phone mount  (single printable piece)
# World frame:  y = 0 is the vent face plane, +y toward the driver,
#               +z up,  +x right.  The clamped vane top sits at z = 60.
# ------------------------------------------------------------------
TILT = 10.0                      # phone lean-back angle (deg)
t = math.radians(TILT)

def box(x0, x1, y0, y1, z0, z1):
    """axis aligned box helper (world/local coords)"""
    return (cq.Workplane("XY")
            .box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
            .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)))

# ---------------- vent clip: C-shaped saddle that drops over a vane
# slot between jaws is y = -16 .. -6  (10 mm) so a 5-9 mm vane
# sitting 6-11 mm behind the vent face is gripped.
front_wall = (box(-18, 18, -6.0, -3.0, 50.0, 61.0)    # jaw in front of vane
              .edges(cq.selectors.NearestToPointSelector((-18, -6.0, 50.0)))
              .chamfer(1.2))
back_wall  = (box(-18, 18, -18.5, -16.0, 50.0, 61.0)  # jaw behind vane
              .edges(cq.selectors.NearestToPointSelector((-18, -16.0, 50.0)))
              .chamfer(1.2))
bridge     = box(-18, 18, -18.5, -3.0, 60.0, 64.5)    # sits on vane top
spine      = box(-18, 18, -3.5, 2.0, 46.0, 64.0)      # through the opening

# ---------------- wedge body (front face is the tilted cradle plane)
top_y, bot_y = 8.0, 8.0 + (76.0 - 30.0) * math.tan(t)
wedge = (cq.Workplane("YZ")
         .polyline([(0, 30), (0, 76), (top_y + 1.0, 76), (bot_y + 1.0, 30)])
         .close().extrude(30, both=True))

# ---------------- cradle, built flat then tilted + positioned
# local frame: origin at (0, 8, 76); local +y = phone support normal
plate = box(-44, 44, 0, 4, -95, 0)                    # back plate 88 x 95
floor = (cq.Workplane("YZ")
         .polyline([(0, -95), (22, -95), (22, -106.84), (0, -102.96)])
         .close().extrude(44, both=True))             # flat print footprint
lip   = box(-44, 44, 16, 20, -99, -81)                # front retaining lip
sideL = box(-44, -40, 0, 17, -99, -55)                # side wall  (inner 80)
sideR = box(40, 44, 0, 17, -99, -55)

cradle = (plate.union(floor).union(lip).union(sideL).union(sideR)
          .rotate((0, 0, 0), (1, 0, 0), TILT)
          .translate((0.0, 8.0, 76.0)))

# ---------------- fuse everything
result = (front_wall.union(back_wall).union(bridge).union(spine)
          .union(wedge).union(cradle)).clean()

print("solids:", result.solids().size())