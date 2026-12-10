import cadquery as cq

# ---------------- parameters (mm) ----------------
W        = 600.0   # overall width  (X)
D        = 250.0   # overall depth  (Y), rear edge at y=0, front at y=D
H        = 100.0   # overall height (Z)
T_TOP    = 15.0    # shelf thickness
T_SIDE   = 5.0     # side panel thickness
T_BACK   = 5.0     # rear panel thickness
CABLE_GAP= 30.0    # open slot under the shelf at the rear, for cables

BODY_H = H - T_TOP              # 85  side panel height
BACK_H = BODY_H - CABLE_GAP     # 55  rear panel height -> 30 mm gap at the top

def block(w, d, h, x, y, z):
    """Axis aligned block, lower corner at (x, y, z)."""
    return cq.Workplane("XY").box(w, d, h, centered=False).translate((x, y, z))

# ---------------- main body ----------------
top   = block(W, D, T_TOP, 0.0, 0.0, BODY_H)                 # shelf
left  = block(T_SIDE, D, BODY_H, 0.0, 0.0, 0.0)              # left side
right = block(T_SIDE, D, BODY_H, W - T_SIDE, 0.0, 0.0)       # right side
back  = block(W - 2*T_SIDE, T_BACK, BACK_H, T_SIDE, 0.0, 0.0)  # rear panel (short)

riser = top.union(left).union(right).union(back)

# ---------------- soften the concave joints ----------------
# 3 mm fillets: stiffer joints, no support material needed when printed upside down
r = 3.0
joint_pts = [
    (T_SIDE,       D/2,   BODY_H),   # shelf underside / left inner face
    (W - T_SIDE,   D/2,   BODY_H),   # shelf underside / right inner face
    (T_SIDE,       T_BACK, BACK_H/2),# left side / rear panel
    (W - T_SIDE,   T_BACK, BACK_H/2),# right side / rear panel
]
for p in joint_pts:
    riser = riser.edges(cq.NearestToPointSelector(p)).fillet(r)

result = riser