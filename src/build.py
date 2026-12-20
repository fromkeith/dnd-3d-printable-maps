"""D&D 3D-printable maps - build (single source of truth).

Builds the seven-part fit sampler in print orientation, exports each part's STL
to its set folder (`sets/<set>/stl/`, routed by `stlpaths.stlp`), assembles a
small diorama + catalog into web/assembly.glb for the viewer, and runs the
design-invariant checks.

Run from the repo root:
    .venv\\Scripts\\python.exe src\\build.py
"""
import os
import sys

import numpy as np
import trimesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import params as P          # noqa: E402
import geo                  # noqa: E402
import bases                # noqa: E402
import build_templates      # noqa: E402
import checks               # noqa: E402
import materials            # noqa: E402
import nature               # noqa: E402
import nature2              # noqa: E402
import sets                 # noqa: E402
from stlpaths import ROOT, stlp, webpath  # noqa: E402


PARTS = {
    "floor_plain": geo.floor_tile,
    "floor_cracked": lambda: geo.floor_tile(cracked=True),
    "floor_mosaic": geo.floor_mosaic,
    "floor_grate": geo.floor_grate,
    "floor_large": geo.floor_large,
    "floor_rock": geo.floor_rock,
    "floor_carpet": geo.floor_carpet,
    "wall_straight": geo.wall_straight,
    "wall_long": geo.wall_long,
    "wall_tiny": geo.wall_tiny,
    "wall_niche": geo.wall_niche,
    "wall_crypt": geo.wall_crypt,
    "wall_arch": geo.wall_arch,
    "wall_pilaster": geo.wall_pilaster,
    "wall_rubble": geo.wall_rubble,
    "wall_wood": geo.wall_wood,
    "wall_steel": geo.wall_steel,
    "wall_art": geo.wall_art,
    "wall_window": geo.wall_window,
    "wall_mossy": geo.wall_mossy,
    "window_square": geo.window_square,
    "door_jamb": geo.door_jamb,
    "door_leaf": geo.door_leaf,
    "door_single_jamb": geo.door_single_jamb,
    "door_single_leaf": geo.door_single_leaf,
    "column": geo.column,
    "dais": geo.dais,
    "platform": geo.platform,
    "platform_corner_round": geo.platform_corner_round,
    "stair": geo.stair,
    "stairs_spiral": geo.stairs_spiral,
    "sarcophagus": geo.sarcophagus,
    "table": geo.table,
    "fireplace": geo.fireplace,
    "vault_frame": geo.vault_frame,
    "vault_wheel": geo.vault_wheel,
    "chest": geo.chest,
    "barrel": geo.barrel,
    "brazier": geo.brazier,
    "treasure": geo.treasure,
    "cupboard": geo.cupboard,
    "statue": geo.statue,
    "gold_pile": geo.gold_pile,
    "frieze": geo.frieze,
    # ---- nature floor tiles + props (Phase 2/3/6) ----
    "floor_dirt": nature.floor_dirt,
    "floor_moss": nature.floor_moss,
    "floor_maple": nature.floor_maple,
    "floor_gravel": nature.floor_gravel,
    "grass_tuft": nature.grass_tuft,
    "bush": nature.bush,
    "log": nature.log,
    "tree_trunk": nature.tree_trunk,
    "tree_canopy": nature.tree_canopy,
    # ---- nature2 floors (art-first woodland set) ----
    "floor_litter": nature2.floor_litter,
    "floor_bedrock": nature2.floor_bedrock,
    "floor_grass": nature2.floor_grass,
    "floor_earth": nature2.floor_earth,
    "floor_meadow": nature2.floor_meadow,
    # ---- nature2 walls (natural barrier SURFACES on base_swall_2x1) ----
    "wall_boulder": nature2.wall_boulder,
    "wall_log": nature2.wall_log,
    "wall_brush": nature2.wall_brush,
    # bridge decks: FLOOR TILE + kerbs, glued to a standard floor base
    "bridge_mid_5": bases.bridge_mid_5,
    "bridge_mid_10": bases.bridge_mid_10,
    "bridge_end_5": bases.bridge_end_5,
    "bridge_end_10": bases.bridge_end_10,
}

