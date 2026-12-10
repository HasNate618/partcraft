import cadquery as cq


def chamfered_prism(outer, inner, z_top, z_ch=2.0):
    """Prism with a 45 deg, z_ch-tall chamfered foot (inner outline at z=0)."""
    skirt = (cq.Workplane("XY").polyline(inner).close()
             .workplane(offset=z_ch).polyline(outer).close().loft(ruled=True))
    upper = (cq.Workplane("XY").polyline(outer).close()
             .extrude(z_top - z_ch).translate((0, 0, z_ch)))
    return skirt.union(upper)


# ------------------------------------------------------------- main body 14 x 45
# 4 mm wall | 6 mm slot | 4 mm wall  (slot 12 mm deep, open at the front end)
body_outer = [(0, -11), (45, -11), (45, 3), (0, 3),
              (0, -1), (12, -1), (12, -7), (0, -7)]
body_inner = [(2, -9), (43, -9), (43, 1), (2, 1),
              (2, -3), (10, -3), (10, -5), (2, -5)]

body = chamfered_prism(body_outer, body_inner, 18.0)

# ------------------------------------------------------------- thumb tab
# 10 mm along the length, projecting 8 mm from the back face (y = 3 -> 11)
tab_outer = [(35, 3), (45, 3), (45, 11), (35, 11)]
tab_inner = [(37, 0), (43, 0), (43, 9), (37, 9)]
tab = chamfered_prism(tab_outer, tab_inner, 11.0)

# ------------------------------------------------------------- wedge top
# top face: 18 mm high at x = 15, sloping down to 6 mm at x = 45
wedge = (cq.Workplane("XZ").polyline([(-5, 26), (50, 4), (50, 32), (-5, 32)]).close()
         .extrude(17).translate((0, 5, 0)))
body = body.cut(wedge)

# tab is added after the wedge cut so it keeps its own flat top
part = body.union(tab)

result = part.val()