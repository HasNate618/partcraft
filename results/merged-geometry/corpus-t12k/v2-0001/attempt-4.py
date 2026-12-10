import cadquery as cq

ROD = 4.5
BEND_R = 14.0
Z0 = -95.0
PEG_END = -34.0

bend_prof = cq.Workplane("YZ").moveTo(PEG_END, Z0).circle(ROD)
bend = bend_prof.revolve(
    90.0,
    axisStart=cq.Vector(1.0, PEG_END, Z0 + BEND_R),
    axisEnd=cq.Vector(0.0, PEG_END, Z0 + BEND_R),
)
bb = bend.val().BoundingBox()
print("bend bbox", bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)
result = bend