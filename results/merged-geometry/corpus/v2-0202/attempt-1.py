import cadquery as cq

# ---------------- dimensions (mm) ----------------
H       = 70.0     # overall height
R_BOT   = 30.0     # outer radius at the base
R_TOP   = 41.0     # outer radius just below the lip
R_LIP   = 43.5     # outer radius of the rim lip
LIP_H   = 9.0      # height of the lip band
WALL    = 4.0      # wall thickness
FLOOR   = 6.0      # floor thickness
DRAIN_D = 9.0      # centre drainage hole
SIDE_D  = 5.5      # satellite drainage holes
SIDE_R  = 16.0     # radius the satellites sit on

slope = (R_TOP - R_BOT) / (H - LIP_H)

# ---------------- outer body ----------------
outer_pts = [(0.0, 0.0), (R_BOT, 0.0), (R_TOP, H - LIP_H), (R_LIP, H), (0.0, H)]
pot = (cq.Workplane("XZ")
       .polyline(outer_pts).close()
       .revolve(360, (0, 0, 0), (0, 1, 0)))

# ---------------- inner cavity (runs past the top for a clean cut) ----------------
r_top_in = (R_BOT - WALL) + slope * (H - FLOOR)
cav_pts = [(0.0, FLOOR), (R_BOT - WALL, FLOOR),
           (r_top_in, H), (r_top_in + slope * 6.0, H + 6.0), (0.0, H + 6.0)]
pot = pot.cut(cq.Workplane("XZ").polyline(cav_pts).close()
              .revolve(360, (0, 0, 0), (0, 1, 0)))

# ---------------- soften rim and base edge ----------------
pot = pot.faces(">Z").edges().fillet(1.5)
pot = pot.faces("<Z").edges().chamfer(1.0)

# ---------------- drainage ----------------
pot = pot.cut(cq.Workplane("XY").circle(DRAIN_D / 2).extrude(FLOOR + 4))
for i in range(3):
    pot = pot.cut(cq.Workplane("XY")
                  .center(SIDE_R, 0)
                  .circle(SIDE_D / 2)
                  .extrude(FLOOR + 4)
                  .rotate((0, 0, 0), (0, 0, 1), 120 * i))

result = pot