import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
plate_r   = 27.5      # 55 mm backplate
plate_t   = 4.0
bar_w     = 8.0       # hook body thickness (X)
bar_h     = 10.0      # arm height (Z)
rim_f     = 1.5       # rounding of the bar rims
u_bend    = 36.0      # start of the bend (centre-line)
v_c       = 8.0       # bend centre height
r_in      = 3.0       # inner bend radius
r_out     = 13.0      # outer bend radius
u_tip_in  = u_bend + r_in     # 39
u_tip_out = u_bend + r_out    # 49  -> 4 + 45 = 49  (45 mm projection)
u_tipc    = 44.0
tip_r     = 5.0
v_tipbox  = 12.0      # end of the straight part of the tip
v_tiptop  = v_tipbox + tip_r  # 17  -> 12 mm rise above the arm top (v=5)

# ---------------- hook body ----------------
# 2D J-profile drawn in the YZ plane (local u = Y, v = Z), extruded 8 mm in X
hook = (
    cq.Workplane("YZ")
    .moveTo(0, bar_h / 2.0)
    .lineTo(u_bend, bar_h / 2.0)
    .threePointArc((u_bend + r_in * math.cos(math.radians(-45)),
                    v_c + r_in * math.sin(math.radians(-45))),
                   (u_tip_in, v_c))
    .lineTo(u_tip_in, v_tipbox)
    .threePointArc((u_tipc, v_tiptop), (u_tip_out, v_tipbox))
    .lineTo(u_tip_out, v_c)
    .threePointArc((u_bend + r_out * math.cos(math.radians(-45)),
                    v_c + r_out * math.sin(math.radians(-45))),
                   (u_bend, -bar_h / 2.0))
    .lineTo(0, -bar_h / 2.0)
    .close()
    .extrude(bar_w / 2.0, both=True)
)

# round the two side rims of the bar
hook = hook.faces(">X").edges().fillet(rim_f)
hook = hook.faces("<X").edges().fillet(rim_f)

# ---------------- decorative round backplate ----------------
plate = (
    cq.Workplane("XZ")
    .circle(plate_r)
    .extrude(-plate_t)          # spans Y = 0 .. 4
)
plate = plate.faces(">Y").edges().fillet(1.5)   # soft front rim
plate = plate.faces("<Y").edges().fillet(0.6)   # small back rim

# ---------------- assembly ----------------
result = plate.union(hook)

# soften the junction between hook body and plate face
try:
    result = result.edges(
        cq.selectors.BoxSelector((-6.0, 0.4, -7.0), (6.0, 4.2, 7.0))
    ).fillet(1.2)
except Exception:
    pass

# ---------------- screw holes (3.5 mm) with 90 deg countersink ----------------
for zc in (18.0, -18.0):
    result = result.cut(
        cq.Solid.makeCylinder(1.75, 22, cq.Vector(0, -7, zc), cq.Vector(0, 1, 0))
    )
    result = result.cut(
        cq.Solid.makeCone(3.45, 1.75, 1.7, cq.Vector(0, 4.2, zc), cq.Vector(0, -1, 0))
    )

result = result.clean()