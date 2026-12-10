import cadquery as cq

# ---------------- parameters (mm) ----------------
T       = 3.0     # jaw plate thickness
W       = 18.0    # clip width
A_END   = 75.0    # jaw A outer end
B_END   = 77.5    # jaw B outer end (runs past A so its hook can wrap A)
H       = 1.5     # hinge half length
RIB_H   = 0.8
RIB_W   = 1.0

# ---------------- the two jaws (printed flat, both on the bed) ----------------
jawA = (cq.Workplane("XY")
        .center((H + A_END) / 2.0, 0)
        .rect(A_END - H, W)
        .extrude(T))

jawB = (cq.Workplane("XY")
        .center(-(H + B_END) / 2.0, 0)
        .rect(B_END - H, W)
        .extrude(T))

# ---------------- living hinge: thin bridge joining the two top faces ----------------
hinge = (cq.Workplane("XY")
         .workplane(offset=T - 0.4)
         .center(0, 0)
         .rect(2 * H + 1.0, 14.0)      # overlaps 0.5 into each jaw for a clean fuse
         .extrude(0.4))

part = jawA.union(jawB).union(hinge)

# ---------------- grip ribs (on the faces that become the inside when folded) ----------------
for x in (45.0, 51.0, 57.0, 63.0, 69.0):
    part = part.union(cq.Workplane("XY").workplane(offset=T - 0.5)
                      .center(x, 0).rect(RIB_W, 16.0).extrude(0.5 + RIB_H))
for x in (-48.0, -54.0, -60.0, -66.0, -72.0):
    part = part.union(cq.Workplane("XY").workplane(offset=T - 0.5)
                      .center(x, 0).rect(RIB_W, 16.0).extrude(0.5 + RIB_H))

# ---------------- snap hook at the end of jaw B ----------------
# modelled as the printed (open) shape: a flexure wall rising off jaw B's top face
# with a barb that, once the clip is folded 180 deg, reaches under jaw A's end.
hook_pts = [(-77.4, 2.5),
            (-75.0, 2.5),
            (-75.0, 7.2),
            (-73.5, 7.2),
            (-73.0, 7.7),
            (-73.0, 8.6),
            (-77.4, 8.6)]

hook = (cq.Workplane("XZ")
        .polyline(hook_pts).close()
        .extrude(6.0, both=True))

part = part.union(hook)

# ---------------- tidy the print footprint ----------------
result = part.clean()