# unstyled functional primitives (envelope + connectors + openings only)
BASES = {
    "base_floor": bases.floor_base,
    "base_floor_half": bases.floor_half_base,
    "base_floor_small": bases.floor_small_base,
    "base_floor_4x1": lambda: geo.base_frame((4 * P.GRID, P.GRID)),
    "base_stair": bases.stair_base,
    # a raised dais/platform is a raised floor replacement and rides base_floor:
    # the square frame was a duplicate registration, only the curved corner is a
    # genuinely different connector.
    "base_platform_corner_round": bases.platform_corner_round_base,
    # bridge decks are surfaces on base_floor_small / base_floor_half (a deck is
    # a floor tile with kerbs), so there is no bridge base any more.
    # separate walls: half-inch base + glued drop-on wall (two parts, locating bosses)
    "base_swall_1x1": lambda: bases.separate_wall_base(P.GRID),
    "base_swall_2x1": lambda: bases.separate_wall_base(P.TILE),
    "base_swall_3x1": lambda: bases.separate_wall_base(3 * P.GRID),
    "base_swall_4x1": lambda: bases.separate_wall_base(4 * P.GRID),
}

# Parts whose PRINT orientation differs from the assembly pose: rotate the STL
# only (the GLB/demo pose is unchanged). The vault frame is a wall surface like
# any other, but its round bore would be a horizontal hole (a >45 deg overhang at
# the top of the circle), so it prints lying on its back with the bore vertical;
# in that pose the foot locating pockets are side pockets, not ceilings. Every
# other wall
# surface (gabled doorways, square windows) prints standing.
PRINT_ROT = {"vault_frame": (90.0, [1, 0, 0])}

# ---- two-part styled floors -------------------------------------------------
# An OpenForge tile is a 6 mm connector BASE plus a SURFACE glued to it
# (docs/OPENFORGE-SPEC.md). The styled builders in PARTS are the SURFACES: the
# connector lives in base_floor underneath, never in the top. All styled floors
# are 2x2, so the one hollow base fits them all (its well locates the skirt).
FLOOR_BASE = "base_floor"
STYLED_FLOORS = (
    "floor_plain",
    "floor_cracked",
    "floor_large",
    "floor_mosaic",
    "floor_grate",
    "floor_rock",
    "floor_carpet",
    # nature ground cover: the same pairing (a surface on base_floor), authored
    # in sets/nature/src/nature.py (docs/NATURE-KIT.md)
    "floor_dirt",
    "floor_moss",
    "floor_maple",
    "floor_gravel",
    # nature2 ground cover: the same pairing, authored in sets/nature2/src/nature2.py
    "floor_litter",
    "floor_bedrock",
    "floor_grass",
    "floor_earth",
    "floor_meadow",
)
assert all(n in PARTS for n in STYLED_FLOORS)


def place_floor(scene, key, parts, bases, name, x, y, z=0.0, deg=0.0):
    """Stamp a floor in the assembled pose, with its connector base underneath.

    `x, y` is the floor's footprint MIN CORNER (the layout convention in the
    demos); both the base and the surface are centred on that 2x2 cell so the
    surface rim keeps its LOCATE_CLEAR on all four sides. Every entry in
    STYLED_FLOORS is a two-part SURFACE; a one-piece tile (not in the list)
    already carries its own base. `deg` turns the pair together (a rotated
    pattern is still one tile on its own base).
    """
    cx, cy = x + P.TILE / 2, y + P.TILE / 2
    m = parts[name]
    b = bases[FLOOR_BASE] if name in STYLED_FLOORS else None
    if deg:
        R = trimesh.transformations.rotation_matrix(np.radians(deg), [0, 0, 1])
        m = m.copy()
        m.apply_transform(R)
        if b is not None:
            b = b.copy()
            b.apply_transform(R)
    scene[key] = geo.stamp_pose_center(m, cx, cy, z)
    if b is not None:
        scene[f"base_floor_{key}"] = geo.stamp_center(b, cx, cy, z)


