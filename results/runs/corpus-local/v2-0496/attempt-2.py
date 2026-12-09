import cadquery as cq
import math

th = math.radians(20.0)
s, c = math.sin(th), math.cos(th)

W          = 130.0   # overall width (X)
base_depth = 95.0    # footprint depth (Y)
base_t     = 6.0     # base plate thickness
lip_t      = 10.0    # lip depth (Y)
lip_h      = 32.0    # lip height
gap        = 1.5     # clearance tablet front face -> lip
slot       = 15.0    # perpendicular tablet slot width
back_L     = 140.0   # back rest length along incline
back_T     = 15.0    # back rest thickness

y0 = lip_t + gap                        # tablet front face at base level
px, pz = y0 + slot / c, base_t          # incline bottom point

tx, tz = px + back_L * s, pz + back_L * c   # top of incline
gx, gz = tx + back_T * c, tz - back_T * s   # top back corner
qx, qz = px + back_T * c, pz - back_T * s   # back face point
hx = qx + (base_t - qz) * s / c             # back face at base top

profile = [
    (0.0, 0.0),
    (0.0, lip_h),
    (lip_t, lip_h),
    (lip_t, base_t),
    (px, pz),
    (tx, tz),
    (gx, gz),
    (hx, base_t),
    (base_depth, base_t),
    (base_depth, 0.0),
]

body = cq.Workplane("YZ").polyline(profile).close().extrude(W).translate((-W / 2.0, 0, 0))

# lightening window straight through the back rest
mu = back_L / 2.0
mx = px + mu * s + (back_T / 2.0) * c
mz = pz + mu * c - (back_T / 2.0) * s
window = (cq.Workplane("XY")
          .box(70.0, 45.0, 82.0)
          .rotate((0, 0, 0), (1, 0, 0), -20.0)
          .translate((0.0, mx, mz)))
body = body.cut(window)

# central cable pass-through notch in the lip
notch = (cq.Workplane("XY")
         .box(24.0, 16.0, 20.0, centered=(True, True, False))
         .translate((0.0, 6.0, 0.0)))
body = body.cut(notch)

# soften the top rim of the back rest and the lip
body = body.fillet(4.0, body.edges(cq.selectors.BoxSelector((-W, 66.0, 126.0), (W, 96.0, 142.0))))
body = body.fillet(2.5, body.edges(cq.selectors.BoxSelector((-W, -1.0, 30.5), (W, 11.0, 33.5))))

result = body