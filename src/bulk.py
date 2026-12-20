#!/usr/bin/env python3
"""Bulk print plate packer for the Bambu Lab A1 mini (180 x 180 x 180).

Packs copies of the already-built print STLs into full beds, one plate at a time,
and writes each set's plates into that set's own folder, named after the part:

    sets/<set>/bulk/<run>/<item>.stl    <- merged plate, import into Bambu Studio
    sets/<set>/bulk/<run>/<item>.3mf    <- same plate with named objects
    sets/<set>/bulk/<run>/manifest.json <- what is on each plate + placement
    sets/<set>/bulk/<run>/README.md     <- print notes for that set's plates
    web/bulk_<run>_<set>.glb            <- plates laid out for inspection

`--stack N` puts up to N copies in each X/Y column: 9 floors/layer becomes 18,
27 or 36 pieces.  A vertical column is joined by breakaway posts - without them
a slicer rejects the air gaps as "empty layers" of one object.  The wall base
(`base_swall_*`) is bulk-printed **lying on its long outer edge face** (rotated
90 deg about X): that long +Y face is the TOP of each copy, copies stack on top
along the 12.7 mm thickness, and four corner breakaway posts sit on that
long-face join - so the original top face/bosses and underside stay clean.
Plain template walls (`template_wall_*`) are **NOT bulk-stacked**: they print
individually in their normal upright pose from `sets/template/stl/`.  Other
parts stack in their print pose.  Base and clean-wall columns print with
supports OFF across a 0.4 mm release gap; surface columns need normal supports
across 0.8 mm and the lower copies' tops get support scars.  Protruding-face
walls stay one layer.  See docs/BULK-PRINT.md for the recipe.

Usage (from the repo root):
    .venv\\Scripts\\python.exe src\\bulk.py --preset floor-set --sets 3 --stack 3
    .venv\\Scripts\\python.exe src\\bulk.py --parts floor_plain=27,base_floor=27 --stack 3
    .venv\\Scripts\\python.exe src\\bulk.py --preset wall-set --gap 4 --dry-run

Every surface STL is exported in its assembled pose (bottom at BASE_H); the
packer drops each copy to z=0, which is exactly what the slicer's "place on
build plate" step does.
"""
import argparse
import json
import os
import sys
import zipfile
from dataclasses import dataclass, field

import numpy as np
import trimesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import params as P                              # noqa: E402
import materials                                # noqa: E402
from stlpaths import SETS_DIR, WEB_DIR, stlp  # noqa: E402


# ---------------------------------------------------------------- presets
# A preset is a curated print SET: surfaces plus the connector bases they need.
# A two-part tile is two prints (docs/OPENFORGE-SPEC.md), so a set is only
# useful if both halves are in it.  Counts are per set; --sets multiplies them.
PRESETS = {
    # 9 mixed 2x2 floor tiles + their 9 connector bases -> 2 plates
    "floor-set": {
        "floor_plain": 3,
        "floor_cracked": 2,
        "floor_large": 1,
        "floor_mosaic": 1,
        "floor_grate": 1,
        "floor_rock": 1,
        "base_floor": 9,
    },
    # a pure batch of the walkable reference tile
    "floor-plain-set": {
        "floor_plain": 9,
        "base_floor": 9,
    },
    # 16 styled wall surfaces + the exact base each length needs
    "wall-set": {
        "wall_tiny": 1,
        "wall_straight": 4,
        "wall_arch": 1,
        "wall_window": 1,
        "wall_niche": 1,
        "wall_pilaster": 1,
        "wall_crypt": 1,
        "wall_rubble": 1,
        "wall_wood": 1,
        "wall_steel": 1,
        "wall_art": 1,
        "wall_mossy": 1,
        "wall_long": 2,
        "base_swall_1x1": 1,
        "base_swall_2x1": 14,
        "base_swall_3x1": 2,
    },
    # the 2x1 wall module: 18 wall bases + 18 brick wall surfaces.
    "wall-2x1-set": {
        "base_swall_2x1": 18,
        "wall_straight": 18,
    },
    # the plain wall body, to decorate/paint later
    # wall bases only: template walls are NOT bulk-stacked (they print
    # individually from sets/template/stl/template_wall_*.stl).
    "wall-plain-set": {
        "base_swall_2x1": 18,
    },
    # one-piece nature floors (base is built in) + scatter
    "nature-set": {
        "floor_dirt": 2,
        "floor_moss": 2,
        "floor_maple": 2,
        "floor_gravel": 2,
        "grass_tuft": 8,
        "bush": 1,
        "log": 1,
        "tree_trunk": 1,
        "tree_canopy": 1,
    },
    # room dressing
    "prop-set": {
        "column": 2,
        "chest": 1,
        "barrel": 2,
        "brazier": 1,
        "gold_pile": 1,
        "treasure": 1,
        "table": 1,
        "sarcophagus": 1,
        "statue": 1,
        "dais": 1,
        "base_floor": 1,       # the dais is a floor replacement on a 2x2 base
    },
}


# ---------------------------------------------------------------- packing
@dataclass
class Rect:
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self):
        return self.x + self.w

    @property
    def top(self):
        return self.y + self.h


@dataclass
class Placement:
    name: str
    x: float          # min-corner of the packed (inflated) cell
    y: float
    rot: int          # degrees about Z, 0 or 90
    w: float          # actual footprint
    h: float
    z: float          # printed height of ONE copy
    z0: float = 0.0   # bottom of this copy above the bed
    stack: int = 0    # groups copies that share x/y (a vertical column)
    layers: int = 1   # only set on the unexpanded stack record


@dataclass
class Plate:
    index: int
    placements: list = field(default_factory=list)

    @property
    def height(self):
        return max((p.z0 + p.z for p in self.placements), default=0.0)

    @property
    def stacks(self):
        return len({p.stack for p in self.placements})


