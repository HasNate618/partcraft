import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H = 248.0, 206.0, 110.0     # overall width / depth / height
TOP_T, LEG_T = 14.0, 15.0         # platform thickness, leg thickness
CORNER = 10.0                     # plan corner radius of platform
RF, RB = 28.0, 12.0               # leg bottom fillets (front / back)
LEG_H = H - TOP_T                 # clear height under the platform
K = 0.292893                      # 1 - cos(45)

# ---------------- platform ----------------
top = (cq.Workplane("XY")
       .box(W, D, TOP_T, centered=(True, True, False))
       .edges("|Z").fillet(CORNER)
       .translate((0, 0, LEG_H)))

# cable pass-through notch in the back edge
notch = (cq.Workplane("XY")
         .box(60.0, 30.0, TOP_T + 6.0, centered=(True, True, False))
         .edges("|Z").fillet(6.0)
         .translate((0, D / 2 - 5.0, LEG_H - 3.0)))
top = top.cut(notch)

# ---------------- front retaining lip ----------------
lip = (cq.Workplane("XY")
       .box(W - 2 * CORNER - 12.0, 6.0, 6.0, centered=(True, True, False))
       .translate((0, -D / 2 + 3.0, H)))
lip = lip.faces(">Z").edges().fillet(1.5)

# ---------------- side legs ----------------
def leg_solid():
    return (cq.Workplane("YZ")
            .moveTo(-D / 2, LEG_H)                    # top of front face
            .lineTo(-D / 2, RF)                       # down the front face
            .threePointArc((-D / 2 + RF * K, RF * K), (-D / 2 + RF, 0.0))
            .lineTo(D / 2 - RB, 0.0)                  # along the floor
            .threePointArc((D / 2 - RB * K, RB * K), (D / 2, RB))
            .lineTo(D / 2, LEG_H)                     # up the back face
            .close()                                  # across the top
            .extrude(LEG_T)
            .edges("|Z").fillet(4.0))

leg_l = leg_solid().translate((-W / 2, 0, 0))
leg_r = leg_solid().translate((W / 2 - LEG_T, 0, 0))

# ---------------- assemble ----------------
result = top.union(lip).union(leg_l).union(leg_r)

n = len(result.solids().vals())
print("solids:", n)
print("volume:", result.val().Volume())