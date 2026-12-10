import cadquery as cq

# ---------------- parameters (mm) ----------------
W        = 80.0    # width along the bench edge
WALL_T   = 5.0     # wall / lip thickness
LIP_H    = 50.0    # lip height above the bench top surface
SLOT     = 44.0    # nominal bench thickness the slot is sized for
PLATE_T  = 6.0     # top plate thickness
PLATE_L  = 12.0    # top plate reach onto the bench top
FLANGE_T = 8.0     # bottom flange thickness
FLANGE_L = 35.0    # bottom flange reach under the bench
TOOTH    = 0.8     # grip tooth height on the flange face
BED      = -(SLOT + FLANGE_T)   # -52 : flange underside = print bed

profile = [
    (WALL_T, BED),                     # front bottom (on the print bed)
    (WALL_T, LIP_H),                   # front face of the lip
    (WALL_T - 2.0, LIP_H),             # lip top face
    (0.0, LIP_H - 4.0),                # chamfered inner top corner
    (0.0, PLATE_T),                    # wall inner face above the top plate
    (-PLATE_L, PLATE_T),               # top plate upper face
    (-PLATE_L, PLATE_T - 1.0),         # blunt rear end of the plate
    (-(PLATE_L - 6.0), 0.0),           # ~40 deg self-supporting underside ramp
    (0.0, 0.0),                        # flat contact band on the bench top
    (0.0, -SLOT),                      # wall inner face inside the slot
    (-(FLANGE_L - 9.0), -SLOT),        # flange contact face
    (-(FLANGE_L - 3.0), -SLOT + TOOTH),# grip tooth (bites the bench underside)
    (-(FLANGE_L - 6.0), -SLOT),        # back down to the flange face
    (-(FLANGE_L - 6.0), -SLOT),        # (kept flat to the mouth)
    (-FLANGE_L, BED + 2.0),            # 45 deg lead-in at the slot mouth
    (-FLANGE_L, BED),                  # blunt rear end of the flange
]

result = (
    cq.Workplane("XZ", origin=(0, W / 2.0, 0))
    .polyline(profile)
    .close()
    .extrude(W)
)