class MaxRects:
    """Tiny max-rects packer: best-short-side-fit with a free-rectangle list.

    Good enough for <200 rectangles (the biggest plate is ~40 pieces).  A
    guillotine/shelf packer would waste the 27 mm strip left by a 3x3 grid of
    50.8 mm tiles; max-rects fills it with 1x1 pieces and wall strips.
    """

    EPS = 1e-6

    def __init__(self, width, height):
        self.free = [Rect(0.0, 0.0, width, height)]

    def insert(self, w, h, rotate=True):
        best = None
        for r in self.free:
            for rw, rh, rot in self._orientations(w, h, rotate):
                if rw <= r.w + self.EPS and rh <= r.h + self.EPS:
                    dw, dh = r.w - rw, r.h - rh
                    score = (min(dw, dh), max(dw, dh), r.y, r.x)
                    if best is None or score < best[0]:
                        best = (score, r, rw, rh, rot)
        if best is None:
            return None
        _, r, rw, rh, rot = best
        placed = Rect(r.x, r.y, rw, rh)
        self._split(placed)
        return placed, rot

    @staticmethod
    def _orientations(w, h, rotate):
        yield w, h, 0
        if rotate and abs(w - h) > 1e-9:
            yield h, w, 90

    def _split(self, used):
        out = []
        for f in self.free:
            if (used.x >= f.right - self.EPS or used.right <= f.x + self.EPS
                    or used.y >= f.top - self.EPS or used.top <= f.y + self.EPS):
                out.append(f)
                continue
            if used.x > f.x + self.EPS:
                out.append(Rect(f.x, f.y, used.x - f.x, f.h))
            if used.right < f.right - self.EPS:
                out.append(Rect(used.right, f.y, f.right - used.right, f.h))
            if used.y > f.y + self.EPS:
                out.append(Rect(f.x, f.y, f.w, used.y - f.y))
            if used.top < f.top - self.EPS:
                out.append(Rect(f.x, used.top, f.w, f.top - used.top))
        pruned = []
        for i, a in enumerate(out):
            if a.w <= self.EPS or a.h <= self.EPS:
                continue
            contained = any(
                i != j
                and b.x <= a.x + self.EPS and b.y <= a.y + self.EPS
                and b.right >= a.right - self.EPS and b.top >= a.top - self.EPS
                for j, b in enumerate(out)
            )
            if not contained:
                pruned.append(a)
        self.free = pruned


def _orientation_dims(name, mesh):
    w, h = (float(v) for v in mesh.extents[:2])
    return w, h


def _pack_once(batch, bed, margin, gap, rotate, order):
    """One max-rects pass.  A batch item is (name, mesh, layers).

    `layers` is the number of Z-stacked copies for that column; the 2D packer
    only cares about the footprint, so the column is one rectangle.
    """
    # +gap lets the LAST cell in a row use its trailing gap as real space;
    # without it a 10 mm part gap cannot fit a 3x3 grid that truly fits.
    usable_w = bed[0] - 2 * margin + gap
    usable_h = bed[1] - 2 * margin + gap
    items = []
    for name, mesh, layers in batch:
        w, h = _orientation_dims(name, mesh)
        items.append((name, w, h, w * h, layers))
    items.sort(key=order)

    remaining = list(items)
    plates = []
    while remaining:
        packer = MaxRects(usable_w, usable_h)
        plate = Plate(index=len(plates) + 1)
        left = []
        for name, w, h, area, layers in remaining:
            spot = packer.insert(w + gap, h + gap, rotate=rotate)
            if spot is None:
                left.append((name, w, h, area, layers))
                continue
            cell, rot = spot
            plate.placements.append(Placement(
                name=name,
                x=margin + cell.x,
                y=margin + cell.y,
                rot=rot,
                w=(h if rot else w),
                h=(w if rot else h),
                z=0.0,
                layers=layers,
            ))
        if not plate.placements:
            raise SystemExit(f"'{remaining[0][0]}' is larger than the usable bed")
        plates.append(plate)
        remaining = left
    return plates


def _shelf_once(batch, bed, margin, gap, rotate, order):
    """Row (shelf) packer: long wall strips tile a plate far better than a
    greedy max-rects pass, which strands a 12 mm column.  Kept as a candidate
    because it is worse for mixed props (the last shelf is usually short)."""
    usable_w = bed[0] - 2 * margin + gap
    usable_h = bed[1] - 2 * margin + gap
    items = []
    for name, mesh, layers in batch:
        w, h = _orientation_dims(name, mesh)
        items.append((name, w, h, w * h, layers))
    items.sort(key=order)

    plates = []
    remaining = list(items)
    while remaining:
        plate = Plate(index=len(plates) + 1)
        left = []
        x = y = 0.0
        shelf_h = 0.0
        for name, ow, oh, area, layers in remaining:
            w, h, rot = ow, oh, 0
            if rotate and h > w:
                # put the long side along X: that is what makes a full row
                w, h, rot = h, w, 90
            cw, ch = w + gap, h + gap
            if x + cw > usable_w + 1e-6:
                y += shelf_h
                x = 0.0
                shelf_h = 0.0
            if y + ch > usable_h + 1e-6:
                left.append((name, ow, oh, area, layers))
                continue
            plate.placements.append(Placement(
                name=name,
                x=margin + x,
                y=margin + y,
                rot=rot, w=w, h=h, z=0.0, layers=layers,
            ))
            x += cw
            shelf_h = max(shelf_h, ch)
        if not plate.placements:
            raise SystemExit(f"'{remaining[0][0]}' is larger than the usable bed")
        plates.append(plate)
        remaining = left
    return plates


