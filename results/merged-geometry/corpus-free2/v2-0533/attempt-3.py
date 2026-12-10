import cadquery as cq
import math

# ---- envelope (kept inside the 250 x 210 x 210 build volume) ----------
W       = 248.0   # width  (X)
D       = 204.0   # depth  (Y)
H_BACK  = 90.0    # back-edge lift (given)
ANG     = 20.0    # incline angle (given)
T_TOP   = 6.0     # top plate thickness, normal to the incline
T_WALL  = 4.0     # side wall thickness
T_RIB   = 4.0     # internal rib thickness
LIP_H   = 7.0     # front retaining lip height above the surface
LIP_D   = 6.0     # front retaining lip depth along the slope

hw = W / 2.0
hd = D / 2.0

slope = math.tan(math.radians(ANG))
H_FRONT = H_BACK - D * slope          # top-surface height at the front edge
voff    = T_TOP / math.cos(math.radians(ANG))

under_front = H_FRONT - voff
under_back  = H_BACK - voff


def ztop(y):
    """height of the inclined top surface at depth y"""
    return H_FRONT + (y + hd) * slope


# ---- inclined top plate (6 mm, measured perpendicular) -----------------
plate = (
    cq.Workplane("YZ")
    .polyline([(-hd, H_FRONT), (hd, H_BACK), (hd, under_back), (-hd, under_front)])
    .close()
    .extrude(W)
    .translate((-hw, 0, 0))
)

# ---- side wall / rib profile: sits on the bed, follows plate underside
wall_prof = [(-hd, 0.0), (hd, 0.0), (hd, under_back + 2.0), (-hd, under_front + 2.0)]

wall = cq.Workplane("YZ").polyline(wall_prof).close().extrude(T_WALL)
left_wall  = wall.translate((-hw, 0, 0))
right_wall = wall.translate((hw - T_WALL, 0, 0))

# two internal ribs -> three equal airflow openings
gap = (W - 2 * T_WALL - 2 * T_RIB) / 3.0
rib_c = hw - T_WALL - gap - T_RIB / 2.0
rib = cq.Workplane("YZ").polyline(wall_prof).close().extrude(T_RIB)
rib_l = rib.translate((-rib_c - T_RIB / 2.0, 0, 0))
rib_r = rib.translate(( rib_c - T_RIB / 2.0, 0, 0))

# ---- front retaining lip (stops the laptop sliding down the incline) ---
lip_bottom = -1.0   # sink 1 mm into the plate so the fuse is solid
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

# soften the lip edges that contact the laptop
lip_top = ztop(-hd + LIP_D) + LIP_H
sel = cq.selectors.BoxSelector(
    (-hw - 1, -hd - 1, H_FRONT + LIP_H - 1.0),
    (hw + 1, -hd + LIP_D + 1, lip_top + 1.0),
)
result = result.edges(sel).fillet(1.5)

print("incline deg:", math.degrees(math.atan(slope)))
print("front top z: %.2f  underside front/back z: %.2f / %.2f" % (H_FRONT, under_front, under_back))
print("rib centres: %.2f  gap: %.2f" % (rib_c, gap))
print("solids:", len(result.solids().vals()), "valid:", result.val().isValid())