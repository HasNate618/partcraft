import cadquery as cq

# ---------------- Chip-packet bag clip (single-piece living hinge) ----------------
# Printed flat on the bed (XY plane), hinge bend axis along Y.
# One continuous arm plate runs from the jaw tip (front, -X) to the handles (+X).
# The living hinge sits mid-length: squeezing the wide ribbed handles rotates the
# arms about the hinge so the front jaws open ~3 mm to accept the folded packet
# mouth; release and the hinge springs the toothed jaws shut on the film.
# Fingers only ever contact the wide rounded ribs on the outer faces, and stop
# bosses on the inner faces prevent the arms clamping shut -> no finger pinching.
#
# Dimensions (mm): arms 115 long x 30 wide x 3 thick, 2 mm rest gap,
# hinge 1.2 thick / 2.5 bend radius / 20 wide, 7 teeth per jaw (0.8 high,
# 0.4 tip gap), jaw slot depth ~20, grip ribs r1.2, squeeze stops 0.8 high.

L_FRONT  = -25.0  # jaw tip
L_REAR   = 90.0   # handle end
W        = 30.0
T        = 3.0
GAP      = 2.0
ZC       = GAP/2 + T          # hinge arc centre height = 4.0
HT       = 1.2
HR       = 2.5
HW       = 20.0
TEETH    = 7
TB       = 2.4
TH       = 0.8
RIB_R    = 1.2
RIB_X    = [56.0, 62.0, 68.0, 74.0]
BOSS_X   = [80.0, 87.0]
BOSS_Y   = 8.0
BOSS_R   = 3.0
BOSS_H   = 0.8

def arm(zbot):
    a = (cq.Workplane("XY", origin=(0, 0, zbot))
         .moveTo((L_REAR + L_FRONT)/2, 0).rect(L_REAR - L_FRONT, W).extrude(T))
    a = a.edges("|Z").edges("<X").fillet(8.0)
    return a

def teeth(zface, up):
    t = None
    for i in range(TEETH):
        x0 = -20.0 + i*(TB + 0.2)
        zt = zface + TH if up else zface - TH
        zb = zface - 0.2 if up else zface + 0.2   # embed base 0.2 into arm
        tri = (cq.Workplane("XZ")
               .moveTo(x0, zb).lineTo(x0 + TB, zb).lineTo(x0 + TB/2, zt)
               .close().extrude(12.0, both=True))
        t = tri if t is None else t.union(tri)
    return t

# ---- arms ----
lower = arm(0.0)
upper = arm(GAP + T)

# ---- living hinge: half annulus in XZ plane, bulging to +X ----
hinge = (cq.Workplane("XZ").moveTo(0, ZC).circle(HR + HT/2).extrude(HW/2, both=True)
         .cut(cq.Workplane("XZ").moveTo(0, ZC).circle(HR - HT/2).extrude(HW/2 + 1, both=True))
         .cut(cq.Workplane("XY").box(10, 40, 40).translate((-5, 0, ZC))))

# ---- jaw teeth on inner faces (bases embedded in arms) ----
lower = lower.union(teeth(T, True))
upper = upper.union(teeth(GAP + T, False))

# ---- lead-in flare: chamfer inner front corners so the folded bag slides in ----
flare_l = (cq.Workplane("XZ")
           .moveTo(L_FRONT - 1.0, T).lineTo(L_FRONT - 1.0, T - 1.4).lineTo(L_FRONT + 2.0, T)
           .close().extrude(16.0, both=True))
flare_u = (cq.Workplane("XZ")
           .moveTo(L_FRONT - 1.0, GAP + T).lineTo(L_FRONT - 1.0, GAP + T + 1.4).lineTo(L_FRONT + 2.0, GAP + T)
           .close().extrude(16.0, both=True))
lower = lower.cut(flare_l)
upper = upper.cut(flare_u)

# ---- handle grip ribs on outer faces (half-embedded cylinders) ----
for x in RIB_X:
    lower = lower.union(cq.Workplane("XZ").moveTo(x, 0).circle(RIB_R).extrude(13.0, both=True))
    upper = upper.union(cq.Workplane("XZ").moveTo(x, GAP + 2*T).circle(RIB_R).extrude(13.0, both=True))

# ---- squeeze-stop bosses on inner handle faces ----
for x in BOSS_X:
    for y in (BOSS_Y, -BOSS_Y):
        lower = lower.union(cq.Workplane("XY", origin=(x, y, T)).circle(BOSS_R).extrude(BOSS_H))
        upper = upper.union(cq.Workplane("XY", origin=(x, y, GAP + T - BOSS_H)).circle(BOSS_R).extrude(BOSS_H))

result = lower.union(upper).union(hinge)
print("valid:", result.val().isValid(), "solids:", len(result.solids().vals()))