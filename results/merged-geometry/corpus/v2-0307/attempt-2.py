import cadquery as cq

# ------------------------------------------------------------------
# Shallow ring dish  ~75 mm dia x 14 mm rim, with a central peg
# One revolved profile: local X = radius, local Y = height (mm)
# ------------------------------------------------------------------

# outer silhouette (bottom -> rim)
p_bot_c   = (0.0, 0.0)
p_bot_r   = (33.0, 0.0)      # flat base radius
p_wall    = (37.0, 11.0)     # outer wall, slight outward flare
p_rim_out = (37.6, 14.0)     # rim outer top edge
p_rim_in  = (34.4, 14.0)     # rim inner top edge (rim width 3.2)
p_in_wall = (32.6, 11.4)     # inner wall start

# bowl interior: arc tangent-continuous with both the wall and the floor
arc_mid   = (28.86, 8.09)
floor_r   = 24.0
floor_z   = 3.6              # 3.6 mm thick floor

# central peg for rings
peg_base_r = 6.0             # 12 mm dia at the base
peg_top_z  = 18.0
peg_top_r  = 5.2             # gentle taper
dome_mid   = (3.68, 21.68)   # spherical cap (R 5.2)
dome_apex  = (0.0, 23.2)

prof = (
    cq.Workplane("XZ")
    .moveTo(*p_bot_c)
    .lineTo(*p_bot_r)
    .lineTo(*p_wall)
    .lineTo(*p_rim_out)
    .lineTo(*p_rim_in)
    .lineTo(*p_in_wall)
    .threePointArc(arc_mid, (floor_r, floor_z))
    .lineTo(peg_base_r, floor_z)
    .lineTo(peg_top_r, peg_top_z)
    .threePointArc(dome_mid, dome_apex)
    .close()
)

dish = prof.revolve(360, (0, 0, 0), (0, 1, 0))


def circle_at(radius, z, tol=0.05):
    """Pick the full circle of given radius lying at height z."""
    def flt(e):
        if e.geomType() != "CIRCLE":
            return False
        bb = e.BoundingBox()
        return (abs(bb.zmin - z) < tol and abs(bb.zmax - z) < tol
                and abs(bb.xmax - radius) < tol and abs(bb.xmin + radius) < tol)
    return flt


# soften the base edge so the dish does not scratch / rock
dish = dish.edges(circle_at(33.0, 0.0)).fillet(2.0)
# smooth, strong transition where the peg grows out of the floor
dish = dish.edges(circle_at(6.0, 3.6)).fillet(2.0)
# rounded rim for comfort
dish = dish.edges(circle_at(37.6, 14.0)).fillet(1.0)
dish = dish.edges(circle_at(34.4, 14.0)).fillet(1.0)

result = dish