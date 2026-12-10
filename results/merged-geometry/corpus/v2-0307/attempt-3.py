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


class CircleAt(cq.selectors.Selector):
    """Selects the full circular edge of a given radius lying at height z."""

    def __init__(self, radius, z, tol=0.05):
        self.radius = radius
        self.z = z
        self.tol = tol

    def filter(self, objectList):
        found = []
        for e in objectList:
            if e.geomType() != "CIRCLE":
                continue
            bb = e.BoundingBox()
            if (abs(bb.zmin - self.z) < self.tol and abs(bb.zmax - self.z) < self.tol
                    and abs(bb.xmax - self.radius) < self.tol
                    and abs(bb.xmin + self.radius) < self.tol):
                found.append(e)
        return found


# soften the base edge so the dish does not scratch / rock
dish = dish.edges(CircleAt(33.0, 0.0)).fillet(2.0)
# smooth, strong transition where the peg grows out of the floor
dish = dish.edges(CircleAt(6.0, 3.6)).fillet(2.0)
# rounded rim for comfort
dish = dish.edges(CircleAt(37.6, 14.0)).fillet(1.0)
dish = dish.edges(CircleAt(34.4, 14.0)).fillet(1.0)

result = dish