import math
import cadquery as cq

# ---------------- parameters (mm) ----------------
W           = 330.0   # overall width
D           = 120.0   # base depth
H           = 340.0   # overall height (top of the tilted back panel)
BASE_T      = 10.0    # base slab thickness
PANEL_T     = 5.0     # back panel thickness
PANEL_ANG   = 80.0    # back panel angle measured from the base plane
FRONT_LIP_T = 10.0    # bottom (front) lip thickness
FRONT_LIP_H = 30.0    # bottom lip height above the base slab
SIDE_LIP_T  = 10.0    # side lip thickness
SIDE_LIP_H  = 40.0    # side lip height above the base slab
EMBED       = 6.0     # how deep the panel foot sinks into the base slab
PANEL_Y0    = 15.0    # panel front face position where it meets the slab top

a       = math.radians(PANEL_ANG)
ty, tz  = math.cos(a), math.sin(a)     # panel run / rise direction (backwards & up)
ny, nz  = -tz, ty                      # panel outward (front) normal

# ---------------- base slab ----------------
base = cq.Workplane("XY").box(W, D, BASE_T, centered=(True, False, False))

# ---------------- bottom (front) lip ----------------
front_lip = (cq.Workplane("XY")
             .box(W, FRONT_LIP_T, FRONT_LIP_H, centered=(True, False, False))
             .translate((0, 0, BASE_T)))

# ---------------- side lips ----------------
def side_lip(x_left):
    return (cq.Workplane("XY")
            .box(SIDE_LIP_T, D, SIDE_LIP_H, centered=(False, False, False))
            .translate((x_left, 0, BASE_T)))

left_lip  = side_lip(-W / 2.0)
right_lip = side_lip(W / 2.0 - SIDE_LIP_T)

# ---------------- tilted back panel ----------------
zf   = BASE_T - EMBED                                   # panel foot height
t    = (zf - BASE_T) / tz
p_fb = (PANEL_Y0 + ty * t, zf)                          # front bottom
t    = (H - BASE_T) / tz
p_ft = (PANEL_Y0 + ty * t, H)                           # front top
p_bt = (p_ft[0] + tz * PANEL_T, p_ft[1] - ty * PANEL_T) # back top
p_bb = (p_fb[0] + tz * PANEL_T, p_fb[1] - ty * PANEL_T) # back bottom

panel = (cq.Workplane("YZ")
         .polyline([p_fb, p_bb, p_bt, p_ft]).close()    # CCW -> normal +X
         .extrude(W)
         .translate((-W / 2.0, 0, 0)))

result = (base.union(front_lip)
              .union(left_lip)
              .union(right_lip)
              .union(panel))

# --- diagnostic only: shrink to check sliceability independent of bed size ---
result = cq.Workplane("XY").add(result.val().scale(0.6))