# ---- two-part styled walls ---------------------------------------------------
# Same architecture as the floors: a styled `wall_*` builder is the SURFACE; the
# connector (locating bosses + flex sockets) lives in `base_swall_<n>x1`
# underneath. Which
# base a surface rides is derived from its as-built length, never a table
# (R8.1). A corner is not a piece: two straight walls meet at 90 degrees (see
# `place_corner`), so every wall part is a glued drop-on surface.


def wall_surfaces(parts):
    """Every part that is a wall SURFACE on a base_swall_<n>x1 (R8.1, derived).

    A wall surface stands ON its base (foot at BASE_H), runs the full wall
    height, and its as-built length names a base_swall_* connector. That covers
    the styled walls, the door jambs and the window without a hand-kept list:
    floors are too short, raised platforms too wide for the inch grid, and
    props stand on the bed (z=0) — so a surface cannot silently drop out of the
    checks, and a new one is gated the moment it builds.
    """
    out = []
    for n, m in parts.items():
        if m.bounds[0][2] < P.BASE_H - 0.01:        # not standing on a base
            continue
        if m.bounds[1][2] < P.BASE_H + P.WALL_T:    # not wall height
            continue
        try:
            bases.wall_base_name(m.extents[0])
        except ValueError:
            continue
        out.append(n)
    return tuple(sorted(out))


def template_walls():
    """The plain wall SURFACES from the template manifest (one wall family).

    The former `swall_*` duplicate retired; `template_wall_*` is the surviving
    catalogue name. They are gated and demoed with the styled surfaces so the
    plain walls keep the same locating-pocket joint checks (R8.1).
    """
    return {n: m for n, m in build_templates.templates().items()
            if n.startswith("template_wall_")}


def place_wall(scene, key, parts, base_parts, name, x, y, z=0.0, deg=0.0):
    """Stamp a wall SURFACE on its connector base (the two-part pairing).

    `x, y` is the footprint MIN CORNER, as in the demos. Both halves are
    modelled around the shared origin, so they are placed by origin (a
    decorated face may bulge past the base footprint, so a bbox-centre placement
    would drag the wall off its base). `deg` rotates the pair together.
    """
    m = parts[name].copy()
    b = base_parts[bases.wall_base_name(m.extents[0])].copy()
    if deg:
        R = trimesh.transformations.rotation_matrix(np.radians(deg), [0, 0, 1])
        m.apply_transform(R)
        b.apply_transform(R)
    cx, cy = x + b.extents[0] / 2, y + b.extents[1] / 2
    scene[key] = geo.stamp_pose_origin(m, cx, cy, z)
    scene[f"base_{key}"] = geo.stamp_pose_origin(b, cx, cy, z)


# A corner is not a piece: two straight walls meet at 90 degrees on the grid
# (`geo.corner_arms` owns the layout; demos and checks share it).
def place_corner(scene, key, parts, base_parts, name, x, y, ang=0):
    """Stamp an L corner built from two straight wall pairs (surface + base)."""
    b = base_parts[bases.wall_base_name(parts[name].extents[0])]
    for tag, m in geo.corner_arms(parts[name], b, x, y, ang).items():
        scene[f"{key}_{tag}"] = m


def build_parts():
    return {name: fn() for name, fn in PARTS.items()}


def build_bases():
    return {name: fn() for name, fn in BASES.items()}


