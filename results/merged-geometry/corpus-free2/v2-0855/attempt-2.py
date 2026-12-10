import cadquery as cq

# ---- parameters (mm) -------------------------------------------------------
LEN   = 60.0     # body length along the pipe axis (Z)
BORE  = 26.0     # 26 mm inner bore (25 mm pipe + clearance)
WALL  = 5.0      # wall thickness
RO    = BORE / 2 + WALL          # 18 mm outer radius
RI    = BORE / 2                 # 13 mm inner radius
MOUTH = 30.0     # clear width of the C opening
FLOOR = 0.0      # mouth floor (at bore equator so a 25 mm pipe drops in)

# ---- C-shaped body ---------------------------------------------------------
body = (
    cq.Workplane("XY")
    .circle(RO)
    .circle(RI)
    .extrude(LEN / 2, both=True)
)

# opening: 30 mm wide slot, cut down to the bore equator, mouth faces +Y
mouth = (
    cq.Workplane("XY")
    .box(MOUTH, 40.0, LEN + 20.0)
    .translate((0.0, FLOOR + 20.0, 0.0))
)
body = body.cut(mouth)

# ---- cable-tie tail: 12 mm wide x 30 mm long, 5 mm hole --------------------
TT   = 6.0       # tail thickness
TW   = 12.0      # tail width (along pipe axis)
TEND = -(RO + 30.0)          # outer end of the tail (-48 mm)
TMID = (TEND + (-(RO - 4.0))) / 2.0
TLEN = abs(TEND - (-(RO - 4.0)))   # 34 mm blank (4 mm buried in the wall)

tail = (
    cq.Workplane("XY")
    .box(TT, TLEN, TW)
    .translate((0.0, TMID, 0.0))
)
part = body.union(tail)

# 5 mm hole through the tail thickness (axis tangential -> tie wraps the pipe)
tie_hole = (
    cq.Workplane("YZ")
    .circle(2.5)
    .extrude(20.0, both=True)
    .translate((0.0, TEND + 7.0, 0.0))
)
part = part.cut(tie_hole)

# soften the free end of the tail
try:
    part = part.edges("<Y").fillet(2.0)
except Exception:
    pass

# small fillet where the tail blends into the shell (stress relief)
try:
    root = part.edges(cq.selectors.BoxSelector(
        (-TT / 2 - 0.6, -(RO) - 1.2, -TW / 2 - 0.6),
        (TT / 2 + 0.6, -(RO) + 1.4, TW / 2 + 0.6)))
    part = root.fillet(1.2)
except Exception:
    pass

result = part