import cadquery as cq
import math

# ---------------------------------------------------------------- parameters
ANG = math.radians(65.0)          # screen tilt back from horizontal
C, S = math.cos(ANG), math.sin(ANG)
COT = C / S

W       = 140.0                   # overall width
BY0, BY1 = -95.0, 35.0            # base plate front / rear
BT      = 6.0                     # base plate thickness
LIP_H   = 22.0                    # lip height off the print bed
LIP_D   = 10.0                    # lip thickness at the bottom
SLOT    = 18.0                    # horizontal gap lip-face -> panel-face
PT      = 5.0                     # panel thickness
PL      = 150.0                   # panel length along the slope
GUS_T   = 6.0                     # gusset thickness
RIB_T   = 4.0                     # centre rib thickness
GUS_H   = 76.0                    # gusset height measured along the slope

# ---------------------------------------------------------------- base plate
base = (cq.Workplane("XY")
        .box(W, BY1 - BY0, BT, centered=(True, True, False))
        .translate((0, (BY0 + BY1) / 2.0, 0)))

# ---------------------------------------------------------------- front lip
lip_fb = BY0 + LIP_D                       # bottom of the angled face
lip_tb = lip_fb + (LIP_H - BT) * COT       # top of the angled face
lip = (cq.Workplane("YZ")
       .polyline([(BY0, 0.0), (BY0, LIP_H), (lip_tb, LIP_H),
                  (lip_fb, BT), (BY0, BT)])
       .close()
       .extrude(W)
       .translate((-W / 2.0, 0, 0)))

# ------------------------------------------------------- inclined back panel
F0 = (lip_fb + SLOT, BT)                   # panel face bottom corner
along = lambda p, d: (p[0] + d * C, p[1] + d * S)
perp  = lambda p, d: (p[0] + d * S, p[1] - d * C)
q1 = along(F0, -2.0)                       # 2 mm sunk into the base plate
q2 = along(F0, PL)
q3 = perp(q2, PT)
q4 = perp(q1, PT)
panel = (cq.Workplane("YZ")
         .polyline([q1, q2, q3, q4]).close()
         .extrude(W)
         .translate((-W / 2.0, 0, 0)))

# ------------------------------------------------------- gussets + centre rib
apex = along(F0, GUS_H)
tri  = [(F0[0], BT - 2.0), apex, (BY1, BT - 2.0)]

def prism(pts, t, x0):
    return (cq.Workplane("YZ").polyline(pts).close()
            .extrude(t).translate((x0, 0, 0)))

gus_l = prism(tri, GUS_T,  W / 2.0 - GUS_T)
gus_r = prism(tri, GUS_T, -W / 2.0)
rib   = prism(tri, RIB_T, -RIB_T / 2.0)

# ---------------------------------------------------------------- assembly
part = base.union(lip).union(panel).union(gus_l).union(gus_r).union(rib)

# charging-cable channel through the centre of the lip
notch = (cq.Workplane("XY")
         .box(14.0, 26.0, 19.0, centered=(True, True, False))
         .translate((0, -83.0, 4.0)))
part = part.cut(notch)

# lightening pockets in the underside of the base plate (3 mm floor left)
for (x0, x1) in [(-61.0, -23.0), (-19.0, 19.0), (23.0, 61.0)]:
    for (y0, y1) in [(-58.0, -34.0), (-28.0, -4.0), (2.0, 28.0)]:
        part = part.cut(cq.Workplane("XY")
                        .box(x1 - x0, y1 - y0, 3.0, centered=(True, True, False))
                        .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, 0)))

# soften the top edges of the back panel
try:
    part = part.edges(cq.selectors.BoxSelector(
        (-W/2 - 1, q2[0] - 1, q2[1] - 1), (W/2 + 1, q3[0] + 1, q3[1] + 1))).fillet(1.5)
except Exception:
    pass

result = part