def stack_gap_for(name, override=None):
    """Vertical air gap between two copies in a stack.

    `base_*` parts are frames: the upper rim band lands on the lower rim band,
    so a thin release gap (0.4 mm = two 0.2 mm layers) prints without support
    and snaps apart.  Every other part gets 0.8 mm because the slicer has to
    grow support/interface under it; 0.8 leaves 0.2 mm top clearance + a
    0.4-0.6 mm support interface.
    """
    if override is not None:
        return float(override)
    if name.startswith("base_swall_"):
        return 0.4          # bulk pose on long face: 0.4 mm release gap
    if (name.startswith("base_") or name.startswith("wall_")
            or name.startswith("template_wall_")):
        return 0.4          # flat top/rim band; no slicer support
    return 0.8              # surface: normal supports fill the gap


POST_W = 1.0          # breakaway post cross-section (>= 0.6 mm feature, R1.1)
POST_EMBED = 0.4      # post sinks into each neighbour so the stack is one body
POST_INSETS = (3.0, 5.0, 7.0, 9.0, 11.0)

# `base_swall_*` (the wall base) is printed LYING ON ITS LONG +Y FACE: a 90 deg
# rotation about X turns the local +Y long outer edge into the TOP face of
# each copy.  Copies then stack along the 12.7 mm thickness, and the breakaway
# posts sit on that long outer edge join instead of on the functional
# top/bottom faces.  Template wall surfaces are NOT bulk-stacked for now: they
# print individually in their normal upright STL pose.  (docs/BULK-PRINT.md.)
BULK_ON_LONG_FACE = ("base_swall_",)


def _tile_surface(name):
    """A TWO-PART floor/dais/platform surface: its 2 mm rim overhangs the
    skirt, so the plate needs normal supports under the rim and a wider
    support-base gap.  The one-piece nature floors (floor_dirt/moss/maple/
    gravel) sit flat on their own base and are NOT in this set."""
    return name in {
        "floor_plain", "floor_cracked", "floor_large", "floor_mosaic",
        "floor_grate", "floor_rock", "floor_carpet",
        "dais", "platform", "platform_corner_round",
    } or name.startswith("template_floor_")


def _stackable(name):
    """Only flat tile-like parts have solid corners for breakaway posts.

    Walls stand on an 0.8 mm cap; bridges have curbs/piers; stairs and props
    have no flat full-face neighbour.  Those stay one layer per plate.
    """
    fixed = {
        "base_floor", "base_floor_half", "base_floor_small", "base_floor_4x1",
        "base_platform_corner_round",
        "dais", "platform", "platform_corner_round",
    }
    # Straight/clean wall surfaces have a flat 11.1 mm top cap, so the next
    # wall's foot lands on it.  The protruding-face walls (arch, window,
    # pilaster, rubble, wood, steel, mossy) stay one layer: their bbox is
    # wider than the foot, so corner posts would land on decoration.
    walls = {
        "wall_straight", "wall_long", "wall_tiny",
        "wall_niche", "wall_crypt", "wall_art",
    }
    return (name in fixed or name in walls
            or name.startswith("base_swall_")
            or name.startswith("floor_") or name.startswith("template_floor_"))
    # NOTE: template_wall_* is deliberately NOT stackable: walls print
    # individually for now (docs/BULK-PRINT.md).


def _box(x0, x1, y0, y1, z0, z1):
    m = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    m.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return m


def _on_long_face(name):
    """True for parts bulk-printed lying on their long +Y face, then stacked."""
    return name.startswith(BULK_ON_LONG_FACE)


def _plate_gap(names, gap):
    """Per-family plate spacing: floor surfaces 8 mm, everything else as asked."""
    if any(_tile_surface(n) for n in names):
        return max(gap, 8.0)
    return gap


def _lay_on_long_face(mesh):
    """Bulk orientation for the wall base: rotate 90 deg about X so local +Y
    (the long outer edge) faces UP (+Z).  Copies stack on top along the 12.7 mm
    thickness; the join is on that long face, and the old top/bottom faces stay
    vertical and clean."""
    m = mesh.copy()
    m.apply_transform(trimesh.transformations.rotation_matrix(
        np.pi / 2.0, [1.0, 0.0, 0.0]))
    m.apply_translation([0.0, 0.0, -float(m.bounds[0][2])])
    return m


def _ray_z(mesh, x, y, from_above):
    """Z of the first solid hit at (x,y), or None if the ray misses."""
    if from_above:
        z = float(mesh.bounds[1][2]) + 1.0
        direction = [0.0, 0.0, -1.0]
    else:
        z = float(mesh.bounds[0][2]) - 1.0
        direction = [0.0, 0.0, 1.0]
    loc, _, _ = mesh.ray.intersects_location(
        ray_origins=[[x, y, z]], ray_directions=[direction])
    if len(loc) == 0:
        return None
    return float(loc[:, 2].max() if from_above else loc[:, 2].min())


def _posts_between(lower, upper):
    """Four breakaway posts joining two copies at their footprint corners.

    A post is the only thing that makes a Z-stack one printable object: it
    puts material in the air gap, so the slicer no longer sees "empty layers".
    It is 1 mm square and sinks 0.4 mm into each neighbour; snip it after the
    print.  The corner search skips a point that is not solid on both copies
    (e.g. the round-corner platform).
    """
    lb = lower.bounds
    cx, cy = (lb[0][0] + lb[1][0]) / 2, (lb[0][1] + lb[1][1]) / 2
    hw, hh = (lb[1][0] - lb[0][0]) / 2, (lb[1][1] - lb[0][1]) / 2
    posts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for inset in POST_INSETS:
                x = cx + sx * max(0.0, hw - inset)
                y = cy + sy * max(0.0, hh - inset)
                lz = _ray_z(lower, x, y, from_above=True)
                uz = _ray_z(upper, x, y, from_above=False)
                if lz is None or uz is None or uz <= lz + 0.2:
                    continue
                z0 = lz - POST_EMBED
                z1 = uz + POST_EMBED
                if z1 - z0 < 0.8:
                    z1 = z0 + 0.8
                posts.append(_box(x - POST_W / 2, x + POST_W / 2,
                                  y - POST_W / 2, y + POST_W / 2, z0, z1))
                break
    return posts


