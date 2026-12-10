import cadquery as cq

# ---------------- parameters (mm) ----------------
BASE_D, BASE_T = 120.0, 10.0        # round base: diameter / thickness
POST_D = 16.0                       # vertical post diameter
TOTAL_H = 280.0                     # overall height (base bottom -> saddle rim)
SADDLE_L = 90.0                     # saddle width (along Y)
R_IN, WALL = 25.0, 5.0              # cradle curve radius / wall thickness
R_OUT = R_IN + WALL                 # 30
RIM_H = 10.0                        # rim height above the saddle axis
AXIS_Z = TOTAL_H - RIM_H            # 270

HOOK_Z = 160.0                      # cable hook height above base
HOOK_R = 3.5
HOOK_OUT = 15.0                     # hook projection beyond post surface
R_BEND = 6.0

# ---------------- base + post ----------------
part = (cq.Workplane("XY")
        .circle(BASE_D / 2.0).extrude(BASE_T)
        .faces(">Z").workplane()
        .circle(POST_D / 2.0).extrude(AXIS_Z - BASE_T))

# ---------------- curved top saddle (half-pipe shell) ----------------
outer = cq.Workplane(obj=cq.Solid.makeCylinder(
    R_OUT, SADDLE_L, cq.Vector(0, -SADDLE_L / 2.0, AXIS_Z), cq.Vector(0, 1, 0)))
inner = cq.Workplane(obj=cq.Solid.makeCylinder(
    R_IN, SADDLE_L + 40.0,
    cq.Vector(0, -(SADDLE_L + 40.0) / 2.0, AXIS_Z), cq.Vector(0, 1, 0)))
top_cut = (cq.Workplane("XY", origin=(0, 0, AXIS_Z + RIM_H))
           .box(400, 400, 200, centered=(True, True, False)))
part = part.union(outer.cut(inner).cut(top_cut))

# ---------------- cable hook on the back of the post (-Y) ----------------
tip_y = -(POST_D / 2.0 + HOOK_OUT - HOOK_R)      # -19.5
bend_y = tip_y + R_BEND                          # -13.5
arm = cq.Workplane(obj=cq.Solid.makeCylinder(
    HOOK_R, abs(bend_y) - 4.0, cq.Vector(0, -4.0, HOOK_Z), cq.Vector(0, -1, 0)))
bend = cq.Workplane(obj=cq.Solid.makeTorus(
    R_BEND, HOOK_R, cq.Vector(0, bend_y, HOOK_Z + R_BEND), cq.Vector(1, 0, 0)))
bend = bend.intersect(cq.Workplane("XY", origin=(0, bend_y - 200.0, HOOK_Z + R_BEND))
                      .box(400, 200, 200, centered=(True, False, False)))
tip = cq.Workplane(obj=cq.Solid.makeCylinder(
    HOOK_R, 8.0, cq.Vector(0, tip_y, HOOK_Z + R_BEND), cq.Vector(0, 0, 1)))
cap = cq.Workplane(obj=cq.Solid.makeSphere(
    HOOK_R, cq.Vector(0, tip_y, HOOK_Z + R_BEND + 8.0)))
part = part.union(arm).union(bend).union(tip).union(cap)

# ---------------- fillets ----------------
part = part.edges(cq.selectors.BoxSelector((-9, -9, 9.7), (9, 9, 10.3), boundingbox=True)).fillet(3.0)
part = part.edges(cq.selectors.BoxSelector((-9, -9, 239.3), (9, 9, 242.5), boundingbox=True)).fillet(3.0)

result = part