def diorama(parts):
    """One piece per cell, print orientation, so nothing overlaps in the catalog."""
    CELL = 90.0
    COLS = 7
    order = [
        "floor_plain", "floor_cracked", "floor_large", "floor_rock", "floor_carpet",
        "floor_mosaic", "floor_grate", "floor_dirt", "floor_moss", "floor_maple",
        "floor_gravel",
        "wall_straight", "wall_long", "wall_tiny", "wall_arch",
        "wall_niche", "wall_crypt", "wall_pilaster", "wall_art", "wall_window",
        "wall_rubble", "wall_wood", "wall_steel", "wall_mossy", "window_square",
        "fireplace",
        "door_jamb", "door_leaf", "door_single_jamb", "door_single_leaf",
        "vault_frame", "vault_wheel",
        "stair", "stairs_spiral",
        "column", "dais", "platform", "platform_corner_round",
        "chest", "barrel", "brazier", "treasure", "cupboard",
        "statue", "gold_pile", "sarcophagus", "table", "frieze",
    ]
    scene = {}
    for i, name in enumerate(order):
        if name not in parts:
            continue
        r, c = divmod(i, COLS)
        # drop each part onto the catalog's ground plane (surfaces are modelled
        # in their assembled pose, BASE_H above the bed)
        z = -float(parts[name].bounds[0][2])
        scene[name] = geo.stamp_center(parts[name], c * CELL, -r * CELL, z)
    for name, m in sorted(parts.items()):          # fallback for anything new
        if name in scene:
            continue
        i = len(scene)
        r, c = divmod(i, COLS)
        scene[name] = geo.stamp_center(m, c * CELL, -r * CELL,
                                       -float(m.bounds[0][2]))
    return scene


def floors_demo(parts, base_parts):
    """Every styled floor SURFACE assembled on its base_floor (the pairing)."""
    CELL = 90.0
    COLS = 4
    scene = {}
    for i, name in enumerate(STYLED_FLOORS):
        r, c = divmod(i, COLS)
        x, y = c * CELL, -r * CELL
        scene[f"base_floor_{name}"] = geo.stamp_center(
            base_parts[FLOOR_BASE], x, y, 0.0)
        scene[name] = geo.stamp_pose_center(parts[name], x, y, 0.0)
    return scene


def walls_demo(parts, base_parts):
    """Every wall SURFACE assembled on its base_swall_* (the pairing).

    The last cell shows one pair exploded (surface lifted clear) so the locating
    bosses on the base and the pockets in the wall's foot can be read. Cells are
    derived
    from the widest/deepest piece (a 4 in wall and the projecting hearth do not
    fit a fixed 90 mm cell), so adding a surface cannot overlap its neighbour.
    """
    names = wall_surfaces(parts)
    CELLX = max(parts[n].extents[0] for n in names) + 20.0
    CELLY = max(parts[n].extents[1] for n in names) + 20.0
    COLS = 3
    scene = {}
    for i, name in enumerate(names):
        r, c = divmod(i, COLS)
        place_wall(scene, name, parts, base_parts, name, c * CELLX, -r * CELLY)
    if names:
        r, c = divmod(len(names), COLS)
        place_wall(scene, "wall_exploded", parts, base_parts, names[0],
                   c * CELLX, -r * CELLY)
        scene["wall_exploded"].apply_translation([0, 0, 8.0])
    return scene


def platform_demo(parts, base_parts):
    """Three assembled raised platforms: base + surface, as they print.

    Top-left: 2x2 square-corner platform. Centre: 3x3 round-corner platform
    (rounded square). Bottom-right: 2x2 round-corner platform (a true circle).
    The pair is rotated together so each round-corner tile's fillet points out.
    """
    T, g = P.TILE, P.TILE_GAP
    step = T + g
    N = 7

    def cell(r, c):
        return ((c - (N - 1) / 2) * step, ((N - 1) / 2 - r) * step)

    SQ = ("base_floor", "platform", 0)
    pieces = {}
    # 2x2 square platform at rows 0..1, cols 0..1: all square tiles
    for r in (0, 1):
        for c in (0, 1):
            pieces[(r, c)] = SQ
    # 3x3 round platform at rows 2..4, cols 2..4: four round corners + square tiles
    pieces.update({
        (2, 2): ("base_platform_corner_round", "platform_corner_round", 90),
        (2, 4): ("base_platform_corner_round", "platform_corner_round", 0),
        (4, 2): ("base_platform_corner_round", "platform_corner_round", 180),
        (4, 4): ("base_platform_corner_round", "platform_corner_round", -90),
    })
    for r in (2, 3, 4):
        for c in (2, 3, 4):
            pieces.setdefault((r, c), SQ)
    # 2x2 round platform at rows 5..6, cols 5..6: four round corners
    pieces.update({
        (5, 5): ("base_platform_corner_round", "platform_corner_round", 90),
        (5, 6): ("base_platform_corner_round", "platform_corner_round", 0),
        (6, 5): ("base_platform_corner_round", "platform_corner_round", 180),
        (6, 6): ("base_platform_corner_round", "platform_corner_round", -90),
    })

    scene = {}
    for r in range(N):
        for c in range(N):
            if (r, c) not in pieces:
                continue
            x, y = cell(r, c)
            base, surf, rot = pieces[(r, c)]
            b = base_parts[base].copy()
            s = parts[surf].copy()
            if rot:
                R = trimesh.transformations.rotation_matrix(
                    np.radians(rot), [0, 0, 1])
                b.apply_transform(R)
                s.apply_transform(R)
            scene[f"{base}_{r}_{c}"] = geo.stamp_center(b, x, y, 0.0)
            scene[f"{surf}_{r}_{c}"] = geo.stamp_pose_center(s, x, y, 0.0)
    return scene


