"""D&D 3D-printable map tile system - single parameter surface (R8.2).

All dimensions are millimetres. Derived values are computed here and imported
everywhere else; never re-type a number in a builder. Each value carries the
one-line reason it is what it is (R2.5).
"""

# ---- grid / OpenForge-compatible envelope (docs/RESEARCH.md) -------------
GRID = 25.4               # 1 inch battle grid
TILE = 2 * GRID           # 50.8 mm = 2x2 OpenForge footprint
BASE_H = 6.0              # OpenForge-compatible base height
TILE_GAP = 0.25           # assembled edge gap so tiles never fuse (R2.1)
WALL_T = 12.7             # 0.5 in OpenForge wall thickness
WALL_H = 25.4             # wall height above the base (1 in)
WALL_CAP = 0.8            # 45 deg top cap chamfer (printable, R1.2)
WALL_TOTAL = BASE_H + WALL_H

# ---- FROZEN SPEC (docs/OPENFORGE-SPEC.md) --------------------------------
# SPEC_VERSION names the recorded standard in checks.SPEC_FROZEN. The connector
# and envelope values below (socket, band, base/tile/wall/surface height and
# the wall locating bosses) are FROZEN for this version: changing any of them
# is a spec bump, not an implementation detail. A deliberate change bumps this
# string and records a new table in src/checks.py; any unreleased drift fails
# the build.
SPEC_VERSION = "v2"

# ---- connector: OpenForge 2.0 magnetic+flex socket (MEASURED) -------------
# The connector is a VERTICAL pocket in the 6 mm base, open at the TOP face,
# with a 1.00 mm "flex" wall between the pocket and the tile face. A magnet
# dropped in is pressed toward the face by its neighbour and the thin wall
# flexes so the two magnets meet. One socket per inch of edge, centred on each
# inch segment. Every number below is measured from the reference STL set --
# see docs/OPENFORGE-SPEC.md (the spec, not this comment, is the source of
# truth; the socket plan area is arithmetic-verified at 32.14 mm2).
# The previous design used a horizontal O5.0 x 3.0 bore; that is the older
# OpenForge convention and is NOT interchangeable with the flex socket.
SOCKET_W = 6.0            # pocket width along the edge
SOCKET_ROUND = 3.0        # half-round inner end radius (= SOCKET_W / 2)
SOCKET_DEPTH = 6.0        # 3.0 straight + 3.0 half round, inward from the wall
SOCKET_WALL = 1.0         # material between pocket and tile face (the flex wall)
SOCKET_FLOOR = 1.0        # material under the pocket: socket bottom at z = 1.0
SOCKET_PITCH = GRID       # one socket per inch segment
SOCKET_WIN_W = 1.8        # push-out window through the socket floor ...
SOCKET_WIN_L = 3.9        # ... at the face end; also frees the flex tongue
SOCKET_AREA = (SOCKET_W * (SOCKET_DEPTH - SOCKET_ROUND)
               + 3.14159265358979 * SOCKET_ROUND ** 2 / 2)   # 32.14 mm2
BASE_BAND = 13.7          # measured: a 2x2 base hollows to 23.4 (50.8 - 2*13.7)
SOCKET_COUNT_PER = 1.0 / SOCKET_PITCH                     # per mm of edge

# ---- LEGACY connector (pre-flex horizontal bore) -------------------------
# DEPRECATED. The old design drilled an O5.0 x 3.0 bore into the side face. It
# is NOT the current OpenForge connector and is NOT interchangeable with the
# flex socket above; it survives only so wall/door/prop builders that have not
# yet been split into base + surface keep building. Delete each block of users
# as they migrate (see docs/OPENFORGE-SPEC.md).
MAG_DIA = 5.0             # legacy bore diameter
MAG_DEPTH = 3.0           # legacy bore depth
MAG_R = MAG_DIA / 2
MAG_CLEAN = 1.0           # cutter over-travel past the face
MAG_Z = BASE_H / 2        # legacy bore centre height

