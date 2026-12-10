import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H = 100.0, 70.0, 80.0     # cup outer width (X), depth (Y, away from bench), height (Z)
T, F    = 3.5, 4.0              # wall thickness, floor thickness
RO      = 12.0                  # outer vertical corner radius

GAP     = 40.0                  # bench top thickness the hook accepts
CLR     = 0.5                   # clearance on the lip contact face
LIP_T   = 5.0                   # hook lip thickness
LIP_H   = 26.0                  # how far the lip drops down the bench inner face
ARM_T   = 5.0                   # hook arm thickness

lip_face = -(GAP + CLR)         # contact face (against bench inner face)
arm_end  = lip_face - LIP_T     # outer end of the hook arm

# ---------------- cup body ----------------
cup = (cq.Workplane("XY")
       .box(W, D, H, centered=False)
       .translate((-W / 2, 0, 0))
       .edges("|Z").fillet(RO))

cavity = (cq.Workplane("XY")
          .box(W - 2 * T, D - 2 * T, H + 2, centered=False)
          .translate((-(W - 2 * T) / 2, T, F))
          .edges("|Z").fillet(RO - T))

cup = cup.cut(cavity)

# ---------------- over-the-bench hook ----------------
arm = (cq.Workplane("XY")
       .box(W, T - arm_end, ARM_T, centered=False)      # Y: arm_end .. wall top
       .translate((-W / 2, arm_end, H)))                 # sits on bench top at z = H

lip = (cq.Workplane("XY")
       .box(W, LIP_T, LIP_H + ARM_T, centered=False)
       .translate((-W / 2, arm_end, H - LIP_H)))

hook = arm.union(lip)

# round the two outer vertical corners of the hook
hook = hook.edges(cq.selectors.BoxSelector((-W / 2 - 2, arm_end - 2, -5),
                                           (W / 2 + 2, arm_end + 2, H + ARM_T + 5))
                  ).fillet(4.0)
# soften the lip's entry edge (long bottom edges only)
hook = hook.edges(cq.selectors.BoxSelector((-W / 2 - 2, arm_end - 2, H - LIP_H - 1.5),
                                           (W / 2 + 2, arm_end + LIP_T + 2, H - LIP_H + 0.5))
                  ).fillet(1.0)

result = cup.union(hook)