def _union(meshes, name):
    """Boolean-union a column, or concatenate when a part is not a volume.

    Nature floors such as floor_moss/floor_gravel are several shells in one
    watertight body and cannot go through manifold's volume union.  They still
    print as one object (the posts fill the gaps); the gate just skips the
    shell-count equality for those columns.
    """
    if all(m.is_volume for m in meshes):
        try:
            out = trimesh.boolean.union(meshes, engine="manifold")
        except Exception:                          # noqa: BLE001
            out = None
        if out is not None:
            if isinstance(out, trimesh.Scene):
                out = trimesh.util.concatenate(list(out.geometry.values()))
            out.metadata["stack_connected"] = True
            return out
    out = trimesh.util.concatenate(meshes)
    out.metadata["stack_connected"] = False
    return out


def _stack_objects(plate, prototypes, stack_gap=None):
    """One connected object per vertical column (layers + breakaway posts)."""
    groups = {}
    for p in plate.placements:
        groups.setdefault(p.stack, []).append(p)
    out = []
    for _, ps in sorted(groups.items()):
        ps.sort(key=lambda p: p.z0)
        meshes = []
        for p in ps:
            m = prototypes[p.name].copy()
            if p.rot:
                m.apply_transform(trimesh.transformations.rotation_matrix(
                    np.radians(p.rot), [0, 0, 1]))
            b = m.bounds
            m.apply_translation([p.x - b[0][0], p.y - b[0][1], p.z0 - b[0][2]])
            meshes.append(m)
        if len(meshes) == 1:
            out.append((ps[0].name, meshes[0]))
            continue
        posts = []
        for lower, upper in zip(meshes, meshes[1:]):
            posts += _posts_between(lower, upper)
        if len(posts) < 2:
            raise SystemExit(
                f"cannot stack {ps[0].name}: no solid corner/post for a breakaway tie")
        out.append((ps[0].name, _union(meshes + posts, ps[0].name)))
    return out


def _plate_groups(batch):
    """Split connector bases from everything else.

    Base plates print with supports off (supports would fill the sockets).
    The other plate may contain floor/dais/platform surfaces that DO need
    supports and a wider gap; `_tile_surface` decides that per plate.
    """
    base = [(n, m) for n, m in batch if n.startswith("base_")]
    rest = [(n, m) for n, m in batch if not n.startswith("base_")]
    return [g for g in (base, rest) if g]


def _as_stacks(batch, stack):
    """Turn a piece batch into one rectangle per vertical column."""
    counts = {}
    proto = {}
    for name, mesh in batch:
        counts[name] = counts.get(name, 0) + 1
        proto[name] = mesh
    stacks = []
    for name in sorted(counts):
        n = counts[name]
        # parts without a stacking face stay one layer (wall bases with their
        # bosses, decorated wall surfaces, props) instead of failing the run
        per = stack if _stackable(name) else 1
        full, rem = divmod(n, per)
        stacks.extend([(name, proto[name], per)] * full)
        if rem:
            stacks.append((name, proto[name], rem))
    return stacks, proto


def pack(batch, bed, margin, gap, rotate=True, max_plates=None,
         stack=1, stack_gap=None):
    """batch: list of (name, mesh) -> list[Plate]; each mesh is a prototype.

    Max-rects is greedy, so a single pass can strand a row (rotating one wall
    strip fragments the free list).  Try a few cheap strategies and keep the
    one with the fewest plates, then the most balanced fill: for these parts a
    no-rotation area-first pass is the best bulk layout, but a mixed prop plate
    still gets the rotated option when it wins.

    `stack` > 1 puts up to that many copies in one vertical column, separated
    by `stack_gap_for()`; the 2D packer sees only the column footprint.
    """
    usable_area = max(1e-9, (bed[0] - 2 * margin) * (bed[1] - 2 * margin))
    by_area = lambda t: (-t[3], -max(t[1], t[2]), t[0])
    by_long = lambda t: (-max(t[1], t[2]), -t[3], t[0])
    by_width = lambda t: (-min(t[1], t[2]), -t[3], t[0])

    stacks, proto = _as_stacks(batch, max(1, int(stack)))
    candidates = []
    for rot in ((True, False) if rotate else (False,)):
        for order in (by_area, by_long, by_width):
            candidates.append(_pack_once(stacks, bed, margin, gap, rot, order))
            candidates.append(_shelf_once(stacks, bed, margin, gap, rot, order))

    def score(plates):
        fills = [sum(p.w * p.h for p in pl.placements) / usable_area for pl in plates]
        return (len(plates), -sum(f * f for f in fills), -min(fills))

    plates = min(candidates, key=score)
    if max_plates and len(plates) > max_plates:
        raise SystemExit(
            f"needs {len(plates)} plate(s), --max-plates is {max_plates}")

    # expand every column into its individual Z layers, then validate
    expanded = []
    for plate in plates:
        out = Plate(index=plate.index)
        sid = 0
        for st in plate.placements:
            sid += 1
            h = float(proto[st.name].extents[2])
            dz = stack_gap_for(st.name, stack_gap)
            for k in range(int(st.layers)):
                out.placements.append(Placement(
                    name=st.name, x=st.x, y=st.y, rot=st.rot,
                    w=st.w, h=st.h, z=h,
                    z0=k * (h + dz), stack=sid,
                ))
        expanded.append(out)
    plates = expanded

    for plate in plates:
        for p in plate.placements:
            x0, y0 = p.x, p.y
            x1, y1 = x0 + p.w, y0 + p.h
            if (x0 < margin - 1e-6 or y0 < margin - 1e-6
                    or x1 > bed[0] - margin + 1e-6
                    or y1 > bed[1] - margin + 1e-6):
                raise SystemExit(
                    f"packing bug: {p.name} at ({x0:.1f},{y0:.1f}) is outside the bed")
            if p.z0 + p.z > bed[2] + 1e-6:
                raise SystemExit(
                    f"{p.name} stack reaches {p.z0 + p.z:.1f} mm; "
                    f"bed is {bed[2]:.0f}")
        plate.height  # noqa: B018  (touch the property; raises if empty)
    return plates