# ---- magnet family the socket accepts ------------------------------------
# The flex socket takes the 5 mm sphere and 5x3 / 5x2 / 4x3 / 4x2 cylinders.
MAG_FAMILY = ((5.0, 3.0), (5.0, 2.0), (4.0, 3.0), (4.0, 2.0))
MAGNET_D = 4.0            # reference magnet we build around
MAGNET_H = 2.0

# ---- two-part tile: base + glued surface (OpenForge architecture) ---------
# An OpenForge tile is a 6 mm connector BASE plus a surface glued to it with CA.
# Sockets are open at the base's top face, so the surface is what closes them:
# the magnet goes in before gluing.
# 2x2 and larger bases are hollow (13.7 band round a through-well); their top
# DROPS INTO the well and rests on the frame with a rim, so it is located on
# four sides. 1-wide bases are solid, so their top is flat and glued.
# SURFACE_H is the rim height: it sets how proud a finished floor is, and it
# has to carry the decoration. Styled surfaces cut 0.8 mm mortar grooves, so
# 1.0 mm would leave 0.2 mm under them (R1.1 needs 0.6). 2.0 mm leaves 1.2 mm.
SURFACE_H = 5.0                            # rim / surface plate thickness
FLOOR_SKIRT_H = 2.0                        # how far the top drops into the well
LOCATE_CLEAR = 0.15                        # skirt-to-well clearance per side
TILE_TOTAL = BASE_H + SURFACE_H            # assembled floor height (11.0 mm)

# ---- per-floor surface heights (R2.5: named, each with its own reason) ----
# A styled floor is a SURFACE on a base; the height is how far it stands above
# the 6 mm base. SURFACE_H is the default walkable plate, not a spec: a sunken
# floor is thinner, a hewn one can rise to the same plane. Every height is
# declared here and gated against the as-built mesh (checks.py, R7.12).
FLOOR_PLAIN_H = SURFACE_H        # walkable reference: butts level with template_floor_2x2
FLOOR_CRACKED_H = SURFACE_H      # same plate as plain so a cracked tile butts level with it
FLOOR_LARGE_H = SURFACE_H        # large slabs are the same walkable plane as plain
FLOOR_MOSAIC_H = SURFACE_H       # medallion is recessed 0.8 into the same walkable plate
FLOOR_GRATE_H = 4.0              # sunken drain: the grate top sits 1.0 below a walkable floor
FLOOR_GRATE_PIT_D = 2.5          # drain pit depth below the grate top face (>= 0.6 stays solid)
FLOOR_GRATE_BAR_H = 1.2          # bar height above the pit floor (bar top 1.3 below the rim)
FLOOR_ROCK_H = 5.0               # hewn rock reaches the walkable plane (plate + plate relief)
FLOOR_ROCK_PLATE_H = 2.0         # solid plate under the rock plates (they embed 0.5, R7.13)
FLOOR_ROCK_LOW_H = 3.2           # lowest rock plate top: relief varies 1.2..3.0 above the plate
FLOOR_CARPET_H = 3.7             # rug lies in a stone margin: pile tops 1.3 below a walkable floor
FLOOR_CARPET_PLATE_H = 2.5       # stone margin the rug lies on (rug embeds 0.3 into it, R7.13)

