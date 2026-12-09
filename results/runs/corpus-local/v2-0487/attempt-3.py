import cadquery as cq

# ---------------- parameters (mm) ----------------
D      = 200.0   # depth, front to back
W      = 210.0   # overall width (fits a standard 220 mm bed)
FIN_T  = 6.0     # side fin (rail) thickness
HF     = 18.0    # rail height at the front
HB     = 68.0    # rail height at the back  -> atan(50/200) = 14 deg tilt
LIP_T  = 10.0    # front lip thickness (depth)
LIP_H  = 12.0    # lip rise above the front rail  -> total front height 30
RIB_T  = 12.0    # rear rib thickness
RIB_H  = 22.0    # rear rib height

# ---------------- side profile (X = depth, Z = height) ----------------
prof = [(0, 0), (D, 0), (D, HB), (0, HF)]

def make_fin(y0):
    """Trapezoidal side rail, 6 mm thick, standing on Z=0."""
    return (cq.Workplane("XZ")
            .polyline(prof).close()
            .extrude(FIN_T)
            .translate((0, y0 + FIN_T, 0)))

part = make_fin(0.0).union(make_fin(W - FIN_T))

# ---------------- front lip (stops the laptop sliding down) ----------------
lip_prof = [(0, 0),
            (LIP_T, 0),
            (LIP_T, HF + LIP_H - 2.0),
            (LIP_T - 2.0, HF + LIP_H),
            (2.0, HF + LIP_H),
            (0, HF + LIP_H - 2.0)]
lip = (cq.Workplane("XZ")
       .polyline(lip_prof).close()
       .extrude(W)
       .translate((0, W, 0)))
part = part.union(lip)

# ---------------- rear rib (keeps the rails parallel, leaves air gap) ------
rib = (cq.Workplane("XY")
       .box(RIB_T, W, RIB_H, centered=False)
       .translate((D - RIB_T, 0, 0)))
part = part.union(rib)

# ---------------- soften the slanted rail edges the laptop rests on -------
_sol = part.val()
_sols = _sol.Solids()
if len(_sols) == 1:
    _sol = _sols[0]
_sel = [e for e in _sol.Edges()
        if abs(e.tangentAt(0.5).y) < 0.02 and 0.10 < abs(e.tangentAt(0.5).z) < 0.60]
if _sel:
    part = cq.Workplane("XY").add(_sol.fillet(1.5, _sel))

# ---------------- lightening holes through each fin ----------------
for y0 in (0.0, W - FIN_T):
    for (hx, hz) in ((105.0, 24.0), (155.0, 36.0)):
        cutter = (cq.Workplane("XZ")
                  .moveTo(hx, hz).circle(13.0)
                  .extrude(FIN_T + 4.0, both=True)
                  .translate((0, y0 + FIN_T / 2.0, 0)))
        part = part.cut(cutter)

result = part