# ---------------------------------------------------------------- writers
def _mesh_xml(obj_id, name, mesh):
    verts = np.asarray(mesh.vertices, dtype=np.float64)
    faces = np.asarray(mesh.faces, dtype=np.int64)
    v = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>'
                for x, y, z in verts)
    t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>'
                for a, b, c in faces)
    return (f'<object id="{obj_id}" name="{name}" type="model">'
            f'<mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh>'
            f'</object>')


def write_3mf(path, objects, title):
    """Minimal, dependency-free 3MF (OPC zip), one object per supplied mesh.

    Vertices are written in final world coordinates and every build item has
    an identity transform, so any 3MF reader (Bambu Studio, Orca, Prusa) opens
    the plate exactly as packed.  On a stack run each object is a whole column
    (layers + posts), not a loose copy.
    """
    resources, items = [], []
    for i, (name, mesh) in enumerate(objects, start=1):
        # unique names: the slicer object list is easier to read than 9 x "base_floor"
        resources.append(_mesh_xml(i, f"{name}_{i:02d}", mesh))
        items.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>')
    model = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
        f'<metadata name="Application">dnd-map bulk packer</metadata>'
        f'<metadata name="Title">{title}</metadata>'
        f'<resources>{"".join(resources)}</resources>'
        f'<build>{"".join(items)}</build>'
        '</model>')
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" '
        'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="model" '
        'ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
        '</Types>')
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        '</Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)


def check_plate(plate, prototypes, bed, margin, stack_gap=None, objects=None):
    """Gate the plate before it becomes a file (same spirit as checks.py).

    Each vertical column is one connected body (layers joined by breakaway
    posts).  A column must sit on z=0, stay inside the bed, and not touch the
    next column.  A silent fuse or a part hovering 4 mm over the bed is exactly
    what a render can hide.
    """
    objects = objects if objects is not None else _stack_objects(
        plate, prototypes, stack_gap)
    groups = {}
    for p in plate.placements:
        groups.setdefault(p.stack, p.name)
    boxes = []
    for name, m in objects:
        b = np.asarray(m.bounds)
        if abs(b[0][2]) > 1e-4:
            raise SystemExit(
                f"plate {plate.index}: stack '{name}' bottom at {b[0][2]:.3f}, not 0")
        if (b[0][0] < margin - 1e-4 or b[0][1] < margin - 1e-4
                or b[1][0] > bed[0] - margin + 1e-4
                or b[1][1] > bed[1] - margin + 1e-4):
            raise SystemExit(f"plate {plate.index}: {name} outside the bed")
        if b[1][2] > bed[2] + 1e-4:
            raise SystemExit(f"plate {plate.index}: {name} too tall")
        boxes.append((name, b))
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            (na, a), (nb, b) = boxes[i], boxes[j]
            if (a[0][0] < b[1][0] - 1e-4 and b[0][0] < a[1][0] - 1e-4
                    and a[0][1] < b[1][1] - 1e-4 and b[0][1] < a[1][1] - 1e-4
                    and a[0][2] < b[1][2] - 1e-4 and b[0][2] < a[1][2] - 1e-4):
                raise SystemExit(
                    f"plate {plate.index}: stacks '{na}' and '{nb}' touch/overlap")

    # count shells, not placements: a nature floor is legitimately several
    # shells in one watertight body (moss/gravel clumps), but two stacks that
    # touch merge into one shell and must fail the gate (R7.13).
    expected = sum(_shell_count(prototypes[name]) for name in groups.values())
    bodies = len(trimesh.util.concatenate([m for _, m in objects]).split(
        only_watertight=False))
    connected = all(m.metadata.get("stack_connected", True)
                    for _, m in objects)
    if connected and bodies != expected:
        raise SystemExit(
            f"plate {plate.index}: {bodies} shells, expected {expected} "
            f"({len(objects)} stacks) -- a part fused or is open")
    if not connected and bodies < len(objects):
        raise SystemExit(
            f"plate {plate.index}: {bodies} shells from {len(objects)} stacks")
    return bodies


_SHELLS = {}


def _shell_count(mesh):
    key = id(mesh)
    if key not in _SHELLS:
        _SHELLS[key] = len(mesh.split(only_watertight=False))
    return _SHELLS[key]


def _stats(objects):
    vol = 0.0
    for _, m in objects:
        if m.is_volume:
            vol += float(m.volume)
        else:
            # multi-shell nature floor: sum the closed shells
            for shell in m.split(only_watertight=False):
                if shell.is_volume:
                    vol += float(shell.volume)
    cm3 = vol / 1000.0
    return {
        "count": len(objects),
        "volume_cm3": round(cm3, 1),
        "filament_g": round(cm3 * P.PLA_DENSITY, 1),
        "height_mm": round(max((float(m.bounds[1][2]) for _, m in objects),
                               default=0.0), 1),
    }