# ---- floor grid legibility (R7.15: OUR rule, NOT the frozen connector spec) --
# The 5-ft grid is what tells a player which square a mini stands in, so every
# floor tile carries a division at each interior 25.4 mm line (and its own edge
# is the boundary). The gate samples the as-built mesh: along the line the
# surface must sit GRID_RELIEF_MIN below the standing height of the panes either
# side, for most of the line. 0.30 mm is visible at the table and is above
# R1.1's 0.6 mm printable floor only because it is a shallow *step*, not a
# free-standing feature. None of this is part of SPEC v1: it is legibility, so
# tuning it is not a spec bump.
GRID_RELIEF_MIN = 0.30    # how far below the panes a grid line must sit
GRID_SAMPLE_EDGE = 7.0    # skip this band at the edge: socket band / locating skirt
GRID_PASS_SHARE = 0.80    # share of sample points on a line that must clear the min
# The division is a MAJOR joint, not another stone joint: a 45 deg shoulder out
# of the walkable plane (no knife edge) over a flat-bottom channel twice as deep
# as the 0.8 mortar joint, so the squares read at a glance and the texture stays
# subordinate. 1.6 deep clears the deepest settled stone (0.66 of wear + tilt +
# grain) with 3.4 mm of plate still under it (R1.1).
GRID_CHANNEL_W = 0.8      # flat-bottom width of the major joint (>= 0.6, R1.1)
GRID_CHANNEL_BEVEL_W = 2.8   # 45 deg opening at the walkable plane: wider than the
                             # 1.6 mm stone-joint bevel, so the grid outranks the texture
GRID_CHANNEL_BEVEL_D = 0.30  # shoulder depth before the flat-bottom channel
GRID_CHANNEL_D = 1.6      # major joint depth below the walkable plane
GRID_BORDER_INSET = 1.6   # template floors: flat lip at the rim, then the border joint
FLOOR_CRACK_SLAB_D = 0.75  # sunken broken slab: under GRID_CHANNEL_D - GRID_RELIEF_MIN
                           # so the grid joint still reads over the broken pane
FLOOR_ROCK_JOINT_W = 2.4  # rock: the grid joint is cut straight through the plates at a
                          # common floor, wider than the Voronoi gaps so the grid outranks
                          # them; straight walls (no shoulder) so crossing joints cannot
                          # leave thin spikes between their chamfers (R1.1)
FLOOR_ROCK_JOINT_BEVEL_W = 2.4
FLOOR_ROCK_JOINT_BEVEL_D = 0.0
FLOOR_ROCK_JOINT_DROP = 0.35  # joint floor sits this far under the LOWEST rock plate
FLOOR_MOSAIC_MED_R = 15.0  # medallion recess radius (named: the checks probe it)
FLOOR_MOSAIC_MED_D = 0.8   # medallion recess depth below the walkable plane
FLOOR_MOSAIC_INLAY_DROP = 0.5  # ring and cross sit this far below the walkable
                               # plane, so the 5-ft joint reads across the medallion
FLOOR_CARPET_GRID_D = 0.6  # rug: a woven 5-ft seam in the pile (half the 1.2 pile,
                           # so no slot is cut through to the stone)

# ---- separate wall: its own base + glue-alignment locating bosses (OURS) ---
# A wall cannot carry a socket (a socket must open upward and the wall stands
# on it), so walls get their own base. Depth = wall thickness: the wall covers
# its own sockets and traps the magnets, so the wall face is flush with the
# floor edge (no gap, no ledge) and the wall adds only its own thickness.
# Joint (SPEC v2): the wall is GLUED flat onto its base. Two shallow round
# bosses (~1 mm high) stand on the base top and drop into two matching blind
# pockets in the wall's foot. No undercut, no slide, no tunnel: the wall drops
# straight down, the pockets locate it while the CA cures, and the bosses add
# glue area. Both halves print without supports (R1.2) and stack in bulk.
WALL_BASE_D = WALL_T      # 12.7: half-inch wall base (the OpenForge SW depth)
WALL_LOCATE_D = 3.0       # aligning boss diameter on the base top (>= 0.6, R1.1)
WALL_LOCATE_H = 1.0       # boss height above the base top (~1 mm divot depth)
WALL_LOCATE_CY = 3.4      # boss centre toward the wall face, clear of socket band
WALL_LOCATE_INSET = 5.0   # boss centre from each wall end (two points locate a run)
WALL_LOCATE_CLEAR = 0.2   # radial + vertical clearance per side (named, R2.1/R2.5)
WALL_LOCATE_POCKET_D = WALL_LOCATE_D + 2 * WALL_LOCATE_CLEAR      # 3.4 divot
WALL_LOCATE_POCKET_DEPTH = WALL_LOCATE_H + WALL_LOCATE_CLEAR      # 1.2 blind depth
WALL_SURFACE_H = TILE_TOTAL + WALL_H - BASE_H   # 30.4: top lands at 36.4

