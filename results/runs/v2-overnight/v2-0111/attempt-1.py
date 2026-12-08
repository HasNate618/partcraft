import cadquery as cq

# Button cap housing for a low-profile 6x6 mm tactile switch, panel-mount style.
# Print orientation: flange flat on the bed, plug + cap pointing up (cavity opens upward).
#
# Key dimensions (mm):
#   Flange/skirt : 22 dia x 1.6 thick  -> overlaps panel around the cutout, hides the gap
#   Plug         : 11 dia x 5 long     -> press-fit into a ~11.4 mm panel cutout
#   Cap top      : 13 dia x 2.5 tall   -> the button the user presses
#   Cavity       : 6.4 sq x 4 deep     -> houses the 6x6x~2.5 low-profile switch body
#   Top wall     : 2.5 thick           -> transmits the press to the switch actuator

flange_d, flange_t = 22.0, 1.6
plug_d,  plug_len  = 11.0, 5.0
cap_d,   cap_h     = 13.0, 2.5
cav,     cav_depth = 6.4, 4.0
cone_h = 1.0  # 45-ish deg flare under the cap for printability

z_plug_top = flange_t + plug_len          # 6.6  (plug free end / cavity opening)
z_cap_top  = z_plug_top + cap_h           # 9.1

# --- base stack: flange + plug + transition cone + cap ---
body = cq.Workplane("XY").circle(flange_d / 2).extrude(flange_t)
body = body.union(
    cq.Workplane("XY", origin=(0, 0, flange_t)).circle(plug_d / 2).extrude(plug_len)
)
body = body.union(
    cq.Workplane("XY", origin=(0, 0, z_plug_top - cone_h))
    .add(cq.Solid.makeCone(plug_d / 2, cap_d / 2, cone_h))
)
body = body.union(
    cq.Workplane("XY", origin=(0, 0, z_plug_top)).circle(cap_d / 2).extrude(cap_h)
)

# --- switch cavity, opening at the plug end face ---
body = body.cut(
    cq.Workplane("XY", origin=(0, 0, z_plug_top - cav_depth))
    .rect(cav, cav)
    .extrude(cav_depth)
)

# --- edge treatments ---
def circles_at(wp, z, dia=None):
    out = []
    for e in wp.edges().vals():
        if e.geomType() != "CIRCLE":
            continue
        c = e.Center()
        if abs(c.z - z) > 1e-3 or abs(c.x) > 1e-6 or abs(c.y) > 1e-6:
            continue
        bb = e.BoundingBox()
        if dia is not None and abs(bb.xlen - dia) > 1e-3:
            continue
        out.append(e)
    return out

# round the button top edge (1.0 fillet)
body = body.newObject(circles_at(body, z_cap_top, cap_d)).fillet(1.0)
# lead-in chamfer on the plug end for easy insertion into the cutout
body = body.newObject(circles_at(body, z_plug_top, plug_d)).chamfer(0.6)
# small cosmetic chamfer on the flange bottom outer edge
body = body.newObject(circles_at(body, 0.0, flange_d)).chamfer(0.4)

result = body