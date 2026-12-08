import cadquery as cq

# Tablet easel stand for an 11-inch tablet (~248 x 179 x 7 mm, portrait).
# Base plate 150 W x 120 D x 12 T. Backrest 200 mm long, tilted 62 deg from
# the base, with two 8 mm deep grooves cradling the tablet's side edges.
# Front ledge 90 mm long standing 22 mm proud of the base top.

# ---- base plate: X -75..75, Y 0..120, Z 0..12 ----
base = cq.Workplane("XY").box(150, 120, 12, centered=(True, False, False))

# ---- front ledge: 90 long, 8 thick, top 22 mm above base top (Z=12) ----
# sits just in front of the tablet's bottom edge to stop forward sliding
ledge = cq.Workplane("XY").box(90, 8, 26).translate((0, 18, 21))  # Y 14..22, Z 8..34

# ---- backrest built in local frame: width X, thickness Y 0..12, length Z 0..200 ----
back = cq.Workplane("XY").box(150, 12, 200, centered=(True, False, False))

# two grooves in the front face, 8 mm deep, 7 mm wide, 180 mm long,
# spaced for an 11" tablet side edges (~179 mm apart, edges at X = +/-89.5)
groove_r = cq.Workplane("XY").box(7, 9, 180).translate((90.5, 3.5, 105))
groove_l = cq.Workplane("XY").box(7, 9, 180).translate((-90.5, 3.5, 105))
back = back.cut(groove_r).cut(groove_l)

# tilt backrest so it makes 62 deg with the base, then seat it on the base
back = back.rotate((0, 0, 0), (1, 0, 0), -28)   # 90 - 62 = 28 deg tilt
back = back.translate((0, 24, 12))              # bottom edge at Y=24, on base top

result = base.union(ledge).union(back)