# ---- clearance policy for parts that slide / slot in -------------------
CLEAR = 0.3               # slip clearance per side (doors, wheels)
CLEAR_MIN = 0.1           # hard minimum verified for any sliding fit

# ---- stone surface relief (printable, R1.1) -----------------------------
# Two-level joint: a wide shallow bevel (BW x BD) plus a narrow deep groove
# (W x D). The ~45 deg step reads as a chamfered stone edge and prints clean.
MORTAR_W = 0.8            # deep groove width (>= 0.6)
MORTAR_D = 0.8            # deep groove depth
MORTAR_BEVEL_W = 1.6      # wide bevel width
MORTAR_BEVEL_D = 0.35     # shallow bevel depth
FLOOR_BEVEL_W = 2.4       # floor arris chamfer is wider: traffic rounds stone edges
FLOOR_WANDER = 0.22       # per-segment chamfer width variation (worn edges vary)
FLOOR_WANDER_SEG = 4.0    # mm segment length of the wandering chamfer
ASH_COURSE = 6.0          # ashlar course height on wall faces
CRACK_W = 0.9             # cracked-floor crack width

# ---- floor wear: settle + soften the plain flagstones (R1.1, R1.13) ------
# A flat recess cut at one depth reads as a milled rectangle. Real traffic wear
# is uneven: every stone settles a little differently, each top tips slightly
# out of level, and the arris rolls over where feet cross it. The relief derives
# from the same stone cells as the joints (R8.1); every cut stays inside the
# surface plate, which sits on the base's 6 mm connector frame.
WEAR_GRID = 1.0          # mm pitch of the wear heightfield (smooth, cheap)
WEAR_RAMP = 1.2          # mm arris chamfer: the stone stays flat, only its edge rolls
WEAR_SINK_MIN = 0.18     # shallowest settled stone (subtle, still reads)
WEAR_SINK_MAX = 0.55     # deepest settled stone (kept under the 0.8 joint)
WEAR_JITTER = 0.05       # per-stone settle scatter so no two stones match
WEAR_TILT = 0.06         # mm across a stone: slabs settle slightly out of level
WEAR_GRAIN = 0.03        # mm micro-relief so a settled top is not mirror-flat
WEAR_PATH = ((-19.0, -19.0), (19.0, 19.0))  # traffic line across the tile
WEAR_PATH_GAIN = 0.18    # extra sink for stones on the traffic line
WEAR_PATH_HALF = 9.0     # mm half-width of the traffic band
WEAR_MIN_CUT = 0.002     # keeps the relief off the nominal top (no coplanar CSG)
WEAR_SEED = 11           # deterministic settle scatter (rebuilds reproduce)