def write_preview(path, plates, prototypes, bed, margin, stack_gap=None):
    """A viewer GLB: each bed as a slab, every copy in its material colour."""
    scene = trimesh.Scene()
    pitch_x, pitch_y = bed[0] + 22.0, bed[1] + 22.0
    cols = min(3, len(plates))
    for i, plate in enumerate(plates):
        ox = (i % cols) * pitch_x
        oy = -(i // cols) * pitch_y
        slab = trimesh.creation.box(extents=[bed[0], bed[1], 0.8])
        slab.apply_translation([ox + bed[0] / 2, oy + bed[1] / 2, -0.4])
        slab.visual.vertex_colors = np.tile([38, 42, 49, 255], (len(slab.vertices), 1))
        scene.add_geometry(slab, node_name=f"bed_{plate.index}", geom_name=f"bed_{plate.index}")
        for j, (name, mesh) in enumerate(
                _stack_objects(plate, prototypes, stack_gap)):
            m = mesh.copy()
            m.apply_translation([ox, oy, 0])
            materials.apply_to_mesh(m, name)
            gname = f"p{plate.index:02d}_{j:03d}_{name}"
            scene.add_geometry(m, node_name=gname, geom_name=gname)
    scene.export(path)


def _readme(name, bed, margin, gap, plates, manifest):
    stack_n = int(manifest.get("stack", 1))
    has_surface = any(_tile_surface(part) for part in manifest["parts"])
    layers = "one layer per plate" if stack_n == 1 else f"up to {stack_n} high"
    lines = [
        f"# Bulk print run: `{name}` — set `{manifest.get('set', '')}`",
        "",
        f"Bed: {bed[0]:.0f} x {bed[1]:.0f} x {bed[2]:.0f} mm  |  "
        f"margin {margin:.1f} mm  |  XY gap {gap:.1f} mm "
        f"(tile surfaces 8 mm)  |  {len(plates)} plate(s)  |  {layers}",
        "",
        "| file | pieces | stacks | supports | tallest | solid volume | PLA (solid) |",
        "|---|---|---|---|---|---|---|",
    ]
    for p in manifest["plates"]:
        lines.append(
            f"| `{p.get('file', p['plate'])}.stl` | {p['pieces']} | "
            f"{p.get('stacks', p['pieces'])} | "
            f"**{p.get('supports', 'off')}** | "
            f"{p['height_mm']:.1f} mm | {p['volume_cm3']:.0f} cm3 | "
            f"{p['filament_g']:.0f} g |")
    lines += [
        "",
        "## Print",
        "",
        "1. Open the `.stl` (or `.3mf`) file from the table in Bambu Studio,",
        "   printer **A1 mini**.",
        "2. Keep the layout. Do **not** auto-arrange. Auto-orient a surface",
        "   plate only if it stands the stack on its 7 mm edge (decor face",
        "   vertical), not face-down; a vertical stack needs no supports.",
        "3. 0.4 mm nozzle, 0.20 mm layer, 3 walls, 15% gyroid (tiles are not",
        "   load-bearing; 3 walls is what makes the magnet sockets flex).",
    ]
    support_plates = [str(p["plate"]) for p in manifest["plates"]
                      if p.get("supports") == "normal"]
    if stack_n > 1 and support_plates:
        lines += [
            "4. Supports **ON** on plate(s) " + ", ".join(support_plates)
            + ": type **normal(auto) - NOT tree**,",
            "   placement everywhere, 2 interface layers, top Z distance",
            "   0.2 mm, support threshold **45 deg**. Every other plate: supports",
            "   **OFF**. Set **skirt loops = 0, brim = 0, prime tower = off**,",
            "   and do **not auto-arrange**.",
        ]
    elif stack_n > 1:
        lines += [
            "4. Supports **OFF on every plate**. These are base/wall stacks:",
            "   the release gaps and the breakaway posts carry the next",
            "   copy. Set **skirt loops = 0, brim = 0, prime tower = off**, and",
            "   do **not auto-arrange**. For tall columns use glue stick.",
        ]
    elif has_surface:
        lines += [
            "4. A plate with floor/dais/platform **surfaces** needs supports **ON**,",
            "   normal(auto), placement everywhere, 2 interface layers, top Z",
            "   distance 0.2 mm, threshold 45 deg. The surface's rim overhangs",
            "   the 2 mm skirt, so it needs support even one layer. Base/wall/",
            "   prop plates stay **OFF**. Also set skirt loops = 0, brim = 0.",
        ]
    else:
        lines += [
            "4. Supports **off**. Bases are flat frames; walls print upright",
            "   with their 45 deg caps.",
        ]
    lines += [
        "5. Brim **off**. A brim would bridge the gap and fuse two parts.",
        "   For tall walls use glue stick, not brim.",
        "6. Insert the 4 x 2 mm magnets before gluing a surface to its base.",
        "",
    ]
    if stack_n > 1:
        lines += [
            "## Stacked columns: posts and supports",
            "",
            "- Each column is up to %d copies joined by breakaway ties. The" % stack_n,
            "  ties put material through the air gap, so the slicer accepts the",
            "  stack as one object instead of rejecting",
            "  it for empty layers. **Snip them flush after the print**.",
            "- Wall bases (`base_swall_*`) are **laid on the long outer edge**",
            "  (90 deg about X): local +Y long outer face becomes the top of",
            "  each copy. Copies stack on top along the 12.7 mm thickness",
            "  (0.4 mm release gap, supports OFF), joined by four 1 mm posts on",
            "  that long-face interface. Snip/sand there; bosses, sockets and",
            "  the underside stay clean on vertical faces.",
        ]
        if has_surface:
            lines += [
                "- Surface column: normal supports fill the 0.8 mm gap. The",
                "  **topmost** tile is clean; the **top face of every lower tile",
                "  gets grid scars**. Sand/paint those faces, or stack only",
                "  `base_*` parts, whose top is hidden under the floor surface.",
                "- Surface plates are spaced **8 mm** apart (not the 3 mm base",
                "  gap): the tile's 2 mm rim overhangs the skirt, so supports",
                "  are generated under it even at layer 2, and their bases need",
                "  room. If Bambu says 'G-code paths conflict at layer 2', the",
                "  plate was packed at 3 mm; regenerate it with this version.",
            ]
        lines += [
            "- Base column: supports OFF. The upper band lands on the lower band",
            "  across the 0.4 mm release gap. Snip the posts and separate. Tree",
            "  supports are also safe on a base plate (hidden top), just not needed.",
            "- Plain `template_wall_*` is **NOT bulk-stacked**: walls print",
            "  individually (normal upright pose) from `sets/template/stl/`.",
            "- Wall bases (`base_swall_*`) bulk pose is standing on the long",
            "  edge (local +Y long outer face becomes up): 2x1 footprint",
            "  50.8 x 7.0, height 12.7; a 3-high stack is 38.9 mm tall. Four",
            "  breakaway posts per gap sit on the long-face interface (clear of",
            "  the bosses/sockets, which are now vertical side faces).",
            "- Use the `.stl` file from the table for the stacked plate: it is ONE object, so Bambu",
            "  cannot split or re-arrange the columns. The `.3mf` is one object per",
            "  column; keep its layout and do not auto-arrange.",
            "",
        ]
    lines += [
        "Bambu Studio may warn \"The 3mf file has invalid config, load geometry",
        "data only\" when opening the `.3mf`. That only means a generic 3MF has",
        "no Bambu project settings; click OK. The packed layout and separate",
        "objects are intact. The `.stl` does not show this warning.",
        "",
        "`filament_g` is the solid mesh volume at PLA density "
        f"({P.PLA_DENSITY:.2f} g/cm3); a 15% infill print uses less. "
        "Support material is extra.",
        "",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------- CLI
def parse_parts(text):
    out = {}
    for chunk in text.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "=" not in chunk:
            raise SystemExit(f"--parts entry '{chunk}' must be name=count")
        name, count = chunk.split("=", 1)
        out[name.strip()] = int(count)
    return out


def load_prototypes(counts):
    proto, missing = {}, []
    for name, count in counts.items():
        if count <= 0:
            continue
        path = stlp(f"{name}.stl")
        if not os.path.isfile(path):
            missing.append(name)
            continue
        proto[name] = trimesh.load(path, force="mesh")
        if _on_long_face(name):
            proto[name] = _lay_on_long_face(proto[name])
    if missing:
        raise SystemExit(
            "not built: " + ", ".join(missing)
            + "\n  run  .venv\\Scripts\\python.exe src\\build.py  first")
    batch = []
    for name, count in counts.items():
        if name in proto:
            batch.extend([(name, proto[name])] * count)
    return proto, batch


def slugify(text):
    return "".join(c if c.isalnum() or c in "-_" else "-" for c in text).strip("-")


def set_of(name):
    """The theme set that owns a part, read from stlpaths' canonical path."""
    path = os.path.normpath(stlp(name + ".stl"))
    bits = path.split(os.sep)
    if "sets" in bits:
        i = bits.index("sets")
        if i + 1 < len(bits):
            return bits[i + 1]
    return "misc"


def plate_stems(plates):
    """Name every plate after the item it is printing, not `plate_01`.

    One item on the plate -> its part name.  A mixed plate -> the dominant
    part plus `_mixed`.  If the same item needs several plates they get _1,
    _2, ... suffixes so nothing collides.
    """
    bases = []
    for plate in plates:
        counts = {}
        for p in plate.placements:
            counts[p.name] = counts.get(p.name, 0) + 1
        names = sorted(counts, key=lambda n: (-counts[n], n))
        base = names[0] if len(names) == 1 else names[0] + "_mixed"
        bases.append(slugify(base))
    totals = {}
    for b in bases:
        totals[b] = totals.get(b, 0) + 1
    seen = {}
    stems = []
    for b in bases:
        if totals[b] > 1:
            seen[b] = seen.get(b, 0) + 1
            stems.append(f"{b}_{seen[b]}")
        else:
            stems.append(b)
    return stems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preset", choices=sorted(PRESETS), help="curated print set")
    ap.add_argument("--parts", help="custom list, e.g. floor_plain=18,base_floor=18")
    ap.add_argument("--sets", type=int, default=1, help="repeat the preset N times")
    ap.add_argument("--name", help="output folder (default: preset or custom)")
    ap.add_argument("--bed", default=f"{P.PRINT_BED_X:g}x{P.PRINT_BED_Y:g}x{P.PRINT_BED_Z:g}",
                    help="bed size XxYxZ in mm (default: A1 mini 180x180x180)")
    ap.add_argument("--margin", type=float, default=P.PRINT_MARGIN)
    ap.add_argument("--gap", type=float, default=P.PRINT_GAP,
                    help="clear space between parts (must exceed 2x brim)")
    ap.add_argument("--no-rotate", action="store_true", help="keep every part at 0 deg")
    ap.add_argument("--stack", type=int, default=1, metavar="N",
                    help="put up to N copies in each vertical column (default 1)")
    ap.add_argument("--stack-gap", type=float, default=None, metavar="MM",
                    help="air gap between stacked copies (default: 0.4 base_*, 0.8 surface)")
    ap.add_argument("--max-plates", type=int, help="fail instead of writing more plates")
    ap.add_argument("--dry-run", action="store_true", help="plan only, write nothing")
    ap.add_argument("--no-preview", action="store_true", help="skip the viewer GLB")
    args = ap.parse_args(argv)

    if not args.preset and not args.parts:
        ap.error("give --preset or --parts")

    counts = {}
    if args.preset:
        counts.update({k: v * args.sets for k, v in PRESETS[args.preset].items()})
    if args.parts:
        for k, v in parse_parts(args.parts).items():
            counts[k] = counts.get(k, 0) + v
    if args.sets < 1:
        ap.error("--sets must be >= 1")
    if args.stack < 1:
        ap.error("--stack must be >= 1")
    if args.stack_gap is not None and args.stack_gap <= 0:
        ap.error("--stack-gap must be > 0")
    one_layer = sorted(n for n, c in counts.items()
                       if c > 0 and not _stackable(n))

    bed = tuple(float(v) for v in args.bed.lower().split("x"))
    if len(bed) != 3:
        ap.error("--bed must be XxYxZ")

    name = slugify(args.name or args.preset or "custom")

    proto, all_batch = load_prototypes(counts)

    # Each set owns its own bulk output.  Pack every set separately (and, within
    # a set, bases apart from surfaces/walls) so every file lands under
    # sets/<set>/bulk/<run>/ and is named after the part it prints.
    by_set = {}
    for n, c in counts.items():
        if c > 0:
            by_set.setdefault(set_of(n), {})[n] = c

    jobs = []
    for set_name in sorted(by_set):
        sub = by_set[set_name]
        batch = [(n, proto[n]) for n, c in sub.items()
                 for _ in range(c)]
        plates = []
        for group in _plate_groups(batch):
            gnames = [n for n, _ in group]
            is_tile = any(_tile_surface(n) for n in gnames)
            fam_gap = max(args.gap, 8.0) if is_tile else args.gap
            fam_gap = _plate_gap(gnames, fam_gap)
            plates += pack(group, bed, args.margin, fam_gap,
                           rotate=not args.no_rotate,
                           stack=args.stack, stack_gap=args.stack_gap)
        for i, plate in enumerate(plates, start=1):
            plate.index = i
        jobs.append((set_name, sub, batch, plates, plate_stems(plates)))

    total_plates = sum(len(j[3]) for j in jobs)
    if args.max_plates and total_plates > args.max_plates:
        raise SystemExit(
            f"needs {total_plates} plate(s), --max-plates is {args.max_plates}")

    print(f"bulk run '{name}': {len(all_batch)} pieces -> {total_plates} plate(s)"
          f" in {len(jobs)} set(s)"
          + (f", up to {args.stack} high" if args.stack > 1 else ""))
    if args.stack > 1 and one_layer:
        print(f"  one layer only: {', '.join(one_layer)}")

    for set_name, sub, batch, plates, stems in jobs:
        out_dir = os.path.join(SETS_DIR, set_name, "bulk", name)
        rel_out = os.path.relpath(out_dir, os.path.dirname(SETS_DIR))
        set_one = sorted(n for n in sub if not _stackable(n))
        print(f"  [{set_name}] {len(plates)} plate(s) -> {rel_out}"
              + ("  (dry run)" if args.dry_run else ""))

        if not args.dry_run and plates:
            os.makedirs(out_dir, exist_ok=True)
            for f in os.listdir(out_dir):
                if f.lower().endswith((".stl", ".3mf")):
                    os.remove(os.path.join(out_dir, f))   # stale plate names

        manifest = {"name": name, "set": set_name,
                    "bed": bed, "margin": args.margin,
                    "gap": _plate_gap(sub.keys(), args.gap),
                    "stack": args.stack, "stack_gap_mm": args.stack_gap,
                    "one_layer": set_one,
                    "preset": args.preset, "sets": args.sets, "parts": sub,
                    "plates": []}
        total_g = 0.0
        for plate, stem in zip(plates, stems):
            objects = _stack_objects(plate, proto, args.stack_gap)
            bodies = check_plate(plate, proto, bed, args.margin,
                                 stack_gap=args.stack_gap, objects=objects)
            stats = _stats(objects)
            stats["count"] = len(plate.placements)   # real pieces, not columns
            stats["bodies"] = bodies
            total_g += stats["filament_g"]
            counts_on_plate = {}
            for p in plate.placements:
                counts_on_plate[p.name] = counts_on_plate.get(p.name, 0) + 1
            supports = any(_tile_surface(n) for n in counts_on_plate)
            # fill is the 2D footprint of the columns, not one layer
            area = sum(p.w * p.h for p in {
                p.stack: p for p in plate.placements
            }.values())
            fill = 100.0 * area / (bed[0] * bed[1])
            print(f"    {stem}.stl: {stats['count']:2d} pieces "
                  f"({plate.stacks} stacks), fill {fill:4.0f}%, "
                  f"tallest {stats['height_mm']:5.1f} mm, "
                  f"{stats['filament_g']:6.0f} g solid, "
                  f"supports {'NORMAL' if supports else 'off'}")
            for part, n in sorted(counts_on_plate.items()):
                print(f"        {n:2d} x {part}")
            manifest["plates"].append({
                "plate": plate.index,
                "file": stem,
                "pieces": stats["count"],
                "stacks": plate.stacks,
                "supports": "normal" if supports else "off",
                "bodies": stats["bodies"],
                "parts": counts_on_plate,
                "fill_pct": round(fill, 1),
                "height_mm": stats["height_mm"],
                "volume_cm3": stats["volume_cm3"],
                "filament_g": stats["filament_g"],
                "placements": [
                    {"name": p.name, "x": round(p.x, 2), "y": round(p.y, 2),
                     "rot": p.rot, "w": round(p.w, 2), "h": round(p.h, 2),
                     "z": round(p.z, 2), "z0": round(p.z0, 2), "stack": p.stack}
                    for p in plate.placements
                ],
            })
            if not args.dry_run:
                stl_path = os.path.join(out_dir, stem + ".stl")
                mf_path = os.path.join(out_dir, stem + ".3mf")
                merged = trimesh.util.concatenate([m for _, m in objects])
                merged.export(stl_path)
                # On a stack run `objects` is one connected column per stack;
                # on a one-layer run it is one object per part.  Either way the
                # columns do not overlap, so the slicer keeps the layout.
                write_3mf(mf_path, objects, f"{name} {set_name} {stem}")
                print(f"    write {rel_out}/{stem}.stl")
                print(f"    write {rel_out}/{stem}.3mf")

        manifest["total_filament_g"] = round(total_g, 1)
        print(f"    total: {total_g:.0f} g solid PLA-equivalent")

        if args.dry_run:
            continue
        with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)
        with open(os.path.join(out_dir, "README.md"), "w", encoding="utf-8") as f:
            f.write(_readme(name, bed, args.margin, manifest["gap"], plates, manifest))
        if not args.no_preview:
            os.makedirs(WEB_DIR, exist_ok=True)
            preview = os.path.join(WEB_DIR, f"bulk_{name}_{set_name}.glb")
            write_preview(preview, plates, proto, bed, args.margin, args.stack_gap)
            print(f"    write {os.path.relpath(preview, os.path.dirname(WEB_DIR))}")

    if args.dry_run:
        print("  dry run: nothing written")
    else:
        print(f"done: {len(jobs)} set folder(s) under sets/<set>/bulk/{name}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