def tiny_demo(parts, base_parts):
    """One floor tile + the 1in tiny wall on its base, to check the floor seam."""
    g = P.TILE_GAP
    T = P.TILE
    scene = {}
    place_floor(scene, "floor_plain", parts, base_parts, "floor_plain", 0, 0)
    place_wall(scene, "wall_tiny", parts, base_parts, "wall_tiny",
               T / 2 - P.GRID / 2, T + g)
    return scene


def single_door_demo(parts, base_parts):
    """One floor tile + the 2in single-door piece on its wall base."""
    g = P.TILE_GAP
    T = P.TILE
    scene = {}
    place_floor(scene, "floor_plain", parts, base_parts, "floor_plain", 0, 0)
    place_wall(scene, "door_single_jamb", parts, base_parts, "door_single_jamb",
               0, T + g)
    scene["door_single_leaf"] = geo.upright_leaf(
        parts["door_single_leaf"], T / 2 - P.DOOR_SINGLE_LEN / 2,
        T + g + P.WALL_T / 2, P.DOOR_GROOVE_FLOOR)
    return scene


def wrap_demo(parts, base_parts):
    """Corner + two floor tiles + a straight wall, to check the wrap and run.

    The corner is two straight walls meeting at 90 degrees (there is no corner
    piece): `place_corner` builds the L, then a normal straight run continues
    along the back edge.
    """
    g = P.TILE_GAP
    T = P.TILE
    scene = {}
    place_floor(scene, "floor_plain", parts, base_parts, "floor_plain", 0, 0)
    place_corner(scene, "corner", parts, base_parts, "wall_straight",
                 -P.WALL_T, -P.WALL_T)
    place_floor(scene, "floor_cracked", parts, base_parts, "floor_cracked", T + g, 0)
    place_wall(scene, "wall_straight", parts, base_parts, "wall_straight",
               T + g, -P.WALL_T)
    return scene


def crypt(parts, base_parts):
    """2x2-tile crypt vignette: catacomb walls, statue, cupboard, gold hoard."""
    g = P.TILE_GAP
    T = P.TILE
    step = T + g
    scene = {}
    for i in range(2):
        for j in range(2):
            name = "floor_cracked" if (i + j) == 1 else "floor_plain"
            place_floor(scene, f"floor_{i}{j}", parts, base_parts, name,
                        i * step, j * step)

    # catacomb back wall behind the rear floor row (niches face the room, -Y)
    back = 2 * T + g + g
    place_wall(scene, "wall_crypt", parts, base_parts, "wall_crypt",
               0, back, deg=180)
    place_wall(scene, "wall_niche", parts, base_parts, "wall_niche",
               step, back, deg=180)

    # props stand on the finished floor (TILE_TOTAL, not the 6 mm base top)
    statue = parts["statue"].copy()
    statue.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [0, 0, 1]))
    scene["statue"] = geo.stamp(statue, 0, step, P.TILE_TOTAL)

    cub = parts["cupboard"].copy()
    cub.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [0, 0, 1]))
    scene["cupboard"] = geo.stamp(cub, step, step + 4, P.TILE_TOTAL)
    scene["gold_pile"] = geo.stamp_center(parts["gold_pile"], T / 2, T / 2, P.TILE_TOTAL)
    scene["sarcophagus"] = geo.stamp_center(parts["sarcophagus"],
                                            step + T / 2, T / 2, P.TILE_TOTAL)
    return scene


