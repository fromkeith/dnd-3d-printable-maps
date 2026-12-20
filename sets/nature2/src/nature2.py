#!/usr/bin/env python3
"""nature2 floors: the locked 2D concepts as decorated SURFACES on
`base_floor` (art-first woodland set).

Two floors are kept from the first round; `floor_path` and `floor_roots` were
dropped after review and went back to the drawing board (round-2 concepts:
grass / dirt / meadow, see `docs/reference/nature2/concept/`). Each built floor
mirrors its SELECTED 2D variant in `sets/nature2/src/canvas/facet.html`
(variant renders: `tmp/nature2/variants/`, picks in PROPS.md):

  floor_litter  <- floor_litter v1: 20 hero leaf blades (10 brown, 10 green)
                   with a fine midrib and a slight curl, 24 small filler leaves,
                   twigs, lobed tan + green ground patches and a few stones
  floor_bedrock <- floor_moss v2: soft cloudy grey slab, fine dark pebble
                   chips (half low bumps, half small shallow pits) along lump
                   outlines, and ragged faceted moss cushions; no hummocks and
                   no crevice grooves (the earlier hummock build was an invented
                   design that was never in the concept)

Geometry is authored in the surface frame (z = 0 = plate top) and mounted by
`_mount_surface` at its declared height. Everything is periodic on the 50.8 mm
tile (integer-frequency waves / wrapped feature copies). The 5-ft division is
MODELLED, never painted: `_grid_cut` uses the shared house major-joint profile
(`geo.grid_channel_cuts`: 0.8 mm flat-bottom channel, bevelled shoulders
opening to 2.8 mm carried up through every raised feature that crosses the
line, R7.15) over a flat shoulder strip in the soil heightfield. Every floor is
one watertight body (R7.13) and stays mini-friendly: fine 2D texture becomes
low embossed relief, not standing posts or mounds. Colour is region-painted:
each vertex carries a semantic material token (soil / wood / leaf / moss /
stone / pebble / vein) and `src/materials.py` owns the palette hexes (R8.1).
"""
from __future__ import annotations

import math

import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from scipy import ndimage
import trimesh
from trimesh.boolean import difference, intersection, union
from trimesh.geometry import align_vectors
from trimesh.transformations import rotation_matrix, translation_matrix

import geo
import materials
import params as P


# ----------------------------------------------------------- periodic fields
def _fbm_xy(X, Y, T, seed, octaves=4, base=1, grow=2):
    """Tileable smooth noise from integer-frequency waves (period exactly T)."""
    rng = np.random.default_rng(seed)
    out = np.zeros_like(X, dtype=np.float64)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        fx = int(rng.integers(base, base + 2 + grow * o))
        fy = int(rng.integers(base, base + 2 + grow * o))
        px = float(rng.uniform(0, 2 * np.pi))
        py = float(rng.uniform(0, 2 * np.pi))
        out += amp * np.sin(2 * np.pi * fx * X / T + px) * \
            np.sin(2 * np.pi * fy * Y / T + py)
        total += amp
        amp *= 0.55
    return out / max(total, 1e-9)


def _value_noise_xy(X, Y, T, n, seed):
    """Irregular, tileable value noise (wrapped grid lookup)."""
    rng = np.random.default_rng(seed)
    g = rng.random((n, n)).astype(np.float32)
    u = (X / T + 0.5) * n
    v = (Y / T + 0.5) * n
    return ndimage.map_coordinates(g, [u, v], order=1, mode="grid-wrap")


def _sample(field, xs, x, y):
    """Bilinear lookup in a field sampled on `xs` (both axes)."""
    n = len(xs) - 1
    ix = (x - xs[0]) / (xs[-1] - xs[0]) * n
    iy = (y - xs[0]) / (xs[-1] - xs[0]) * n
    return float(ndimage.map_coordinates(field, [[ix], [iy]], order=1,
                                         mode="nearest")[0])


def _wrap_copies(cx, cy, r, T):
    """Centres plus wrapped copies so a feature crossing the edge repeats."""
    dxs, dys = [0.0], [0.0]
    if cx + r > T / 2:
        dxs.append(-T)
    if cx - r < -T / 2:
        dxs.append(T)
    if cy + r > T / 2:
        dys.append(-T)
    if cy - r < -T / 2:
        dys.append(T)
    return [(cx + dx, cy + dy) for dx in dxs for dy in dys]


