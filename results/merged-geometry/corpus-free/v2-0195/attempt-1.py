import cadquery as cq

T = 4.0

def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0)
            .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)))

# print orientation: lid-contact plate face down on the bed, all features rising in +z
# (in service the part is flipped over: plate sits on the lid, lip and hook arm hang down)

# 1. main plate - horizontal leg of the L (60 mm long envelope shared with tab)
plate = box(0, 56, 0, 25, 0, 4)

# 2. back hook arm - vertical leg of the L, 20 mm tall, 4 mm thick
arm = box(0, 4, 0, 25, 0, 20)

# 3. hook toe - clips over the handle bar (forward lip at the top of the arm)
toe = box(4, 10, 0, 25, 16, 20)

# 4. front overhang lip - 15 mm tall catch wall (front 15 mm of the part overhangs the rim)
lip = box(52, 56, 0, 25, 0, 15)

# 5. finger pull tab - 5 mm long grab tab on the front of the lip
tab = box(56, 60, 6, 19, 0, 8)

result = plate.union(arm).union(toe).union(lip).union(tab)

# soften exposed edges so the part prints and handles well
result = result.edges("|Y").chamfer(0.8)