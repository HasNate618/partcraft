import cadquery as cq
import math

# ---------------------------------------------------------------
# Wall-mounted tablet holder for a 240 x 170 mm tablet
#   - 260 mm wide back plate, 4 mm thick (flat on the wall)
#   - tablet tray tilted 70 deg to the horizontal (20 deg back-lean)
#   - 20 mm bottom lip, 10 mm side lips, two 5 mm screw holes 200 mm apart
# ---------------------------------------------------------------

tilt = 20.0                      # degrees back from the wall (=> 70 deg to horizontal)
th = math.radians(tilt)
st, ct = math.sin(th), math.cos(th)

W = 260.0                        # overall width
H = 235.0                        # back plate height
plate_t = 4.0                    # back plate thickness
tray_t = 4.0                     # tray plate thickness
L = 190.0                        # tray length measured along the slope
lip_out = 20.0                   # bottom lip protrusion past the tray face
lip_len = 12.0                   # bottom lip extent down the slope
side_h = 10.0                    # side lip height above the tray face
side_t = 6.0                     # side lip wall thickness
side_s = 185.0                   # side lip length along the slope

# local tray frame: s = up the slope (from the bottom end), t = out from tray back face
y0 = L * st                      # tray bottom end, distance from the wall
z0 = lip_len * ct                # ... and height, so the lip bottoms out at z = 0

def P(s, t):
    return (y0 - s * st + t * ct, z0 + s * ct + t * st)

s_c = (y0 - plate_t) / st                                    # tray back face meets the wall plate
s_h = (y0 + tray_t * ct - plate_t) / st                      # tray face meets the wall plate
p_c = (plate_t, z0 + s_c * ct)
p_h = (plate_t, z0 + s_h * ct + tray_t * st)

profile = [
    (0.0, 0.0),                       # on the wall, bottom
    (plate_t, 0.0),                   # back plate front, bottom
    p_c,                              # up the wall plate face to the tray underside
    P(-lip_len, 0.0),                 # down the tray underside / lip back, to z = 0
    P(-lip_len, tray_t + lip_out),    # out along the lip bottom face
    P(0.0, tray_t + lip_out),         # up the lip front face
    P(0.0, tray_t),                   # in along the lip top face (tablet seat)
    p_h,                              # up the tilted tablet face
    (plate_t, H),                     # up the wall plate face
    (0.0, H),                         # across the top
]

body = (cq.Workplane("YZ")
        .workplane(offset=-W / 2)
        .polyline(profile).close()
        .extrude(W))

# ---- side lips (10 mm high walls along the tray edges) --------------
d3 = (0.0, -st, ct)              # up-slope
n3 = (0.0, ct, st)               # out of the tray face
start = P(-lip_len, tray_t)
plane = cq.Plane(origin=(W / 2, start[0], start[1]), xDir=d3, normal=(-1.0, 0.0, 0.0))
lip_r = (cq.Workplane(plane)
         .rect(side_s + lip_len, side_h, centered=False)
         .extrude(side_t))
lip_l = lip_r.mirror("YZ")

holder = body.union(lip_r).union(lip_l)

# ---- two 5 mm screw holes, 200 mm apart, drilled square to the wall ----
hole_plane = cq.Plane(origin=(0.0, 5.0, 0.0), xDir=(1.0, 0.0, 0.0), normal=(0.0, -1.0, 0.0))
holes = (cq.Workplane(hole_plane)
         .pushPoints([(-100.0, 210.0), (100.0, 210.0)])
         .circle(2.5)
         .extrude(60.0))
holder = holder.cut(holes)

# ---- soften the top corners of the wall plate ----------------------
holder = (holder.edges("|Y")
          .filter(lambda e: e.Center().z > H - 8 and abs(e.Center().x) > W / 2 - 8)
          .fillet(10.0))

result = holder