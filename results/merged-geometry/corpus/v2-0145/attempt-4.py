import cadquery as cq

# ---------------- dimensions (mm) ----------------
W, D, T = 210.0, 200.0, 7.0      # tray width (X), depth (Y), base plate thickness
R       = 14.0                   # footprint corner radius
LIP_H, LIP_T = 28.0, 8.0         # tall front lip (knee side, +Y)
BACK_H, BACK_T = 8.0, 6.0        # low rear lip (body side, -Y)
SIDE_H, SIDE_T = 9.0, 6.0        # side rails (X edges)
H_MAX = 90.0                     # helper height for boolean trims

REC_DEPTH, REC_INSET, REC_R = 2.5, 10.0, 12.0   # top laptop seat recess
GW, GD, GP = 3.0, 2.0, 10.0      # underside grip V-grooves: width, depth, pitch
GX = 100.0                       # groove half-length in X

# ---------------- base plate + full-height helper ----------------
foot_sk = cq.Sketch().rect(W, D).vertices().fillet(R)
foot = cq.Workplane("XY").placeSketch(foot_sk)
plate = foot.extrude(T)
tall = foot.extrude(H_MAX)


def wall_yz(y_outer, y_inner, h):
    """Wall running along X, in the YZ plane, bull-nosed top."""
    r = abs(y_outer - y_inner) / 2.0
    top = T + h
    prof = (cq.Workplane("YZ")
            .moveTo(y_outer, 0.0)
            .lineTo(y_outer, top - r)
            .threePointArc(((y_outer + y_inner) / 2.0, top), (y_inner, top - r))
            .lineTo(y_inner, 0.0)
            .close())
    return prof.extrude(W / 2.0, both=True).intersect(tall)


def wall_xz(x_outer, x_inner, h):
    """Wall running along Y, in the XZ plane, bull-nosed top."""
    r = abs(x_outer - x_inner) / 2.0
    top = T + h
    prof = (cq.Workplane("XZ")
            .moveTo(x_outer, 0.0)
            .lineTo(x_outer, top - r)
            .threePointArc(((x_outer + x_inner) / 2.0, top), (x_inner, top - r))
            .lineTo(x_inner, 0.0)
            .close())
    return prof.extrude(D / 2.0, both=True).intersect(tall)


front_lip = wall_yz(D / 2, D / 2 - LIP_T, LIP_H)
back_lip = wall_yz(-D / 2, -D / 2 + BACK_T, BACK_H)
left_rail = wall_xz(-W / 2, -W / 2 + SIDE_T, SIDE_H)
right_rail = wall_xz(W / 2, W / 2 - SIDE_T, SIDE_H)

tray = (plate.union(front_lip).union(back_lip)
        .union(left_rail).union(right_rail))

# ---------------- recessed seat for the laptop ----------------
seat_sk = (cq.Sketch()
           .rect(W - 2 * REC_INSET, D - 2 * REC_INSET)
           .vertices().fillet(REC_R))
seat = (cq.Workplane("XY")
        .workplane(offset=T)
        .placeSketch(seat_sk)
        .extrude(REC_DEPTH))
tray = tray.cut(seat)

# ---------------- anti-slip V-grooves on the underside ----------------
grooves = []
y = -(D / 2 - 15.0)
while y <= (D / 2 - 15.0) + 1e-6:
    prof = (cq.Workplane("YZ")
            .moveTo(y - (GD + 0.5), -0.5)
            .lineTo(y + (GD + 0.5), -0.5)
            .lineTo(y, GD)
            .close())
    grooves.append(prof.extrude(GX, both=True))
    y += GP

tool = grooves[0]
for g in grooves[1:]:
    tool = tool.union(g)
tray = tray.cut(tool)

result = tray