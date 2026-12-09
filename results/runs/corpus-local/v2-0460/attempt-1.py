import cadquery as cq

W, D, H = 300.0, 100.0, 120.0      # overall width (X), depth (Y), height (Z)
BT, WT = 6.0, 5.0                  # back panel thickness, wall thickness
SHELF_D, SHELF_T = 40.0, 5.0       # bottom shelf depth / thickness
LIP_H, LIP_T = 25.0, 5.0           # front lip height / thickness
RIB_H, RIB_T = 15.0, 5.0           # divider rib height / thickness
R = 10.0                           # corner radius


def slab(x0, x1, y0, y1, z0, z1):
    """Axis aligned box from (x0,y0,z0) to (x1,y1,z1)."""
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=True)
            .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)))


# --- rounded outer silhouette (front view, XZ plane), prism along +Y ---
c45 = 0.70710678 * R
sil = (cq.Workplane("XZ")
       .moveTo(0, 0)
       .lineTo(W, 0)
       .lineTo(W, H - R)
       .threePointArc((W - R + c45, H - R + c45), (W - R, H))
       .lineTo(R, H)
       .threePointArc((R - c45, H - R + c45), (0, H - R))
       .close()
       .extrude(-(D + 4)))

# --- uprights: back panel + two full-depth side walls, trimmed by silhouette ---
uprights = slab(0, W, 0, D, 0, H).cut(slab(WT, W - WT, BT, D + 6, -1, H + 1))
uprights = uprights.intersect(sil)

# --- bottom shelf (40 deep from back panel) ---
part = uprights.union(slab(0, W, 0, SHELF_D, 0, SHELF_T))

# --- front lip at the front edge of the shelf ---
part = part.union(slab(0, W, SHELF_D - LIP_T, SHELF_D, 0, LIP_H))

# --- divider ribs, 100 mm spacing, 15 mm tall above shelf ---
for cx in (100.0, 200.0):
    part = part.union(slab(cx - RIB_T / 2.0, cx + RIB_T / 2.0,
                           BT, SHELF_D, SHELF_T, SHELF_T + RIB_H))

result = part