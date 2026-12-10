import cadquery as cq

# ---------------- parameters ----------------
W, D, H = 300.0, 100.0, 120.0   # overall width / depth / height
T = 5.0                          # general wall thickness
BACK_T = 6.0                     # back panel thickness
SHELF_D = 40.0                   # bottom shelf depth (front)
LIP_H = 25.0                     # front lip height
RIB_H = 15.0                     # divider rib height
RIB_PITCH = 100.0                # divider rib spacing
R_BACK = 10.0                    # rounded corners, back panel
R_FRONT = 4.0                    # rounded corners, front lip / shelf


def blk(x0, x1, y0, y1, z0, z1):
    """Axis aligned block given by two opposite corners."""
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


# ---------------- back panel (Y = 0..6, full width and height) ----------------
back = blk(0, W, 0, BACK_T, 0, H)
back = back.edges("|Y").edges(">Z").fillet(R_BACK)   # rounded top corners

# ---------------- divider ribs / side walls ----------------
# 5 mm thick, 15 mm tall, run from the back panel forward to the front lip,
# centres spaced 100 mm apart (0, 100, 200 and the closing right wall)
ribs = None
for x in (0.0, RIB_PITCH, 2 * RIB_PITCH, W - T):
    r = blk(x, x + T, BACK_T - 1.0, D - T + 1.0, 0, RIB_H)   # slight overlap
    ribs = r if ribs is None else ribs.union(r)

# ---------------- bottom shelf (40 mm deep, at the front) ----------------
shelf = blk(0, W, D - SHELF_D, D, 0, T)

# ---------------- front lip (25 mm tall, front edge of the shelf) ----------------
lip = blk(0, W, D - T, D, 0, LIP_H)

# ---------------- assemble ----------------
result = back.union(ribs).union(shelf).union(lip)
result = result.edges("|Z").edges(">Y").fillet(R_FRONT)   # rounded front corners
result = result.clean()

result = cq.Workplane("XY").add(result.val().scale(0.8))
print("bbox:", result.val().BoundingBox())