# ---- doorway: a drop-in leaf that lifts out the top (DM opens/closes) ----
# The jamb is a two-part WALL SURFACE on base_swall_2x1, so its floor datum is
# the FINISHED FLOOR plane (TILE_TOTAL), not the old one-piece base top. The
# surface carries a solid threshold sill whose top is that plane, so the leaf
# stands ON the floor (it used to sit 8 mm below the walkable surface).
# A pointed opening of constant profile physically cannot pass a same-shape leaf
# straight up, so the leaf rides in a 5.0 mm central channel between front/back
# arch plates; the pointed look is preserved and the leaf is removable upward.
DOOR_W = 30.0             # clear opening width (leaves 10.4 mm jambs)
DOOR_LEAF_T = 3.0         # door leaf thickness (body)
DOOR_LEAF_DECOR = 1.4     # raised bands/rivets proud of the body
DOOR_APEX = TILE_TOTAL + WALL_H + 1.0  # arch apex breaks through the wall top
DOOR_SPRING = DOOR_APEX - DOOR_W / 2  # 45 deg gable sides (R1.2)
# slot must clear the decorated leaf + slip clearance on both faces
DOOR_CHANNEL = DOOR_LEAF_T + DOOR_LEAF_DECOR + 2 * 0.3   # 5.0 mm
# threshold slot that captures the leaf bottom so it cannot fall out; the leaf
# stands on the sill at the floor plane and still lifts vertically out the top.
DOOR_GROOVE_DEPTH = 1.5
DOOR_GROOVE_FLOOR = TILE_TOTAL                    # 11.0: leaf bottom on the floor
DOOR_CUT_BOTTOM = DOOR_GROOVE_FLOOR + DOOR_GROOVE_DEPTH  # 12.5: opening above it
# 4.6 = decorated leaf + minimum slip; wider would leave <0.6 mm of sill
# between the slot and the jamb's outer face (R1.1).
DOOR_GROOVE_W = DOOR_LEAF_T + DOOR_LEAF_DECOR + 2 * CLEAR_MIN   # 4.6
# single-width door: 1 in wall segment, narrow opening + narrow leaf
DOOR_SINGLE_LEN = GRID    # 25.4 mm wall run
DOOR_SINGLE_W = 14.0      # clear opening width
DOOR_TAB_W = 8.0          # grab tab width above the arch
DOOR_TAB_TOP = DOOR_APEX + 4.0        # grab tab top (protrudes for fingers)

# ---- plain square window (wall surface) ---------------------------------
# A window is a wall SURFACE: the connector (locating bosses + flex sockets) is in
# base_swall_2x1, and the opening is cut in the surface. Clear size and the
# sill/head geometry are the authored ones, now measured from the finished
# floor plane the surface stands beside.
WINDOW_SQ_CLEAR = 16.0    # clear square opening (as authored)
WINDOW_SQ_SILL = 5.0      # sill height above the finished floor plane
WINDOW_SQ_HEAD = WINDOW_SQ_SILL + WINDOW_SQ_CLEAR   # 21 above the floor

# ---- frieze recess (accepts a separate accent-colour insert) -------------
FRIEZE_X = 40.0
FRIEZE_Z0 = 15.0
FRIEZE_Z1 = 19.0
FRIEZE_DEPTH = 0.8

# ---- column prop ---------------------------------------------------------
COL_PLINTH = 24.0
COL_SHAFT_R = 10.0
COL_SHAFT_H = 18.0
COL_CAP_H = 3.0

# ---- straight stair ------------------------------------------------------
STAIR_STEPS = 6
STAIR_H = 25.4            # rises one story above the base top

# ---- dais (raised vault floor) ------------------------------------------
# A raised FLOOR: the dais surface stands DAIS_H above the FINISHED FLOOR
# plane (TILE_TOTAL + DAIS_H = 23.7), on its own 6 mm connector base.
DAIS_H = 12.7             # one 0.5 in tier above the finished floor
DAIS_CHAMFER = 2.0        # 45 deg top edge
DAIS_INSET = 6.0          # rune-border groove inset from the edge
DAIS_RECESS_R = 11.0      # central token recess
DAIS_RECESS_D = 0.8

# ---- modular raised platform (new base set) ------------------------------
# The platform is a raised floor replacement: same 50.8 footprint and socket
# z as base_floor, but its surface top stands PLATFORM_H above the FINISHED
# FLOOR plane (TILE_TOTAL), not above the bed. Multiple tiles make any size.
PLATFORM_H = 12.7         # rise above the finished floor (top at TILE_TOTAL + 12.7)
PLATFORM_ROUND_R = GRID   # outer-corner fillet; keeps four straight magnet edges

