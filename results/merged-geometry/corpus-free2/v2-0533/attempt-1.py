import cadquery as cq
import math

# ---- overall envelope -------------------------------------------------
W       = 320.0   # width  (X)
D       = 220.0   # depth  (Y)
H_FRONT = 10.0    # top-surface height at front edge
H_BACK  = 90.0    # top-surface height at back edge  -> 90 mm lift
T_TOP   = 6.0     # top plate thickness (normal to the incline)
T_WALL  = 4.0     # side wall thickness
T_RIB   = 4.0     # internal rib thickness
LIP_H   = 7.0     # front retaining lip height
LIP_D   = 6.0     # front retaining lip depth (along slope)

hw = W / 2.0
hd = D / 2.0

slope = (H_BACK - H_FRONT) / D                 # 80/220
ang   = math.degrees(math.atan(slope))         # ~19.98 deg (20 deg)
voff  = T_TOP / math.cos(math.radians(ang))    # vertical offset of underside

under_front = H_FRONT - voff
under_back  = H_BACK - voff


def ztop(y):
    """height of the inclined top surface at depth y"""
    return H_FRONT + (y + hd) * slope


# ---- inclined top plate (6 mm, perpendicular measure) -----------------
plate = (
    cq.Workplane("YZ")
    .polyline([(-hd, H_FRONT), (hd, H_BACK), (hd, under_back), (-hd, under_front)])
    .close()
    .extrude(W)
    .translate((-hw, 0, 0))
)

# ---- side wall / rib profile (sits on the bed, follows plate underside)
wall_prof = [(-hd, 0.0), (hd, 0.0), (hd, under_back + 2.0), (-hd, under_front + 2.0)]

wall = cq.Workplane("YZ").polyline(wall_prof).close().extrude(T_WALL)
left_wall  = wall.translate((-hw, 0, 0))
right_wall = wall.translate((hw - T_WALL, 0, 0))

rib = cq.Workplane("YZ").polyline(wall_prof).close().extrude(T_RIB)
rib_l = rib.translate((-52.0 - T_RIB / 2.0, 0, 0))
rib_r = rib.translate(( 52.0 - T_RIB / 2.0, 0, 0))

# ---- front retaining lip (stops the laptop sliding down the incline) --
lip_bottom = -1.0        # sink 1 mm into the plate so the fuse is solid
lip = (
    cq.Workplane("YZ")
    .polyline(
        [
            (-hd, H_FRONT + lip_bottom),
            (-hd + LIP_D, ztop(-hd + LIP_D) + lip_bottom),
            (-hd + LIP_D, ztop(-hd + LIP_D) + LIP_H),
            (-hd, H_FRONT + LIP_H),
        ]
    )
    .close()
    .extrude(W)
    .translate((-hw, 0, 0))
)

# ---- assemble ---------------------------------------------------------
result = (
    plate.union(left_wall)
    .union(right_wall)
    .union(rib_l)
    .union(rib_r)
    .union(lip)
)

print("incline angle (deg):", ang)
print("top plate underside front/back z:", under_front, under_back)
print("solids:", len(result.solids().vals()))
print("valid:", result.val().isValid())