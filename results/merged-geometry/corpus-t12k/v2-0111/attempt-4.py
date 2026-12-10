import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
t       = 6.0    # strap thickness (sheet gauge of the bracket)
W       = 30.0   # strap / arm width (front-to-back is X, width is Y)
gap     = 42.0   # clear inside gap over the door  (fits 38-42 mm doors)

xf_in, xf_out = 1.0, 7.0        # front leg, inner / outer face (door face at X=0)
xb_in, xb_out = -41.0, -47.0    # back leg, inner / outer face (door back at X=-40)
z_top   = 0.0                   # bridge underside = rests on door top
z_bridge_top = z_top + t        # 6

arm_x0   = 42.0                 # start of tip bend (inner radius centre X)
arm_top  = -64.0                # top surface of the towel arm
arm_bot  = arm_top - t          # -70
ri       = 8.0                  # inner bend radius at tip
ro       = ri + t               # 14
tip_xin  = arm_x0 + ri          # 50
tip_xout = tip_xin + t          # 56
tip_top  = -30.0                # top of the up-turned retaining lip
rf       = 6.0                  # concave fillet where arm meets front face
xb_bot   = -90.0                # bottom of back leg

def am(cx, cz, r, deg):
    a = math.radians(deg)
    return (cx + r * math.cos(a), cz + r * math.sin(a))

# ---------------- side profile, drawn in the XZ plane ----------------
p = cq.Workplane("XZ").moveTo(0.0, z_bridge_top)

# top bridge, to the rear
p = p.lineTo(-44.0, z_bridge_top)
p = p.threePointArc(am(-44.0, 3.0, 3.0, 225), (xb_out, 3.0))          # rear top corner
# back leg
p = p.lineTo(xb_out, xb_bot + 3.0)
p = p.threePointArc((xb_out + 3.0, xb_bot), (xb_in, xb_bot + 3.0))    # rounded bottom
p = p.lineTo(xb_in, -1.5)
p = p.threePointArc(am(-42.5, -1.5, 1.5, 45), (-42.5, z_top))         # relief into bridge
# bridge underside (sits on the door top)
p = p.lineTo(2.5, z_top)
p = p.threePointArc(am(2.5, -1.5, 1.5, 135), (xf_in, -1.5))
# front leg, inner face
p = p.lineTo(xf_in, arm_bot + 2.0)
p = p.threePointArc(am(3.0, arm_bot + 2.0, 2.0, 225), (3.0, arm_bot))
# underside of towel arm
p = p.lineTo(arm_x0, arm_bot)
p = p.threePointArc(am(arm_x0, arm_top + ri, ro, -45), (tip_xout, arm_top + ri))
# up-turned retaining lip
p = p.lineTo(tip_xout, tip_top)
p = p.threePointArc((tip_xin + 3.0, tip_top + 3.0), (tip_xin, tip_top))
p = p.lineTo(tip_xin, arm_top + ri)
p = p.threePointArc(am(arm_x0, arm_top + ri, ri, 315), (arm_x0, arm_top))
# top surface of towel arm
p = p.lineTo(13.0, arm_top)
p = p.threePointArc(am(13.0, arm_top + rf, rf, 225), (xf_out, arm_top + rf))
# front leg, outer face, up to the bridge
p = p.lineTo(xf_out, 3.0)
p = p.threePointArc(am(4.0, 3.0, 3.0, -45), (4.0, z_bridge_top))
p = p.close()

body = p.extrude(W / 2.0, both=True)

# ---------------- lightening window in the back plate ----------------
# back plate is 6 mm thick in X, 30 mm wide in Y: cut an oval through X
win = (
    cq.Workplane(cq.Plane(origin=((xb_in + xb_out) / 2.0, 0, 0),
                          xDir=(0, 1, 0), normal=(1, 0, 0)))
    .center(0.0, -48.0)
    .slot2D(44.0, 18.0, angle=90)
    .extrude(8.0, both=True)
)
def pad_pocket(x_face, normal, z_c, length):
    """Shallow strip recess sunk into a door-facing face for a felt pad."""
    xdir = (0, 1, 0) if normal > 0 else (0, -1, 0)
    return (
        cq.Workplane(cq.Plane(origin=(x_face, 0, 0), xDir=xdir,
                              normal=(normal, 0, 0)))
        .center(0.0, z_c)
        .slot2D(length, 16.0, angle=90)
        .extrude(1.2)
    )

pads = pad_pocket(xf_in, +1, -34.0, 40.0)      # front leg, against door front
pads = pads.union(pad_pocket(xb_in, -1, -78.0, 12.0))  # back plate, door back

result = body.cut(win).cut(pads)