# ---- bridge kit (surfaces on standard floor bases) -----------------------
# A bridge deck is a FLOOR TILE with kerbs: the span joins are the standard
# floor base's own flex sockets, so no connector is modelled here. "5 ft" and
# "10 ft" are the CLEAR DECK widths; the kerbs sit outside that so a 25 mm mini
# base still stands on the deck. Deck top = TILE_TOTAL (11.0), flush with a
# floor tile; a piece is one 5 ft grid cell, so two ends alone = 10 ft.
BRIDGE_LEN = GRID         # one 5 ft grid cell (25.4 mm) per piece
BRIDGE_W5 = GRID          # 5 ft clear deck (25.4 mm) -> base_floor_small
BRIDGE_W10 = TILE         # 10 ft clear deck (50.8 mm) -> base_floor_half
BRIDGE_CURB_W = 1.6       # kerb thickness outside the clear deck (overhangs base)
BRIDGE_CURB_H = 2.6       # kerb height above the deck
BRIDGE_CHAMFER = 0.4      # 45 deg kerb/pier top chamfer
BRIDGE_PIER_LEN = 3.0     # raised end pier length along the span
BRIDGE_PIER_H = 6.0       # end pier height above the deck
BRIDGE_WING = 4.0         # splayed abutment wing, outward at the shore
BRIDGE_WING_LEN = 3.0     # wing length back from the shore face

# ---- round vault door ----------------------------------------------------
# The frame is a wall SURFACE on base_swall_2x1 and its STL prints lying on its
# back (PRINT_ROT in build.py) so the bore is a vertical hole (no overhang).
VAULT_BORE = 25.0         # clear bore diameter (keeps a thick lintel above)
VAULT_Z = 16.5            # bore centre height in the authored one-piece frame
                          # (was 15.5: lifted 1 mm so the bore's lowest point
                          #  clears the surface foot locating pockets by 1 mm; the lintel
                          #  above the bore stays 2.4 mm)
VAULT_WHEEL_Z = VAULT_Z + SURFACE_H   # bore centre in the assembled surface
VAULT_LIP = 19.5          # smaller back bore -> retaining lip for the wheel
VAULT_LIP_D = 2.5         # lip thickness at the back
VAULT_DISC_T = 8.0        # wheel thickness
VAULT_CLEAR = CLEAR       # wheel-to-bore running clearance per side

# ---- nature kit (Phase 2/3/6) -------------------------------------------
NATURE_PITCH = 0.45       # voxel pitch for metaball/marching-cubes organics

# ---- nature floors: decorated SURFACES on base_floor (two-part) -----------
# A nature floor used to be a one-piece tile carrying its own sockets; it is
# now a decorated SURFACE that glues to `base_floor` (docs/OPENFORGE-SPEC.md),
# so the connector lives in the base and the tile is just the ground cover.
# Each floor declares its own height above the base top - heights are a range,
# not a spec - and the builder sets the texture on a solid plate of whatever
# the declared height leaves under it. Heights sit near the old one-piece tops
# (7.4-8.4 assembled) so the tiles keep their low ground-cover look.
NATURE_PLATE_MIN = 0.6    # material under the deepest relief (R1.1 floor)
NATURE_MIN_RELIEF = 0.8   # a floor must still read as relief; flatter = defect
NATURE_GRID_SINK = 0.65   # ground-cover channel: deeper than the gate (R7.15) so
                          # the soil's own grain cannot swamp the division
# ---- nature2 floors: decorated SURFACES on base_floor ---------------------
# Same two-part contract as the other floor surfaces: a 50.5 mm rim, a locating
# skirt and the 5-ft grid channel cut through the material (R7.15). Heights are
# declared per floor; the builder leaves >= NATURE_PLATE_MIN of plate under it.
NATURE2_GRID = 140        # heightfield samples per tile edge (round-1 floors)
NATURE2_TEX_GRID = 240    # round-2 texture floors: 0.21 mm cells resolve 0.8 mm grooves
NATURE2_LITTER_H = 2.7    # leaf-litter carpet: printer-readable leaves / twigs / stones
NATURE2_BEDROCK_H = 2.9   # bedrock slab + readable pebble marks + moss cushions
NATURE2_GRASS_H = 2.8     # herringbone turf + quilted patches + crosshatch + flat sprigs
NATURE2_EARTH_H = 3.5     # crisscross crackle + dimple stipple + mini-wave damp + cracks
NATURE2_MEADOW_H = 3.4    # turf + deep carved daisy medallions + flat sprigs
# round-4 water family (same water plane 2.3 mm above base; H adds the
# highest relief above the water plane: wave crest / bank + stones + reeds)
NATURE2_WATER_H = 3.11    # open water: sculpted waves, pebble ripple rings (no pads)
NATURE2_POND_H = 3.89     # corner pond: waves in the -X/-Y corner, bank, stones, reeds
NATURE2_RIVERBANK_H = 3.63  # land/water transition: periodic wavy shore, waves, bank stones, reeds