def nature_demo(parts, base_parts):
    """3x3 repeat field: the nature floor SURFACES on their base_floor, rotated.

    The pattern test is the repeated field, not a prop vignette. Every floor is
    the two-part pairing (`place_floor`), so the field shows the assembled
    tile: surface rim on the base, skirt in the well. The 3D tufts, bush, log
    and tree stay in `parts.glb`; this scene is the floor kit.
    """
    g = P.TILE_GAP
    step = P.TILE + g
    layout = [
        ("floor_dirt", 0), ("floor_moss", 90), ("floor_maple", 180),
        ("floor_gravel", 270), ("floor_dirt", 90), ("floor_moss", 180),
        ("floor_maple", 270), ("floor_gravel", 0), ("floor_dirt", 180),
    ]
    scene = {}
    for k, (name, deg) in enumerate(layout):
        r, c = divmod(k, 3)
        place_floor(scene, f"{name}_{r}{c}", parts, base_parts, name,
                    c * step, r * step, deg=deg)
    return scene


def nature_repeat(parts, base_parts):
    """Same-tile 2x2 blocks: the definitive seam/repeat test for each pattern."""
    step = P.TILE + P.TILE_GAP
    blocks = [("floor_dirt", 0.0, 0.0), ("floor_moss", 2 * step, 0.0),
              ("floor_maple", 0.0, 2 * step), ("floor_gravel", 2 * step, 2 * step)]
    scene = {}
    for name, ox, oy in blocks:
        for r in range(2):
            for c in range(2):
                place_floor(scene, f"{name}_{r}{c}", parts, base_parts, name,
                            ox + c * step, oy + r * step)
    return scene


def tree_demo(parts):
    """Assembled two-piece tree: the canopy seats on the trunk peg."""
    scene = {}
    scene["tree_trunk"] = parts["tree_trunk"].copy()
    canopy = parts["tree_canopy"].copy()
    canopy.apply_translation([0.0, 0.0, P.TREE_TRUNK_H])
    scene["tree_canopy"] = canopy
    return scene


def place_bridge(scene, key, parts, base_parts, name, x, y, flip=False):
    """Stamp a bridge deck SURFACE on the standard floor base it rides.

    `x, y` is the deck's footprint MIN CORNER and the span runs along X. The
    base is derived from the as-built clear deck and turned so its long side
    runs across the deck: that puts the flex sockets at the inch pitch on the
    span ends (R7.12) instead of the old hand-rolled bore rows. The kerbs and
    the abutment wings hang outside the base footprint, so the pair is placed
    by the deck centre, never by a union bbox.
    """
    s = parts[name].copy()
    width = bases.bridge_deck_width(s)
    if flip:                       # far shore: the abutment faces the other way
        s.apply_transform(trimesh.transformations.rotation_matrix(np.pi,
                                                                 [0, 0, 1]))
    b = base_parts[bases.bridge_base_name(width)].copy()
    if b.extents[0] > b.extents[1] + 0.01:      # 50.8 across, 25.4 along the span
        b.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2,
                                                                 [0, 0, 1]))
    cx, cy = x + s.extents[0] / 2, y + s.extents[1] / 2
    scene[key] = geo.stamp_pose_center(s, cx, cy, 0.0)
    scene[f"base_{key}"] = geo.stamp_center(b, cx, cy, 0.0)


