import cadquery as cq
from math import tan, radians

# ---------------- nominal dimensions (mm) ----------------
L, W, H = 260.0, 200.0, 15.0     # tray length, width, height
T = 1.5                          # wall and floor thickness
R = 8.0                          # outside corner radius
DRAFT_DEG = 2.0                  # wall draft
TD = tan(radians(DRAFT_DEG))     # 0.03492
DROP = H * TD                    # lateral shrink per side, top -> bottom

LIP_OUT = 10.0                   # finger lip projection past the front wall
LIP_T = 2.0                      # finger lip thickness

def rr_wire(w, l, r, z):
    """Rounded-rectangle wire, overall size w x l, corner radius r, at height z."""
    return (cq.Workplane("XY", origin=(0.0, 0.0, z))
            .rect(w - 2 * r, l - 2 * r)
            .vertices().fillet(r)
            .wire())

# ---- outer shell: 2 deg draft, widest at the open top -------------------
outer = cq.Solid.makeLoft(
    [rr_wire(L - 2 * DROP, W - 2 * DROP, R, 0.0),
     rr_wire(L, W, R, H)],
    True)

# ---- front finger lip (10 mm projection, flush with the rim) ------------
lip = (cq.Workplane("XY", origin=(0.0, -100.0, H - LIP_T))
       .rect(L - 2 * R, 20.0 - 2 * R)
       .vertices().fillet(R)
       .extrude(LIP_T))

# ---- inner cavity: parallel to the drafted walls, 1.5 wall / 1.5 floor --
cav = cq.Solid.makeLoft(
    [rr_wire(L - 2 * (H - T) * TD - 2 * T, W - 2 * (H - T) * TD - 2 * T, R - T, T),
     rr_wire(L - 2 * T + 2 * 2.0 * TD, W - 2 * T + 2 * 2.0 * TD, R - T, H + 2.0)],
    True)

part = outer.fuse(lip).cut(cav).clean()
result = cq.Workplane("XY").newObject([part])