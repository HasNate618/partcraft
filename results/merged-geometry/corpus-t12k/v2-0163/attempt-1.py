import cadquery as cq

# ---------------------------------------------------------------
# Desk-edge cable tidy clip  (modelled in print orientation:
# spine lying flat on the build plate, U opening facing up)
#
#   X = 50 mm  : along the desk edge
#   Y = 34 mm  : across the desk thickness (jaw direction)
#   Z = 25 mm  : from spine outer face out to the arm tips
# ---------------------------------------------------------------
L       = 50.0          # length along desk edge
W       = 25.0          # overall width (spine face -> arm tips)
T       = 3.0           # body wall thickness
GAP     = 22.0          # jaw gap (desk is 20 mm)
CH_W    = 8.0           # cable channel width
CH_D    = 6.0           # cable channel depth
TOP_T   = T + CH_D      # 9 mm thick upper arm (3 mm floor + 6 mm walls)
H       = T + GAP + TOP_T   # 3 + 22 + 9 = 34 mm overall
RIB_W   = 3.0           # rib width (along Z)
RIB_H   = 1.0           # rib protrusion into the jaw

# --- outer blank -----------------------------------------------
blank = cq.Workplane("XY").box(L, H, W, centered=False)

# --- jaw slot, opens toward +Z --------------------------------
jaw = (cq.Workplane("XY").box(L, GAP, W - T, centered=False)
       .translate((0, T, T)))
result = blank.cut(jaw)

# --- cable channel in the upper face of the upper arm ---------
chan = (cq.Workplane("XY").box(L, CH_D, CH_W, centered=False)
        .translate((0, H - CH_D, T + (W - T - CH_W) / 2.0)))
result = result.cut(chan)

# --- two 3 mm grip ribs inside the jaw ------------------------
rib_z0 = T + (W - T) / 2.0 - RIB_W / 2.0      # centred in the jaw depth
rib_a = (cq.Workplane("XY").box(L, RIB_H, RIB_W, centered=False)
         .translate((0, T, rib_z0)))
rib_b = (cq.Workplane("XY").box(L, RIB_H, RIB_W, centered=False)
         .translate((0, T + GAP - RIB_H, rib_z0)))
result = result.union(rib_a).union(rib_b)

# --- lead-in chamfers on the two inner mouth edges ------------
for yc in (T, T + GAP):
    result = result.edges(
        cq.selectors.BoxSelector((-1, yc - 0.6, W - 0.6),
                                 (L + 1, yc + 0.6, W + 0.6))
    ).chamfer(1.5)

# --- small chamfer on the outer arm tips ---------------------
for yc in (0.0, H):
    result = result.edges(
        cq.selectors.BoxSelector((-1, yc - 0.6, W - 0.6),
                                 (L + 1, yc + 0.6, W + 0.6))
    ).chamfer(1.0)

result = result.clean()