def bridge_demo(parts, base_parts):
    """Two assembled bridges landing on plain floor tiles at both shores.

    A deck is a floor tile with kerbs, so a piece is one 5 ft grid cell: two
    ends alone = 2 cells (10 ft) and each middle adds 5 ft. 5 ft wide:
    2 ends + 3 middles = 25 ft. 10 ft wide: 2 ends + 1 middle = 15 ft. The
    shores are 2x2 floor tiles (base_floor + floor_plain), so the deck can be
    seen landing flush on the finished floor plane (TILE_TOTAL).
    """
    gap = P.TILE_GAP
    scene = {}
    runs = (
        ("bridge_end_5", "bridge_mid_5", 3, 0.0),
        ("bridge_end_10", "bridge_mid_10", 1,
         -(P.BRIDGE_W10 + 2 * P.BRIDGE_CURB_W + 18.0)),
    )
    for row, (end, mid, nmid, y) in enumerate(runs):
        seq = [end] + [mid] * nmid + [end]
        for i, name in enumerate(seq):
            place_bridge(scene, f"bridge_{row}_{i}", parts, base_parts, name,
                         i * (P.BRIDGE_LEN + gap), y, flip=(i == len(seq) - 1))
        span = len(seq) * P.BRIDGE_LEN + (len(seq) - 1) * gap
        yc = y + parts[end].extents[1] / 2
        place_floor(scene, f"shore_l_{row}", parts, base_parts, "floor_plain",
                    -gap - P.TILE, yc - P.TILE / 2)
        place_floor(scene, f"shore_r_{row}", parts, base_parts, "floor_plain",
                    span + gap, yc - P.TILE / 2)
    return scene


def vault_bay(parts, base_parts):
    """6x6in vault room: wrap corners + one 2in wall per side middle."""
    g = P.TILE_GAP
    T = P.TILE
    step = T + g
    span = 3 * T + 2 * g                  # floor block extent
    scene = {}

    # floors (stair and dais replace the tiles at their cells)
    stair_ij = (0, 1)
    dais_ij = (1, 1)
    for i in range(3):
        for j in range(3):
            if (i, j) in (stair_ij, dais_ij):
                continue
            if (i, j) == (1, 0):
                name = "floor_mosaic"
            elif (i, j) == (1, 2):
                name = "floor_grate"
            elif (i + j) % 4 == 0:
                name = "floor_cracked"
            else:
                name = "floor_plain"
            place_floor(scene, f"floor_{i}{j}", parts, base_parts, name,
                        i * step, j * step)
    st = parts["stair"].copy()
    st.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 0, 1]))
    scene["stair"] = geo.stamp(st, stair_ij[0] * step, stair_ij[1] * step)

    # corners: two straight walls meeting at 90 degrees (no corner piece)
    for k, (x, y, ang) in enumerate(((-P.WALL_T, -P.WALL_T, 0),
                                     (2 * step, -P.WALL_T, 90),
                                     (2 * step, 2 * step, 180),
                                     (-P.WALL_T, 2 * step, 270))):
        place_corner(scene, f"corner_{k}", parts, base_parts, "wall_straight",
                     x, y, ang)

    # front middle: centred round vault door (a wall surface + its base)
    vbx = step
    place_wall(scene, "vault_frame", parts, base_parts, "vault_frame",
               vbx, -P.WALL_T)
    scene["vault_wheel"] = geo.place_wheel_in_bore(parts["vault_wheel"],
                                                   vbx, -P.WALL_T)
    pivot = [vbx + T / 2, -P.WALL_T + P.WALL_T / 2, 0]
    flip = trimesh.transformations.rotation_matrix(np.pi, [0, 0, 1], pivot)
    for key in ("vault_frame", "vault_wheel", "base_vault_frame"):
        scene[key].apply_transform(flip)

    # back middle: centred drop-in door (doorway is a wall surface + its base)
    place_wall(scene, "door_jamb", parts, base_parts, "door_jamb", vbx, span)
    scene["door_leaf"] = geo.upright_leaf(parts["door_leaf"], vbx + T / 2,
                                          span + P.WALL_T / 2, P.DOOR_GROOVE_FLOOR)

    # side middles: 2in straight walls, rotated to run along Y
    for side, x in (("left", -P.WALL_T), ("right", span)):
        place_wall(scene, f"wall_{side}", parts, base_parts, "wall_straight",
                   x, step, deg=90)

    # dais replaces the centre floor tile (2x2 raised floor: base + surface),
    # four columns around it (all standing on the finished floor)
    cx, cy = step + T / 2, step + T / 2
    scene["base_floor"] = geo.stamp_center(base_parts["base_floor"], cx, cy, 0.0)
    scene["dais"] = geo.stamp_pose_center(parts["dais"], cx, cy, 0.0)
    c = P.COL_PLINTH / 2
    for k, (mx, my) in enumerate(((38.1, 38.1), (span - 38.1, 38.1),
                                  (38.1, span - 38.1), (span - 38.1, span - 38.1))):
        scene[f"column_{k}"] = geo.stamp(parts["column"], mx - c, my - c, P.TILE_TOTAL)

    # props
    scene["treasure"] = geo.stamp_center(parts["treasure"], cx, cy - 5,
                                        P.TILE_TOTAL + P.DAIS_H)
    scene["chest"] = geo.stamp_center(parts["chest"], cx, cy + 17.5,
                                      P.TILE_TOTAL + P.DAIS_H)
    scene["brazier"] = geo.stamp_center(parts["brazier"], 127.0, cy, P.TILE_TOTAL)
    scene["barrel"] = geo.stamp_center(parts["barrel"], 12.7, 127.0, P.TILE_TOTAL)
    return scene