# ---- periodic floor-tile patterns (all repeat on the 50.8 mm tile) ------
DIRT_GRID = 96            # heightfield samples per tile edge
DIRT_BASE_RELIEF = 0.45   # fBm relief above the 6 mm base
DIRT_GRAIN = 0.35         # high-frequency grain contribution
DIRT_CLODS = 30           # wrapped dirt clods per tile
DIRT_CLOD_R = (1.2, 3.4)  # clod radius range
DIRT_CLOD_H = 0.60        # clod height contribution
DIRT_EXTRA_CLODS = 10     # separate raised clod meshes
DIRT_EXTRA_CLOD_R = (1.8, 3.2)
DIRT_CRUMBS = 121         # 11x11 jittered crumb grid for loose soil
DIRT_CRUMB_R = (0.9, 1.5)
DIRT_RUT_DEPTH = 0.28     # shallow foot rut
DIRT_RUT_W = 1.3          # rut Gaussian width
DIRT_EDGE_KEEPOUT = 2.2   # keep scatter off the flat border ring

MOSS_TILE_CLUMPS = 40     # moss patches per tile
MOSS_TILE_R = (1.8, 4.0)  # patch radius range
MOSS_TILE_SQUASH = 0.55   # patch z squash
MOSS_TILE_SPACING = 5.5   # jittered-grid spacing
MOSS_PITCH = 0.60         # fused-carpet field pitch (coarser than NATURE_PITCH)
MOSS_MAT_EMBED = 1.2      # blob centre below the stone top (the mat fuses into the joints)
MOSS_MAT_H = 10.0         # field domain height
MOSS_FIELD_DZ = 4.0       # field domain starts this far under the stone top
MOSS_MARGIN = 4.0         # field margin for a seam-matched carpet

MAPLE_UNDER = 9           # large underlayer maple leaves (3x3 grid)
MAPLE_UNDER_R = (11.0, 14.0)
MAPLE_TOP = 0             # no dense top layer; leave shapes must read
MAPLE_TOP_R = (7.5, 10.0)
MAPLE_SMALL = 0           # no small shard fill
MAPLE_SMALL_R = (3.0, 4.5)
MAPLE_FOCAL = 4           # large same-height focal leaves with visible stems
MAPLE_FOCAL_R = (9.0, 11.0)
MAPLE_T = 0.70            # leaf thickness (>= 0.6 mm feature floor)
MAPLE_MAT_H = 0.30        # leaf-coloured mat under the pile

GRAVEL_TILE_COUNT = 110   # pebbles per tile (a true gravel bed, not a soft field)
GRAVEL_TILE_R = (0.7, 1.9)  # pebble radius range (>=0.7 mm prints clean)
GRAVEL_PAD = 20.0         # flat standing slab width (mm)

TUFT_BASE_R = 2.6         # grass root plug radius
TUFT_BASE_H = 1.4         # root plug height
TUFT_BLADES = 8           # flat blades per clump (readable at 28 mm)
TUFT_BLADE_W0 = 1.8       # blade width at the root
TUFT_BLADE_W1 = 1.0       # blade width below the tip (>= 0.6 mm feature floor)
TUFT_BLADE_TIP = 0.7      # blunt tip width (>= 0.6 mm; kills the crystal read)
TUFT_BLADE_T = 1.0        # blade thickness (fleshy leaf, not a flat shard)
TUFT_RIB_W = 0.6          # raised central rib width
TUFT_RIB_H = 0.30         # rib height above each face
TUFT_SPLAY = (0.10, 0.40) # blade lean range (rad)
TUFT_SOCKET_D = 2.6       # tuft socket diameter
TUFT_SOCKET_DEPTH = 1.2   # blind socket depth

