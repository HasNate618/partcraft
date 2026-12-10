import cadquery as cq

# ------------------------------------------------------------------
# TALL BOOKEND - upright panel + deep base + two triangular gussets
# Coordinates: book-contact face on the y = 0 plane, part sits on z = 0
# ------------------------------------------------------------------
W      = 120.0    # overall width                       (X)
H      = 200.0    # panel height, tall enough for hardbacks (Z)
T      = 8.0      # panel thickness                     (Y)
D      = 140.0    # base depth, front to back           (Y)
BT     = 8.0      # base thickness                      (Z)
R_P    = 3.0      # fillet, panel vertical edges
R_BF   = 3.0      # fillet, base front corners
R_BR   = 18.0     # fillet, base rear corners
R_TOP  = 2.5      # fillet, panel top edges
G_TH   = 5.0      # gusset thickness
G_DEP  = 80.0     # gusset run back along the base
G_HGT  = 112.0    # gusset rise above the base top
G_INS  = 18.0     # gusset inset from the panel sides
EMB    = 1.0      # overlap so the booleans are unambiguous
FOOT_R = 7.0      # rubber-foot recess radius
FOOT_D = 1.6      # rubber-foot recess depth

# ---- upright panel -------------------------------------------------
panel = (
    cq.Workplane("XY")
    .box(W, T, H)
    .translate((0, T / 2.0, H / 2.0))
    .edges("|Z")
    .fillet(R_P)
)

# ---- base plate : front edge flush with the panel front ------------
base = (
    cq.Workplane("XY")
    .box(W, D, BT)
    .translate((0, D / 2.0, BT / 2.0))
)
base = base.edges("|Z").filter(lambda e: e.Center().y > D * 0.7).fillet(R_BR)
base = base.edges("|Z").filter(lambda e: e.Center().y < D * 0.3).fillet(R_BF)

# ---- triangular gussets in the panel/base corner -------------------
gusset_plane = cq.Plane(origin=(0, 0, 0), xDir=(0, 1, 0), normal=(1, 0, 0))


def make_gusset(side):
    tri = (
        cq.Workplane(gusset_plane)
        .polyline([
            (T - EMB, BT - EMB),
            (T + G_DEP, BT - EMB),
            (T - EMB, BT + G_HGT),
        ])
        .close()
        .extrude(G_TH)
    )
    x0 = (W / 2.0 - G_INS - G_TH) if side > 0 else -(W / 2.0 - G_INS)
    return tri.translate((x0, 0, 0))


part = panel.union(base).union(make_gusset(1)).union(make_gusset(-1))

# ---- non-slip foot recesses in the underside of the base -----------
feet = (
    cq.Workplane("XY")
    .pushPoints([(-40, 26), (40, 26), (-40, D - 26), (40, D - 26)])
    .circle(FOOT_R)
    .extrude(FOOT_D)
)
part = part.cut(feet)

# ---- soften the top edge -------------------------------------------
part = part.edges(">Z").fillet(R_TOP)

result = part