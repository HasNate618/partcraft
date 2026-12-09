import cadquery as cq
import math

W = 300.0          # overall width
BASE_D = 120.0     # base depth
BASE_T = 4.0       # base / wall thickness
PLATE_L = 220.0    # back plate slant length
PLATE_T = 4.0      # back plate thickness
ANG = 70.0         # back plate angle from horizontal

rad = math.radians(ANG)
c, s = math.cos(rad), math.sin(rad)

# ---------- base ----------
base = cq.Workplane("XY").box(W, BASE_D, BASE_T, centered=(True, False, False))

# ---------- back plate (220 x 300 x 4, leaning back at 70 deg) ----------
# front-bottom edge of the plate sits on the base top at Y = 16
plate = (
    cq.Workplane("XY")
    .box(W, PLATE_L, PLATE_T)
    .rotate((0, 0, 0), (1, 0, 0), ANG)
    .translate((0, 16 + (PLATE_L / 2) * c + (PLATE_T / 2) * s,
                   4 + (PLATE_L / 2) * s - (PLATE_T / 2) * c))
)

# ---------- front lip / book tray ----------
lip = cq.Workplane("XY").box(W, 4.0, 14.0, centered=(True, False, False)).translate((0, 0, 4))

# ---------- page clips ----------
# profile drawn in slope coords (s = along plate, t = distance from plate face),
# converted to Y/Z.  Inner face tapers 3.5 mm -> 1.5 mm so the page is pinched.
def slope_to_yz(su, t):
    return (16 - t * s + su * c, 4 + t * c + su * s)

pts = [slope_to_yz(-5, 6.5), slope_to_yz(-5, 3.5), slope_to_yz(34, 1.5),
       slope_to_yz(38, 1.5), slope_to_yz(41, 4.0), slope_to_yz(41, 6.5)]

def clip(xc):
    return (
        cq.Workplane("YZ")
        .polyline(pts).close()
        .extrude(15.0)
        .translate((xc - 7.5, 0, 0))
    )

result = (
    base.union(plate)
    .union(lip)
    .union(clip(-100.0))
    .union(clip(100.0))
    .clean()
)