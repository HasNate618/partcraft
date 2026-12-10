import cadquery as cq
import math

W = 60.0
t = 4.0
A = math.radians(70.0)
ta, ca, sa = math.tan(A), math.cos(A), math.sin(A)

Zb = 4.0          # base plate thickness / top of base
H = 80.0          # overall height
y0 = -50.0        # rest face bottom Y at Z = Zb
y_rear_top = 4.0
y_rear_jaw = 2.0
jaw_open = 30.0
jaw_th = 6.0

def yb(z):
    # Y of the inclined back face of the 70 deg rest plate at height z
    return y0 + t * sa + (z - (Zb - t * ca)) / ta

zt = H - t            # 76 = underside of top jaw
zj = zt - jaw_open    # 46 = top of lower jaw
zk = zj - jaw_th      # 40 = underside of lower jaw

pts = [
    (-60.0, 0.0),                 # base front bottom
    (-60.0, 12.0),                # lip front top
    (-56.0, 12.0),                # lip back top
    (-56.0, Zb),                  # base top, front
    (y0, Zb),                     # 70 deg rest face bottom
    (y0 + (H - Zb) / ta, H),      # 70 deg rest face top
    (y_rear_top, H),              # top jaw top
    (y_rear_top, zt),             # top jaw rear
    (yb(zt), zt),                 # top jaw underside -> back face
    (yb(zj), zj),                 # back face -> lower jaw top
    (y_rear_jaw, zj),
    (y_rear_jaw, zk),
    (yb(zk), zk),                 # lower jaw underside -> back face
    (yb(Zb), Zb),                 # back face -> base top
    (0.0, Zb),                    # base top, rear
    (0.0, 0.0),                   # base rear bottom
]

body = (cq.Workplane("YZ")
        .polyline(pts).close()
        .extrude(W)
        .translate((-W / 2.0, 0.0, 0.0)))

# 5 mm screw clamp stub on the lower jaw
boss = (cq.Workplane("XY").workplane(offset=zj - 1.0)
        .center(0.0, -8.0).circle(5.5).extrude(6.0))
hole = (cq.Workplane("XY").workplane(offset=zk - 1.0)
        .center(0.0, -8.0).circle(2.5).extrude(14.0))

result = body.union(boss).cut(hole)