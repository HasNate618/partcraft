import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
R = 25.0              # knob outer radius -> 50 mm diameter
H = 22.0              # overall height
RT = 6.0              # rounded top edge radius
RB = 1.5              # rounded bottom edge radius
BORE_D = 10.6         # clearance bore for M10 / 3-8" tensioner rod
NUT_AF = 17.2         # across flats of captive-nut pocket (M10 / 7-16" nut)
NUT_AC = NUT_AF / math.cos(math.radians(30.0))
POCKET_DEPTH = 11.0
KNURL_Z0 = 2.0
KNURL_Z1 = 15.5
KNURL_H = KNURL_Z1 - KNURL_Z0
KNURL_DEPTH = 1.0
KNURL_N = 24          # grooves per helix direction

S45 = math.sqrt(0.5)

# ---------------- revolved body (rounds built into the profile) ----------------
profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R - RB, 0)
    .threePointArc(
        (R - RB + RB * S45, RB - RB * S45),   # 45 deg point of bottom round
        (R, RB),
    )
    .lineTo(R, H - RT)
    .threePointArc(
        (R - RT + RT * S45, H - RT + RT * S45),   # 45 deg point of top round
        (R - RT, H),
    )
    .lineTo(0, H)
    .close()
)
body = profile.revolve(360.0, (0, 0, 0), (0, 0, 1))

# ---------------- through bore + captive nut pocket ----------------
bore = cq.Solid.makeCylinder(BORE_D / 2.0, 3.0 * H, (0, 0, H), (0, 0, -1))
pocket = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .polygon(6, NUT_AC)
    .extrude(POCKET_DEPTH + 1.0)
)
body = body.cut(bore).cut(pocket)

base = body.val()
vol0 = base.Volume()


# ---------------- knurl cutters ----------------
def helical_cutters():
    """Diamond knurl: two families of 45 deg helical V grooves."""
    pitch = 2.0 * math.pi * R          # 45 deg helix
    path = cq.Wire.makeHelix(pitch, KNURL_H, R,
                             center=(0, 0, KNURL_Z0), dir=(0, 0, 1))
    prof = (
        cq.Workplane("XZ", origin=(0, 0, KNURL_Z0))
        .moveTo(R - KNURL_DEPTH, -0.55)
        .lineTo(R - KNURL_DEPTH, 0.55)
        .lineTo(R + 1.4, 1.9)
        .lineTo(R + 1.4, -1.9)
        .close()
    )
    rib = prof.sweep(path, isFrenet=True).val()
    rib_l = rib.mirror("XZ")
    out = []
    for i in range(KNURL_N):
        a = 360.0 * i / KNURL_N
        out.append(rib.rotate((0, 0, 0), (0, 0, 1), a))
        out.append(rib_l.rotate((0, 0, 0), (0, 0, 1), a))
    return out


def straight_cutters():
    """Fallback: straight fluted knurl."""
    out = []
    n = 28
    for i in range(n):
        t = (
            cq.Workplane("XY")
            .workplane(offset=KNURL_Z0)
            .moveTo(R - KNURL_DEPTH, 0.0)
            .lineTo(R + 1.6, 1.9)
            .lineTo(R + 1.6, -1.9)
            .close()
            .extrude(KNURL_H)
        )
        out.append(t.val().rotate((0, 0, 0), (0, 0, 1), 360.0 * i / n))
    return out


knurled = None
for maker in (helical_cutters, straight_cutters):
    try:
        cutters = maker()
        cand = base.cut(cq.Compound.makeCompound(cutters))
        if cand.Volume() > 0.75 * vol0 and len(cand.Solids()) == 1:
            knurled = cand
            break
    except Exception:
        knurled = None

if knurled is None:
    knurled = base

result = cq.Workplane().add(knurled)