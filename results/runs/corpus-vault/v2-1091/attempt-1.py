import cadquery as cq
from math import tan, radians

# ---------------- parameters (mm) ----------------
PITCH   = 25.4 / 16.0      # 1.5875  (3/8-16 UNC)
R_MAJ   = 9.525 / 2.0      # 4.7625 major radius
R_BORE  = 4.00             # printed bore radius (basic minor = 3.903)
R_ROOT  = 4.90             # thread root radius (clears bolt crest)

BOSS_R  = 8.0              # boss dia 16 -> 3.24 mm wall over the thread
BOSS_H  = 12.0
TIP_X   = 22.0             # 44 mm wing span
TOP_Z   = 19.0             # overall height
ROOT_X  = 5.5              # wing root buried inside boss
W_ROOT  = 5.0              # wing thickness at root
W_TIP   = 2.5              # wing thickness at tip
Z_UNDER = 2.5              # wing underside start on boss
Z_TIP   = TOP_Z - W_TIP    # 16.5 : underside at tip -> 45 deg printable

# ---------------- boss + 3/8-16 internal thread ----------------
boss = cq.Workplane("XY").circle(BOSS_R).extrude(BOSS_H)

# helical thread groove cutter (symmetric trapezoid, 30 deg flanks)
half_base = (R_ROOT - R_BORE) * tan(radians(30.0))
z0 = -0.7
prof = (cq.Workplane("XZ")
        .moveTo(R_BORE, z0 - half_base)
        .lineTo(R_ROOT, z0 - 0.05)
        .lineTo(R_ROOT, z0 + 0.05)
        .lineTo(R_BORE, z0 + half_base)
        .close())
helix = cq.Wire.makeHelix(pitch=PITCH, height=BOSS_H + 1.4, radius=R_ROOT).translate((0, 0, z0))
groove = prof.sweep(cq.Workplane(obj=helix), isFrenet=True)

boss = boss.cut(cq.Workplane("XY").circle(R_BORE).extrude(BOSS_H))
boss = boss.cut(groove)

# ---------------- wings ----------------
# plan view: tapered blade with rounded tip
plan = (cq.Workplane("XY")
        .moveTo(ROOT_X, -W_ROOT / 2)
        .lineTo(BOSS_R, -W_ROOT / 2)
        .lineTo(TIP_X - W_TIP / 2, -W_TIP / 2)
        .threePointArc((TIP_X, 0), (TIP_X - W_TIP / 2, W_TIP / 2))
        .lineTo(BOSS_R, W_ROOT / 2)
        .lineTo(ROOT_X, W_ROOT / 2)
        .close()
        .extrude(TOP_Z + 6))

# side view: 45 deg underside, top edge rising to 19 mm at the tip
side = (cq.Workplane("XZ", origin=(0, 5, 0))
        .moveTo(ROOT_X, Z_UNDER)
        .lineTo(BOSS_R, Z_UNDER)
        .lineTo(TIP_X, Z_TIP)
        .lineTo(TIP_X, TOP_Z)
        .lineTo(BOSS_R, BOSS_H)
        .lineTo(ROOT_X, BOSS_H)
        .close()
        .extrude(10.0))

wing = plan.intersect(side)
result = boss.union(wing).union(wing.mirror("YZ"))