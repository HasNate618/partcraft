import cadquery as cq

# ---------------- overall envelope (mm) ----------------
W, D, H = 520.0, 240.0, 110.0      # width (X), depth (Y), overall height (Z)

TOP_T     = 6.0     # top plate thickness
SIDE_T    = 7.0     # side panel thickness -> bays come out at exactly 250 mm
SIDE_H    = 90.0    # side panel height
DIV_T     = 6.0     # middle divider
SHELF_T   = 5.0     # shelf thickness
SHELF_Z   = 40.0    # shelf top face, 40 mm above the desk
RIB_INSET = 20.0    # riser rib set back from the front / back edges
FILLET    = 4.0     # fillet radius

HW, HD  = W / 2.0, D / 2.0
TOP_BOT = H - TOP_T          # 104 -> underside of the top plate


def box(x0, x1, y0, y1, z0, z1):
    """Axis aligned solid from two opposite corners."""
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=True)
            .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)))


# 1) top plate 520 x 240 x 6 : 4 mm corner fillets + 4 mm rounded top rim
top = box(-HW, HW, -HD, HD, TOP_BOT, H)
top = top.edges("|Z").fillet(FILLET)
top = top.faces(">Z").edges().fillet(FILLET)

# 2) side panels, 90 mm tall, 7 mm thick, full 240 mm depth,
#    4 mm round on the two outer vertical corners (2D profile -> extrude)
def side_panel(x_sign):
    x_out = x_sign * HW
    x_in = x_sign * (HW - SIDE_T)
    prof = (cq.Workplane("XY")
            .center((x_out + x_in) / 2.0, 0.0)
            .rect(SIDE_T, D)
            .vertices(">X" if x_sign > 0 else "<X")
            .fillet(FILLET))
    return prof.extrude(SIDE_H)

left  = side_panel(-1)
right = side_panel(+1)

# 3) 14 mm riser ribs on the side panels -> carry the top plate up to 110 mm
rib_l = box(-HW, -HW + SIDE_T, -HD + RIB_INSET, HD - RIB_INSET,
            SIDE_H - 1.0, TOP_BOT + 1.0)
rib_r = box(HW - SIDE_T, HW, -HD + RIB_INSET, HD - RIB_INSET,
            SIDE_H - 1.0, TOP_BOT + 1.0)

# 4) 6 mm middle divider, desk to the underside of the top plate
div = box(-DIV_T / 2, DIV_T / 2, -HD, HD, 0.0, TOP_BOT + 1.0)

# 5) 5 mm shelf in each 250 mm bay, 40 mm above the desk
shelf_l = box(-HW + SIDE_T - 2.0, -DIV_T / 2 + 1.0, -HD, HD, SHELF_Z - SHELF_T, SHELF_Z)
shelf_r = box(DIV_T / 2 - 1.0, HW - SIDE_T + 2.0, -HD, HD, SHELF_Z - SHELF_T, SHELF_Z)

# ---------------- one connected frame ----------------
frame = (top.union(left).union(right)
            .union(rib_l).union(rib_r)
            .union(div).union(shelf_l).union(shelf_r))
result = frame.clean()