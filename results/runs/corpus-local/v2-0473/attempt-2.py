import cadquery as cq

W, D, H = 520.0, 240.0, 110.0     # overall envelope
T       = 6.0                     # panel thickness (sides, top, divider)
TOP_T   = 6.0                     # top plate thickness
SHELF_T = 5.0                     # lower shelf thickness
SHELF_Z = 40.0                    # underside of shelf above the desk
R       = 4.0                     # fillet radius

PH = H - TOP_T                    # panel height under the top = 104
hw, hd = W / 2.0, D / 2.0


def blk(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


parts = [
    blk(-hw, hw, -hd, hd, PH, H),                       # 6 mm top plate, flush with sides
    blk(-hw, -hw + T, -hd, hd, 0, PH),                  # left side panel
    blk(hw - T, hw, -hd, hd, 0, PH),                    # right side panel
    blk(-T / 2, T / 2, -hd, hd, 0, PH),                 # 6 mm middle divider -> 2 x 251 mm bays
    blk(-hw + T, hw - T, -hd, hd, SHELF_Z, SHELF_Z + SHELF_T),  # 5 mm shelf, 40 mm off the desk
]

body = parts[0]
for p in parts[1:]:
    body = body.union(p)
body = body.clean()

# 4 mm rounds on the four outer vertical corners (continuous over panels and top)
vert = body.edges("|Z").filter(
    lambda e: abs(abs(e.Center().x) - hw) < 1e-6 and abs(abs(e.Center().y) - hd) < 1e-6
)
body = vert.fillet(R)

# 4 mm round on the top perimeter
body = body.edges(">Z").fillet(R)

result = body