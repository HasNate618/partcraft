import cadquery as cq

# ---- dimensions (mm) ----
FLANGE_R, FLANGE_T = 14.0, 4.0
NECK_R_BOT, NECK_R_TOP = 11.0, 8.0
WAIST_Z = 12.0
GRIP_R, GRIP_Z = 19.0, 24.0     # grip dia 38, widest point 24 mm off the face
TOP_Z = 31.0
BOLT_D, CBORE_D, CBORE_DEPTH = 5.5, 9.4, 5.6


def is_circ(e, r, z, tol=0.05):
    bb = e.BoundingBox()
    return (abs(bb.zmin - z) < tol and abs(bb.zmax - z) < tol
            and abs(bb.xmax - r) < tol and abs(bb.xmin + r) < tol)


def fillet_circ(wp, r, z, radius):
    solid = wp.val()
    edges = [e for e in solid.Edges() if is_circ(e, r, z)]
    return cq.Workplane(obj=solid.fillet(radius, edges))


def chamfer_circ(wp, r, z, length):
    solid = wp.val()
    edges = [e for e in solid.Edges() if is_circ(e, r, z)]
    return cq.Workplane(obj=solid.chamfer(length, length, edges))


# ---- base flange ----
knob = cq.Workplane("XY").circle(FLANGE_R).extrude(FLANGE_T)

# ---- neck (slight inward taper -> waist you can hook a finger around) ----
knob = knob.union(cq.Workplane("XY").workplane(offset=FLANGE_T)
                  .circle(NECK_R_BOT)
                  .workplane(offset=WAIST_Z - FLANGE_T)
                  .circle(NECK_R_TOP).loft(combine=False))

# ---- grip underside flare, ~47 deg from horizontal (self supporting) ----
knob = knob.union(cq.Workplane("XY").workplane(offset=WAIST_Z)
                  .circle(NECK_R_TOP)
                  .workplane(offset=GRIP_Z - WAIST_Z)
                  .circle(GRIP_R).loft(combine=False))

# ---- grip rim band ----
knob = knob.union(cq.Workplane("XY").workplane(offset=GRIP_Z)
                  .circle(GRIP_R).extrude(TOP_Z - GRIP_Z))

# ---- soften edges (each is a single circular edge) ----
knob = fillet_circ(knob, FLANGE_R, FLANGE_T, 1.5)      # flange top outer
knob = fillet_circ(knob, NECK_R_BOT, FLANGE_T, 1.0)    # flange / neck (concave)
knob = fillet_circ(knob, NECK_R_TOP, WAIST_Z, 2.0)     # waist
knob = fillet_circ(knob, GRIP_R, GRIP_Z, 1.5)          # widest point
knob = fillet_circ(knob, GRIP_R, TOP_Z, 5.0)           # top round-over
knob = chamfer_circ(knob, FLANGE_R, 0.0, 0.8)          # bed-contact edge

# ---- single through-bolt mounting (replaces the stripped thread) ----
knob = knob.cut(cq.Workplane("XY").workplane(offset=-1.0)
                .circle(BOLT_D / 2).extrude(TOP_Z + 2.0))
knob = knob.cut(cq.Workplane("XY").workplane(offset=TOP_Z - CBORE_DEPTH)
                .circle(CBORE_D / 2).extrude(CBORE_DEPTH + 1.5))

result = knob