import cadquery as cq

# Baking soda box holder: open-top tray with front cutaway and retaining lip
L, W, H = 95.0, 65.0, 60.0          # overall length (X), width (Y), height (Z)
WALL, FLOOR_T = 2.0, 2.0            # wall and floor thickness
CR = 4.0                            # outer corner radius
LIP_W, LIP_H = 3.0, 3.0             # 3 mm lip: 3 mm wide, top 3 mm band
LIP_R = 1.0
FRONT_H = 20.0                      # front cutaway height


def slab(l, w, z0, h, r):
    """Rounded-rectangle prism: l x w section, from z0 up h, vertical fillets r."""
    s = cq.Workplane("XY").workplane(offset=z0).rect(l, w).extrude(h)
    if r > 0:
        s = s.edges("|Z").fillet(r)
    return s


# --- outer body -------------------------------------------------------------
outer = slab(L, W, 0.0, H, CR)

# --- inner cavity (2 mm walls, 2 mm floor, R2 inner corners) ----------------
cavity = slab(L - 2 * WALL, W - 2 * WALL, FLOOR_T, H - FLOOR_T + 5.0, CR - WALL)
body = outer.cut(cavity)

# --- 3 mm inward lip around the top rim ------------------------------------
lip_outer = slab(L, W, H - LIP_H - 1.0, LIP_H + 1.0, CR)
lip_hole = slab(L - 2 * (WALL + LIP_W), W - 2 * (WALL + LIP_W),
                H - LIP_H - 1.0, LIP_H + 3.0, LIP_R)
lip = lip_outer.cut(lip_hole)
body = body.union(lip)

# --- front cutaway (front wall + its lip removed above 20 mm) --------------
front_cut = (cq.Workplane("XY")
             .box(L + 20.0, WALL + 5.0, H - FRONT_H + 5.0)
             .translate((0.0, -(W / 2.0) - 2.5 + WALL / 2.0 + 2.5 - 4.0 + 1.5,
                         FRONT_H + (H - FRONT_H + 5.0) / 2.0)))
# y span: from -(W/2 + 5) to -(W/2 - WALL)  -> width 7, centre -34
front_cut = (cq.Workplane("XY")
             .box(L + 20.0, WALL + 5.0, H - FRONT_H + 5.0)
             .translate((0.0, -((W / 2.0 + 5.0) + (W / 2.0 - WALL)) / 2.0,
                         FRONT_H + (H - FRONT_H + 5.0) / 2.0)))

result = body.cut(front_cut).clean()