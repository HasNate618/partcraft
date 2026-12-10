import cadquery as cq
from math import atan, degrees

W, D, H = 150.0, 100.0, 80.0      # outer envelope
wall, floor = 2.0, 2.5            # wall / floor thickness
r_out = 6.0                       # outer corner radius
front_h = 20.0                    # front lip height after cutaway

# --- outer shell outline (upright, floor at z = 0) ---
outer = (
    cq.Workplane("XY")
    .box(W, D, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(r_out)
)

# --- inner cavity: 2 mm walls, 2.5 mm floor, open at the top ---
cavity = (
    cq.Workplane("XY")
    .workplane(offset=floor)
    .rect(W - 2 * wall, D - 2 * wall)
    .extrude(H)                    # runs past the top so the box is open
    .edges("|Z")
    .fillet(r_out - wall)
)

bin_ = outer.cut(cavity)

# --- front cutaway: inclined plane, 20 mm at front, 80 mm at back ---
rise = H - front_h                # 60 mm of rise over the 100 mm depth
slope = rise / D                  # mm of rise per mm of depth (0.6)
ang = degrees(atan(slope))

# cut plane:  z = z0 + slope * y   with z0 chosen so z(-D/2) = front_h
z0 = front_h + slope * (D / 2)

cutter = (
    cq.Workplane("XY")
    .box(3 * W, 4 * D, 4 * H, centered=(True, True, False))
    .rotate((0, 0, 0), (1, 0, 0), ang)   # bottom face now tilts up toward +Y
    .translate((0, 0, z0))
)

result = bin_.cut(cutter)