def export_stls(parts):
    for name, mesh in parts.items():
        m = mesh
        if name in PRINT_ROT:
            ang, axis = PRINT_ROT[name]
            m = mesh.copy()
            m.apply_transform(trimesh.transformations.rotation_matrix(np.radians(ang), axis))
            m.apply_translation([0, 0, -m.bounds[0][2]])
        path = stlp(f"{name}.stl")
        m.export(path)
        print(f"  stl  {os.path.relpath(path, ROOT)}")


def export_glb(scene, filename="assembly.glb"):
    """Write a scene dict to web/<filename> (material bake lives in src/sets.py)."""
    return sets.export_glb(scene, filename)


def _color(name):
    """Backward-compatible wrapper; the family table lives in src/materials.py."""
    return materials.base_rgba(name)


def main():
    print("building D&D 3D-printable map tiles ...")
    parts = build_parts()
    base_parts = build_bases()

    print("writing material bridge ...")
    materials.write_viewer_json(webpath("materials.json"))

    # theme sets: one GLB + README per theme, membership derived from the
    # registries (src/sets.py, R8.1). Must run before the invariant suite so the
    # set-completeness gate reads the files it just wrote.
    print("writing theme sets ...")
    sets.write_all(parts, base_parts, export_glb, builders=(PARTS, BASES))

    # plain wall templates are surfaces too: gate + demo them on their
    # base_swall_* connector alongside the styled walls (one wall family).
    check_parts = {**parts, **template_walls()}

    # print files first: the set-completeness gate asserts every generated
    # member's STL sits in its set folder (sets/<set>/stl/), so the build must
    # have written them before the suite reads them (R8.1).
    print("exporting print files ...")
    export_stls(parts)
    export_stls(base_parts)
    export_stls(build_templates.templates())

    print("checking invariants ...")
    checks.run_checks(check_parts, base_parts, wall_surfaces(check_parts))

    print("exporting ...")
    export_glb(diorama(parts), "parts.glb")
    export_glb(floors_demo(parts, base_parts), "floors.glb")
    export_glb(walls_demo(check_parts, base_parts), "walls.glb")
    export_glb(platform_demo(parts, base_parts), "platform.glb")
    export_glb(bridge_demo(parts, base_parts), "bridge.glb")
    export_glb(vault_bay(parts, base_parts), "assembly.glb")
    export_glb(crypt(parts, base_parts), "crypt.glb")
    export_glb(wrap_demo(parts, base_parts), "wrap.glb")
    export_glb(nature_demo(parts, base_parts), "nature_field.glb")
    export_glb(nature_repeat(parts, base_parts), "nature_repeat.glb")
    export_glb(tree_demo(parts), "tree.glb")
    export_glb(single_door_demo(parts, base_parts), "single_door.glb")
    export_glb(tiny_demo(parts, base_parts), "tiny_wall.glb")
    print("done.")


if __name__ == "__main__":
    main()
