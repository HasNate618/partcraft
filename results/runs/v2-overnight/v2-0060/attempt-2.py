import cadquery as cq

# Two-bolt saddle pipe clamp for 28 mm OD conduit
# Base plate: 70 (X) x 40 (Y) x 12 (Z) mm, bolt holes 6.5 mm on 50 mm centres
# Pipe axis along Y at x=0, bore centreline z=18 (set by saddle groove depth)
# Saddle groove radius 17 = pipe radius 14 + 3 mm clearance all round
# Strap: 10 mm thick arch; inner face hugs pipe at R17 (3 mm clearance),
# inner crown rises 20 mm above bore centreline (flat crown z=38),
# outer crown 10 mm above that (z=48). Legs land on plate at x=+/-25..30
# so the 6.5 mm bolt holes pass clear through the legs and plate.

plate_l, plate_w, plate_t = 70.0, 40.0, 12.0
hole_d, hole_pitch = 6.5, 50.0
pipe_r = 14.0
clr = 3.0
saddle_r = pipe_r + clr          # 17
zc = 18.0                        # bore centreline height
groove_cz = zc + (saddle_r - pipe_r)   # 21, groove centre
strap_t = 10.0
inner_crown = zc + 20.0          # 38, strap inner crown
outer_crown = inner_crown + strap_t    # 48, strap outer crown
leg_x = 25.0                     # leg inner face (bolt hole centreline)
leg_out = 30.0                   # leg outer face

# Base plate
result = cq.Workplane("XY").box(plate_l, plate_w, plate_t, centered=(True, True, False))

# Saddle groove: R17 cylinder along Y, cut from plate top
groove = (cq.Workplane("XZ")
          .moveTo(0, groove_cz).circle(saddle_r)
          .extrude(plate_w, both=True))
result = result.cut(groove)

# Strap: outer arch (R27 about bore axis + raised crown block),
# minus inner cavity (R17 about bore axis + raised inner crown block)
outer_arch = (cq.Workplane("XZ").moveTo(0, zc).circle(saddle_r + strap_t)
              .extrude(plate_w, both=True))
crown_block = (cq.Workplane("XY")
               .box(2 * saddle_r, plate_w, outer_crown - zc, centered=(True, True, False))
               .translate((0, 0, zc)))
legs = (cq.Workplane("XY")
        .box(leg_out - leg_x, plate_w, outer_crown - plate_t, centered=(False, True, False))
        .translate((leg_x, 0, plate_t)))
legs = legs.union(legs.mirror("YZ"))
strap = outer_arch.union(crown_block).union(legs)

inner_cav = (cq.Workplane("XZ").moveTo(0, zc).circle(saddle_r)
             .extrude(plate_w, both=True))
inner_cav = inner_cav.union(
    cq.Workplane("XY")
    .box(2 * saddle_r, plate_w, inner_crown - zc, centered=(True, True, False))
    .translate((0, 0, zc)))
strap = strap.cut(inner_cav)
strap = strap.intersect(cq.Workplane("XY").box(plate_l, plate_w, 60, centered=(True, True, False)))

result = result.union(strap)

# Bolt holes through legs and plate
result = (result.faces(">Z").workplane(origin=(0, 0, 0))
          .pushPoints([(hole_pitch / 2, 0), (-hole_pitch / 2, 0)])
          .hole(hole_d))

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen, result.val().BoundingBox().ylen, result.val().BoundingBox().zlen)