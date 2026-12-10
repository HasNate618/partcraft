import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
# Assumed iron: ~190 long overall, tip 25, barrel to ~65, handle ~65..190, handle dia 18..22
BASE_T   = 6.0
BASE_X0  = -75.0          # back edge
BASE_X1  =  88.0          # front edge
BASE_HY  =  38.0          # half width

WALL_T   = 7.0            # cradle wall thickness (along X)
FRONT_X  = 0.0            # front cradle seat plane
REAR_X   = -60.0          # rear cradle seat plane
SEAT_R   = 11.0           # seat radius -> accepts handle dia up to 22
SEAT_Z_F = 33.0           # front seat centre height above bed
SEAT_Z_R = 41.4           # rear seat centre, 60 mm apart -> ~8 deg nose-down tilt
WALL_BOT_HY = 30.0        # cradle footprint half width
WALL_TOP_HY = 14.0        # cradle top half width
WALL_EXTRA  = 13.0        # wall height above seat centre
FUNNEL_HY   = 11.0        # funnel opening half width at wall top

# ---------------- base plate ----------------
base = (cq.Workplane("XY")
        .rect(BASE_X1 - BASE_X0, 2 * BASE_HY)
        .extrude(BASE_T)
        .translate(((BASE_X0 + BASE_X1) / 2.0, 0, 0))
        .edges("|Z").fillet(10))

# ---------------- one cradle wall ----------------
def cradle(xc, seat_z):
    top = seat_z + WALL_EXTRA
    z0 = BASE_T - 1.0                                   # sink 1 mm into base for a solid fuse
    prof = (cq.Workplane("YZ", origin=(xc - WALL_T / 2.0, 0, 0))
            .polyline([(-WALL_BOT_HY, z0), (WALL_BOT_HY, z0),
                       (WALL_TOP_HY, top), (-WALL_TOP_HY, top)])
            .close().extrude(WALL_T))
    seat = (cq.Workplane("YZ", origin=(xc - WALL_T, 0, 0))
            .center(0, seat_z).circle(SEAT_R).extrude(WALL_T * 2.0))
    fun = (cq.Workplane("YZ", origin=(xc - WALL_T, 0, 0))
           .polyline([(0, seat_z), (FUNNEL_HY, top + 2.0), (-FUNNEL_HY, top + 2.0)])
           .close().extrude(WALL_T * 2.0))
    return prof.cut(seat).cut(fun)

stand = base.union(cradle(FRONT_X, SEAT_Z_F)).union(cradle(REAR_X, SEAT_Z_R))

# ---------------- solder catch tray under the hot tip ----------------
recess = (cq.Workplane("XY", origin=(0, 0, BASE_T - 3.0))
          .center((12 + 74) / 2.0, 0)
          .rect(62, 48)
          .extrude(4.0)
          .edges("|Z").fillet(6))
stand = stand.cut(recess)

# ---------------- cord keeper at the back ----------------
clip = (cq.Workplane("XY")
        .box(4, 26, 22, centered=(True, True, False))
        .translate((-66, 0, BASE_T - 1.0)))
slot = (cq.Workplane("XY")
        .box(6, 5, 20, centered=(True, True, False))
        .translate((-66, 0, BASE_T + 8.0)))
stand = stand.union(clip.cut(slot))

result = stand.val()