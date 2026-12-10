import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W, D, H = 220.0, 150.0, 200.0      # overall width / depth / height
T_SIDE, T_BACK = 8.0, 5.0          # side / back panel thickness
TILT = 12.0                        # back panel lean from vertical (deg)
R_TOP = 30.0                       # side panel top-front corner radius
SHELF_D, SHELF_T = 45.0, 8.0       # bottom shelf depth / thickness
LIP_T, LIP_H = 8.0, 20.0           # front lip thickness / height above shelf
FIL = 4.0                          # fillet radius

tr = math.radians(TILT)
dy = H * math.tan(tr)                          # back panel horizontal run
oy, oz = T_BACK * math.cos(tr), T_BACK * math.sin(tr)

def bf(z):
    """y of back-panel front face at height z"""
    return oy + (H + oz - z) * math.tan(tr)

inner = W / 2 - T_SIDE                         # 102
shelf_front = bf(SHELF_T) + SHELF_D            # front edge of shelf
lip_back = shelf_front - LIP_T
shelf_back = 44.0                              # buried inside back panel

# ---------------- side panels ----------------
sp_pts = [(dy, 0.0), (D, 0.0), (D, H - R_TOP)]
mid = (D - R_TOP + R_TOP * math.cos(math.radians(45)),
       H - R_TOP + R_TOP * math.sin(math.radians(45)))

def side_panel(x0):
    return (cq.Workplane("YZ", origin=(x0, 0, 0))
            .polyline(sp_pts)
            .threePointArc(mid, (D - R_TOP, H))
            .lineTo((0, H))
            .close()
            .extrude(T_SIDE))

side_l = side_panel(-W / 2)
side_r = side_panel(inner)

# ---------------- back panel, tilted 12 deg ----------------
bp_pts = [(0.0, H), (bf(H), H), (bf(0.0), 0.0), (dy, 0.0)]
back = (cq.Workplane("YZ", origin=(-inner, 0, 0))
        .polyline(bp_pts).close().extrude(2 * inner))

# ---------------- bottom shelf (45 deep) ----------------
shelf = (cq.Workplane("XY", origin=(0, (shelf_back + shelf_front) / 2, SHELF_T / 2))
         .box(2 * inner, shelf_front - shelf_back, SHELF_T))

# ---------------- front lip (20 tall above shelf) ----------------
lip = (cq.Workplane("XY", origin=(0, shelf_front - LIP_T / 2, (SHELF_T + LIP_H) / 2))
       .box(2 * inner, LIP_T, SHELF_T + LIP_H))

part = side_l.union(side_r).union(back).union(shelf).union(lip)

# ---------------- 4 mm fillets on the inside corners ----------------
B = cq.selectors.BoxSelector

def bx(p1, p2):
    return B(p1, p2)

sel_inner = (
    bx((-103.5, 50, 6.5), (-100.5, 78, 9.5)) +          # L shelf-top / side
    bx((100.5, 50, 6.5), (103.5, 78, 9.5)) +            # R shelf-top / side
    bx((-103.5, 80.5, 9.5), (-100.5, 85, 29)) +         # L lip-rear / side
    bx((100.5, 80.5, 9.5), (103.5, 85, 29)) +           # R lip-rear / side
    bx((-103.5, 20, 95), (-100.5, 31, 113)) +           # L back / side
    bx((100.5, 20, 95), (103.5, 31, 113)) +             # R back / side
    bx((-40, 44, 6.5), (40, 48, 9.5))                   # shelf-top / back
)
part = part.edges(sel_inner).fillet(FIL)

sel_lip_top = (
    bx((-40, 88, 26.5), (40, 94, 29.5)) +
    bx((-40, 80, 26.5), (40, 85.5, 29.5)) +
    bx((-104, 81, 26.5), (-100, 92, 29.5)) +
    bx((100, 81, 26.5), (104, 92, 29.5))
)
part = part.edges(sel_lip_top).fillet(FIL)

result = part