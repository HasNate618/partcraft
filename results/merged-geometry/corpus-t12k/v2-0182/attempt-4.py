import cadquery as cq

# ---------------- parameters ----------------
W        = 80.0          # overall bracket width  (X)
GAP      = 40.0          # internal gap over the 38 mm door top (Y)
WALL     = 4.0           # wall thickness
LEG      = 60.0          # leg height below the top plate
DEPTH    = GAP + 2*WALL  # 48 overall depth
TOPZ     = LEG + WALL    # 64 overall height
SCREW_D  = 5.0           # thumbscrew hole
HOOK_GAP = 25.0          # hook centre to centre
HOOK_L   = 20.0          # forward projection
HOOK_TIP = 8.0           # upturned tip height
HOOK_W   = 10.0          # hook width (X)
HOOK_T   = 6.0           # hook bar thickness (Z)

SEL = cq.selectors.BoxSelector


# ---------------- U-channel body over the door ----------------
prof = [(0, 0), (0, TOPZ), (DEPTH, TOPZ), (DEPTH, 0),
        (DEPTH - WALL, 0), (DEPTH - WALL, LEG), (WALL, LEG), (WALL, 0)]
body = (cq.Workplane("YZ").polyline(prof).close()
        .extrude(W).translate((-W/2, 0, 0)))
body = body.edges(SEL((-W, -1, TOPZ - 1), (W, 1, TOPZ + 1))).fillet(3.0)
body = body.edges(SEL((-W, DEPTH - 1, TOPZ - 1), (W, DEPTH + 1, TOPZ + 1))).fillet(3.0)

# ---------------- one forward hook ----------------
yb      = DEPTH - WALL                # 44 : base buried 4 mm into the plate
arm_lo  = 30.0
arm_hi  = arm_lo + HOOK_T             # 36
tip_y   = DEPTH + HOOK_L              # 68
tip_z   = arm_hi + HOOK_TIP           # 44
inner_y = tip_y - HOOK_T              # 62

hp = [(yb, arm_lo), (tip_y, arm_lo), (tip_y, tip_z),
      (inner_y, tip_z), (inner_y, arm_hi), (yb, arm_hi)]
hook = (cq.Workplane("YZ").polyline(hp).close()
        .extrude(HOOK_W).translate((-HOOK_W/2, 0, 0)))
hook = hook.edges(SEL((-HOOK_W, tip_y - 1, arm_lo - 1),
                      (HOOK_W, tip_y + 1, arm_lo + 1))).fillet(4.0)     # outer bend
hook = hook.edges(SEL((-HOOK_W, inner_y - 1, arm_hi - 1),
                      (HOOK_W, inner_y + 1, arm_hi + 1))).fillet(3.0)   # inner bend
hook = hook.edges(SEL((-HOOK_W, inner_y - 1, tip_z - 1),
                      (HOOK_W, inner_y + 1, tip_z + 1))).fillet(2.5)    # tip top inner
hook = hook.edges(SEL((-HOOK_W, tip_y - 1, tip_z - 1),
                      (HOOK_W, tip_y + 1, tip_z + 1))).fillet(2.5)      # tip top outer

h1 = hook.translate((-HOOK_GAP/2, 0, 0)).val()
h2 = hook.translate(( HOOK_GAP/2, 0, 0)).val()

# ---------------- thumbscrew boss + through hole ----------------
boss_z = 10.0
boss = (cq.Workplane("XZ").workplane(offset=-(DEPTH - WALL))
        .center(0, boss_z).circle(6.0).extrude(-(WALL + 5.0)))
hole = (cq.Workplane("XZ").workplane(offset=-(DEPTH - WALL))
        .center(0, boss_z).circle(SCREW_D/2).extrude(-(WALL + 5.5)))

part_wp = cq.Workplane("XY").newObject([body.val().fuse(h1, h2, boss.val())])
# blend the hook roots into the front face (concave fillets, add material)
for xc in (-HOOK_GAP/2, HOOK_GAP/2):
    part_wp = part_wp.edges(SEL((xc - HOOK_W/2 - 1, DEPTH - 1, arm_lo - 2),
                                (xc + HOOK_W/2 + 1, DEPTH + 1, arm_hi + 2))).fillet(1.5)
part = part_wp.val().clean().cut(hole.val())

result = cq.Workplane("XY").newObject([part])