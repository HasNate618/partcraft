import cadquery as cq

# ---------------- Chip-packet bag clip ----------------
# Single-piece living-hinge clip, printed flat on the bed (XY), hinge axis along Y.
# Jaw slot at the front receives the folded-over packet mouth; long rear handles
# with wide rounded grip ribs are squeezed to open the jaws -> no finger pinching.
#
# Key dimensions (mm):
#   arms 90 long x 30 wide x 3 thick, 2 mm rest gap between inner faces
#   living hinge: 1.2 thick, 2.5 bend radius, 20 wide (flexes when handles squeezed)
#   jaws: 8 teeth per arm, 0.8 high, tips 0.4 apart at rest (grips packet film)
#   jaw slot depth 13.6, entry lead-in flare, retention bump near slot root
#   handles: 4 grip ribs per arm, squeeze-stop bosses keep arms from clamping shut

L        = 90.0   # arm length from hinge tangent
W        = 30.0   # arm width
T        = 3.0    # arm thickness
GAP      = 2.0    # rest gap between inner faces
ZC       = GAP/2 + T          # hinge arc center height = 4.0
HT       = 1.2    # living hinge thickness
HR       = 2.5    # living hinge centerline bend radius
HW       = 20.0   # living hinge width
X0       = -0.8   # arm rear end (overlaps hinge arc for solid fuse)
TEETH    = 8
TB       = 2.4    # tooth base width
TH       = 0.8    # tooth height
TIPGAP   = 0.4    # gap between tooth tips at rest
SLOT_X0  = 5.0    # jaw slot root (front wall)
SLOT_X1  = 18.6   # jaw slot mouth
RIB_R    = 1.2    # handle grip rib radius
RIB_X    = [56.0, 62.0, 68.0, 74.0]
BOSS_X   = [80.0, 87.0]
BOSS_Y   = 8.0
BOSS_R   = 3.0
BOSS_H   = 0.8

def arm(zbot):
    a = (cq.Workplane("XY", origin=(0, 0, zbot))
         .moveTo((L + X0)/2, 0).rect(L - X0, W).extrude(T))
    a = a.edges("|Z").edges(">X").fillet(8.0)
    return a

def teeth(zface, up):
    t = None
    for i in range(TEETH):
        x0 = SLOT_X0 + 0.4 + i*(TB + 0.2)
        zt = zface + TH if up else zface - TH
        tri = (cq.Workplane("XZ")
               .moveTo(x0, zface).lineTo(x0 + TB, zface).lineTo(x0 + TB/2, zt)
               .close().extrude(12.0, both=True))
        t = tri if t is None else t.union(tri)
    return t

# ---- arms ----
lower = arm(0.0)
upper = arm(GAP + T)

# ---- living hinge: half annulus in XZ plane, bulging to -X ----
hinge = (cq.Workplane("XZ").moveTo(0, ZC).circle(HR + HT/2).extrude(HW/2, both=True)
         .cut(cq.Workplane("XZ").moveTo(0, ZC).circle(HR - HT/2).extrude(HW/2 + 1, both=True))
         .cut(cq.Workplane("XY").box(10, 40, 20).translate((5, 0, ZC))))

# ---- jaw teeth ----
lower = lower.union(teeth(T, True))     # on inner face z=3, pointing up
upper = upper.union(teeth(GAP + T, False))  # on inner face z=5, pointing down

# ---- jaw slot: cut a channel through both arms at the front ----
slot = (cq.Workplane("XY", origin=(0, 0, -2))
        .moveTo((SLOT_X0 + SLOT_X1)/2, 0).rect(SLOT_X1 - SLOT_X0, W + 4).extrude(12))
slot = slot.edges("|Z").edges("<X").fillet(1.5)
lower = lower.cut(slot)
upper = upper.cut(slot)

# ---- lead-in flare at slot mouth (wedge cut, wider at the outside) ----
for zc, s in ((T, 1), (GAP + T, -1)):
    flare = (cq.Workplane("XZ")
             .moveTo(SLOT_X1 - 1.5, zc).lineTo(SLOT_X1 + 0.5, zc).lineTo(SLOT_X1 + 0.5, zc + s*1.2)
             .close().extrude(16.0, both=True))
    lower = lower.cut(flare) if s > 0 else upper.cut(flare)

# ---- retention bump near slot root (grips the folded film) ----
bump_l = (cq.Workplane("XZ").moveTo(SLOT_X0 + 2.2, T).circle(0.5).extrude(12.0, both=True))
bump_u = (cq.Workplane("XZ").moveTo(SLOT_X0 + 2.2, GAP + T).circle(0.5).extrude(12.0, both=True))
lower = lower.union(bump_l)
upper = upper.union(bump_u)

# ---- handle grip ribs (outer faces, rounded, wide) ----
for x in RIB_X:
    lower = lower.union(cq.Workplane("XZ").moveTo(x, 0).circle(RIB_R).extrude(13.0, both=True))
    upper = upper.union(cq.Workplane("XZ").moveTo(x, GAP + T*2).circle(RIB_R).extrude(13.0, both=True))

# ---- squeeze-stop bosses on inner handle faces (arms can't clamp shut) ----
for x in BOSS_X:
    for y in (BOSS_Y, -BOSS_Y):
        lower = lower.union(cq.Workplane("XY", origin=(x, y, T)).circle(BOSS_R).extrude(BOSS_H))
        upper = upper.union(cq.Workplane("XY", origin=(x, y, GAP + T - BOSS_H)).circle(BOSS_R).extrude(BOSS_H))

result = lower.union(upper).union(hinge)
print("valid:", result.val().isValid(), "solids:", len(result.solids().vals()))