BUSH_R = 11.0             # bush envelope radius
BUSH_H = 18.0             # bush height
BUSH_LOBES = 12           # overlapping lobe spheres
BUSH_SMOOTH = 8           # Taubin passes after the union (kills crease seams)
BUSH_SKIRT_R = 0.98       # root skirt top radius (fraction of R)
BUSH_SKIRT_H = 0.30       # root skirt height (fraction of H)

LOG_L = 38.0              # log length
LOG_R = 5.0               # log radius (half-log height 5 mm)
LOG_END_RINGS = (1.5, 2.7, 3.7)  # concentric end-grain grooves at the cut end
LOG_END_W = 0.7           # end-grain groove width
LOG_END_DEPTH = 0.45      # end-grain groove depth

TREE_TRUNK_H = 40.0       # trunk height (canopy sits here)
TREE_TRUNK_R = 2.8        # trunk radius
TREE_ROOT_D = 10.0        # root flare footprint
TREE_ROOT_H = 4.0         # root flare height (self-supporting)
TREE_BRANCH_R = 1.4       # branch radius at the trunk
TREE_BRANCH_R_TIP = 0.55  # branch tip radius (tapered, blunt)
TREE_BRANCH_L = 10.0      # branch length
TREE_BRANCH_TILT = (0.45, 0.72)  # branch tilt from vertical (rad)
TREE_ROOT_BUTTRESS = 4    # root fins into the base
TREE_PEG_D = 3.0          # canopy peg diameter
TREE_PEG_H = 5.0          # canopy peg height
TREE_SOCKET_D = 3.4       # canopy socket diameter (0.2 mm/side clearance)
TREE_SOCKET_DEPTH = 5.2   # blind canopy socket depth
TREE_CANOPY_R = 13.0      # canopy envelope radius
TREE_CANOPY_H = 22.0      # canopy height

# ---- printer / visible-detail floor (Bambu Lab A1 mini, 0.4 mm nozzle) ----
# Every tile and relief is authored for the stock A1 mini 0.4 mm nozzle.  The
# nozzle sets how small a detail can survive slicing: sub-0.6 mm grooves,
# gaps and ribs are averaged away or filled (R1.1), structural walls are
# >=0.8 mm, and shallow relief shallower than about a layer (0.20 mm) reads
# only as a faint step.  Keep generated detail at the 0.6 mm feature floor and
# carry legibility in relief >= 0.30 mm (GRID_RELIEF_MIN, R7.15).
PRINT_NOZZLE = 0.4        # Bambu Lab A1 mini stock nozzle diameter (mm)
PRINT_LAYER_H = 0.20      # reference slice layer height (mm)
PRINT_MIN_FEATURE = 0.6   # narrowest free-standing detail the 0.4 nozzle keeps (R1.1)

# ---- bulk print packing (src/bulk.py) -----------------------------------
# Bambu Lab A1 mini envelope: 180 x 180 x 180 mm. The packer leaves a margin
# so bed clips and the prime line never touch a part, and a part-to-part gap
# that is wider than any brim (a brim that touches a neighbour fuses the two
# prints). Neither value is a geometry param; they describe the printer bed.
PRINT_BED_X = 180.0       # A1 mini build volume X
PRINT_BED_Y = 180.0       # A1 mini build volume Y
PRINT_BED_Z = 180.0       # A1 mini build volume Z (tallest part is < 50 mm)
PRINT_MARGIN = 3.0        # keep parts off the bed edge: clip + prime line
PRINT_GAP = 3.0           # clear space between two parts on a plate
PLA_DENSITY = 1.24        # g/cm3, for the plate mass estimate (not a print setting)

# ---- build layout (viewer only) -----------------------------------------
CATALOG_GAP = 12.0        # empty space between pieces in the inspection scene
