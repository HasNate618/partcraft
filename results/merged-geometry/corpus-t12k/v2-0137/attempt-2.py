import cadquery as cq
import math

T = 5.0        # strip thickness
W = 40.0       # strip width (across the door)
GAP = 40.0     # door gap
HX = GAP / 2 + T / 2      # 22.5  leg centreline
TOP = T / 2               # 2.5   bridge centreline height
R_TOP = 9.5
R_HOOK = 8.0


def mid(p1, p2, c):
    ux, uz = p1[0] - c[0], p1[1] - c[1]
    vx, vz = p2[0] - c[0], p2[1] - c[1]
    sx, sz = ux + vx, uz + vz
    n = math.hypot(sx, sz)
    r = math.hypot(ux, uz)
    return (c[0] + r * sx / n, c[1] + r * sz / n)


# --- centreline path in the XZ plane (x = across door, z = up) ---
pA = (-HX, -55.0)                 # bottom of back leg
pB = (-HX, TOP - R_TOP)           # start of top arc, back side
cB = (-HX + R_TOP, TOP - R_TOP)
pC = (-HX + R_TOP, TOP)           # arc tangent -> horizontal
pD = (HX - R_TOP, TOP)            # start of top arc, front side
cD = (HX - R_TOP, TOP - R_TOP)
pE = (HX, TOP - R_TOP)            # arc tangent -> vertical
pF = (HX, -22.0)                  # bottom of front leg
cF = (HX + R_HOOK, -22.0)
pG = (HX + R_HOOK, -30.0)         # arc tangent -> horizontal (+x)
pH = (40.0, -30.0)
cH = (40.0, -30.0 + R_HOOK)
pI = (48.0, -22.0)                # arc tangent -> vertical (+z)
pJ = (48.0, -14.0)                # hook tip

path = (cq.Workplane("XZ")
        .moveTo(*pA)
        .lineTo(*pB)
        .threePointArc(mid(pB, pC, cB), pC)
        .lineTo(*pD)
        .threePointArc(mid(pD, pE, cD), pE)
        .lineTo(*pF)
        .threePointArc(mid(pF, pG, cF), pG)
        .lineTo(*pH)
        .threePointArc(mid(pH, pI, cH), pI)
        .lineTo(*pJ))

profile = cq.Workplane("XY").workplane(offset=-55.0).center(-HX, 0).rect(T, W)

result = profile.sweep(path, makeSolid=True, isFrenet=False)

# soften the two exposed strip ends (hook tip and free end of the back leg)
result = (result
          .edges(cq.selectors.BoxSelector((44, -21, -15.6), (52, 21, -13.4)))
          .fillet(2.0)
          .edges(cq.selectors.BoxSelector((-26, -21, -55.6), (-19, 21, -54.4)))
          .fillet(2.0))