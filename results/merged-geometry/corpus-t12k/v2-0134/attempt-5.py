import cadquery as cq

# ============ desk-edge earphone cradle (self-clamping) ============
W        = 62.0   # width along the desk edge  (this is also the PRINT height)
DESK_T   = 20.0   # nominal desk thickness
WALL_T   = 6.0    # front wall thickness
OVERHANG = 6.0    # how far the front wall hangs in front of the desk face
PLATE_T  = 5.0    # desk-top plate thickness
PLATE_IN = 40.0   # plate reach onto the desk (from the wall inner face)
RIM_H    = 17.0   # retaining rim height above the plate
LIP_T    = 6.0    # under-desk lip thickness
LIP_IN   = 16.0   # lip reach under the desk
CLEAR    = 0.3    # running clearance on a nominal desk (snug, no rattle)
R        = 1.5    # edge blend radius

# ---- derived --------------------------------------------------------
x_front    = -(OVERHANG + WALL_T)         # -12
x_wall_in  = -OVERHANG                    # -6
x_plate_in = x_wall_in + PLATE_IN         # 34
x_lip_in   = x_wall_in + LIP_IN           # 10
rim_top    = PLATE_T + RIM_H              # 22
lip_top    = -DESK_T - CLEAR              # -20.3 (gap at the wall)
lip_tip_t  = lip_top - 2.4                # -22.7 (lead-in ramp, lip tip)
lip_bot    = lip_top - LIP_T              # -26.3

# ---- closed cross-section in the XZ plane ---------------------------
pts = [
    (x_lip_in,   lip_bot),      # A  lip tip, bottom
    (x_front,    lip_bot),      # B  front, bottom
    (x_front,    rim_top),      # C  front, top
    (x_wall_in,  rim_top),      # D  rim, inner top
    (x_wall_in,  PLATE_T),      # E  rim, inner bottom (plate level)
    (x_plate_in, PLATE_T),      # F  plate, back top
    (x_plate_in, 0.0),          # G  plate, back bottom
    (x_wall_in,  0.0),          # H  plate front bottom / wall at desk top
    (x_wall_in,  lip_top),      # I  wall inner face at lip
    (x_lip_in,   lip_tip_t),    # J  lip tip, top
]

body = cq.Workplane("XZ").polyline(pts).close().extrude(W / 2.0, both=True)

# blend every profile corner (all edges running along the desk edge)
body = body.edges("|Y").fillet(R)

# ---- cord drop slot through the retaining rim -----------------------
slot = (cq.Workplane("XY")
        .box(14.0, 10.0, 22.0)
        .translate(((x_front + x_wall_in) / 2.0, 0.0, rim_top - 5.0)))
result = body.cut(slot).clean()