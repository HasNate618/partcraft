import cadquery as cq

# ------------------------------------------------------------------
# Ring dish: shallow ceramic-look saucer with a central tapered post
# ------------------------------------------------------------------
R_OUT = 45.0          # outer max radius (90 mm dia)
H_RIM = 22.0          # rim height

# --- dish cross-section (r, z), revolved about Z ------------------
# interior surface, from the axis outward to the inner rim
inner = [(0.0, 11.0), (9.0, 11.15), (20.0, 11.75), (29.0, 13.2),
         (35.0, 15.5), (38.6, 18.4), (39.8, 21.2)]
# rim top, then the outer surface back down to the bottom edge
outer = [(42.6, 22.0), (44.2, 20.2), (45.0, 15.0), (44.0, 8.0),
         (41.0, 3.0), (39.6, 0.0)]

prof = (cq.Workplane("XZ")
        .moveTo(*inner[0])
        .spline(inner[1:], includeCurrent=True)
        .lineTo(*outer[0])
        .spline(outer[1:], includeCurrent=True)
        .lineTo(0.0, 0.0)
        .close())

dish = prof.revolve(360, (0, 0, 0), (0, 1, 0))

# --- shallow sump ring in the dish floor, around the post base ----
dish = dish.cut(cq.Workplane("XY").workplane(offset=10.0).circle(8.0)
                .extrude(1.2))

# --- central post: tapered, domed top ----------------------------
post = (cq.Workplane("XY").workplane(offset=9.5)
        .circle(5.0)
        .workplane(offset=3.5).circle(3.2)
        .workplane(offset=9.0).circle(2.4)
        .loft())
post = post.faces(">Z").edges().fillet(1.8)

dish = dish.union(post)

# --- drain hole in the sump --------------------------------------
dish = dish.cut(cq.Workplane("XY").workplane(offset=-1.0)
                .pushPoints([(6.0, 0.0)])
                .circle(1.5).extrude(13.0))

# --- four drainage channels in the underside ---------------------
chan = (cq.Workplane("XY").workplane(offset=-0.5)
        .rect(120.0, 8.0).extrude(2.5)
        .union(cq.Workplane("XY").workplane(offset=-0.5)
               .rect(8.0, 120.0).extrude(2.5)))
dish = dish.cut(chan)

result = dish