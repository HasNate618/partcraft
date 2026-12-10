import cadquery as cq

# ---------------- parameters (mm) ----------------
L        = 150.0            # length along the desk edge
RAIL_W   = 20.0             # rail width (how far it reaches onto the desk top)
RAIL_H   = 8.0              # rail height above the desk top
DESK_T   = 20.0             # desktop thickness
GAP      = 3.0              # clearance gap under the desktop
JAW_D    = 25.0             # jaw depth (reach under the desktop)
WALL     = 3.0              # wall thickness
N_RIDGE  = 5
RIDGE_H  = 6.0              # ridge height above rail top
RIDGE_TOP= 1.0              # flat crest width of each ridge
PITCH    = RAIL_W / N_RIDGE # 4.0 mm -> five 4 mm wide ridges fill the rail top

slot_h   = DESK_T + GAP          # 23 mm clear opening for the 20 mm top
z_lip    = -slot_h               # -23  top face of the lower jaw lip
z_bot    = z_lip - WALL          # -26  underside of the part
z_ridge  = RAIL_H + RIDGE_H      # 14   ridge crests
y_front  = -WALL                 # -3   outside of the front jaw plate
y_back   = JAW_D                 # 25   tip of the lower jaw lip

# ---------------- cross-section (Y, Z) ----------------
pts = [
    (y_front, z_bot),    # outside bottom-front corner
    (y_back,  z_bot),    # jaw lip tip, underside
    (y_back,  z_lip),    # jaw lip tip, upper face
    (0.0,     z_lip),    # slot bottom, against desk front face
    (0.0,     0.0),      # slot top (reflex corner: rail starts here)
    (RAIL_W,  0.0),      # rail rear underside
    (RAIL_W,  RAIL_H),   # rail rear top
]
# five ridges, pitch 4 mm, walked from the rear edge forward
for i in range(N_RIDGE - 1, -1, -1):
    y0 = i * PITCH
    pts.append((y0 + PITCH / 2 + RIDGE_TOP / 2, z_ridge))   # crest, rear corner
    pts.append((y0 + PITCH / 2 - RIDGE_TOP / 2, z_ridge))   # crest, front corner
    if i > 0:
        pts.append((y0, RAIL_H))                            # valley bottom
pts.append((0.0, RAIL_H))        # rail top front edge
pts.append((y_front, RAIL_H))    # flat 3 mm ledge over the front jaw plate

wp = cq.Workplane("YZ").moveTo(pts[0][0], pts[0][1])
for p in pts[1:]:
    wp = wp.lineTo(p[0], p[1])

result = wp.close().extrude(L)