def grid_lines(T=P.TILE):
    n = int(round(T / P.GRID))
    return [k * P.GRID for k in range(-(n // 2) + 1, n // 2)]


def _clears_grid(poly, margin=0.10, T=P.TILE):
    """True if `poly` stays clear of the modelled joint's 2.8 mm opening."""
    xmin, ymin, xmax, ymax = poly.bounds
    pad = P.GRID_CHANNEL_BEVEL_W / 2.0 + margin
    for g in grid_lines(T):
        if xmin < g + pad and xmax > g - pad:
            return False
        if ymin < g + pad and ymax > g - pad:
            return False
    return True


def _on_grid(x, y, clear, T=P.TILE):
    """True if a point at (x, y) is within `clear` of a modelled grid joint."""
    pad = P.GRID_CHANNEL_BEVEL_W / 2.0 + clear
    return any(abs(x - g) < pad or abs(y - g) < pad for g in grid_lines(T))


# ------------------------------------------------------------- mesh helpers
def _heightfield_solid(xs, ys, top, bottom):
    """Closed slab whose top is a heightfield and bottom is flat."""
    nx, ny = len(xs), len(ys)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    tv = np.column_stack([X.ravel(), Y.ravel(), top.ravel()])
    bv = np.column_stack([X.ravel(), Y.ravel(), np.full(X.size, bottom)])
    verts = np.vstack([tv, bv])
    tid = lambda i, j: i * ny + j
    bid = lambda i, j: nx * ny + i * ny + j
    faces = []
    for i in range(nx - 1):
        for j in range(ny - 1):
            faces += [[tid(i, j), tid(i + 1, j), tid(i + 1, j + 1)],
                      [tid(i, j), tid(i + 1, j + 1), tid(i, j + 1)]]
            faces += [[bid(i, j), bid(i + 1, j + 1), bid(i + 1, j)],
                      [bid(i, j), bid(i, j + 1), bid(i + 1, j + 1)]]
    for j in range(ny - 1):
        faces += [[tid(0, j), tid(0, j + 1), bid(0, j + 1)],
                  [tid(0, j), bid(0, j + 1), bid(0, j)]]
        faces += [[tid(nx - 1, j), bid(nx - 1, j), bid(nx - 1, j + 1)],
                  [tid(nx - 1, j), bid(nx - 1, j + 1), tid(nx - 1, j + 1)]]
    for i in range(nx - 1):
        faces += [[tid(i, 0), bid(i, 0), bid(i + 1, 0)],
                  [tid(i, 0), bid(i + 1, 0), tid(i + 1, 0)]]
        faces += [[tid(i, ny - 1), tid(i + 1, ny - 1), bid(i + 1, ny - 1)],
                  [tid(i, ny - 1), bid(i + 1, ny - 1), bid(i, ny - 1)]]
    m = trimesh.Trimesh(vertices=verts, faces=np.array(faces), process=True)
    m.fix_normals()
    if m.volume < 0:
        m.invert()
    return m


def _largest_body(m):
    """Drop zero-volume boolean dust; keep the printable body."""
    parts = m.split(only_watertight=False)
    if len(parts) <= 1:
        return m
    return max(parts, key=lambda b: abs(float(b.volume)))


def _mount_surface(decorated, h):
    """Glue the decorated top onto the surface plate its declared height leaves."""
    top = float(decorated.bounds[1][2])
    plate_h = h - top
    if plate_h < P.NATURE_PLATE_MIN - 0.12:
        raise ValueError(
            f"nature2 surface: declared height {h:.2f} mm leaves {plate_h:.2f} "
            f"mm of plate under {top:.2f} mm of relief (R1.1 wants "
            f"{P.NATURE_PLATE_MIN:.2f}, channel floor adds 0.12)")
    rim = P.TILE - 2 * P.LOCATE_CLEAR
    dec = intersection(
        [decorated,
         geo.box(-rim / 2, rim / 2, -rim / 2, rim / 2, -200.0, 200.0)],
        engine="manifold")
    dec.apply_translation([0.0, 0.0, P.BASE_H + plate_h])
    dec = intersection([dec, geo.box(-200.0, 200.0, -200.0, 200.0,
                                     P.BASE_H, 200.0)], engine="manifold")
    body = geo.surface_body(P.TILE, P.TILE, plate_h)
    return union([body, dec], engine="manifold")


_GRID_SHOULDER_BASE = 0.36                 # soil base level along the joint
_GRID_TOP = _GRID_SHOULDER_BASE + P.NATURE_GRID_SINK
_GRID_FLOOR = 0.12                         # channel floor above the plate top


def _grid_cut(body, ztop=_GRID_TOP, floor_z=_GRID_FLOOR):
    """Cut the 5-ft division with the shared house major-joint profile (R7.15).

    Same modelled cutter every dressed floor uses (`geo.grid_channel_cuts`): a
    0.8 mm flat-bottom channel, bevelled shoulders opening to 2.8 mm at the
    walkable plane, and a vertical slot of that same 2.8 mm width carried up
    through any raised feature crossing the line. The division is carved into
    the print itself, never implied by paint; the soil heightfield is flattened
    in a shoulder strip along the joint (`_soil_base`) so the modelled bevel
    lands on a consistent level all the way round.
    """
    T = P.TILE
    cuts = list(geo.grid_channel_cuts(T, T, ztop, floor=floor_z))
    bw = P.GRID_CHANNEL_BEVEL_W
    z0 = ztop - 0.005
    cuts.append(geo.box(-bw / 2, bw / 2, -T / 2 - 1, T / 2 + 1, z0, 80.0))
    cuts.append(geo.box(-T / 2 - 1, T / 2 + 1, -bw / 2, bw / 2, z0, 80.0))
    cutter = union(cuts, engine="manifold")
    return difference([body, cutter], engine="manifold")


def _finish(body, h, paint, rim):
    """Crop to the rim, mount on the plate at declared height, paint regions."""
    body = intersection(
        [body, geo.box(-rim / 2, rim / 2, -rim / 2, rim / 2, -20, 80)],
        engine="manifold")
    body = _largest_body(body)
    top = float(body.bounds[1][2])
    plate_h = h - top
    body = _largest_body(_mount_surface(body, h))
    return paint.apply(body, P.BASE_H + plate_h)


# --------------------------------------------------------------- region paint
class _Paint:
    """Semantic vertex labels; `materials.REGION_PALETTE` owns the colours.

    Only real material regions are painted. Nothing here draws the 5-ft grid:
    that line is the modelled joint cut by `_grid_cut`.
    """

    def __init__(self, base="soil", base_field=None):
        self.base = materials.region_index(base)
        self.base_field = base_field
        self.regions = []       # (kind_idx, shapely polygon, zmin local mm)

    def add(self, kind, geom, zmin=0.0):
        """Paint `geom`; zmin is a height above the plate top (local frame).

        Only the decorated top (local z >= 0) is ever region-painted, so the
        plate rim and the locating skirt keep the base colour. Features pass
        their own soil-level zmin where they must not tint the soil beneath
        them (low grass blades, raised pads, rocks, cushions).
        """
        if geom is None or geom.is_empty:
            return
        k = materials.region_index(kind)
        parts = [geom] if geom.geom_type == "Polygon" else (
            list(geom.geoms) if geom.geom_type in ("MultiPolygon",
                                                   "GeometryCollection") else [])
        for g in parts:
            if g.geom_type == "Polygon" and not g.is_empty and g.area > 0.02:
                self.regions.append((k, g, float(zmin)))

    def apply(self, mesh, z_plate=0.0):
        v = np.asarray(mesh.vertices, dtype=np.float64)
        n = len(v)
        x, y = v[:, 0], v[:, 1]
        zl = v[:, 2] - z_plate           # height above the plate top
        # the cut face at the tile rim stays base-coloured (no leaf/grass
        # strips on the tile side where a wrapped feature meets the edge)
        rim_half = (P.TILE - 2 * P.LOCATE_CLEAR) / 2.0
        edge = np.maximum(np.abs(x), np.abs(y)) >= rim_half - 0.015
        idx = np.full(n, self.base, dtype=np.uint8)
        if self.base_field is not None:
            # heightfield ground: the decorated top (local z >= 0) gets the
            # terrain's own colour field; the plate rim / skirt below it keeps
            # the base colour (dark earth sides, like the concept slab)
            top = zl >= -0.002
            if np.any(top):
                idx[top] = np.asarray(self.base_field(x[top], y[top]),
                                      dtype=np.uint8)
        for k, g, zmin in self.regions:
            xmin, ymin, xmax, ymax = g.bounds
            cand = np.nonzero((x >= xmin) & (x <= xmax)
                              & (y >= ymin) & (y <= ymax)
                              & (zl >= zmin - 1e-6) & (~edge))[0]
            if len(cand) == 0:
                continue
            hit = shapely.intersects_xy(g, x[cand], y[cand])
            idx[cand[hit]] = k
        mesh.metadata["region_idx"] = idx
        return mesh


# ---------------------------------------------------------- feature builders
def _soil_base(seed, level=0.34, amp=0.14, grain=0.10):
    """Periodic soil heightfield WITHOUT the grid channel (that is cut later)."""
    T, n = P.TILE, P.NATURE2_GRID
    xs = np.linspace(-T / 2, T / 2, n + 1)
    X, Y = np.meshgrid(xs, xs, indexing="ij")
    f = _fbm_xy(X, Y, T, seed, 4)
    v = _value_noise_xy(X, Y, T, 40, seed + 7)
    g = _value_noise_xy(X, Y, T, 90, seed + 8)
    cr = _value_noise_xy(X, Y, T, 140, seed + 9)
    base = (level + amp * (0.5 + 0.5 * f) + grain * (v - 0.5) * 2.0
            + 0.06 * (g - 0.5) * 2.0 + 0.028 * (cr - 0.5) * 2.0)
    base = np.clip(base, 0.20, 0.72)
    # flat shoulder strip along the 5-ft joint lines so the modelled chamfered
    # groove (`_grid_cut`) lands at one consistent level all the way round
    d = np.minimum(np.abs(X - np.round(X / P.GRID) * P.GRID),
                   np.abs(Y - np.round(Y / P.GRID) * P.GRID))
    w = np.clip((d - 1.55) / 1.45, 0.0, 1.0)
    w = w * w * (3.0 - 2.0 * w)
    base = _GRID_SHOULDER_BASE + (base - _GRID_SHOULDER_BASE) * w
    return xs, base


def _pane(base):
    """Soil top in the surface frame: soil + the sink the grid channel frees."""
    return base + P.NATURE_GRID_SINK


def _poly_from_polar(cx, cy, rx, ry, rng, n=8, jitter=(0.78, 1.08), ang=0.0):
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    a0 = rng.uniform(0, 2 * math.pi)
    for i in range(n):
        a = a0 + 2 * math.pi * i / n + rng.uniform(-0.24, 0.24) * (2 * math.pi / n)
        rr = rng.uniform(*jitter)
        x, y = rx * rr * math.cos(a), ry * rr * math.sin(a)
        pts.append((cx + ca * x - sa * y, cy + sa * x + ca * y))
    return Polygon(pts)


def _lobed_blob(cx, cy, rx, ry, rng, lobes=3, ang=0.0, jitter=(0.78, 1.06)):
    """Organic multi-lobed patch outline (union of overlapping ellipses).

    The 2D plates draw patches as ragged multi-lobe blobs; a plain polar
    polygon read too much like a gear. Keeps the outline simple (no holes).
    """
    ca, sa = math.cos(ang), math.sin(ang)

    def rot(x, y):
        return cx + ca * x - sa * y, cy + sa * x + ca * y

    shapes = []
    main = []
    for i in range(11):
        a = 2 * math.pi * i / 11
        rr = rng.uniform(*jitter)
        main.append(rot(rx * rr * math.cos(a), ry * rr * math.sin(a)))
    shapes.append(Polygon(main))
    for _ in range(max(0, int(lobes) - 1)):
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(0.38, 0.78)
        lr = rng.uniform(0.42, 0.72)
        lx, ly = math.cos(a) * rx * d, math.sin(a) * ry * d
        a0 = rng.uniform(0, 2 * math.pi)
        lobe = []
        for i in range(9):
            aa = a0 + 2 * math.pi * i / 9
            rr = rng.uniform(*jitter)
            lobe.append(rot(lx + rx * lr * rr * math.cos(aa),
                            ly + ry * lr * rr * math.sin(aa)))
        shapes.append(Polygon(lobe))
    geom = unary_union(shapes)
    if geom.geom_type == "MultiPolygon":
        geom = max(geom.geoms, key=lambda g: g.area)
    geom = geom.simplify(0.045, preserve_topology=True)
    if geom.geom_type != "Polygon" or geom.is_empty or geom.area < 0.12:
        return _poly_from_polar(cx, cy, rx, ry, rng, n=9, jitter=jitter, ang=ang)
    if geom.interiors:
        geom = Polygon(geom.exterior)
    return geom


def _reach(poly, cx, cy):
    """Wrap radius covering a polygon built around (cx, cy)."""
    xmin, ymin, xmax, ymax = poly.bounds
    return max(abs(cx - xmin), abs(xmax - cx), abs(cy - ymin),
               abs(ymax - cy)) + 0.25


def _faceted(poly, z0, z_top, taper=0.7, top_jitter=0.0, rng=None):
    """Extruded irregular polygon with a tapered, slightly uneven top."""
    h = z_top - z0
    m = trimesh.creation.extrude_polygon(poly, height=h)
    v = np.asarray(m.vertices, dtype=float).copy()
    v[:, 2] += z0
    top = v[:, 2] > z_top - 1e-6
    c = poly.centroid
    v[top, 0] = c.x + (v[top, 0] - c.x) * taper
    v[top, 1] = c.y + (v[top, 1] - c.y) * taper
    if top_jitter and rng is not None:
        v[top, 2] += rng.uniform(-top_jitter, top_jitter * 0.4,
                                 size=int(top.sum()))
    m.vertices = v
    m.fix_normals()
    return m


def _poly_span(pane, xs, poly):
    """(min, max) soil height under a footprint polygon."""
    c = poly.centroid
    pts = [(c.x, c.y)]
    for px, py in list(poly.exterior.coords)[:-1]:
        pts.append((px, py))
        pts.append((0.5 * (c.x + px), 0.5 * (c.y + py)))
    zs = [_sample(pane, xs, px, py) for px, py in pts]
    return min(zs), max(zs)


def _rect_poly(cx, cy, L, W, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2)]
    return Polygon([(cx + ca * x - sa * y, cy + sa * x + ca * y)
                    for x, y in pts])


def _add_chip(parts, paint, pane, xs, rng, cx, cy, rx, ry, relief,
              kind="stone", sides=5, taper=0.62, jitter=(0.72, 1.06),
              ang=None, top_jitter=0.02, clear_grid=True, margin=0.10):
    """Add one faceted low stone/grit chip (+ wrapped copies). False if skipped."""
    T = P.TILE
    ang = rng.uniform(0, math.pi) if ang is None else ang
    poly = _poly_from_polar(cx, cy, rx, ry, rng, n=sides, jitter=jitter, ang=ang)
    if poly.area < 0.08:
        return False
    if clear_grid and not _clears_grid(poly, margin):
        return False
    for wx, wy in _wrap_copies(cx, cy, max(rx, ry) * 1.15 + 0.2, T):
        pp = affinity.translate(poly, xoff=wx - cx, yoff=wy - cy)
        lo, hi = _poly_span(pane, xs, pp)
        parts.append(_faceted(pp, lo - 0.12, hi + relief, taper=taper,
                              top_jitter=top_jitter, rng=rng))
        paint.add(kind, pp, zmin=hi + 0.03)
    return True


def _patch_clusters(parts, paint, pane, xs, rng, T, kind, n_clusters, r_range,
                    pick=None, pad_h=0.42):
    """Crisp lobed ground patches: clusters of 1-3 low irregular pads."""
    placed, tries = 0, 0
    while placed < n_clusters and tries < 80 * n_clusters:
        tries += 1
        cx = rng.uniform(-T / 2, T / 2)
        cy = rng.uniform(-T / 2, T / 2)
        if pick is not None and not pick(cx, cy):
            continue
        r0 = rng.uniform(*r_range)
        blobs = [(cx, cy, r0)]
        for _ in range(int(rng.integers(0, 3))):
            a = rng.uniform(0, 2 * math.pi)
            d = r0 * rng.uniform(0.45, 0.80)
            blobs.append((cx + d * math.cos(a), cy + d * math.sin(a),
                          r0 * rng.uniform(0.55, 0.82)))
        for bx, by, br in blobs:
            sq = rng.uniform(0.68, 0.95)
            ang = rng.uniform(0, math.pi)
            poly = _lobed_blob(bx, by, br, br * sq, rng,
                               lobes=int(rng.integers(2, 4)), ang=ang,
                               jitter=(0.80, 1.07))
            for wx, wy in _wrap_copies(bx, by, _reach(poly, bx, by), T):
                pp = affinity.translate(poly, xoff=wx - bx, yoff=wy - by)
                lo, hi = _poly_span(pane, xs, pp)
                parts.append(_faceted(pp, lo - 0.12, hi + pad_h, taper=0.93,
                                      top_jitter=0.02, rng=rng))
                paint.add(kind, pp, zmin=hi + 0.03)
        placed += 1


# ---- leaf (concept hero leaf: pointed oval blade + fine raised midrib) ----
def _leaf_outline(L, W):
    """Local (origin-centred, long axis = y) pointed-oval leaf outline."""
    N = 12
    pts = []
    for side in (1, -1):
        idxs = range(N + 1) if side == 1 else range(N - 1, 0, -1)
        for i in idxs:
            t = i / N
            u = 1.0 - t
            x = side * (3 * u * u * t * W + 3 * u * t * t * (0.85 * W))
            y = (u ** 3 * (-0.55 * L) + 3 * u * u * t * (-0.22 * L)
                 + 3 * u * t * t * (0.26 * L) + t ** 3 * (0.55 * L))
            pts.append((x, y))
    return Polygon(pts)


def _vein_local(L, w=0.60):
    return Polygon([(-w / 2, -0.42 * L), (w / 2, -0.42 * L),
                    (w / 2, 0.40 * L), (-w / 2, 0.40 * L)])


def _bend_val(y, L, bend):
    u = np.clip((np.asarray(y) / L + 0.55) / 1.10, 0.0, 1.0)
    return bend * 0.075 * L * np.sin(np.pi * u)


def _bend_poly(poly, L, bend):
    if abs(bend) < 1e-6:
        return poly
    pts = [(float(x) + float(_bend_val(y, L, bend)), float(y))
           for x, y in list(poly.exterior.coords)[:-1]]
    return Polygon(pts)


def _xf_poly(poly, cx, cy, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(cx + ca * x - sa * y, cy + sa * x + ca * y)
           for x, y in list(poly.exterior.coords)[:-1]]
    return Polygon(pts)


def _ridge_local(L, w=0.60, h=0.20, z0=0.62, y0=0.42, y1=0.40):
    """Fine triangular midrib prism in the leaf's local frame."""
    tri = [(-w / 2, z0), (w / 2, z0), (0.0, z0 + h)]
    verts = []
    for yy in (-y0 * L, y1 * L):
        for xx, zz in tri:
            verts.append([xx, yy, zz])
    faces = []
    for a, b in ((0, 2), (2, 1), (1, 0)):
        faces += [[a, b, b + 3], [a, b + 3, a + 3]]
    faces += [[0, 1, 2], [3, 5, 4]]
    m = trimesh.Trimesh(vertices=np.array(verts, float),
                        faces=np.array(faces), process=True)
    m.fix_normals()
    return m


def _leaf_mesh(cx, cy, z0, L, W, ang, t1, t2, thick=0.68, bend=0.0):
    blade = trimesh.creation.extrude_polygon(_leaf_outline(L, W), height=thick)
    # chamfer the blade edge: inset the top face so the leaf reads as a thin
    # blade with a soft bevel instead of a slab with vertical walls
    bv = np.asarray(blade.vertices, dtype=float).copy()
    top = bv[:, 2] > thick - 1e-6
    bv[top, :2] *= 0.86
    blade.vertices = bv
    blade.fix_normals()
    ridge = _ridge_local(L, z0=thick - 0.05)
    m = union([blade, ridge], engine="manifold")
    if abs(bend) > 1e-6:
        mv = np.asarray(m.vertices, dtype=float).copy()
        mv[:, 0] += _bend_val(mv[:, 1], L, bend)
        m.vertices = mv
    T4 = (translation_matrix([cx, cy, z0])
          @ rotation_matrix(ang, [0, 0, 1])
          @ rotation_matrix(t1, [1, 0, 0])
          @ rotation_matrix(t2, [0, 1, 0]))
    m.apply_transform(T4)
    return m


def _place_leaf(parts, paint, pane, xs, cx, cy, L, W, ang, kind, rng,
                thick=0.68):
    """Add a leaf (+ wrapped copies) and its paint footprints. False if on grid."""
    T = P.TILE
    bend = rng.uniform(-1.0, 1.0)
    outline = _bend_poly(_leaf_outline(L, W), L, bend)
    vein = _bend_poly(_vein_local(L, 0.60), L, bend)
    world = _xf_poly(outline, cx, cy, ang)
    if not _clears_grid(world, 0.10):
        return False
    t1, t2 = rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04)
    for wx, wy in _wrap_copies(cx, cy, L / 2 + 0.3, T):
        wp = _xf_poly(outline, wx, wy, ang)
        lo, _hi = _poly_span(pane, xs, wp)
        parts.append(_leaf_mesh(wx, wy, lo - 0.10, L, W, ang, t1, t2, thick,
                                bend))
        # eroded outline: blade top face painted; the chamfer wall base and any
        # clipped soil vertices sit outside it and stay soil-coloured
        paint.add(kind, wp.buffer(-0.06))
        paint.add("vein", _xf_poly(vein, wx, wy, ang))
    return True


# ------------------------------------------------------------------ litter
def floor_litter(seed: int = 1) -> trimesh.Trimesh:
    """Leaf-litter carpet = locked concept `floor_litter` v1, on base_floor."""
    T, rim = P.TILE, P.TILE - 2 * P.LOCATE_CLEAR
    xs, base = _soil_base(seed + 100, level=0.34, amp=0.13, grain=0.10)
    pane = _pane(base)
    paint = _Paint(base="soil")
    body = _heightfield_solid(xs, xs, pane, -0.5)
    parts = [body]
    rng = np.random.default_rng(seed + 1)

    # crisp lobed ground patches: tan (wood) + green (leaf)
    _patch_clusters(parts, paint, pane, xs, rng, T, "wood", 10, (1.30, 2.50))
    _patch_clusters(parts, paint, pane, xs, rng, T, "leaf", 12, (1.30, 2.50))

    # twigs (wood strokes in the concept)
    n_twig = 0
    for _ in range(80):
        if n_twig >= 6:
            break
        L = rng.uniform(2.8, 5.8)
        ang = rng.uniform(0, math.pi)
        cx = rng.uniform(-T / 2 + 3.0, T / 2 - 3.0)
        cy = rng.uniform(-T / 2 + 3.0, T / 2 - 3.0)
        fp = _rect_poly(cx, cy, L, 0.86, ang)
        if not _clears_grid(fp, 0.10):
            continue
        lo = _sample(pane, xs, cx, cy)
        for wx, wy in _wrap_copies(cx, cy, L / 2 + 0.3, T):
            m = trimesh.creation.box(extents=[L, 0.84, 0.84])
            m.apply_transform(translation_matrix([wx, wy, lo + 0.22])
                              @ rotation_matrix(ang, [0, 0, 1]))
            parts.append(m)
            paint.add("wood", affinity.translate(fp, xoff=wx - cx, yoff=wy - cy),
                      zmin=lo + 0.30)
        n_twig += 1

    # small pale stones in the litter (a few chips in the concept)
    n_stone = 0
    for _ in range(80):
        if n_stone >= 8:
            break
        cx = rng.uniform(-T / 2 + 1.6, T / 2 - 1.6)
        cy = rng.uniform(-T / 2 + 1.6, T / 2 - 1.6)
        if _add_chip(parts, paint, pane, xs, rng, cx, cy,
                     rng.uniform(0.42, 0.72), rng.uniform(0.34, 0.56),
                     rng.uniform(0.34, 0.46), kind="stone", sides=5,
                     taper=0.70, jitter=(0.80, 1.06)):
            n_stone += 1

    # filler leaves (under-layer; small readable curled blades)
    n_small = 0
    for _ in range(300):
        if n_small >= 24:
            break
        L = rng.uniform(2.0, 3.1)
        Wd = rng.uniform(1.25, 1.85)
        ang = rng.uniform(0, 2 * np.pi)
        cx = rng.uniform(-T / 2 + 2.2, T / 2 - 2.2)
        cy = rng.uniform(-T / 2 + 2.2, T / 2 - 2.2)
        r = rng.random()
        kind = "wood" if r < 0.38 else ("leaf" if r < 0.82 else "moss")
        if _place_leaf(parts, paint, pane, xs, cx, cy, L, Wd, ang, kind, rng,
                       thick=0.66):
            n_small += 1

    # 20 hero leaves on a jittered 5 x 4 grid so they spread over the tile:
    # 10 brown (wood), 10 green (leaf), sizes of the selected variant v1
    sizeK = 0.82
    cols, rows = 5, 4
    cells = [(c, r) for c in range(cols) for r in range(rows)]
    rng.shuffle(cells)
    hero_c = []
    for i in range(20):
        kind = "wood" if i % 2 == 0 else "leaf"
        for attempt in range(90):
            c, r = (cells[i] if attempt == 0
                    else (int(rng.integers(0, cols)), int(rng.integers(0, rows))))
            cx = -T / 2 + (c + 0.5 + rng.uniform(-0.42, 0.42)) * (T / cols)
            cy = -T / 2 + (r + 0.5 + rng.uniform(-0.42, 0.42)) * (T / rows)
            if any((cx - ux) ** 2 + (cy - uy) ** 2 < 3.3 ** 2
                   for ux, uy in hero_c):
                continue
            L = T * (0.105 + rng.uniform(0, 0.045)) * sizeK
            Wd = T * (0.050 + rng.uniform(0, 0.020)) * sizeK
            ang = rng.uniform(0, 2 * np.pi)
            if _place_leaf(parts, paint, pane, xs, cx, cy, L, Wd, ang, kind, rng):
                hero_c.append((cx, cy))
                break

    body = union(parts, engine="manifold")
    body = _grid_cut(body)
    return _finish(body, P.NATURE2_LITTER_H, paint, rim)


# ------------------------------------------------------------------ bedrock
def floor_bedrock(seed: int = 2) -> trimesh.Trimesh:
    """Bedrock slab = locked concept `floor_moss` v2, a SURFACE on base_floor.

    Softly cloudy grey slab, fine dotted dark pebble marks along the outlines
    of the concept's rock lumps (half low bumps, half small shallow pits), and
    ragged faceted moss cushions. No hummocks, no crevice grooves, no straight
    joints.
    """
    T, rim = P.TILE, P.TILE - 2 * P.LOCATE_CLEAR
    xs, base = _soil_base(seed + 200, level=0.36, amp=0.14, grain=0.12)
    pane = _pane(base)
    paint = _Paint(base="bedrock")
    body = _heightfield_solid(xs, xs, pane, -0.5)
    rng = np.random.default_rng(seed + 2)

    # the slab keeps its softly cloudy heightfield: broad raised "plates"
    # read as broken ice sheets and were dropped
    slab = body

    # ---- dark pebble marks along lump outlines: low bumps + shallow pits --
    lumps = [
        (0.16, 0.20, 0.14, 0.12), (0.38, 0.18, 0.16, 0.13),
        (0.60, 0.22, 0.15, 0.12), (0.82, 0.18, 0.14, 0.11),
        (0.24, 0.44, 0.16, 0.13), (0.48, 0.40, 0.15, 0.12),
        (0.72, 0.44, 0.16, 0.13), (0.90, 0.42, 0.12, 0.11),
        (0.20, 0.68, 0.15, 0.12), (0.44, 0.66, 0.17, 0.13),
        (0.68, 0.70, 0.15, 0.12), (0.86, 0.66, 0.13, 0.11),
    ]
    for _ in range(10):
        lumps.append((rng.uniform(0.10, 0.90), rng.uniform(0.10, 0.90),
                      rng.uniform(0.05, 0.11), rng.uniform(0.04, 0.09)))
    raised = []
    pit_cutters = []
    for (fx, fy, frx, fry) in lumps:
        cx = T * (fx - 0.5)
        cy = T * (0.5 - fy)
        rx, ry = T * frx, T * fry
        a0 = rng.uniform(0, 2 * math.pi)
        ring = []
        for k in range(9):
            a = a0 + (k / 9.0) * 2 * math.pi
            rr = 0.76 + rng.random() * 0.42
            ring.append((cx + math.cos(a) * rx * rr,
                         cy + math.sin(a) * ry * rr))
        ring.append(ring[0])
        line = LineString(ring)
        perim = line.length
        n_chip = max(3, int(round(perim / 2.15)))
        for k in range(n_chip):
            if rng.random() < 0.30:
                continue
            s = (k + rng.uniform(0.2, 0.8)) / n_chip
            pt = line.interpolate(s * perim)
            p0 = line.interpolate(max(0.0, s * perim - 0.4))
            p1 = line.interpolate(min(perim, s * perim + 0.4))
            ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
            rl = rng.uniform(0.52, 0.82)
            rw = rng.uniform(0.32, 0.45)
            poly = _poly_from_polar(pt.x, pt.y, rl, rw, rng, n=6,
                                    jitter=(0.80, 1.04), ang=ang)
            if poly.area < 0.22 or not _clears_grid(poly, 0.16):
                continue
            if rng.random() < 0.45:
                # pebble-shaped pit cut into the slab; printer-readable depth
                # (>= 0.34 mm, about two 0.2 mm layers; R1.1 width >= 0.64 mm)
                top_poly = affinity.scale(poly, xfact=1.14, yfact=1.14,
                                          origin="centroid")
                if not _clears_grid(top_poly, 0.14):
                    continue
                for wx, wy in _wrap_copies(pt.x, pt.y, rl * 1.4 + 0.25, T):
                    pp = affinity.translate(top_poly, xoff=wx - pt.x, yoff=wy - pt.y)
                    lo, hi = _poly_span(pane, xs, pp)
                    depth = rng.uniform(0.34, 0.46)
                    zf = hi - depth
                    cut = trimesh.creation.extrude_polygon(pp, height=hi + 0.5 - zf)
                    cut.apply_translation([0.0, 0.0, zf])
                    pit_cutters.append(cut)
                    paint.add("cliff", pp, zmin=zf - 0.05)
            else:
                for wx, wy in _wrap_copies(pt.x, pt.y, rl * 1.15 + 0.25, T):
                    pp = affinity.translate(poly, xoff=wx - pt.x, yoff=wy - pt.y)
                    lo, hi = _poly_span(pane, xs, pp)
                    relief = rng.uniform(0.34, 0.46)
                    raised.append(_faceted(pp, lo - 0.12, hi + relief, taper=0.72,
                                           top_jitter=0.02, rng=rng))
                    paint.add("cliff", pp, zmin=hi + 0.03)

    if pit_cutters:
        slab = difference([slab, union(pit_cutters, engine="manifold")],
                          engine="manifold")

    # ---- moss cushions: ragged lobed blobs in clusters
    placed, tries = 0, 0
    while placed < 15 and tries < 800:
        tries += 1
        cx = rng.uniform(-T / 2, T / 2)
        cy = rng.uniform(-T / 2, T / 2)
        rx0 = rng.uniform(1.4, 2.3)
        blobs = [(cx, cy, rx0)]
        for _ in range(int(rng.integers(0, 3))):
            a = rng.uniform(0, 2 * math.pi)
            d = rx0 * rng.uniform(0.55, 0.95)
            blobs.append((cx + d * math.cos(a), cy + d * math.sin(a),
                          rx0 * rng.uniform(0.5, 0.8)))
        polys = []
        ok = True
        for bx, by, br in blobs:
            ry = br * rng.uniform(0.62, 0.9)
            ang = rng.uniform(0, math.pi)
            poly = _lobed_blob(bx, by, br, ry, rng,
                               lobes=int(rng.integers(2, 4)), ang=ang,
                               jitter=(0.76, 1.08))
            if not _clears_grid(poly, 0.12):
                ok = False
                break
            polys.append((bx, by, poly))
        if not ok:
            continue
        for bx, by, poly in polys:
            hgt = (rng.uniform(0.62, 0.84) if poly.area > 2.5
                   else rng.uniform(0.48, 0.62))
            for wx, wy in _wrap_copies(bx, by, _reach(poly, bx, by), T):
                pp = affinity.translate(poly, xoff=wx - bx, yoff=wy - by)
                lo, hi = _poly_span(pane, xs, pp)
                raised.append(_faceted(pp, lo - 0.12, hi + hgt, taper=0.82,
                                       top_jitter=0.07, rng=rng))
                paint.add("moss_wall", pp, zmin=hi + 0.03)
        placed += 1

    body = union([slab] + raised, engine="manifold")
    body = _grid_cut(body)
    return _finish(body, P.NATURE2_BEDROCK_H, paint, rim)


# ===========================================================================
# Round-2 floors converted from the isometric concepts:
#   floor_grass  (concept floor_grass A: raised turf relief + chunky fused tufts)
#   floor_earth  (concept floor_dirt A: packed earth relief, cracks, stones/clods)
#   floor_meadow (concept floor_meadow A: daisy drifts on relief turf)
# Every colour blob has height; every object on top is a fused printable solid
# (no hair-thin blades); grid + rim + plate follow the house surface rules.
# ===========================================================================
def _smoothstep(a, b, x):
    t = np.clip((np.asarray(x, dtype=float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _blob_clusters(rng, n, r_min, r_max, sub_min, sub_max, sq=(0.62, 0.92),
                   lo=-27.0, hi=27.0):
    clusters = []
    for _ in range(n):
        cx = rng.uniform(lo, hi)
        cy = rng.uniform(lo, hi)
        r = rng.uniform(r_min, r_max)
        ns = int(rng.integers(sub_min, sub_max + 1))
        subs = []
        for s in range(ns):
            if s == 0:
                ox = oy = 0.0
            else:
                a = rng.uniform(0.0, 2.0 * math.pi)
                d = r * rng.uniform(0.35, 0.80)
                ox, oy = math.cos(a) * d, math.sin(a) * d
            rr = r * rng.uniform(0.55, 1.0)
            ry = rr * rng.uniform(*sq)
            ang = rng.uniform(0.0, math.pi)
            subs.append((cx + ox, cy + oy, rr, ry, ang))
        clusters.append(subs)
    return clusters


def _ellipse_field(X, Y, clusters):
    X = np.asarray(X, dtype=float)
    Y = np.asarray(Y, dtype=float)
    out = np.zeros(np.broadcast(X, Y).shape, dtype=float)
    for subs in clusters:
        for (cx, cy, rx, ry, ang) in subs:
            ca, sa = math.cos(ang), math.sin(ang)
            dx = X - cx
            dy = Y - cy
            u = (dx * ca + dy * sa) / rx
            v = (-dx * sa + dy * ca) / ry
            w = np.clip(1.0 - (u * u + v * v), 0.0, 1.0)
            np.maximum(out, w, out=out)
    return out


def _field_mask(X, Y):
    gx = np.abs(X - np.round(X / P.GRID) * P.GRID)
    gy = np.abs(Y - np.round(Y / P.GRID) * P.GRID)
    grid = _smoothstep(1.40, 2.75, np.minimum(gx, gy))
    rim = _smoothstep(0.30, 1.90,
                      P.TILE / 2.0 - np.maximum(np.abs(X), np.abs(Y)))
    return grid * rim


def _relief(v):
    """Steep blob shoulder: 0 below 0.12, full above 0.40 (crisp patch edges)."""
    return _smoothstep(0.12, 0.40, np.clip(v, 0.0, 1.0))


def _line_dist(coord, period, offset=0.0):
    """Signed distance (mm) to the nearest line of a periodic family."""
    half = 0.5 * period
    return (coord - offset + half) % period - half


def _groove(dist, hw, wall=0.16):
    """Flat-floored groove mask: 1 for |dist| < hw-wall, 0 beyond hw.

    Authored for the 0.4 mm nozzle: the caller picks hw so the groove is
    >= 0.4 mm per side (>= 0.8 mm full width) and >= 0.36 mm deep.
    """
    return 1.0 - _smoothstep(hw - wall, hw, np.abs(dist))


def _cell_xy(X, Y, ax, ay, stagger=0.5):
    """Local (dx, dy) from the nearest centre of a staggered/brick grid."""
    row = np.round(Y / ay)
    xoff = np.mod(row, 2.0) * stagger * ax
    col = np.round((X - xoff) / ax)
    cx = col * ax + xoff
    return X - cx, Y - row * ay


def _low_blade(parts, paint, rng, zfield, xs, cx, cy, L, W, ang, h,
               kind="leaf"):
    """Flat embossed leaf blade lying on the surface (low relief, print-safe)."""
    ca, sa = math.cos(ang), math.sin(ang)
    prof = ((0.50, 0.00), (0.28, 0.32), (0.02, 0.50), (-0.26, 0.42),
            (-0.50, 0.16), (-0.50, -0.16), (-0.26, -0.42), (0.02, -0.50),
            (0.28, -0.32))
    pts = [(cx + ca * x * L - sa * y * W, cy + sa * x * L + ca * y * W)
           for (x, y) in prof]
    poly = Polygon(pts)
    if poly.area < 0.18:
        return False
    lo, hi = _poly_span(zfield, xs, poly)
    parts.append(_faceted(poly, lo - 0.12, hi + h, taper=0.74,
                          top_jitter=0.018, rng=rng))
    paint.add(kind, poly, zmin=hi + 0.02)
    return True


def _place_low_sprigs(parts, paint, rng, zfield, xs, base_field, soil_idx,
                      count, min_dist=5.2, margin=4.2, avoid=(), tries=6000):
    """Low flat leaf-fan motifs flush with the tile (no standing stems)."""
    T = P.TILE
    pts = []
    tries_n = 0
    while len(pts) < count and tries_n < tries:
        tries_n += 1
        cx = rng.uniform(-T / 2 + margin, T / 2 - margin)
        cy = rng.uniform(-T / 2 + margin, T / 2 - margin)
        if _on_grid(cx, cy, 3.4):
            continue
        if int(np.asarray(base_field(np.array([cx]),
                                     np.array([cy])))[0]) == soil_idx:
            continue
        if any((cx - qx) ** 2 + (cy - qy) ** 2 < min_dist ** 2
               for qx, qy in pts):
            continue
        if any((cx - item[0]) ** 2 + (cy - item[1]) ** 2
               < (item[2] + 2.4) ** 2 for item in avoid):
            continue
        pts.append((cx, cy))
    placed = 0
    for cx, cy in pts:
        mean = rng.uniform(0.0, 2.0 * math.pi)
        nb = int(rng.integers(3, 6))
        L0 = rng.uniform(2.05, 2.55)
        for i in range(nb):
            ang = mean + ((i + 0.5) / nb - 0.5) * 2.5 + rng.uniform(-0.18, 0.18)
            L = L0 * rng.uniform(0.82, 1.08)
            W = rng.uniform(0.98, 1.18)
            h = rng.uniform(0.52, 0.70)
            bx = cx + math.cos(ang) * L * 0.34
            by = cy + math.sin(ang) * L * 0.34
            if _low_blade(parts, paint, rng, zfield, xs, bx, by, L, W, ang, h):
                placed += 1
    return len(pts), placed


def _pick_rosettes(rng, spec):
    """Place flat daisy medallions clear of the modelled grid."""
    T = P.TILE
    placed = []
    tries = 0
    drifts = spec["drifts"]
    idx = 0
    while len(placed) < spec["count"] and tries < 14000:
        tries += 1
        d = drifts[idx % len(drifts)]
        u = (rng.random() + rng.random() + rng.random() - 1.5) / 1.5
        v = (rng.random() + rng.random() + rng.random() - 1.5) / 1.5
        margin = 4.6
        cx = float(np.clip(d[0] + u * d[2], -T / 2 + margin, T / 2 - margin))
        cy = float(np.clip(d[1] + v * d[3], -T / 2 + margin, T / 2 - margin))
        R = rng.uniform(spec["rMin"], spec["rMax"])
        poly = _poly_from_polar(cx, cy, R + 0.2, R + 0.2, rng, n=10,
                                jitter=(0.98, 1.02))
        if not _clears_grid(poly, 0.22) or _on_grid(cx, cy, 2.9):
            continue
        if any((cx - qx) ** 2 + (cy - qy) ** 2
               < (R + qr + spec.get("gap", 0.55)) ** 2
               for (qx, qy, qr, _ph) in placed):
            continue
        placed.append((cx, cy, R, rng.uniform(0.0, 2.0 * math.pi)))
        idx += 1
    return placed


def _rosette_cover(X, Y, rosettes):
    """(z contribution, inside mask) for flat embossed daisy medallions."""
    dz = np.zeros_like(X)
    cover = np.zeros_like(X)
    for (cx, cy, R, ph) in rosettes:
        dx = X - cx
        dy = Y - cy
        rn = np.hypot(dx, dy) / R
        a = np.arctan2(dy, dx)
        inside = _smoothstep(1.06, 0.94, rn)
        pet = 0.5 - 0.5 * np.cos(8.0 * a + ph)
        # >0.7 mm wide flat-bottomed petal grooves clear of the disc rim
        gmask = _smoothstep(0.30, 0.68, pet)
        rmask = _smoothstep(0.40, 0.52, rn) * _smoothstep(0.99, 0.86, rn)
        boss = _smoothstep(0.46, 0.30, rn)
        # printer-depth relief: 0.62 mm disc, 0.60 mm petal grooves, boss 0.34
        rose = (0.62 * inside - 0.60 * gmask * rmask + 0.34 * boss)
        dz += rose
        cover = np.maximum(cover, inside)
    return dz, cover


def _turf_terrain(seed, rng, leaf_n, moss_n, soil_n, shoulder=0.78,
                  rosettes=None):
    """Turf texture authored for the 0.4 mm nozzle / 0.2 mm layers.

    Every pattern is a flat-floored, sharp-walled groove (>= 0.8 mm wide,
    >= 0.40 mm deep = 2+ layers) on a 0.21 mm grid, noise-warped and worn:
    base turf = basket-weave/herringbone stitch (rows 6.2 mm apart, 3.6 mm
    stitch pitch flipping direction each row, 0.46 mm deep grooves); leaf
    patches = staggered 4.4 x 4.0 mm quilted clump pillows (0.52 mm relief);
    moss cushions = 4.4 mm diamond crosshatch (0.42 mm) + flat-bottomed
    2.0-2.6 mm dimples (0.44 mm); soil peeks = 2.0 mm stipple pits (0.42 mm).
    Optional `rosettes` emboss flat daisy medallions (R 2.45-2.85 mm, 0.62 mm
    disc, 0.60 mm carved petal grooves, 0.34 mm centre boss).
    """
    T, n = P.TILE, P.NATURE2_TEX_GRID
    xs = np.linspace(-T / 2, T / 2, n + 1)
    X, Y = np.meshgrid(xs, xs, indexing="ij")
    cl_leaf = _blob_clusters(rng, leaf_n, 3.0, 4.8, 2, 3)
    cl_moss = _blob_clusters(rng, moss_n, 2.8, 4.4, 2, 2)
    cl_soil = _blob_clusters(rng, soil_n, 1.0, 1.8, 1, 2)
    # widen pits to printer-readable flat-bottomed 1.7-2.3 mm dimples
    moss_pits = []
    for subs in cl_moss:
        for (cx, cy, rx, ry, ang) in subs:
            for _ in range(2):
                rr = math.sqrt(rng.random()) * 0.55
                aa = rng.uniform(0.0, 2.0 * math.pi)
                moss_pits.append((cx + math.cos(aa) * rr * rx,
                                  cy + math.sin(aa) * rr * ry,
                                  rng.uniform(1.00, 1.28)))

    def fields(x, y):
        l0 = _ellipse_field(x, y, cl_leaf)
        m0 = _ellipse_field(x, y, cl_moss)
        s0 = _ellipse_field(x, y, cl_soil)
        fl = l0 + 0.12 * (_value_noise_xy(x, y, T, 28, seed + 21) - 0.5) \
            * 2.0 * np.clip(l0 / 0.08, 0.0, 1.0)
        fm = m0 + 0.10 * (_value_noise_xy(x, y, T, 22, seed + 23) - 0.5) \
            * 2.0 * np.clip(m0 / 0.08, 0.0, 1.0)
        fs = s0 + 0.09 * (_value_noise_xy(x, y, T, 32, seed + 27) - 0.5) \
            * 2.0 * np.clip(s0 / 0.08, 0.0, 1.0)
        return (np.clip(fl, 0.0, 1.0), np.clip(fm, 0.0, 1.0),
                np.clip(fs, 0.0, 1.0))

    fL, fM, fS = fields(X, Y)
    sL, sM, sS = _relief(fL), _relief(fM), _relief(fS)
    k = 2.0 * math.pi / T
    # periodic natural variation: broad/medium/fine noise warps the patterns and
    # wears them irregularly so the texture does not look machine-stamped
    nat1 = (_value_noise_xy(X, Y, T, 24, seed + 51) - 0.5) * 2.0
    nat2 = (_value_noise_xy(X, Y, T, 40, seed + 53) - 0.5) * 2.0
    nat3 = (_value_noise_xy(X, Y, T, 72, seed + 55) - 0.5) * 2.0
    # warp shared by all pattern families (max ~0.8 mm, slowly varying)
    Xw = X + 0.55 * nat1 + 0.18 * nat3
    Yw = Y + 0.55 * nat2 + 0.18 * nat3
    wear = np.clip(0.72 + 0.22 * nat1 + 0.14 * nat2, 0.45, 1.0)

    # base turf: basket-weave / herringbone stitch. Flat-topped rows 6.2 mm
    # apart split by 1.0 mm seam grooves; inside each row 3.6 mm stitch pitch
    # flips direction every row. Grooves are flat-floored, 0.46 mm deep.
    row_h = 6.2
    row = np.floor(Yw / row_h + 0.5)
    vloc = Yw - row * row_h
    sdir = np.where(np.mod(row, 2.0) == 0, 1.0, -1.0)
    seam = _groove(_line_dist(Yw, row_h), 0.50)
    stitch = _groove(_line_dist(Xw + sdir * 0.72 * vloc, 3.6,
                                offset=0.37 * row), 0.44)
    weave = np.clip(0.70 * seam + stitch, 0.0, 1.15)
    tex_base = -0.46 * wear * weave + 0.015 * nat3

    # leaf patches: staggered 4.4 x 4.0 mm quilted clump pillows with a flat
    # top and a ~1.0 mm x 0.52 mm groove between clumps
    ldx, ldy = _cell_xy(Xw, Yw, 4.4, 4.0)
    lq = ((np.abs(ldx) / 2.2) ** 4 + (np.abs(ldy) / 2.0) ** 4) ** 0.25
    pillow = 1.0 - _smoothstep(0.74, 1.0, lq)
    tex_leaf = 0.52 * (pillow - 1.0) \
        * np.clip(0.86 + 0.16 * nat1, 0.68, 1.0)

    # moss cushions: 4.4 mm diamond crosshatch (0.96 mm wide, 0.42 mm deep
    # flat grooves) + flat-bottomed 2.0-2.6 mm dimples
    m1 = _groove(_line_dist(Xw * math.cos(0.60) + Yw * math.sin(0.60),
                            4.4, offset=0.4), 0.48)
    m2 = _groove(_line_dist(Xw * math.cos(-0.75) + Yw * math.sin(-0.75),
                            4.4, offset=1.3), 0.48)
    mcross = np.clip(m1 + m2, 0.0, 1.25)
    pit = np.zeros_like(X)
    for (px, py, pr) in moss_pits:
        pit += 1.0 - _smoothstep(pr - 0.16, pr,
                                 np.hypot(X - px, Y - py))
    pit = np.clip(pit, 0.0, 1.0)
    tex_moss = (-0.42 * mcross - 0.44 * pit) \
        * np.clip(0.84 + 0.18 * nat1, 0.60, 1.0)

    # soil peeks: staggered 2.0 mm flat-bottomed stipple pits (0.42 mm deep)
    # in 4.0 x 3.8 mm pitch
    sdx, sdy = _cell_xy(X + 0.35 * nat2, Y + 0.35 * nat1, 4.0, 3.8)
    soil_pits = (1.0 - _smoothstep(0.82, 1.02, np.hypot(sdx, sdy))) \
        * np.clip(0.72 + 0.36 * nat1, 0.30, 1.0)
    tex_soil = -0.42 * soil_pits + 0.015 * nat3
    # zone weights
    sLc, sMc, sSc = np.clip(sL, 0, 1), np.clip(sM, 0, 1), np.clip(sS, 0, 1)
    tot = sLc + sMc + sSc
    den = np.maximum(tot, 1.0)
    wB = 1.0 - np.clip(tot, 0.0, 1.0)
    wL, wM, wS = sLc / den, sMc / den, sSc / den
    tex = wB * tex_base + wL * tex_leaf + wM * tex_moss + wS * tex_soil
    rough = (0.028 * _fbm_xy(X, Y, T, seed + 3, 4)
             + 0.026 * nat2 + 0.012 * nat3 + 0.010 * nat1)
    h = shoulder + 0.55 * sL + 0.40 * sM - 0.42 * sS + rough + tex
    I_MOSS = materials.region_index("moss")
    I_LEAF = materials.region_index("leaf")
    I_MD = materials.region_index("moss_dark")
    I_SOIL = materials.region_index("soil")
    I_PALE = materials.region_index("pale")
    I_GOLD = materials.region_index("gold")
    if rosettes:
        dz, cover = _rosette_cover(X, Y, rosettes)
        # keep the petal faces clean: damp the ground micro-texture under a
        # medallion, leaving only the soft base bump
        h = h + dz - cover * (tex - 0.35 * tex_base)
    mask = _field_mask(X, Y)
    z = shoulder + (h - shoulder) * mask
    z = np.clip(z, 0.20, None)

    def base_field(x, y):
        fl, fm, fs = fields(x, y)
        sl, sm, ss = fl, fm * 0.92, fs * 1.15
        best = np.maximum(np.maximum(sl, sm), ss)
        on = best > 0.10
        idx = np.full(np.shape(fl), I_MD, dtype=np.uint8)
        wl = on & (sl >= sm) & (sl >= ss)
        wm = on & ~wl & (sm >= ss)
        ws = on & ~wl & ~wm
        idx[wl] = I_LEAF
        idx[wm] = I_MOSS
        idx[ws] = I_SOIL
        if rosettes:
            xx, yy = np.broadcast_arrays(np.asarray(x, float),
                                         np.asarray(y, float))
            for (cx, cy, R, _ph) in rosettes:
                rn = np.hypot(xx - cx, yy - cy) / R
                idx[rn < 0.97] = I_PALE
                idx[rn < 0.34] = I_GOLD
        return idx

    return xs, z, base_field


def _earth_terrain(seed, rng, patch_n, damp_n, n_cracks, shoulder=1.10):
    """Packed-earth relief authored for the 0.4 mm nozzle / 0.2 mm layers.

    Three-direction crisscross crackle (flat-floored incised cracks 0.96-1.04
    mm wide, 0.50-0.58 mm deep, 5.2-5.9 mm pitch), flat-bottomed 2.0 mm
    dimple stipple (0.40 mm), 3.8 mm pitch parallel mini-wave grooves in damp
    hollows (1.24 mm wide, 0.44 mm deep) and deep cut cracks (0.76 mm flat
    floor, 0.72 mm deep) with raised lips; all noise-warped/worn.
    """
    T, n = P.TILE, P.NATURE2_TEX_GRID
    xs = np.linspace(-T / 2, T / 2, n + 1)
    X, Y = np.meshgrid(xs, xs, indexing="ij")
    cl_w = _blob_clusters(rng, patch_n, 3.4, 5.2, 2, 3)
    cl_d = _blob_clusters(rng, damp_n, 2.8, 4.4, 2, 2)

    def fields(x, y):
        w0 = _ellipse_field(x, y, cl_w)
        d0 = _ellipse_field(x, y, cl_d)
        fw = w0 + 0.12 * (_value_noise_xy(x, y, T, 26, seed + 21) - 0.5) \
            * 2.0 * np.clip(w0 / 0.08, 0.0, 1.0)
        fd = d0 + 0.10 * (_value_noise_xy(x, y, T, 22, seed + 23) - 0.5) \
            * 2.0 * np.clip(d0 / 0.08, 0.0, 1.0)
        return np.clip(fw, 0.0, 1.0), np.clip(fd, 0.0, 1.0)

    fW, fD = fields(X, Y)
    crack_lines = []
    # 3 long crossing cracks (span the whole tile)
    for _ in range(3):
        a = rng.uniform(0.0, 2.0 * math.pi)
        cx0, cy0 = rng.uniform(-9.0, 9.0), rng.uniform(-9.0, 9.0)
        half, nseg = 34.0, 16
        step = 2.0 * half / nseg
        aa = a
        x = cx0 - math.cos(a) * half
        y = cy0 - math.sin(a) * half
        pts = [(x, y)]
        for _s in range(nseg):
            aa += rng.uniform(-0.30, 0.30)
            x += math.cos(aa) * step
            y += math.sin(aa) * step
            pts.append((x, y))
            if rng.random() < 0.45:
                ba = aa + (1.0 if rng.random() < 0.5 else -1.0) \
                    * rng.uniform(0.65, 1.25)
                bl = rng.uniform(1.8, 3.6)
                crack_lines.append([(x, y), (x + math.cos(ba) * bl,
                                             y + math.sin(ba) * bl)])
        crack_lines.append(pts)
    for _ in range(n_cracks):
        x = rng.uniform(-20.0, 20.0)
        y = rng.uniform(-20.0, 20.0)
        a = rng.uniform(0.0, 2.0 * math.pi)
        pts = [(x, y)]
        for _s in range(int(rng.integers(4, 8))):
            a += rng.uniform(-0.65, 0.65)
            step = rng.uniform(2.4, 3.6)
            x += math.cos(a) * step
            y += math.sin(a) * step
            pts.append((x, y))
            if rng.random() < 0.50:
                ba = a + (1.0 if rng.random() < 0.5 else -1.0) \
                    * rng.uniform(0.7, 1.3)
                bl = rng.uniform(1.4, 2.8)
                crack_lines.append([(x, y), (x + math.cos(ba) * bl,
                                             y + math.sin(ba) * bl)])
        crack_lines.append(pts)

    def crack_dist(PX, PY):
        d = np.full(np.shape(PX), 1e9, dtype=float)
        for pts in crack_lines:
            for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
                vx, vy = x1 - x0, y1 - y0
                L2 = vx * vx + vy * vy or 1e-9
                t = np.clip(((PX - x0) * vx + (PY - y0) * vy) / L2, 0.0, 1.0)
                dx = PX - (x0 + t * vx)
                dy = PY - (y0 + t * vy)
                d = np.minimum(d, np.hypot(dx, dy))
        return d

    sW, sD = _relief(fW), _relief(fD)
    k = 2.0 * math.pi / T
    # periodic natural variation: warp the groove phases and wear the pattern
    # unevenly so the crackle/ripples do not look machine-stamped
    en1 = (_value_noise_xy(X, Y, T, 24, seed + 51) - 0.5) * 2.0
    en2 = (_value_noise_xy(X, Y, T, 42, seed + 53) - 0.5) * 2.0
    en3 = (_value_noise_xy(X, Y, T, 76, seed + 55) - 0.5) * 2.0
    # shared warp (max ~0.7 mm, slowly varying)
    Xw = X + 0.48 * en2 + 0.18 * en3
    Yw = Y + 0.48 * en1 + 0.18 * en3
    ewear = np.clip(0.72 + 0.24 * en1 + 0.12 * en2, 0.45, 1.0)

    # crisscross crackle: three flat-floored incised crack families, 0.96-1.04
    # mm wide and 0.50-0.58 mm deep (2-3 layers on the 0.4 nozzle), 5.2-5.9
    # mm pitch so the crust plates read as big deliberate plates.
    crackle = np.zeros_like(X)
    for ci, (ang, pitch, hw, ph) in enumerate(((0.35, 5.6, 0.50, 0.4),
                                               (1.42, 5.2, 0.48, 1.9),
                                               (2.45, 5.9, 0.52, 3.1))):
        ca, sa = math.cos(ang), math.sin(ang)
        dist = _line_dist(Xw * ca + Yw * sa, pitch, offset=ph)
        crackle += _groove(dist, hw) \
            * np.clip(0.86 + 0.20 * en3, 0.55, 1.0)
    crackle = np.clip(crackle, 0.0, 1.25)
    # flat-bottomed 2.0 mm dimple stipple on the base earth (0.40 mm deep)
    ddx, ddy = _cell_xy(X + 0.35 * en2, Y + 0.35 * en1, 4.2, 4.0)
    dimple = (1.0 - _smoothstep(0.80, 0.98, np.hypot(ddx, ddy))) \
        * np.clip(0.76 + 0.28 * en1, 0.30, 1.0)
    tex_earth = -ewear * (0.50 + 0.10 * sW) * crackle \
        - 0.40 * dimple * (1.0 - sW) + 0.015 * en3
    # damp hollows: 3.8 mm-pitch parallel wavy ripple grooves, 1.24 mm wide
    # flat floors 0.44 mm deep, warped along the crests
    da = 0.45
    dca, dsa = math.cos(da), math.sin(da)
    du = Xw * dca + Yw * dsa
    dv = -Xw * dsa + Yw * dca
    du = du + 0.30 * np.sin(1.9 * dv + 0.8) + 0.22 * en3
    wmask = _groove(_line_dist(du, 3.8, offset=0.3), 0.62) \
        * np.clip(0.80 + 0.24 * en1, 0.50, 1.0)
    tex_damp = -0.44 * wmask
    rough = (0.028 * _fbm_xy(X, Y, T, seed + 3, 4)
             + 0.026 * en2 + 0.012 * en3 + 0.010 * en1)
    grain = (_value_noise_xy(X, Y, T, 100, seed + 9) - 0.5) * 2.0
    mask = _field_mask(X, Y)
    groove = np.zeros_like(X)
    if crack_lines:
        d = crack_dist(X, Y)
        # flat-floored 0.76 mm cut, 0.72 mm deep, with a 0.15 mm raised lip
        groove = (-0.72 * (1.0 - _smoothstep(0.38, 0.58, d))
                  + 0.16 * _smoothstep(0.60, 0.86, d)
                  * _smoothstep(1.16, 0.88, d))
    crust = 0.18 * np.clip(4.0 * sW * (1.0 - sW), 0.0, 1.0) * (1.0 - sD)
    h = (shoulder + 0.54 * sW - 0.46 * sD + rough + crust
         + (1.0 - sD) * tex_earth + sD * tex_damp
         + 0.02 * grain + groove)
    z = shoulder + (h - shoulder) * mask
    z = np.clip(z, 0.20, None)
    I_EARTH = materials.region_index("earth")
    I_WOOD = materials.region_index("wood")
    I_DAMP = materials.region_index("damp")
    I_PEB = materials.region_index("pebble")

    def base_field(x, y):
        fw, fd = fields(x, y)
        fd = fd * 0.98
        idx = np.full(np.shape(fw), I_EARTH, dtype=np.uint8)
        wd = (fd > 0.10) & (fd >= fw)
        ww = (fw > 0.10) & (fw > fd)
        idx[wd] = I_DAMP
        idx[ww] = I_WOOD
        if crack_lines:
            xx, yy = np.broadcast_arrays(np.asarray(x, float),
                                         np.asarray(y, float))
            cd = crack_dist(xx, yy)
            idx[cd < 0.94] = I_PEB
        return idx

    return xs, z, base_field, crack_lines


def floor_grass(seed: int = 11) -> trimesh.Trimesh:
    """Round-2 grass = low-relief stitched/quilted turf texture + flat sprigs."""
    T, rim = P.TILE, P.TILE - 2 * P.LOCATE_CLEAR
    rng = np.random.default_rng(seed)
    shoulder = 0.78
    xs, z, base_field = _turf_terrain(seed + 1100, rng, 10, 10, 5, shoulder)
    body = _heightfield_solid(xs, xs, z, -0.5)
    paint = _Paint(base="moss", base_field=base_field)
    parts = [body]
    I_SOIL = materials.region_index("soil")
    _place_low_sprigs(parts, paint, rng, z, xs, base_field, I_SOIL,
                      8, min_dist=5.6, margin=4.2)
    body = union(parts, engine="manifold")
    body = _grid_cut(body, ztop=shoulder + 0.02)
    return _finish(body, P.NATURE2_GRASS_H, paint, rim)


def floor_earth(seed: int = 12) -> trimesh.Trimesh:
    """Round-2 dirt = low cracked packed earth with crisscross + ripple texture."""
    T, rim = P.TILE, P.TILE - 2 * P.LOCATE_CLEAR
    rng = np.random.default_rng(seed)
    shoulder = 1.10
    xs, z, base_field, crack_lines = _earth_terrain(seed + 1200, rng, 10, 8,
                                                    5, shoulder)
    body = _heightfield_solid(xs, xs, z, -0.5)
    paint = _Paint(base="earth", base_field=base_field)
    parts = [body]
    n_peb = 0
    for _ in range(400):
        if n_peb >= 8:
            break
        cx = rng.uniform(-T / 2 + 2.6, T / 2 - 2.6)
        cy = rng.uniform(-T / 2 + 2.6, T / 2 - 2.6)
        rx = rng.uniform(0.78, 1.35)
        ry = rx * rng.uniform(0.68, 0.9)
        if _add_chip(parts, paint, z, xs, rng, cx, cy, rx, ry,
                     rng.uniform(0.55, 0.85), kind="stone", sides=6,
                     taper=0.60, jitter=(0.72, 1.0), top_jitter=0.04,
                     clear_grid=True, margin=0.18):
            n_peb += 1
    n_grit = 0
    for _ in range(300):
        if n_grit >= 6:
            break
        cx = rng.uniform(-T / 2 + 2.4, T / 2 - 2.4)
        cy = rng.uniform(-T / 2 + 2.4, T / 2 - 2.4)
        rx = rng.uniform(0.42, 0.58)
        ry = rx * rng.uniform(0.74, 0.96)
        if _add_chip(parts, paint, z, xs, rng, cx, cy, rx, ry,
                     rng.uniform(0.28, 0.42), kind="pebble", sides=6,
                     taper=0.72, jitter=(0.78, 1.04), top_jitter=0.02,
                     clear_grid=True, margin=0.16):
            n_grit += 1
    n_clod = 0
    for _ in range(400):
        if n_clod >= 6:
            break
        cx = rng.uniform(-T / 2 + 3.4, T / 2 - 3.4)
        cy = rng.uniform(-T / 2 + 3.4, T / 2 - 3.4)
        r = rng.uniform(1.25, 1.85)
        ang = rng.uniform(0.0, math.pi)
        poly = _lobed_blob(cx, cy, r, r * rng.uniform(0.66, 0.92), rng,
                           lobes=int(rng.integers(3, 6)), ang=ang,
                           jitter=(0.82, 1.06))
        if not _clears_grid(poly, 0.18):
            continue
        lo, hi = _poly_span(z, xs, poly)
        parts.append(_faceted(poly, lo - 0.12, hi + rng.uniform(0.42, 0.58),
                              taper=0.72, top_jitter=0.03, rng=rng))
        paint.add("clay", poly, zmin=hi + 0.03)
        n_clod += 1
    body = union(parts, engine="manifold")
    body = _grid_cut(body, ztop=shoulder + 0.02)
    return _finish(body, P.NATURE2_EARTH_H, paint, rim)


def floor_meadow(seed: int = 13) -> trimesh.Trimesh:
    """Round-2 meadow = turf texture + flat embossed daisy medallions."""
    T, rim = P.TILE, P.TILE - 2 * P.LOCATE_CLEAR
    rng = np.random.default_rng(seed)
    shoulder = 0.78
    spec = dict(count=10, rMin=2.45, rMax=2.85, gap=0.55,
                drifts=[[-11.0, 9.0, 7.2, 5.0], [10.0, -8.0, 7.2, 5.0],
                        [11.5, 12.0, 4.8, 3.8]])
    rosettes = _pick_rosettes(rng, spec)
    xs, z, base_field = _turf_terrain(seed + 1300, rng, 9, 10, 5, shoulder,
                                      rosettes=rosettes)
    body = _heightfield_solid(xs, xs, z, -0.5)
    paint = _Paint(base="moss", base_field=base_field)
    parts = [body]
    I_SOIL = materials.region_index("soil")
    _place_low_sprigs(parts, paint, rng, z, xs, base_field, I_SOIL,
                      6, min_dist=5.5, margin=4.2, avoid=rosettes)
    body = union(parts, engine="manifold")
    body = _grid_cut(body, ztop=shoulder + 0.02)
    return _finish(body, P.NATURE2_MEADOW_H, paint, rim)


# ===========================================================================
# Round-4 water family: water / pond / riverbank (printer-pass surfaces)
#   floor_water     - tileable open water: sculpted rolling waves (NO pads),
#                     smooth raised ripple rings around a half-sunk pebble
#   floor_pond      - CORNER pond: water fills the -X/-Y corner, land wraps
#                     the other three quadrants (rotating 2-4 tiles builds a
#                     pond or adds a corner to any water body); crisp bank
#                     step, mud shore arc, stones, flat reed fans, 2 lily pads
#                     + one blossom
#   floor_riverbank - land (+Y) / tileable open water (-Y) with a periodic wavy
#                     shore in X and the same sculpted waves
# Water plane local WL = 0.80 (2.30 mm above the base on every tile).
# ===========================================================================
WL = 0.80
# shared wave field seed: all three water surfaces use the SAME periodic wave
# field, so water edges line up in height when floor_water / floor_riverbank /
# floor_pond butt at the same orientation.
_WATER_WAVE_SEED = 1121

# zero-mean wave trains: (m, n, phase, sharp, amp, mean)
# wavelength = T / hypot(m, n) -> 8.35, 6.67, 8.03 mm
_WAVE_TRAINS = (
    (1, 6, 0.40, 2.0, 0.68, 0.375),    # primary rolling swell
    (-3, 7, 1.70, 2.0, 0.46, 0.375),   # crossing chop
    (6, 2, 2.90, 2.0, 0.27, 0.375),    # small cross waves (patchy)
)


def _water_field(X, Y, T, seed, ripples=(), pads=()):
    """Sculpted 3D water waves (not grooves) for the water family.

    Three tileable wave trains (integer cycles across the tile) are phase-
    warped by periodic noise and amplitude-modulated in groups (~0.9-1.2 mm
    crest-to-trough, 6.7-8.4 mm wavelengths); smooth raised concentric
    wavelets (`ripples`: (cx, cy, strength, spread, wavelength)) radiate from
    a pebble. Optional lily pads are flat 0.55 mm notched discs with a
    0.08 mm centre boss riding the wave height.
    """
    n1 = 2.0 * _value_noise_xy(X, Y, T, 6, seed + 51) - 1.0
    n2 = 2.0 * _value_noise_xy(X, Y, T, 11, seed + 52) - 1.0
    n3 = 2.0 * _value_noise_xy(X, Y, T, 18, seed + 53) - 1.0
    nm = 2.0 * _value_noise_xy(X, Y, T, 7, seed + 54) - 1.0
    Xw = X + 0.80 * n1 + 0.25 * n3
    Yw = Y + 0.80 * n2 + 0.25 * n3
    wave = np.zeros_like(X)
    for k, (m, n, ph, sharp, amp, mean) in enumerate(_WAVE_TRAINS):
        th = 2.0 * np.pi * (m * Xw + n * Yw) / T + ph
        s = 0.5 + 0.5 * np.cos(th)
        w = s ** sharp - mean
        if k == 2:
            mod = _smoothstep(-0.20, 0.35, 0.7 * n2 + 0.5 * n3)
        else:
            mod = np.clip(0.70 + 0.30 * (0.65 * nm + 0.35 * n3), 0.28, 1.0)
        wave += amp * mod * w
    wave += 0.10 * (0.6 * n1 + 0.4 * nm)
    ripple = np.zeros_like(X)
    for (rx, ry, strength, spread, wl_r) in ripples:
        rr = np.hypot(X - rx, Y - ry)
        env = np.clip(1.0 - rr / spread, 0.0, 1.0) ** 1.4
        ring = (0.5 + 0.5 * np.cos(2.0 * np.pi * rr / wl_r - 0.8)) ** 1.5
        ripple += strength * (ring - 0.36) * env
    pad_m = np.zeros_like(X)
    pad_idx = np.full(X.shape, -1, dtype=int)
    pad_rr = np.zeros_like(X)
    for k, (px, py, pr, prot) in enumerate(pads):
        dx, dy = X - px, Y - py
        rr = np.hypot(dx, dy) / pr
        ang = np.arctan2(dy, dx)
        da = (ang - prot + np.pi) % (2.0 * np.pi) - np.pi
        edge = 1.0 - _smoothstep(0.90, 1.0, rr)
        notch = np.where(rr < 0.16, 1.0, _smoothstep(0.26, 0.44, np.abs(da)))
        m = edge * notch
        take = m > pad_m
        pad_m = np.where(take, m, pad_m)
        pad_idx = np.where(take, k, pad_idx)
        pad_rr = np.where(take, rr, pad_rr)
    boss = np.clip(1.0 - (pad_rr / 0.35) ** 2, 0.0, 1.0)
    base = wave + ripple
    dz = base + 0.55 * pad_m + 0.08 * pad_m * boss
    return dict(dz=dz, wave=wave, ripple=ripple, pad_m=pad_m, pad_idx=pad_idx,
                pad_rr=pad_rr, n1=n1, n2=n2, n3=n3)


def _land_relief(X, Y, T, seed):
    """Organic bank land: scattered varied moss/turf mounds (no grid, no
    chevron weave, no stipple field) - raised 0.34 mm pads on a smooth bank."""
    n1 = 2.0 * _value_noise_xy(X, Y, T, 6, seed + 41) - 1.0
    n2 = 2.0 * _value_noise_xy(X, Y, T, 11, seed + 42) - 1.0
    n3 = 2.0 * _value_noise_xy(X, Y, T, 18, seed + 43) - 1.0
    rng = np.random.default_rng(seed + 400)
    cushion = np.zeros_like(X)
    for _ in range(20):
        bx = rng.uniform(-T / 2, T / 2)
        by = rng.uniform(-T / 2, T / 2)
        rx = rng.uniform(2.4, 4.0)
        ry = rx * rng.uniform(0.65, 0.95)
        ang = rng.uniform(0.0, math.pi)
        ca, sa = math.cos(ang), math.sin(ang)
        u = ((X - bx) * ca + (Y - by) * sa) / rx
        v = (-(X - bx) * sa + (Y - by) * ca) / ry
        rr = np.hypot(u, v)
        bump = 1.0 - _smoothstep(0.50, 1.0, rr)
        np.maximum(cushion, bump, out=cushion)
    cushion *= np.clip(0.80 + 0.20 * n1, 0.55, 1.0)
    return dict(cushion=cushion, n1=n1, n2=n2, n3=n3)


def _pond_corner_radius(X, Y, cfg, seed):
    """Normalised radius from the tile's -X/-Y corner (water inside r < 1)."""
    T = P.TILE
    dx = X + T / 2.0
    dy = Y + T / 2.0
    ang = np.arctan2(dy, dx)
    wob = (1.0 + cfg["wob"] * (0.55 * np.sin(3.0 * ang + cfg["ph"])
                               + 0.30 * np.sin(5.0 * ang + cfg["ph"] * 2.1))
           + 0.04 * (2.0 * _value_noise_xy(X, Y, T, 11, seed + 31) - 1.0))
    return np.hypot(dx, dy) / (cfg["R"] * wob)


def _shore_y(X, cfg):
    T = P.TILE
    k = 2.0 * np.pi / T
    return (cfg["y0"] + cfg["a1"] * np.sin(k * 2.0 * X + cfg["ph1"])
            + cfg["a2"] * np.sin(k * 3.0 * X + cfg["ph2"]))


def _water_idx(X, Y, T, seed, ripples=(), pads=(), mode="open", r=None,
               d=None):
    """Region tokens for a water area: wave crests/troughs, ripple crests,
    shallow shelf bands and optional lily pads."""
    wf = _water_field(X, Y, T, seed, ripples, pads)
    I_W = materials.region_index("water")
    I_D = materials.region_index("water_deep")
    I_L = materials.region_index("water_light")
    I_F = materials.region_index("foam")
    I_PAD = materials.region_index("lily")
    idx = np.full(X.shape, I_W, dtype=np.uint8)
    wv = wf["wave"]
    idx[wv < -0.07] = I_D
    idx[wv > 0.24] = I_L
    idx[wv > 0.52] = I_F
    if mode == "pond":
        idx[r < 0.55] = I_D
        idx[(r > 0.86) & (r < 1.0)] = I_L
    elif mode == "shore":
        idx[d > -2.8] = I_L
    rp = wf["ripple"]
    for (rx, ry, _strength, spread, wl_r) in ripples:
        rr = np.hypot(X - rx, Y - ry)
        cr = np.clip(1.0 - rr / spread, 0.0, 1.0) ** 1.4
        cr = cr * np.clip(0.5 + 0.5 * np.cos(2.0 * np.pi * rr / wl_r - 0.8),
                          0.0, 1.0)
        m = cr > 0.36
        idx[m & (rp > 0.05)] = I_L
        m2 = cr > 0.70
        idx[m2 & (rp > 0.12)] = I_F
    idx[wf["pad_m"] > 0.5] = I_PAD
    idx[(wf["pad_m"] > 0.5) & (wf["pad_rr"] < 0.16)] = I_F
    return idx


def _land_idx(X, Y, T, seed):
    """Mottled turf/earth/leaf patches for the land side."""
    I_MD = materials.region_index("moss_dark")
    I_M = materials.region_index("moss")
    I_LF = materials.region_index("leaf")
    I_E = materials.region_index("earth")
    p1 = _value_noise_xy(X, Y, T, 7, seed + 44)
    p2 = _value_noise_xy(X, Y, T, 11, seed + 45)
    idx = np.full(X.shape, I_MD, dtype=np.uint8)
    idx[p2 < 0.45] = I_M
    idx[p1 < 0.29] = I_E
    idx[p1 > 0.66] = I_LF
    return idx


def _add_stone_mesh(parts, paint, z, xs, rng, cx, cy, rx, ry, relief,
                    kind="stone", sides=6, taper=0.68,
                    jitter=(0.78, 1.04), margin=0.18, ang=None):
    """One faceted low stone fused to the surface (not wrapped)."""
    poly = _poly_from_polar(cx, cy, rx, ry, rng, n=sides, jitter=jitter,
                            ang=rng.uniform(0, math.pi) if ang is None else ang)
    if poly.area < 0.06 or not _clears_grid(poly, margin):
        return False
    lo, _hi = _poly_span(z, xs, poly)
    zc = _sample(z, xs, cx, cy)
    parts.append(_faceted(poly, lo - 0.12, zc + relief, taper=taper,
                          top_jitter=0.025, rng=rng))
    paint.add(kind, poly, zmin=zc + 0.03)
    return True


def _reed_blade(parts, paint, z, xs, cx, cy, L, W, ang, h, rng, wl=WL,
                bend=0.0, kind="leaf"):
    """One flat fused reed/grass blade lying along `ang` (<= 0.4 mm proud)."""
    for k in range(5):
        LL = L * (0.86 ** k)
        ca, sa = math.cos(ang), math.sin(ang)
        left, right = [], []
        ts = (0.0, 0.22, 0.48, 0.74, 1.0)
        for t in ts:
            py = bend * LL * t * t
            ccx = cx + ca * LL * t - sa * py
            ccy = cy + sa * LL * t + ca * py
            hw = 0.5 * W * (1.0 - 0.62 * t ** 1.5) + 0.06
            left.append((ccx - sa * hw, ccy + ca * hw))
            right.append((ccx + sa * hw, ccy - ca * hw))
        tip_w = 0.18 * W + 0.05
        tipx = cx + ca * LL - sa * bend * LL
        tipy = cy + sa * LL + ca * bend * LL
        cap = [(tipx - sa * tip_w, tipy + ca * tip_w),
               (tipx + ca * 0.10, tipy + sa * 0.10),
               (tipx + sa * tip_w, tipy - ca * tip_w)]
        poly = Polygon(left + cap + right[::-1])
        if poly.area < 0.10 or not _clears_grid(poly, 0.12):
            continue
        lo, _hi = _poly_span(z, xs, poly)
        z0 = _sample(z, xs, cx, cy)
        top = max(z0, wl) + h
        parts.append(_faceted(poly, lo - 0.12, top, taper=0.86,
                              top_jitter=0.015, rng=rng))
        paint.add(kind, poly, zmin=z0 + 0.02)
        return True
    return False


def _reed_cluster(parts, paint, z, xs, rng, cx, cy, ang, count, L, wl=WL,
                  w=0.85, h=0.34, spread=1.35):
    placed = 0
    for i in range(count):
        a = ang + ((i / (count - 1) - 0.5) if count > 1 else 0.0) * spread \
            + rng.uniform(-0.12, 0.12)
        Lb = L * rng.uniform(0.78, 1.12)
        off = (i - (count - 1) / 2.0) * 0.55
        bx = cx + math.cos(a + math.pi / 2.0) * off
        by = cy + math.sin(a + math.pi / 2.0) * off
        if _reed_blade(parts, paint, z, xs, bx, by, Lb, w * rng.uniform(0.88, 1.10),
                       a, h * rng.uniform(0.85, 1.12), rng, wl=wl,
                       bend=rng.uniform(-0.26, 0.26),
                       kind=("leaf" if i % 2 == 0 else "moss")):
            placed += 1
    return placed


def _add_lily_flower(parts, paint, z, xs, cx, cy, R, rot, rng,
                     petal_h=0.26, centre_h=0.36):
    """Flat fused water-lily blossom (8 pale petals + gold centre) on a pad."""
    zpad = _sample(z, xs, cx, cy)
    for i in range(8):
        a = rot + i * 2.0 * math.pi / 8.0
        ca, sa = math.cos(a), math.sin(a)
        pcx = cx + ca * R * 0.58
        pcy = cy + sa * R * 0.58
        pts = []
        for t in range(10):
            aa = t / 10.0 * 2.0 * math.pi
            dx = math.cos(aa) * R * 0.42
            dy = math.sin(aa) * R * 0.24
            pts.append((pcx + ca * dx - sa * dy, pcy + sa * dx + ca * dy))
        poly = Polygon(pts)
        if not _clears_grid(poly, 0.14):
            continue
        parts.append(_faceted(poly, zpad - 0.10, zpad + petal_h, taper=0.92,
                              top_jitter=0.012, rng=rng))
        paint.add("pale", poly, zmin=zpad + 0.03)
    cpoly = Polygon([(cx + math.cos(t / 12.0 * 2 * math.pi) * R * 0.25,
                      cy + math.sin(t / 12.0 * 2 * math.pi) * R * 0.25)
                     for t in range(12)])
    parts.append(_faceted(cpoly, zpad - 0.10, zpad + centre_h, taper=0.88,
                          top_jitter=0.010, rng=rng))
    paint.add("gold", cpoly, zmin=zpad + 0.04)


def _place_land_sprigs(parts, paint, rng, z, xs, land_fn, count, avoid=(),
                       min_dist=6.0, margin=4.8, h=(0.38, 0.48)):
    """Flat leaf-fan motifs on land only (bank grass tufts, no standing stems)."""
    T = P.TILE
    pts = []
    tries = 0
    while len(pts) < count and tries < 9000:
        tries += 1
        cx = rng.uniform(-T / 2 + margin, T / 2 - margin)
        cy = rng.uniform(-T / 2 + margin, T / 2 - margin)
        if _on_grid(cx, cy, 3.6) or not land_fn(cx, cy):
            continue
        if any((cx - qx) ** 2 + (cy - qy) ** 2 < min_dist ** 2
               for qx, qy in pts):
            continue
        if any((cx - a[0]) ** 2 + (cy - a[1]) ** 2
               < (a[2] + 2.6) ** 2 for a in avoid):
            continue
        pts.append((cx, cy))
    placed = 0
    for cx, cy in pts:
        mean = rng.uniform(0.0, 2.0 * math.pi)
        nb = int(rng.integers(3, 5))
        L0 = rng.uniform(1.9, 2.4)
        for i in range(nb):
            ang = mean + ((i + 0.5) / nb - 0.5) * 2.3 + rng.uniform(-0.15, 0.15)
            L = L0 * rng.uniform(0.85, 1.10)
            W = rng.uniform(0.95, 1.10)
            hh = rng.uniform(*h)
            bx = cx + math.cos(ang) * L * 0.34
            by = cy + math.sin(ang) * L * 0.34
            if _low_blade(parts, paint, rng, z, xs, bx, by, L, W, ang, hh,
                          kind=("leaf" if i % 2 == 0 else "moss")):
                placed += 1
    return placed


def floor_water(seed: int = 21) -> trimesh.Trimesh:
    """Round-4 water = tileable open water: rolling 3D waves, a pebble ripple.
    No lily pads - it must read as plain water and tile on every edge."""
    T, rim = P.TILE, P.TILE - 2 * P.LOCATE_CLEAR
    rng = np.random.default_rng(seed)
    n = P.NATURE2_TEX_GRID
    xs = np.linspace(-T / 2, T / 2, n + 1)
    X, Y = np.meshgrid(xs, xs, indexing="ij")
    ripples = [(-3.0, -10.0, 0.30, 9.5, 3.3)]
    wseed = _WATER_WAVE_SEED
    wf = _water_field(X, Y, T, wseed, ripples=ripples, pads=())
    z = np.clip(WL + wf["dz"], 0.30, None)
    body = _heightfield_solid(xs, xs, z, -0.5)

    def base_field(x, y):
        xx, yy = np.broadcast_arrays(np.asarray(x, float),
                                     np.asarray(y, float))
        return _water_idx(xx, yy, T, wseed, ripples=ripples, pads=(),
                          mode="open")

    paint = _Paint(base="water", base_field=base_field)
    parts = [body]
    _add_stone_mesh(parts, paint, z, xs, rng, -3.0, -10.0, 1.4, 1.2, 0.44,
                    kind="pebble", sides=6, taper=0.74, margin=0.2)
    body = union(parts, engine="manifold")
    body = _grid_cut(body, ztop=WL + 1.10)
    return _finish(body, P.NATURE2_WATER_H, paint, rim)


def floor_pond(seed: int = 22) -> trimesh.Trimesh:
    """Round-4 pond = CORNER pond: water fills the -X/-Y corner (shore arc
    R ~ 29 mm from the corner, so ~57% of the two corner edges), land wraps
    the other three quadrants. Rotate 2-4 tiles to assemble any pond / edge."""
    T, rim = P.TILE, P.TILE - 2 * P.LOCATE_CLEAR
    rng = np.random.default_rng(seed)
    n = P.NATURE2_TEX_GRID
    xs = np.linspace(-T / 2, T / 2, n + 1)
    X, Y = np.meshgrid(xs, xs, indexing="ij")
    pond = dict(R=29.0, wob=0.055, ph=0.8)
    pads = [(-15.5, -11.0, 3.3, 0.7), (-7.0, -17.5, 2.5, 2.9)]
    ripples = [(-12.5, -6.0, 0.28, 7.5, 3.0)]
    wseed = _WATER_WAVE_SEED
    wf = _water_field(X, Y, T, wseed, ripples=ripples, pads=pads)
    lf = _land_relief(X, Y, T, seed + 1200)
    r = _pond_corner_radius(X, Y, pond, seed + 1200)
    water_mask = 1.0 - _smoothstep(0.985, 1.025, r)
    bank = 0.86 * _smoothstep(0.995, 1.08, r)
    land_z = (WL + bank + 0.05 * lf["n2"]
              + 0.34 * lf["cushion"] * _smoothstep(1.08, 1.18, r))
    z = land_z * (1.0 - water_mask) + (WL + wf["dz"]) * water_mask
    z = np.clip(z, 0.25, None)
    body = _heightfield_solid(xs, xs, z, -0.5)

    I_CLAY = materials.region_index("clay")
    I_EARTH = materials.region_index("earth")
    I_SOIL = materials.region_index("soil")

    def base_field(x, y):
        xx, yy = np.broadcast_arrays(np.asarray(x, float),
                                     np.asarray(y, float))
        idx = _land_idx(xx, yy, T, seed + 1200)
        rr = _pond_corner_radius(xx, yy, pond, seed + 1200)
        sn = 2.0 * _value_noise_xy(xx, yy, T, 14, seed + 1248) - 1.0
        shore = (rr >= 1.0) & (rr < 1.23)
        idx[shore] = I_CLAY
        idx[shore & (sn > 0.10)] = I_EARTH
        idx[shore & (sn > 0.42)] = I_SOIL
        wmask = 1.0 - _smoothstep(0.985, 1.025, rr)
        widx = _water_idx(xx, yy, T, wseed, ripples=ripples, pads=pads,
                          mode="pond", r=rr)
        wi = wmask > 0.5
        idx[wi] = widx[wi]
        return idx

    paint = _Paint(base="moss_dark", base_field=base_field)
    parts = [body]

    def corner_pt(theta, target_r):
        lo, hi = 0.45 * pond["R"], 1.65 * pond["R"]
        for _ in range(22):
            mid = 0.5 * (lo + hi)
            x = -T / 2 + mid * math.cos(theta)
            y = -T / 2 + mid * math.sin(theta)
            rr = float(_pond_corner_radius(np.array([x]), np.array([y]),
                                           pond, seed + 1200)[0])
            if rr < target_r:
                lo = mid
            else:
                hi = mid
        mid = 0.5 * (lo + hi)
        return -T / 2 + mid * math.cos(theta), -T / 2 + mid * math.sin(theta)

    stones = []
    for (theta, rel, srx, sry, kind) in (
            (0.18, 0.74, 1.35, 1.05, "stone"),
            (0.32, 0.64, 1.10, 0.88, "pebble"),
            (1.08, 0.78, 1.45, 1.10, "stone"),
            (1.24, 0.62, 1.15, 0.90, "stone"),
            (1.40, 0.70, 1.25, 0.95, "pebble")):
        sx, sy = corner_pt(theta, 1.055)
        if _add_stone_mesh(parts, paint, z, xs, rng, sx, sy, srx, sry, rel,
                           kind=kind, sides=6, taper=0.68, margin=0.2):
            stones.append((sx, sy, max(srx, sry) + 0.4))
    placed = 0
    for _ in range(260):
        if placed >= 5:
            break
        theta = rng.uniform(0.08, 1.50)
        cx, cy = corner_pt(theta, rng.uniform(1.04, 1.16))
        if _add_stone_mesh(parts, paint, z, xs, rng, cx, cy,
                           rng.uniform(0.45, 0.65), rng.uniform(0.36, 0.50),
                           rng.uniform(0.26, 0.36), kind="pebble", sides=5,
                           taper=0.76, margin=0.2):
            placed += 1
    reeds = []
    for (theta, cnt, L) in ((0.38, 5, 5.8), (1.12, 5, 5.4), (1.37, 4, 5.0)):
        rx_, ry_ = corner_pt(theta, 1.10)
        _reed_cluster(parts, paint, z, xs, rng, rx_, ry_, theta, cnt, L,
                      wl=WL, w=1.10, h=0.34)
        reeds.append((rx_, ry_, 2.8))
    _add_lily_flower(parts, paint, z, xs, -15.5, -11.0, 1.8, 0.5, rng,
                     petal_h=0.24, centre_h=0.34)
    _add_stone_mesh(parts, paint, z, xs, rng, -12.5, -6.0, 1.4, 1.2, 0.46,
                    kind="pebble", sides=6, taper=0.74, margin=0.2)

    def _pond_land(px, py):
        return float(_pond_corner_radius(np.array([px]), np.array([py]),
                                         pond, seed + 1200)[0]) > 1.28
    avoid = list(stones) + reeds + [(-15.5, -11.0, 2.6)]
    _place_land_sprigs(parts, paint, rng, z, xs, _pond_land, 8, avoid=avoid,
                       min_dist=4.8, margin=4.8, h=(0.36, 0.44))
    body = union(parts, engine="manifold")
    body = _grid_cut(body, ztop=WL + 1.10)
    return _finish(body, P.NATURE2_POND_H, paint, rim)


def floor_riverbank(seed: int = 23) -> trimesh.Trimesh:
    """Round-4 riverbank = land +Y / water -Y with periodic wavy shore in X
    and sculpted rolling waves on the water half."""
    T, rim = P.TILE, P.TILE - 2 * P.LOCATE_CLEAR
    rng = np.random.default_rng(seed)
    n = P.NATURE2_TEX_GRID
    xs = np.linspace(-T / 2, T / 2, n + 1)
    X, Y = np.meshgrid(xs, xs, indexing="ij")
    shore = dict(y0=-1.0, a1=3.0, ph1=0.7, a2=1.0, ph2=2.0)
    ripples = [(12.0, -14.0, 0.28, 8.5, 3.0)]
    pads = [(-15.0, -9.5, 3.2, 0.5), (6.5, -18.0, 2.6, 3.1),
            (17.5, -6.5, 2.2, 2.0)]
    wseed = _WATER_WAVE_SEED
    wf = _water_field(X, Y, T, wseed, ripples=ripples, pads=pads)
    lf = _land_relief(X, Y, T, seed + 1300)
    ys = _shore_y(X, shore)
    d = Y - ys
    water_mask = 1.0 - _smoothstep(-0.30, 0.30, d)
    bank = 0.84 * _smoothstep(0.05, 0.55, d)
    land_z = (WL + bank + 0.05 * lf["n2"]
              + 0.34 * lf["cushion"] * _smoothstep(0.55, 0.95, d))
    z = land_z * (1.0 - water_mask) + (WL + wf["dz"]) * water_mask
    z = np.clip(z, 0.25, None)
    body = _heightfield_solid(xs, xs, z, -0.5)

    I_CLAY = materials.region_index("clay")
    I_EARTH = materials.region_index("earth")
    I_SOIL = materials.region_index("soil")

    def base_field(x, y):
        xx, yy = np.broadcast_arrays(np.asarray(x, float),
                                     np.asarray(y, float))
        idx = _land_idx(xx, yy, T, seed + 1300)
        dd = yy - _shore_y(xx, shore)
        sn = 2.0 * _value_noise_xy(xx, yy, T, 14, seed + 1348) - 1.0
        strip = (dd >= 0.0) & (dd < 1.9)
        idx[strip] = I_CLAY
        idx[strip & (sn > 0.10)] = I_EARTH
        idx[strip & (sn > 0.42)] = I_SOIL
        wmask = 1.0 - _smoothstep(-0.30, 0.30, dd)
        widx = _water_idx(xx, yy, T, wseed, ripples=ripples, pads=pads,
                          mode="shore", d=dd)
        wi = wmask > 0.5
        idx[wi] = widx[wi]
        return idx

    paint = _Paint(base="moss_dark", base_field=base_field)
    parts = [body]
    stones = [(-19.0, 0.20, 1.30, 1.00, 0.74, "stone"),
              (-13.0, -0.10, 1.05, 0.85, 0.64, "pebble"),
              (-6.0, 0.45, 1.45, 1.10, 0.80, "stone"),
              (4.0, 0.15, 1.10, 0.90, 0.66, "stone"),
              (10.0, 0.50, 1.25, 0.95, 0.72, "pebble"),
              (16.0, 0.15, 1.40, 1.05, 0.78, "stone"),
              (21.0, 0.40, 1.00, 0.82, 0.60, "stone")]
    for (sx, dc, srx, sry, srel, kind) in stones:
        sy = float(_shore_y(np.array([sx]), shore)[0]) + dc
        _add_stone_mesh(parts, paint, z, xs, rng, sx, sy, srx * 1.25,
                        sry * 1.25, srel, kind=kind, sides=6, taper=0.68,
                        margin=0.2)
    placed = 0
    for _ in range(260):
        if placed >= 6:
            break
        cx = rng.uniform(-T / 2 + 3.0, T / 2 - 3.0)
        dc = rng.uniform(0.25, 1.5)
        cy = float(_shore_y(np.array([cx]), shore)[0]) + dc
        if _add_stone_mesh(parts, paint, z, xs, rng, cx, cy,
                           rng.uniform(0.45, 0.65), rng.uniform(0.36, 0.50),
                           rng.uniform(0.26, 0.36), kind="pebble", sides=5,
                           taper=0.76, margin=0.2):
            placed += 1
    reeds = [(-7.0, 1.2, -1.30, 5, 6.0), (10.0, 1.4, -1.90, 5, 5.4),
             (18.0, 6.5, -1.50, 4, 4.2), (-18.0, 6.0, -1.2, 4, 4.2)]
    for (rx_, dc, ang, cnt, L) in reeds:
        ry_ = float(_shore_y(np.array([rx_]), shore)[0]) + dc
        _reed_cluster(parts, paint, z, xs, rng, rx_, ry_, ang, cnt, L,
                      wl=WL, w=1.10, h=0.34)
    _add_stone_mesh(parts, paint, z, xs, rng, 12.0, -14.0, 1.4, 1.2, 0.46,
                    kind="pebble", sides=6, taper=0.74, margin=0.2)

    def _bank_land(px, py):
        return float(py - _shore_y(np.array([px]), shore)[0]) > 2.0
    avoid = []
    for (sx, dc, srx, sry, _sr, _k) in stones:
        sy = float(_shore_y(np.array([sx]), shore)[0]) + dc
        avoid.append((sx, sy, max(srx, sry) * 1.25 + 0.4))
    for (rx_, dc, _ang, _cnt, _l) in reeds:
        ry_ = float(_shore_y(np.array([rx_]), shore)[0]) + dc
        avoid.append((rx_, ry_, 2.8))
    _place_land_sprigs(parts, paint, rng, z, xs, _bank_land, 8, avoid=avoid,
                       min_dist=4.8, margin=4.8, h=(0.36, 0.44))
    body = union(parts, engine="manifold")
    body = _grid_cut(body, ztop=WL + 1.10)
    return _finish(body, P.NATURE2_RIVERBANK_H, paint, rim)


# ===========================================================================
# Round-3 walls: natural barrier SURFACES on base_swall_2x1
#   wall_boulder - rock outcrop bank with stacked faceted boulders
#   wall_log     - three stacked bark-fluted logs, rope lashings, stakes
#   wall_brush   - thicket of bush clusters on chunky woody stems
# Authored in the one-piece wall frame (foot z=0, top z=WALL_TOTAL) and
# mounted with geo.as_wall_surface(): foot at BASE_H, top at TILE_TOTAL+WALL_H,
# locating pockets cut, foot 50.8 x 12.7.  Foot core is hidden below the bank;
# every decoration starts above the foot slice so the foot stays exact.
# ===========================================================================
def _facet_lump(rx, ry, rz, x, y, z, seed=0, subdiv=1, jitter=0.14):
    """Faceted natural lump (rock, foliage lobe, bank clod): jittered icosphere."""
    rng = np.random.default_rng(seed)
    m = trimesh.creation.icosphere(subdivisions=subdiv, radius=1.0)
    v = np.asarray(m.vertices, dtype=float).copy()
    v *= (1.0 + (rng.random((len(v), 1)) - 0.5) * 2.0 * jitter)
    m.vertices = v
    m.fix_normals()
    m.apply_scale([rx, ry, rz])
    m.apply_translation([x, y, z])
    return m


def _bark_log(cx, cy, cz, length, radius, seed=0, flutes=6, amp=0.05):
    """Log along X with longitudinal bark flutes and enough rings for colour.

    Side rings include two rings 0.55 mm in from each sawn end so the pale
    end-grain paint only bleeds a hair onto the bark (per-vertex regions on a
    plain 2-ring cylinder would gradient over the whole log).
    """
    rng = np.random.default_rng(seed)
    ph1 = rng.uniform(0.0, 2.0 * math.pi)
    ph2 = rng.uniform(0.0, 2.0 * math.pi)
    ns = 28
    u = np.arange(ns)
    ang = 2.0 * math.pi * u / ns
    wob = 1.0 + amp * (0.62 * np.cos(flutes * ang + ph1)
                       + 0.38 * np.cos((flutes * 2 + 1) * ang + ph2))
    xfrac = (-0.5, -0.488, -0.474, -0.25, 0.0, 0.25, 0.474, 0.488, 0.5)
    rings = []
    for xf in xfrac:
        zx = xf * length
        swell = 1.0 + 0.025 * np.cos(math.pi * zx / length + ph1)
        r = radius * wob * swell
        rings.append(np.column_stack([np.full(ns, zx),
                                      r * np.cos(ang), r * np.sin(ang)]))
    verts = [ring for ring in rings]
    verts.append(np.array([[length / 2.0, 0.0, 0.0],
                           [-length / 2.0, 0.0, 0.0]]))
    n0 = len(rings)
    icap = n0 * ns
    faces = []
    for r in range(n0 - 1):
        a0, b0 = r * ns, (r + 1) * ns
        for i in range(ns):
            j = (i + 1) % ns
            faces += [[a0 + i, b0 + i, b0 + j], [a0 + i, b0 + j, a0 + j]]
    for i in range(ns):
        j = (i + 1) % ns
        last = (n0 - 1) * ns
        faces += [[icap, last + j, last + i]]      # +X end cap -> last ring
        faces += [[icap + 1, i, j]]                # -X end cap -> first ring
    v = np.vstack(verts)
    v += np.array([cx, cy, cz], dtype=float)
    out = trimesh.Trimesh(vertices=v, faces=np.array(faces), process=True)
    out.fix_normals()
    if out.volume < 0:
        out.invert()
    return out


def _disc_x(x, cy, cz, radius, thick):
    d = trimesh.creation.cylinder(radius=radius, height=thick, sections=20)
    d.apply_transform(rotation_matrix(np.pi / 2, [0, 1, 0]))
    d.apply_translation([x, cy, cz])
    return d


def _tube(p0, p1, r0, r1, sections=12):
    """Closed tapered rod between two points (stems, stakes, branch stubs)."""
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    d = p1 - p0
    L = float(np.linalg.norm(d))
    if L < 1e-6:
        raise ValueError("zero-length tube")
    ang = 2.0 * np.pi * np.arange(sections) / sections
    bot = np.column_stack([r0 * np.cos(ang), r0 * np.sin(ang),
                           np.zeros(sections)])
    top = np.column_stack([r1 * np.cos(ang), r1 * np.sin(ang),
                           np.full(sections, L)])
    verts = np.vstack([bot, top, [[0, 0, 0]], [[0, 0, L]]])
    faces = []
    for i in range(sections):
        j = (i + 1) % sections
        faces += [[i, j, sections + j], [i, sections + j, sections + i]]
        faces += [[2 * sections, j, i]]
        faces += [[2 * sections + 1, sections + i, sections + j]]
    m = trimesh.Trimesh(vertices=verts, faces=np.array(faces), process=True)
    m.fix_normals()
    if m.volume < 0:
        m.invert()
    m.apply_transform(align_vectors([0, 0, 1], d / L))
    m.apply_translation(p0)
    return m


def _torus_x(x, cy, cz, major, minor):
    t = trimesh.creation.torus(major_radius=major, minor_radius=minor,
                               major_segments=20, minor_segments=8)
    t.apply_transform(rotation_matrix(np.pi / 2, [0, 1, 0]))
    t.apply_translation([x, cy, cz])
    return t


def _seg_dist(v, p0, p1):
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    d = p1 - p0
    L2 = float(d @ d) or 1e-9
    t = np.clip(((v - p0) @ d) / L2, 0.0, 1.0)
    proj = p0 + t[:, None] * d
    return np.linalg.norm(v - proj, axis=1)


def _lump_noise(v, f1=0.33, f2=0.47):
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    return (np.sin(f1 * x + f2 * z) * np.cos(0.51 * y - 0.17 * x)
            + 0.55 * np.sin(0.37 * z - 0.29 * x + 0.8 * y))


def _wall_finish(one, base, rules_fn=None, rules=None):
    """Normalize a one-piece wall to the wall frame, mount as a SURFACE, paint.

    rules_fn(dz) returns [(token, fn(v, nz))] where `v` is in final surface
    coordinates (z 6..36.4) and final_z = one_piece_z + dz.
    """
    comps = one.split(only_watertight=False)
    if len(comps) > 1:
        one = max(comps, key=lambda b: abs(b.volume))
    top = float(one.bounds[1][2])
    shift = P.WALL_TOTAL - top
    one.apply_translation([0.0, 0.0, shift])
    T = P.TILE
    one = intersection([one, geo.box(-T / 2, T / 2, -T, T, -200.0, 200.0)],
                       engine="manifold")
    surf = geo.as_wall_surface(one, T)
    comps = surf.split(only_watertight=False)
    if len(comps) > 1:
        surf = max(comps, key=lambda b: abs(b.volume))
    v = np.asarray(surf.vertices, dtype=float)
    nz = np.asarray(surf.vertex_normals, dtype=float)[:, 2]
    idx = np.full(len(v), materials.region_index(base), dtype=np.uint8)
    if rules is None and rules_fn is not None:
        rules = rules_fn(shift + P.SURFACE_H)
    for kind, fn in (rules or ()):
        mask = np.asarray(fn(v, nz), dtype=bool)
        idx[mask] = materials.region_index(kind)
    surf.metadata["region_idx"] = idx
    return surf


def _wall_assemble(deco_parts, base, rules_fn=None, core_hi=3.2, clip_z=2.0):
    """Union decorations onto the hidden foot core, then finish as a surface."""
    T, W = P.TILE, P.WALL_T
    core = geo.box(-T / 2, T / 2, -W / 2, W / 2, -8.0, core_hi)
    # hidden plinth inside the bank: reaches well below the clip plane so the
    # normalised decorations always overlap the foot core (never a gap)
    plinth = geo.box(-T / 2 + 0.5, T / 2 - 0.5, -W / 2 + 0.4, W / 2 - 0.4,
                     -5.0, 3.5)
    deco = union(list(deco_parts) + [plinth], engine="manifold")
    # normalise the carved mass to the one-piece wall top BEFORE clipping and
    # union so the foot core, the clip plane and the surface mount are exact
    top = float(deco.bounds[1][2])
    deco.apply_translation([0.0, 0.0, P.WALL_TOTAL - top])
    # keep decorations clear of the foot slice (only the core may be at the
    # foot) and inside the 2x1 length; rock faces get trimmed flat at the ends
    deco = intersection([deco, geo.box(-T / 2, T / 2, -T, T, clip_z, 200.0)],
                        engine="manifold")
    comps = deco.split(only_watertight=False)
    if len(comps) > 1:
        deco = max(comps, key=lambda b: abs(b.volume))
    one = union([core, deco], engine="manifold")
    return _wall_finish(one, base, rules_fn=rules_fn)


def wall_boulder(seed: int = 31) -> trimesh.Trimesh:
    """Nature rock outcrop barrier: rubble bank + stacked mossy boulders."""
    rng = np.random.default_rng(seed)
    parts = []
    # main boulder stack: peak crag slightly left of centre, lower shoulders
    rocks = [
        # rx, ry, rz, x, y, z, seed, subdiv, jitter
        (9.4, 6.8, 11.6, -2.0, 0.5, 17.4, 11, 1, 0.14),
        (7.6, 6.2, 10.2, -14.4, -0.5, 16.0, 12, 1, 0.14),
        (8.4, 6.6, 9.8, 13.4, 0.6, 14.6, 13, 1, 0.13),
        (7.2, 5.8, 7.8, 2.5, -4.0, 10.2, 14, 1, 0.14),
        (6.4, 5.6, 8.0, -6.5, 4.0, 10.4, 15, 1, 0.13),
        (6.6, 5.4, 7.0, 15.2, -3.8, 9.2, 16, 1, 0.14),
        (5.6, 5.2, 7.0, -19.0, 1.6, 10.2, 17, 1, 0.13),
        (5.0, 4.6, 5.6, 19.6, -0.8, 10.0, 18, 1, 0.14),
        (5.0, 4.6, 5.4, 7.6, 4.6, 12.6, 19, 1, 0.13),
        (5.4, 4.8, 6.8, -3.6, 0.2, 24.6, 20, 1, 0.12),
        (4.6, 4.4, 5.6, 11.0, 1.4, 16.2, 21, 1, 0.13),
        (4.4, 4.2, 5.0, -9.8, 1.6, 16.0, 22, 1, 0.13),
    ]
    for (rx, ry, rz, x, y, z, sd, sb, jt) in rocks:
        parts.append(_facet_lump(rx, ry, rz, x, y, z, seed=sd, subdiv=sb,
                                 jitter=jt))
    # moss cushions sitting on upper boulder faces
    moss_pads = [
        (-4.2, -1.0, 29.3, 4.3, 3.3, 1.55),
        (3.2, 2.2, 23.4, 3.8, 3.0, 1.45),
        (-13.4, 1.6, 23.2, 3.4, 2.8, 1.40),
        (13.6, -0.6, 21.2, 3.0, 2.5, 1.35),
        (-18.4, 0.2, 16.4, 2.4, 2.1, 1.10),
    ]
    for i, (mx, my, mz, rx, ry, rz) in enumerate(moss_pads):
        parts.append(_facet_lump(rx, ry, rz, mx, my, mz, seed=60 + i,
                                 subdiv=1, jitter=0.16))
    # mid rubble filling between the big boulders and the bank
    for i in range(13):
        x = rng.uniform(-22.5, 22.5)
        y = rng.uniform(-4.8, 4.8)
        rr = rng.uniform(2.1, 3.7)
        parts.append(_facet_lump(rr * rng.uniform(0.9, 1.25),
                                 rr * rng.uniform(0.75, 1.0),
                                 rr * rng.uniform(0.70, 1.0),
                                 x, y, rng.uniform(6.6, 9.8),
                                 seed=100 + i, subdiv=1, jitter=0.16))
    # earth/rubble bank mounds: three overlapping rows cover the plinth top
    bank_clods = []
    for i in range(24):
        row = i % 3
        x = -22.4 + (i // 3) * 5.6 + rng.uniform(-1.3, 1.3)
        yoff = (-3.9, 0.0, 3.9)[row]
        y = yoff + rng.uniform(-0.7, 0.7)
        rx = rng.uniform(3.3, 4.5)
        ry = rng.uniform(3.0, 4.0)
        rz = rng.uniform(2.2, 2.9)
        cz = rng.uniform(3.2, 4.1)
        bank_clods.append((x, y, cz, rx, ry, rz))
        parts.append(_facet_lump(rx, ry, rz, x, y, cz, seed=160 + i,
                                 subdiv=1, jitter=0.16))
    # front/back edge clods bulging over the foot edge to hide the plinth
    edge_clods = []
    for i in range(14):
        x = rng.uniform(-22.6, 22.6)
        side = -1.0 if i % 2 else 1.0
        y = side * rng.uniform(4.9, 6.4)
        rx = rng.uniform(2.3, 3.4)
        ry = rng.uniform(1.8, 2.6)
        rz = rng.uniform(1.1, 1.8)
        cz = rng.uniform(3.0, 3.9)
        edge_clods.append((x, y, cz, rx, ry, rz))
        parts.append(_facet_lump(rx, ry, rz, x, y, cz,
                                 seed=200 + i, subdiv=1 if i % 3 else 0,
                                 jitter=0.17))
    # end/corner clods to bury the plinth corners under the bank
    for i, (x, y) in enumerate(((-24.2, -3.2), (-24.2, 3.2),
                                (24.2, -3.2), (24.2, 3.2),
                                (-22.6, 0.0), (22.6, 0.0))):
        rx, ry, rz = rng.uniform(2.3, 2.9), rng.uniform(2.4, 3.0), \
            rng.uniform(1.2, 1.7)
        cz = rng.uniform(3.2, 4.0)
        edge_clods.append((x, y, cz, rx, ry, rz))
        parts.append(_facet_lump(rx, ry, rz, x, y, cz, seed=240 + i,
                                 subdiv=1, jitter=0.17))

    def rules(dz):
        def low_bank(v, nz):
            m = v[:, 2] < 9.8
            for (cx, cy, cz, rx, ry, rz) in bank_clods + edge_clods:
                zc = cz + dz
                pre = (((v[:, 0] - cx) / (rx * 1.05)) ** 2
                       + ((v[:, 1] - cy) / (ry * 1.05)) ** 2
                       + ((v[:, 2] - zc) / (rz * 1.05)) ** 2)
                m |= pre < 1.0
            return m

        def moss_up(v, nz):
            n = _lump_noise(v)
            return (nz > 0.50) & (v[:, 2] > 13.0) & (n > 0.0)

        def moss_pad_mask(v, nz):
            m = np.zeros(len(v), dtype=bool)
            for (mx, my, mz, rx, ry, rz) in moss_pads:
                zc = mz + dz
                pre = (((v[:, 0] - mx) / (rx * 1.03)) ** 2
                       + ((v[:, 1] - my) / (ry * 1.03)) ** 2
                       + ((v[:, 2] - zc) / (rz * 1.03)) ** 2)
                m |= pre < 1.0
            return m

        return [("earth", low_bank), ("moss_wall", moss_up),
                ("moss_wall", moss_pad_mask)]

    return _wall_assemble(parts, "cliff", rules_fn=rules)


def wall_log(seed: int = 32) -> trimesh.Trimesh:
    """Nature fallen-log barrier: three stacked bark-fluted logs, lashed, staked."""
    parts = []
    # (cx, cy, cz, length, radius, seed, flutes)
    logs = [
        (0.0, 0.0, 11.2, 48.0, 4.6, 5, 7),
        (0.4, 0.2, 19.8, 47.0, 4.2, 6, 6),
        (-0.4, -0.2, 27.6, 45.4, 3.8, 7, 6),
    ]
    for (cx, cy, cz, L, r, sd, fl) in logs:
        parts.append(_bark_log(cx, cy, cz, L, r, seed=sd, flutes=fl,
                               amp=0.072))
        # sawn end grain: concentric raised rings on both ends
        for side in (-1, 1):
            x_end = cx + side * (L / 2.0)
            for frac, th in ((0.80, 0.36), (0.54, 0.42), (0.27, 0.48)):
                parts.append(_disc_x(x_end + side * (th / 2 - 0.10),
                                     cy, cz, r * frac, th))
    # knots on log faces
    knots = [
        (8.4, -3.4, 28.7, 1.9, 1.25, 1.55),
        (-15.2, -3.4, 19.2, 1.65, 1.20, 1.40),
        (17.6, -3.9, 11.6, 1.55, 1.15, 1.30),
        (-4.5, 3.9, 18.6, 1.45, 1.05, 1.25),
    ]
    for i, (kx, ky, kz, rx, ry, rz) in enumerate(knots):
        parts.append(_facet_lump(rx, ry, rz, kx, ky, kz, seed=270 + i,
                                 subdiv=1, jitter=0.18))
    # earth/duff bank lumps between foot core and bottom log
    bank_rng = np.random.default_rng(seed + 40)
    for i in range(10):
        x = -22.5 + i * 5.0 + bank_rng.uniform(-1.0, 1.0)
        y = bank_rng.uniform(-1.8, 1.8)
        rx = bank_rng.uniform(3.4, 4.7)
        ry = bank_rng.uniform(3.8, 4.7)
        rz = bank_rng.uniform(2.2, 3.0)
        parts.append(_facet_lump(rx, ry, rz, x, y, 4.6, seed=200 + i,
                                 subdiv=1, jitter=0.10))
    for i in range(6):
        x = -19.0 + i * 7.6 + bank_rng.uniform(-1.4, 1.4)
        y = (4.3 if i % 2 else -4.3) + bank_rng.uniform(-0.6, 0.6)
        rz = bank_rng.uniform(1.2, 1.7)
        parts.append(_facet_lump(bank_rng.uniform(1.5, 2.1),
                                 bank_rng.uniform(1.3, 1.8), rz,
                                 x, y, 4.8, seed=230 + i, subdiv=1,
                                 jitter=0.15))
    # double-coil rope lashings around every log at two band positions
    for bx in (-9.0, 9.0):
        for (cx, cy, cz, L, r, sd, fl) in logs:
            for dx in (-0.36, 0.36):
                parts.append(_torus_x(bx + dx, cy, cz, r + 0.38, 0.48))
    # three stakes leaning against the FRONT faces, blunt chisel tips
    stakes = []
    for (x, dx, dy, rad, ztip) in ((-15.2, -1.5, 2.6, 1.50, 30.2),
                                   (-0.4, 1.1, 3.0, 1.62, 30.9),
                                   (14.4, 1.7, 2.2, 1.46, 29.8)):
        p0 = (x, -5.4, 10.2)
        p1 = (x + dx * 0.55, -3.55, ztip - 2.7)
        p2 = (x + dx, -3.0 + dy * 0.1, ztip)
        parts.append(_tube(p0, p1, rad, rad - 0.13, sections=12))
        parts.append(_tube(p1, p2, rad - 0.13, max(0.78, rad - 0.58),
                           sections=12))
        stakes.append((p0, p1, p2))
    # two chunky branch stubs on front faces with swollen knots at the root
    stubs = [
        ((4.4, -2.6, 27.4), (7.8, -5.9, 29.4), 1.45, 1.05),
        ((-6.4, -3.4, 14.6), (-9.6, -6.1, 16.6), 1.40, 1.00),
    ]
    for si, (p0, p1, r0, r1) in enumerate(stubs):
        parts.append(_facet_lump(1.95, 1.45, 1.65, p0[0], p0[1], p0[2],
                                 seed=290 + si, subdiv=1, jitter=0.18))
        parts.append(_tube(p0, p1, r0, r1, sections=12))
    # low moss cushions on the top log
    moss_pads = [
        (-10.6, 0.4, 29.4, 3.6, 2.7, 1.50),
        (2.8, -0.6, 29.7, 4.2, 3.0, 1.55),
        (12.4, 0.8, 28.9, 3.1, 2.5, 1.40),
    ]
    for i, (mx, my, mz, rx, ry, rz) in enumerate(moss_pads):
        parts.append(_facet_lump(rx, ry, rz, mx, my, mz, seed=250 + i,
                                 subdiv=1, jitter=0.16))

    def rules(dz):
        def earth_bank(v, nz):
            return v[:, 2] < 11.9

        def end_grain(v, nz):
            x, y, z = v[:, 0], v[:, 1], v[:, 2]
            m = np.zeros(len(v), dtype=bool)
            for (cx, cy, cz, L, r, sd, fl) in logs:
                zc = cz + dz
                end_face = np.abs(np.abs(x - cx) - L / 2.0) < 0.95
                radial = (y - cy) ** 2 + (z - zc) ** 2 < (r * 1.12) ** 2
                m |= end_face & radial
            return m

        def stake_wood(v, nz):
            m = np.zeros(len(v), dtype=bool)
            for (p0, p1, p2) in stakes:
                a = np.array([p0[0], p0[1], p0[2] + dz])
                b = np.array([p2[0], p2[1], p2[2] + dz])
                m |= _seg_dist(v, a, b) < 2.05
            return m

        def rope_band(v, nz):
            x, z = v[:, 0], v[:, 2]
            return ((np.abs(x + 9.0) < 1.0) | (np.abs(x - 9.0) < 1.0)) \
                & (z > 12.0)

        def moss_top(v, nz):
            n = _lump_noise(v, 0.31, 0.43)
            up = (nz > 0.60) & (v[:, 2] > 31.2) & (n > -0.10)
            pads = np.zeros(len(v), dtype=bool)
            for i, (mx, my, mz, rx, ry, rz) in enumerate(moss_pads):
                zc = mz + dz
                pre = (((v[:, 0] - mx) / (rx * 1.02)) ** 2
                       + ((v[:, 1] - my) / (ry * 1.02)) ** 2
                       + ((v[:, 2] - zc) / (rz * 1.02)) ** 2)
                pads |= pre < 1.0
            return up | pads

        return [("earth", earth_bank), ("pale", end_grain),
                ("moss_wall", moss_top), ("clay", stake_wood),
                ("vein", rope_band)]

    return _wall_assemble(parts, "wood", rules_fn=rules)


def wall_brush(seed: int = 33) -> trimesh.Trimesh:
    """Nature thicket barrier: full irregular bush masses, gnarled woody stems."""
    rng = np.random.default_rng(seed)
    parts = []
    stems = []
    # (bx, by, crown_z, spread_x, spread_z, lobe_n)
    clusters = [
        (-18.0, -0.8, 19.2, 3.9, 4.5, 19),
        (-7.2, 0.9, 22.6, 4.8, 5.0, 25),
        (4.2, -0.5, 23.0, 5.2, 5.2, 27),
        (15.0, 0.7, 20.0, 4.6, 4.6, 22),
        (20.8, -0.4, 15.0, 2.5, 2.9, 9),
    ]
    for ci, (bx, by, zc, sx, sz, nl) in enumerate(clusters):
        # short woody stems hidden inside the bush body
        for si, dx in enumerate((-1.7, 1.7)):
            p0 = (bx + dx * 0.9, by + (si - 0.5) * 1.4, 4.2)
            p1 = (bx + dx * 0.55 + rng.uniform(-0.8, 0.8),
                  by + rng.uniform(-1.8, 1.8),
                  zc - rng.uniform(3.6, 5.2))
            r0 = rng.uniform(1.55, 1.9)
            r1 = rng.uniform(1.2, 1.45)
            parts.append(_tube(p0, p1, r0, r1, sections=12))
            stems.append((p0, p1, r0, r1))
        p0b = (bx - 0.4, by + 0.3, 7.4)
        p1b = (bx + rng.uniform(-sx * 0.5, sx * 0.5),
               by + rng.uniform(-2.2, 2.2), zc - 1.6)
        parts.append(_tube(p0b, p1b, 1.35, 1.0, sections=10))
        stems.append((p0b, p1b, 1.35, 1.0))
        # crown lobes: varied sizes so the silhouette is ragged, not ball-shaped
        for li in range(nl):
            rx = rng.uniform(2.1, 4.4)
            ry = rng.uniform(2.0, 3.8)
            rz = rng.uniform(1.7, 3.3)
            ox = rng.uniform(-sx, sx)
            oy = rng.uniform(-4.0, 4.0)
            oz = rng.uniform(-1.0, 1.0) * sz * 0.58 + 0.4
            parts.append(_facet_lump(
                rx, ry, rz, bx + ox, by + oy, zc + oz,
                seed=300 + ci * 40 + li, subdiv=1, jitter=0.16))
        # mid-body lobes fill down the bush (biased forward to hide stems)
        for li in range(11):
            rx = rng.uniform(2.5, 4.0)
            ry = rng.uniform(2.2, 3.5)
            rz = rng.uniform(1.9, 3.0)
            ox = rng.uniform(-sx * 0.84, sx * 0.84)
            oy = rng.uniform(-4.3, 3.2)
            zc_mid = rng.uniform(max(10.2, zc - 9.4), zc - 1.3)
            parts.append(_facet_lump(
                rx, ry, rz, bx + ox, by + oy, zc_mid,
                seed=620 + ci * 40 + li, subdiv=1, jitter=0.16))
        # lower skirt lobes toward the bank
        for li in range(6):
            rx = rng.uniform(2.2, 3.4)
            ry = rng.uniform(1.9, 2.8)
            rz = rng.uniform(1.4, 2.0)
            ox = rng.uniform(-sx * 0.84, sx * 0.84)
            oy = rng.uniform(-3.9, 3.6)
            parts.append(_facet_lump(
                rx, ry, rz, bx + ox, by + oy,
                rng.uniform(8.2, 10.6),
                seed=820 + ci * 20 + li, subdiv=1, jitter=0.16))
        # chunky leaf sprays breaking the crown silhouette (steeper/upward mix)
        for li in range(8):
            a = rng.uniform(0.0, 2.0 * math.pi)
            el = rng.uniform(0.02, 0.85)
            dx, dy, dz = (math.cos(a) * math.cos(el),
                          math.sin(a) * math.cos(el) * 0.8,
                          math.sin(el))
            base = np.array([bx + math.cos(a) * sx * 0.76,
                             by + math.sin(a) * 3.1,
                             zc + math.sin(el) * sz * 0.56 + 0.5])
            leaf = trimesh.creation.icosphere(subdivisions=1, radius=1.0)
            lv = np.asarray(leaf.vertices, dtype=float).copy()
            lv *= (1.0 + (rng.random((len(lv), 1)) - 0.5) * 0.24)
            leaf.vertices = lv
            leaf.fix_normals()
            leaf.apply_scale([2.45, 1.02, 0.72])
            d = np.array([dx, dy, dz], dtype=float)
            d /= np.linalg.norm(d)
            leaf.apply_transform(align_vectors([1, 0, 0], d))
            leaf.apply_translation(base + d * 1.15)
            parts.append(leaf)
    # gnarled forked gap stems: strong bends + side branches, thick to thin
    gap_trunks = [
        ((-12.6, -4.8, 4.0), (-11.2, -4.3, 10.2), 1.65, 1.32),
        ((-11.2, -4.3, 10.2), (-12.0, -3.9, 16.4), 1.32, 1.08),
        ((-12.0, -3.9, 16.4), (-10.4, -3.4, 22.8), 1.08, 0.86),
        ((-11.2, -4.3, 10.2), (-8.9, -3.2, 15.6), 0.95, 0.75),
        ((9.2, -4.7, 4.0), (10.4, -4.2, 10.0), 1.60, 1.30),
        ((10.4, -4.2, 10.0), (9.5, -3.8, 15.8), 1.30, 1.08),
        ((9.5, -3.8, 15.8), (11.2, -3.3, 22.0), 1.08, 0.86),
        ((10.4, -4.2, 10.0), (13.0, -3.2, 15.2), 0.95, 0.75),
    ]
    for p0, p1, r0, r1 in gap_trunks:
        parts.append(_tube(p0, p1, r0, r1, sections=12))
        stems.append((p0, p1, r0, r1))
    # low earth bank and leafy skirt lumps covering the foot transition
    for i in range(10):
        x = -22.2 + i * 4.9 + rng.uniform(-1.0, 1.0)
        y = rng.uniform(-1.8, 1.8)
        parts.append(_facet_lump(rng.uniform(3.3, 4.4),
                                 rng.uniform(3.6, 4.6),
                                 rng.uniform(2.1, 2.8),
                                 x, y, 4.4, seed=400 + i, subdiv=1,
                                 jitter=0.10))
    for i in range(16):
        x = -22.4 + i * 3.0 + rng.uniform(-1.1, 1.1)
        side = -1.0 if i % 2 else 1.0
        y = side * rng.uniform(3.2, 4.8)
        parts.append(_facet_lump(rng.uniform(2.4, 3.4),
                                 rng.uniform(1.8, 2.5),
                                 rng.uniform(1.2, 1.7),
                                 x, y, rng.uniform(4.3, 5.3),
                                 seed=440 + i, subdiv=1, jitter=0.15))
    # end lumps bury the plinth corners
    for i, (x, y) in enumerate(((-24.0, -3.4), (-24.0, 3.4),
                                (24.0, -3.4), (24.0, 3.4))):
        parts.append(_facet_lump(rng.uniform(2.1, 2.6),
                                 rng.uniform(2.1, 2.7),
                                 rng.uniform(1.3, 1.8),
                                 x, y, rng.uniform(4.0, 4.8),
                                 seed=470 + i, subdiv=1, jitter=0.16))
    # small low foliage skirt lobes around the base
    for i in range(9):
        x = -21.0 + i * 5.2 + rng.uniform(-1.4, 1.4)
        y = (-3.9 if i % 2 else 3.9) + rng.uniform(-0.5, 0.5)
        parts.append(_facet_lump(rng.uniform(1.9, 2.6),
                                 rng.uniform(1.5, 2.1),
                                 rng.uniform(1.1, 1.5),
                                 x, y, rng.uniform(5.8, 6.8),
                                 seed=500 + i, subdiv=1, jitter=0.16))

    def rules(dz):
        def earth_bank(v, nz):
            return v[:, 2] < 11.8

        def leaf_mid(v, nz):
            n = _lump_noise(v, 0.31, 0.45)
            return (nz > 0.02) & (n > -0.20)

        def moss_lit(v, nz):
            n = _lump_noise(v, 0.37, 0.41)
            return (nz > 0.40) & (n > 0.16)

        def stem_wood(v, nz):
            m = np.zeros(len(v), dtype=bool)
            for (p0, p1, r0, r1) in stems:
                a = np.array([p0[0], p0[1], p0[2] + dz])
                b = np.array([p1[0], p1[1], p1[2] + dz])
                m |= _seg_dist(v, a, b) < (max(r0, r1) + 0.30)
            return m

        return [("earth", earth_bank), ("bush", leaf_mid),
                ("moss_wall", moss_lit), ("wood", stem_wood)]

    return _wall_assemble(parts, "bush_dark", rules_fn=rules)
