"""Geometry helpers for the D&D 3D-printable map tile kit (trimesh + manifold3d).

Every part is built in its PRINT orientation, bed at z=0. The viewer re-poses
parts into the assembled layout; export is already print-ready. All boolean
work goes through the manifold engine; inputs must be watertight volumes.
"""
import numpy as np
import trimesh
from scipy import ndimage
from scipy.spatial import Voronoi
from shapely import contains_xy
from shapely.geometry import Polygon, LineString
from trimesh.boolean import union, difference, intersection

import params as P


# ---------------------------------------------------------------- primitives
def box(x0, x1, y0, y1, z0, z1):
    m = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    m.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return m


def cyl(radius, z0, z1, center=(0.0, 0.0), sections=48):
    m = trimesh.creation.cylinder(radius=radius, height=z1 - z0, sections=sections)
    m.apply_translation([center[0], center[1], (z0 + z1) / 2])
    return m


def cyl_y(radius, y0, y1, zc, xc=0.0, sections=64):
    """Cylinder with its axis along Y, spanning y0..y1 at height zc."""
    m = trimesh.creation.cylinder(radius=radius, height=y1 - y0, sections=sections)
    m.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    m.apply_translation([xc, (y0 + y1) / 2, zc])
    return m


def cyl_axis(axis, radius, z0, z1, center=(0.0, 0.0), sections=40):
    """Cylinder whose axis is X or Y and whose length spans z0..z1."""
    m = trimesh.creation.cylinder(radius=radius, height=z1 - z0, sections=sections)
    if axis.upper() == "X":
        m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    elif axis.upper() == "Y":
        m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    else:
        raise ValueError(axis)
    m.apply_translation([center[0], center[1], 0])
    # the rotation put the cylinder length along the axis around origin;
    # re-centre its length on z of the mid-value passed in center[2] if given
    return m


def rect_pts(sx, sy, z, cx=0.0, cy=0.0):
    return np.array([
        [cx + sx / 2, cy + sy / 2, z],
        [cx - sx / 2, cy + sy / 2, z],
        [cx - sx / 2, cy - sy / 2, z],
        [cx + sx / 2, cy - sy / 2, z],
    ])


def frustum(sx0, sy0, z0, sx1, sy1, z1, cx=0.0, cy=0.0):
    pts = np.vstack([rect_pts(sx0, sy0, z0, cx, cy),
                     rect_pts(sx1, sy1, z1, cx, cy)])
    return trimesh.convex.convex_hull(pts)


def chamfer_groove(u0, u1, v, ztop, zbot, wtop, wbot, axis="x"):
    """Trapezoidal chamfer along a joint: wide at the surface, narrow below.

    Unlike a box bevel this leaves a true sloped arris (the worn stone edge)
    instead of a flat shelf with a vertical step.
    """
    if axis == "x":
        top = [(u0, v - wtop / 2, ztop), (u1, v - wtop / 2, ztop),
               (u1, v + wtop / 2, ztop), (u0, v + wtop / 2, ztop)]
        bot = [(u0, v - wbot / 2, zbot), (u1, v - wbot / 2, zbot),
               (u1, v + wbot / 2, zbot), (u0, v + wbot / 2, zbot)]
    else:
        top = [(v - wtop / 2, u0, ztop), (v - wtop / 2, u1, ztop),
               (v + wtop / 2, u1, ztop), (v + wtop / 2, u0, ztop)]
        bot = [(v - wbot / 2, u0, zbot), (v - wbot / 2, u1, zbot),
               (v + wbot / 2, u1, zbot), (v + wbot / 2, u0, zbot)]
    return trimesh.convex.convex_hull(np.array(top + bot))


def prism_xz(poly_pts, y0, y1):
    """Extrude a polygon given in the (x,z) plane through y0..y1."""
    poly = Polygon(poly_pts)
    if not poly.is_valid:
        poly = poly.buffer(0)
    h = y1 - y0
    m = trimesh.creation.extrude_polygon(poly, height=h)
    # extrude is (x, z_profile) in XY, thickness in Z. Map profile-Y -> world Z,
    # thickness-Z -> world Y, centred on y=0.
    R = trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])
    m.apply_transform(R)
    m.apply_translation([0, y1, 0])       # put the span at y0..y1
    return m


def heightfield_solid(xs, ys, ztop, zbot):
    """Watertight slab between two Z fields on a grid (row = y, col = x).

    `ztop`/`zbot` are scalars or (ny, nx) arrays. Used for smooth relief cuts
    (a dished, worn stone surface) that a box cutter cannot express.
    """
    nx, ny = len(xs), len(ys)
    gx, gy = np.meshgrid(xs, ys)          # default indexing: row = y, col = x
    ztop = np.broadcast_to(np.asarray(ztop, float), gx.shape)
    zbot = np.broadcast_to(np.asarray(zbot, float), gx.shape)
    verts = np.empty((2 * nx * ny, 3))
    verts[:nx * ny, 0] = gx.ravel()
    verts[:nx * ny, 1] = gy.ravel()
    verts[:nx * ny, 2] = zbot.ravel()
    verts[nx * ny:, 0] = gx.ravel()
    verts[nx * ny:, 1] = gy.ravel()
    verts[nx * ny:, 2] = ztop.ravel()

    faces = []
    top = nx * ny
    for iy in range(ny - 1):
        for ix in range(nx - 1):
            a = iy * nx + ix
            b = iy * nx + ix + 1
            c = (iy + 1) * nx + ix + 1
            d = (iy + 1) * nx + ix
            faces += [[a, c, b], [a, d, c]]                       # bottom -Z
            faces += [[top + a, top + b, top + c],                # top +Z
                      [top + a, top + c, top + d]]
    loop = ([ix for ix in range(nx - 1)]
            + [iy * nx + nx - 1 for iy in range(ny - 1)]
            + [(ny - 1) * nx + ix for ix in range(nx - 1, 0, -1)]
            + [iy * nx for iy in range(ny - 1, 0, -1)])
    for k in range(len(loop)):
        p, q = loop[k], loop[(k + 1) % len(loop)]
        faces += [[p, q, top + q], [p, top + q, top + p]]
    m = trimesh.Trimesh(verts, np.asarray(faces), process=True)
    m.fix_normals()
    if m.volume < 0:
        m.invert()
    return m


# ------------------------------------------------------------- magnet pockets
# ------------------------------------------------------------- magnet pockets
def socket_outline(edge, u, size, wall=P.SOCKET_WALL, width=P.SOCKET_W,
                   depth=P.SOCKET_DEPTH, rnd=P.SOCKET_ROUND):
    """Plan outline of one OpenForge flex socket, in tile coordinates.

    Built in a local frame first (u = along the edge, v = inward from the tile
    face), then mapped onto the named edge. A slot `width` wide and `depth`
    deep, closed at the inner end by a half-round of radius `rnd`, standing
    `wall` inside the face.
    """
    r = width / 2.0
    straight = depth - rnd
    pts = [(r, wall), (r, wall + straight)]
    for i in range(1, 21):                       # inner half round
        a = np.pi * i / 20
        pts.append((r * np.cos(a), wall + straight + rnd * np.sin(a)))
    pts.append((-r, wall))

    out = []
    for p, q in pts:
        if edge == "+y":
            out.append((u + p, size[1] / 2 - q))
        elif edge == "-y":
            out.append((u + p, -(size[1] / 2 - q)))
        elif edge == "+x":
            out.append((size[0] / 2 - q, u + p))
        else:                                    # "-x"
            out.append((-(size[0] / 2 - q), u + p))
    return Polygon(out).buffer(0)


def window_outline(edge, u, size, wall=P.SOCKET_WALL, w=P.SOCKET_WIN_W,
                   length=P.SOCKET_WIN_L):
    """Push-out window through the socket floor: a stadium slot starting at the
    socket's outer edge (leaving the 1 mm flex wall intact) and running inward."""
    r = w / 2.0
    length = max(length, w)
    v0, v1 = wall, wall + length            # slot spans these, rounded at both ends
    c0, c1 = v0 + r, v1 - r
    pts = []
    for i in range(21):                     # inner end
        a = np.pi * i / 20
        pts.append((r * np.cos(a), c1 + r * np.sin(a)))
    for i in range(21):                     # outer end
        a = np.pi * i / 20
        pts.append((-r * np.cos(a), c0 - r * np.sin(a)))

    out = []
    for p, q in pts:
        if edge == "+y":
            out.append((u + p, size[1] / 2 - q))
        elif edge == "-y":
            out.append((u + p, -(size[1] / 2 - q)))
        elif edge == "+x":
            out.append((size[0] / 2 - q, u + p))
        else:
            out.append((-(size[0] / 2 - q), u + p))
    return Polygon(out).buffer(0)


def flex_sockets(size, edges=("+x", "-x", "+y", "-y"), height=P.BASE_H):
    """OpenForge 2.0 flex sockets: one per inch segment on each named edge.

    Vertical pocket open at the top face (the glued surface closes it), plus the
    push-out window through the socket floor. Returns a list of cutters.
    """
    cuts = []
    for edge in edges:
        along_x = edge in ("+y", "-y")        # +-Y edges run along X
        span = size[0] if along_x else size[1]
        n = int(round(span / P.SOCKET_PITCH))
        for k in range(n):
            u = -span / 2 + P.SOCKET_PITCH * (k + 0.5)

            body = trimesh.creation.extrude_polygon(
                socket_outline(edge, u, size), P.BASE_H)
            if body.volume < 0:                   # winding depends on the edge
                body.invert()
            body.apply_translation([0, 0, P.SOCKET_FLOOR])
            cuts.append(body)

            win = trimesh.creation.extrude_polygon(
                window_outline(edge, u, size), 2.0)
            if win.volume < 0:
                win.invert()
            win.apply_translation([0, 0, -0.5])   # through the 1 mm socket floor
            cuts.append(win)
    return cuts


def socket_at(size, edge, u):
    """One flex socket (pocket + push-out window) at segment centre `u`.

    Same cutters as `flex_sockets`; called directly for a footprint whose edge
    is only partly straight, so the segment set is derived from the outline.
    """
    body = trimesh.creation.extrude_polygon(
        socket_outline(edge, u, size), P.BASE_H)
    if body.volume < 0:                       # winding depends on the edge
        body.invert()
    body.apply_translation([0, 0, P.SOCKET_FLOOR])
    win = trimesh.creation.extrude_polygon(
        window_outline(edge, u, size), 2.0)
    if win.volume < 0:
        win.invert()
    win.apply_translation([0, 0, -0.5])       # through the 1 mm socket floor
    return [body, win]


def socket_inside(shape, edge, u, size, margin=0.05):
    """True if the socket at `u` on `edge` lies wholly inside the tile outline."""
    return shape.buffer(-margin).contains(socket_outline(edge, u, size))


def round_corner_shape(size=P.TILE, r=P.PLATFORM_ROUND_R):
    """Plan outline of a square tile with its +X/+Y outer corner filleted.

    The fillet is a quarter arc tangent to both outer sides, so the two sides
    stay straight where the sockets are: a raised platform corner reads as a
    circle at 2x2 and as a rounded square at 3x3 (docs/BASES.md).
    """
    from shapely.geometry import Point, box as shp_box
    t = size
    square = shp_box(-t / 2, -t / 2, t / 2, t / 2)
    corner = shp_box(t / 2 - r, t / 2 - r, t / 2, t / 2)
    fillet = corner.difference(
        Point(t / 2 - r, t / 2 - r).buffer(r, resolution=64))
    return square.difference(fillet)


def base_frame(size, edges=("+x", "-x", "+y", "-y"), hollow=True):
    """The 6 mm connector base: a slab carrying flex sockets on every edge.

    Larger bases hollow to a through-hole leaving the measured 13.7 mm band
    (2x2 -> 23.4 square); the glued surface closes it. The 1x1 is solid.
    """
    sx, sy = size
    body = box(-sx / 2, sx / 2, -sy / 2, sy / 2, 0, P.BASE_H)
    cuts = flex_sockets((sx, sy), edges)
    if hollow and min(sx, sy) >= P.TILE - 1e-6:
        hx, hy = sx / 2 - P.BASE_BAND, sy / 2 - P.BASE_BAND
        if hx > 1 and hy > 1:
            cuts.append(box(-hx, hx, -hy, hy, -0.5, P.BASE_H + 0.5))
    return difference([body, union(cuts, engine="manifold")], engine="manifold")


# ----------------------------------------------------- two-part tile surfaces
def surface_rim(sx, sy, h):
    """The surface plate of a two-part tile: sits ON the base, top at BASE_H+h.

    Inset by LOCATE_CLEAR on every face so print variance can never make a top
    proud of its base (two tiles would then fight at the seam).
    """
    ix, iy = sx - 2 * P.LOCATE_CLEAR, sy - 2 * P.LOCATE_CLEAR
    return box(-ix / 2, ix / 2, -iy / 2, iy / 2, P.BASE_H, P.BASE_H + h)


def surface_skirt(sx, sy):
    """Locating skirt that drops into a hollow base's well (2x2 and larger).

    Four-sided location: the top cannot slide or rock, and it stays centred
    while the CA cures (docs/OPENFORGE-SPEC.md).
    """
    wx, wy = sx - 2 * P.BASE_BAND, sy - 2 * P.BASE_BAND
    return box(-(wx / 2 - P.LOCATE_CLEAR), wx / 2 - P.LOCATE_CLEAR,
               -(wy / 2 - P.LOCATE_CLEAR), wy / 2 - P.LOCATE_CLEAR,
               P.BASE_H - P.FLOOR_SKIRT_H, P.BASE_H)


def surface_body(sx, sy, h, skirt=True):
    """A styled floor surface: rim plate at BASE_H..BASE_H+h (+ locating skirt)."""
    body = surface_rim(sx, sy, h)
    if skirt:
        body = union([body, surface_skirt(sx, sy)], engine="manifold")
    return body


def magnet_cutters(sx, sy, edges=("+x", "-x", "+y", "-y"), z=None,
                   spacing=None):
    """DEPRECATED horizontal O5 x 3 bore - the pre-flex OpenForge convention.

    Still used by wall/door/prop builders that have not been moved to the base +
    surface split yet. Floors use `base_frame` (flex sockets). Do not add new
    callers; see docs/OPENFORGE-SPEC.md.
    """
    # legacy numbers: the deprecated connector, kept until its users migrate
    r, depth, cl = P.MAG_R, P.MAG_DEPTH, P.MAG_CLEAN
    z = P.MAG_Z if z is None else z
    cuts = []
    length = depth + cl
    us = (0.0,) if not spacing else (0.0, spacing, -spacing)
    for u in us:
        if "+x" in edges:
            c = cyl_axis("X", r, -length, 0)
            c.apply_translation([sx / 2 - depth + length / 2, u, z])
            cuts.append(c)
        if "-x" in edges:
            c = cyl_axis("X", r, -length, 0)
            c.apply_translation([-(sx / 2 - depth + length / 2), u, z])
            cuts.append(c)
        if "+y" in edges:
            c = cyl_axis("Y", r, -length, 0)
            c.apply_translation([u, sy / 2 - depth + length / 2, z])
            cuts.append(c)
        if "-y" in edges:
            c = cyl_axis("Y", r, -length, 0)
            c.apply_translation([u, -(sy / 2 - depth + length / 2), z])
            cuts.append(c)
    return cuts


# ------------------------------------------------------------------- floors
def _flagstone_layout():
    """Joint centrelines + stone bands, derived once (R8.1).

    Returns `((hy0, hy1), bands)` where the h-values are the horizontal joint
    Ys and `bands` is a list of `(y0, y1, [x joints])`. The joint cutters and
    the wear field both read this, so a stone can never drift from its joints.
    """
    edges = np.linspace(-P.TILE / 2, P.TILE / 2, 4)
    bands = []
    for i in range(3):
        offset = (i % 2) * (P.TILE / 4)
        xs = np.arange(-P.TILE / 2 + P.TILE / 4 + offset, P.TILE / 2, P.TILE / 2)
        xs = [float(x) for x in xs if abs(x) < P.TILE / 2 - P.FLOOR_BEVEL_W]
        bands.append((float(edges[i]), float(edges[i + 1]), xs))
    return (float(edges[1]), float(edges[2])), bands


def flagstone_cells():
    """The stone footprints between the joint centrelines (shapely polygons)."""
    _, bands = _flagstone_layout()
    cells = []
    for y0, y1, xs in bands:
        cuts = [-P.TILE / 2] + xs + [P.TILE / 2]
        for x0, x1 in zip(cuts[:-1], cuts[1:]):
            cells.append(Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]))
    return cells


def flagstone_joints():
    """Vertical joint spans as (x, y0, y1) between the longitudinal joints."""
    _, bands = _flagstone_layout()
    return [(x, y0, y1) for y0, y1, xs in bands for x in xs]


def flagstone_long_joints():
    """The two longitudinal (constant-Y) joint centrelines."""
    return _flagstone_layout()[0]


def _joint_chamfer(u0, u1, v, axis, ztop, zbot, wbot):
    """Wandering chamfer along a joint: the surface width varies segment to segment.

    A constant-width chamfer reads as a machined bevel; a worn stone edge
    wanders. Segments overlap slightly so the union stays watertight.
    """
    n = max(1, int(np.ceil((u1 - u0) / P.FLOOR_WANDER_SEG)))
    us = np.linspace(u0, u1, n + 1)
    parts = []
    for k in range(n):
        a = us[k] - (0.05 if k else 0.0)
        b = us[k + 1] + (0.05 if k < n - 1 else 0.0)
        mid = 0.5 * (us[k] + us[k + 1])
        wtop = P.FLOOR_BEVEL_W * (1.0 + P.FLOOR_WANDER
                                  * np.sin(mid * 0.72 + v * 1.37 + 0.6))
        parts.append(chamfer_groove(a, b, v, ztop, zbot, wtop, wbot, axis))
    return union(parts, engine="manifold")


def _floor_flagstones(cuts, ztop=P.BASE_H):
    """Running-bond flagstones with a chamfered, two-level worn mortar joint.

    `ztop` is the stone surface: BASE_H for a one-piece tile (the nature tiles
    carve into their base slab), BASE_H + <surface height> for a two-part top.
    """
    zt = ztop
    W, D, BD = P.MORTAR_W, P.MORTAR_D, P.MORTAR_BEVEL_D

    def gx(y, x0, x1):
        cuts.append(_joint_chamfer(x0, x1, y, "x", zt, zt - BD, W))
        cuts.append(box(x0, x1, y - W / 2, y + W / 2, zt - D, zt + 1))

    def gy(x, y0, y1):
        cuts.append(_joint_chamfer(y0, y1, x, "y", zt, zt - BD, W))
        cuts.append(box(x - W / 2, x + W / 2, y0, y1, zt - D, zt + 1))

    (hy0, hy1), bands = _flagstone_layout()
    for y in (hy0, hy1):
        gx(y, -P.TILE / 2 - 1, P.TILE / 2 + 1)
    for y0, y1, xs in bands:
        # cross-joints overshoot the longitudinal joint so every T is clean; a
        # butt-up end leaves a sub-0.6 mm material bridge (R1.1). Keep the
        # tile-edge band unbroken so two tiles meet on a full-height border.
        inset = P.FLOOR_BEVEL_W / 2 + 0.3
        over = W / 2 + 0.2
        ylo = y0 + inset if abs(y0) > P.TILE / 2 - 0.1 else y0 - over
        yhi = y1 - inset if abs(y1) > P.TILE / 2 - 0.1 else y1 + over
        for x in xs:
            gy(x, ylo, yhi)


def _floor_weathering(cuts, ztop=P.BASE_H):
    """Settle and soften the flagstones so the floor reads worn, not milled.

    A flat recess at one depth reads as a machined rectangle. Real traffic wear
    is uneven: every stone settles a little differently, each top tips slightly
    out of level, and the arris rolls over where feet cross it. The field is cut
    from the same cells as the joints (R8.1). Every cut is subtractive, <=1 mm,
    so the surface stays one body above the base (R1.1/R7.13).
    """
    zt = ztop
    cells = flagstone_cells()
    step = P.WEAR_GRID
    # Grid nodes land exactly on the surface rim (+/- (TILE/2 - LOCATE_CLEAR)) and
    # run one cell past it: the outer edge is then cut to exactly nominal height
    # (two tiles butt without a step) and the cutter never shares a face with the
    # surface side.
    edge = P.TILE / 2 - P.LOCATE_CLEAR
    n_tile = 2 * max(1, int(round(edge / step)))
    h = 2.0 * edge / n_tile
    xs = np.arange(-edge - h, edge + h + h / 2, h)
    ys = xs.copy()
    X, Y = np.meshgrid(xs, ys)              # row = y, col = x
    rim = edge
    wear = np.zeros(X.shape)

    rng = np.random.default_rng(P.WEAR_SEED)
    p0 = np.asarray(P.WEAR_PATH[0], float)
    seg = np.asarray(P.WEAR_PATH[1], float) - p0
    d2 = float(seg @ seg)

    for cell in cells:
        inside = contains_xy(cell, X, Y)
        if not inside.any():
            continue
        edge = ndimage.distance_transform_edt(inside) * h   # mm to stone edge
        c = np.asarray(cell.centroid.coords[0])
        t = float(np.clip(((c - p0) @ seg) / d2, 0.0, 1.0))
        perp = float(np.linalg.norm((c - p0) - t * seg))
        bias = np.exp(-(perp / P.WEAR_PATH_HALF) ** 2)
        sink = (P.WEAR_SINK_MIN
                + (P.WEAR_SINK_MAX - P.WEAR_SINK_MIN) * bias
                + rng.uniform(-P.WEAR_JITTER, P.WEAR_JITTER))
        # slabs never settle perfectly level: a small tilt plus stone grain
        minx, miny, maxx, maxy = cell.bounds
        ang = rng.uniform(0.0, 2.0 * np.pi)
        slope = (P.WEAR_TILT * np.cos(ang) * (X - c[0]) / ((maxx - minx) / 2)
                 + P.WEAR_TILT * np.sin(ang) * (Y - c[1]) / ((maxy - miny) / 2))
        grain = P.WEAR_GRAIN * (0.5 * np.sin(2 * np.pi * X / 9.7 + rng.uniform(0, 6.3))
                                * np.sin(2 * np.pi * Y / 12.3 + rng.uniform(0, 6.3)))
        prof = np.maximum(sink + slope + grain, 0.0)
        r = np.clip(edge / P.WEAR_RAMP, 0.0, 1.0)
        wear = np.maximum(wear, prof * r * r * (3.0 - 2.0 * r))

    # a seam node can land a float-epsilon inside a cell; the surface rim must
    # stay at nominal height so two tiles butt without a step
    wear[(np.abs(X) >= rim - 1e-6) | (np.abs(Y) >= rim - 1e-6)] = 0.0

    cuts.append(heightfield_solid(
        xs, ys, zt + 2.0, zt - np.maximum(wear, P.WEAR_MIN_CUT)))


def grid_lines(sx, sy):
    """Interior 5-ft grid lines of a floor footprint: `(xs, ys)` (R7.15, R8.1).

    One derivation for the builders and the gate. A tile is laid on the 25.4 mm
    battle grid, so a tile of an even number of cells is centred on a grid NODE
    (lines at multiples of GRID) and an odd number on a CELL (lines at the
    half-cell offsets). The perimeter is a grid boundary too, but it is the
    part's own edge/seam, so it is not an INTERIOR line.
    """
    xs, ys = [], []
    for out, span in ((xs, sx), (ys, sy)):
        n = max(1, int(round(float(span) / P.GRID)))
        phase = 0.5 * (n % 2)                  # odd cell counts centre on a cell
        half = float(span) / 2.0
        out.extend((k + phase) * P.GRID for k in range(-n, n + 1)
                   if abs((k + phase) * P.GRID) < half - 0.05 * P.GRID)
    return xs, ys


def grid_channel_cuts(sx, sy, ztop, depth=P.GRID_CHANNEL_D, floor=None,
                      w=P.GRID_CHANNEL_W, bevel_w=P.GRID_CHANNEL_BEVEL_W,
                      bevel_d=P.GRID_CHANNEL_BEVEL_D, border=None, clip=None):
    """Cutters that divide a floor top on the 5-ft grid (R7.15).

    The profile is a major joint: a 45 deg shoulder out of the walkable plane so
    there is no knife edge, over a flat-bottom channel. `floor` fixes the bottom
    for a top whose height varies (rock plates); otherwise it is `ztop - depth`.
    `border` insets a perimeter joint that far from the footprint edge, and
    `clip` keeps the division off a central feature (the mosaic medallion).
    """
    xs, ys = grid_lines(sx, sy)
    zf = ztop - depth if floor is None else float(floor)
    cuts = []

    def one(axis, c, u0, u1):
        if bevel_d > 0:
            cuts.append(chamfer_groove(u0, u1, c, ztop, ztop - bevel_d,
                                       bevel_w, w, axis=axis))
        if axis == "x":            # joint at constant y, running along X
            cuts.append(box(u0, u1, c - w / 2, c + w / 2, zf, ztop - bevel_d + 0.1))
        else:                      # joint at constant x, running along Y
            cuts.append(box(c - w / 2, c + w / 2, u0, u1, zf, ztop - bevel_d + 0.1))

    for x in xs:
        one("y", x, -sy / 2 - 1.0, sy / 2 + 1.0)
    for y in ys:
        one("x", y, -sx / 2 - 1.0, sx / 2 + 1.0)
    if border:
        for x in (-sx / 2 + border, sx / 2 - border):
            one("y", x, -sy / 2 - 1.0, sy / 2 + 1.0)
        for y in (-sy / 2 + border, sy / 2 - border):
            one("x", y, -sx / 2 - 1.0, sx / 2 + 1.0)
    if clip is not None:
        cuts = [difference([c, clip], engine="manifold") for c in cuts]
    return cuts


def floor_tile(cracked=False, base=None, h=None):
    """Flagstone floor.

    Two modes, one geometry (docs/OPENFORGE-SPEC.md):
      - `base=None`  -> a two-part SURFACE (rim at BASE_H..BASE_H+h + a skirt
        that drops into the hollow base_floor's well);
      - `base=...`   -> the legacy one-piece tile: the stone pattern is carved
        into the supplied base's top face (retired; no caller left).
    `h` overrides the plate height for a themed surface that declares its own
    (the nature moss floor); the pattern is authored against `zt` either way.
    """
    if base is None:
        h = (P.FLOOR_CRACKED_H if cracked else P.FLOOR_PLAIN_H) if h is None else h
        body = surface_body(P.TILE, P.TILE, h)
        zt = P.BASE_H + h
        cuts = []
    else:
        body = base.copy()
        zt = P.BASE_H
        cuts = []
    _floor_flagstones(cuts, zt)
    _floor_weathering(cuts, zt)
    # R7.15: the 5-ft division is the MAJOR joint of the floor: the flagstone
    # joints are the minor ones, cut deeper so the squares read at a glance.
    cuts.extend(grid_channel_cuts(P.TILE, P.TILE, zt))
    if cracked:
        # a jagged crack and one sunken broken slab; the slab stays shallower
        # than the grid joint so the 5-ft division still reads over it (R7.15)
        pts = [(-18, -22), (-9, -10), (-13, -2), (-2, 4), (-4, 13), (6, 22)]
        crack = LineString(pts).buffer(P.CRACK_W / 2, cap_style=2)
        cm = trimesh.creation.extrude_polygon(crack, height=1.0)
        cm.apply_translation([0, 0, zt - 0.8])   # groove on the top, not through
        cuts.append(cm)
        cuts.append(box(6, 20, -22, -8, zt - P.FLOOR_CRACK_SLAB_D, zt + 1))
    cutter = union(cuts, engine="manifold")
    return difference([body, cutter], engine="manifold")


# -------------------------------------------------------------------- walls
def wall_body(length=P.TILE, height=P.WALL_TOTAL):
    """Base + upright wall + 45 deg top cap, along X, thickness in Y.

    One-piece frame: the 0..BASE_H band is the connector. Two-part wall
    SURFACES are made from this with `as_wall_surface` (below), which shifts the
    decorated body up one surface thickness and cuts the old base band away.
    """
    base = box(-length / 2, length / 2, -P.WALL_T / 2, P.WALL_T / 2, 0, P.BASE_H + 0.01)
    upright = box(-length / 2, length / 2, -P.WALL_T / 2, P.WALL_T / 2,
                  P.BASE_H, height - P.WALL_CAP + 0.01)
    cap = frustum(length, P.WALL_T, height - P.WALL_CAP,
                  length - 2 * P.WALL_CAP, P.WALL_T - 2 * P.WALL_CAP, height)
    return union([base, upright, cap], engine="manifold")


def wall_locate_xs(length=P.TILE):
    """The two locating-boss X centres on a wall run (derived, R8.1).

    Two points along the wall lock its Y position and its in-plane rotation
    while the glue cures, without depending on a long tight fit along the full
    length (each pocket clears its boss by WALL_LOCATE_CLEAR on every side).
    """
    half = length / 2 - P.WALL_LOCATE_INSET
    if half <= P.WALL_LOCATE_POCKET_D / 2:
        raise ValueError(f"wall run {length:.2f} mm is too short for two bosses")
    return (-half, half)


def wall_locate_pockets(length=P.TILE):
    """The two blind glue-alignment pockets in a wall surface's foot (shared).

    A pocket is cut straight up from the foot's bottom face (`BASE_H`), so it
    is a simple ~1 mm divot printed open-to-bed (no undercut, no tunnel). Every
    wall surface cuts these same cutters, and `bases.separate_wall_base` raises
    the matching bosses, so the drop-on fit cannot fork. `WALL_LOCATE_CLEAR`
    is both the radial clearance (pocket diameter - boss diameter = 2*clear)
    and the depth clearance (pocket depth = boss height + clear), so the wall
    seats flush on the base top while the boss never bottoms out (R2.1/R2.5).
    """
    ztop = P.BASE_H + P.WALL_LOCATE_POCKET_DEPTH
    return [cyl(P.WALL_LOCATE_POCKET_D / 2, P.BASE_H - 1.0, ztop,
                center=(x, P.WALL_LOCATE_CY))
            for x in wall_locate_xs(length)]


def as_wall_surface(one_piece, length):
    """Turn a one-piece styled wall into a two-part SURFACE.

    The styled builders are authored in the historic one-piece frame (their own
    0..BASE_H base band, wall above it, decoration written against that frame).
    A surface sits ON `base_swall_<length>` instead: its visible field must start
    at the FINISHED FLOOR plane (TILE_TOTAL), so the decorated body shifts up one
    surface thickness, the old base band is cut away at BASE_H, and the two
    blind locating pockets are cut in the new foot. No decoration is retyped
    (R8.1): the whole authored field moves together.
    """
    m = one_piece.copy()
    m.apply_translation([0.0, 0.0, P.SURFACE_H])
    b = m.bounds
    foot = box(b[0][0] - 1.0, b[1][0] + 1.0, b[0][1] - 1.0, b[1][1] + 1.0,
               b[0][2] - 1.0, P.BASE_H)
    return difference([m, foot] + wall_locate_pockets(length), engine="manifold")


def _face_cuts(cuts, axis, coord, sign, u0, u1, zlo, zhi):
    """Ashlar mortar grooves on one vertical face.

    axis 'x'/'y': the face normal axis; coord: the face plane; sign: outward
    direction (+1/-1); u0..u1: the in-plane horizontal span; zlo..zhi: course
    band. Cutters reach into the solid by MORTAR_D and out by 1 mm.
    """
    W, BW, D, BD = P.MORTAR_W, P.MORTAR_BEVEL_W, P.MORTAR_D, P.MORTAR_BEVEL_D

    def mk(u_lo, u_hi, z0, z1, depth):
        a0, a1 = coord - sign * depth, coord + sign * P.MAG_CLEAN
        lo, hi = min(a0, a1), max(a0, a1)
        if axis == "y":
            cuts.append(box(u_lo, u_hi, lo, hi, z0, z1))
        else:
            cuts.append(box(lo, hi, u_lo, u_hi, z0, z1))

    def hline(z):
        mk(u0 - 1, u1 + 1, z - BW / 2, z + BW / 2, BD)   # wide shallow bevel
        mk(u0 - 1, u1 + 1, z - W / 2, z + W / 2, D)      # narrow deep groove

    def vline(u, z0, z1):
        mk(u - BW / 2, u + BW / 2, z0, z1, BD)
        mk(u - W / 2, u + W / 2, z0, z1, D)

    lines = np.arange(zlo + P.ASH_COURSE, zhi, P.ASH_COURSE)
    for z in lines:
        hline(z)
    bounds = np.concatenate(([zlo], lines, [zhi]))
    span = u1 - u0
    for k in range(len(bounds) - 1):
        z0, z1 = bounds[k] + BW / 2 + 0.3, bounds[k + 1] - BW / 2 - 0.3
        if z1 - z0 < 0.6:
            continue
        offset = (k % 2) * (span / 4)
        us = np.arange(u0 + span / 4 + offset, u1, span / 2)
        for u in us:
            if u < u0 + BW or u > u1 - BW:
                continue
            vline(u, z0, z1)


def _ashlar_cuts(cuts, length, height, faces=("+y", "-y")):
    zlo, zhi = P.BASE_H + 1.0, height - P.WALL_CAP - 0.5
    for face in faces:
        sign = 1 if face == "+y" else -1
        _face_cuts(cuts, "y", sign * P.WALL_T / 2, sign,
                   -length / 2, length / 2, zlo, zhi)


def _wall_trim(cuts, length=P.TILE):
    """Continuous dado + string-course recesses that frame the ashlar field."""
    for sign in (1, -1):
        yf = sign * P.WALL_T / 2
        a, b = yf - sign * 0.5, yf + sign * 0.05
        for zc in (8.6, 27.2):
            cuts.append(box(-length / 2 - 0.5, length / 2 + 0.5,
                            min(a, b), max(a, b), zc - 0.5, zc + 0.5))


def _stone_wear(cuts, length=P.TILE):
    """Recess a handful of individual blocks so the wall isn't perfectly flat."""
    s = length / P.TILE
    spots = [(-14, 16, 6, 3.5), (4, 10.5, 7, 4.0), (15, 22, 6, 3.5), (-6, 24.5, 5, 3.0)]
    for sign in (1, -1):
        yf = sign * P.WALL_T / 2
        a, b = yf - sign * 0.45, yf + sign * 0.05
        for u, z, w, h in spots:
            uu = u * s
            cuts.append(box(uu - w / 2, uu + w / 2, min(a, b), max(a, b),
                            z - h / 2, z + h / 2))


def wall_segment(length=P.TILE, frieze=True):
    """A straight wall SURFACE of any length; 1 in / 2 in / 3 in room runs.

    Two-part: it drops onto `base_swall_<length>` on the locating bosses and
    carries no connector or magnet of its own (docs/OPENFORGE-SPEC.md). The
    decoration is authored in the one-piece frame and lifted onto the base by
    `as_wall_surface`.
    """
    body = wall_body(length)
    cuts = []
    _ashlar_cuts(cuts, length, P.WALL_TOTAL)
    _wall_trim(cuts, length)
    if length >= 40:
        _stone_wear(cuts, length)
    if frieze and length >= P.FRIEZE_X + 4:
        cuts.append(box(-P.FRIEZE_X / 2, P.FRIEZE_X / 2,
                        P.WALL_T / 2 - P.FRIEZE_DEPTH, P.WALL_T / 2 + 1,
                        P.FRIEZE_Z0, P.FRIEZE_Z1))
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    return as_wall_surface(body, length)


def wall_straight():
    return wall_segment(P.TILE, True)


def wall_long():
    return wall_segment(3 * P.GRID, True)     # 3 in filler


def wall_tiny():
    """1 in SURFACE with a 0.5 in wall on one half (base_swall_1x1 underneath).

    The surface covers the whole 1 in base top, so it caps the base's flex
    socket: only one half carries wall content (the other half is a plain apron
    that finishes flush with a floor tile). The connector lives in the base.
    """
    L = P.GRID
    h = P.WALL_TOTAL
    base = box(-L / 2, L / 2, -P.WALL_T / 2, P.WALL_T / 2, 0, P.BASE_H)
    upright = box(-L / 2, 0, -P.WALL_T / 2, P.WALL_T / 2,
                  P.BASE_H, h - P.WALL_CAP + 0.01)
    cap = frustum(L / 2, P.WALL_T, h - P.WALL_CAP,
                  L / 2 - 2 * P.WALL_CAP, P.WALL_T - 2 * P.WALL_CAP, h, cx=-L / 4)
    body = union([base, upright, cap], engine="manifold")
    cuts = []
    zlo, zhi = P.BASE_H + 1.0, h - P.WALL_CAP - 0.5
    _face_cuts(cuts, "y", P.WALL_T / 2, +1, -L / 2, 0, zlo, zhi)
    _face_cuts(cuts, "y", -P.WALL_T / 2, -1, -L / 2, 0, zlo, zhi)
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    return as_wall_surface(body, L)


def _doorway(surface, dc, width):
    """Cut a drop-in doorway into a two-part wall SURFACE.

    Datums: the surface's sill is at the finished-floor plane (`TILE_TOTAL`), so
    the leaf bottom stands ON the floor. The pointed opening they walk through
    starts `DOOR_CUT_BOTTOM` above it; the narrow threshold slot below that
    captures the decorated leaf bottom (it cannot fall forward), and the
    open-top channel above the spring lets the DM lift the leaf out.
    """
    hw = width / 2
    spring = P.DOOR_APEX - hw                   # 45 deg gable sides (R1.2)
    poly = [(dc - hw, P.DOOR_CUT_BOTTOM), (dc + hw, P.DOOR_CUT_BOTTOM),
            (dc + hw, spring), (dc, P.DOOR_APEX), (dc - hw, spring)]
    # full-thickness pointed opening ...
    cuts = [prism_xz(poly, -P.WALL_T / 2 - 1, P.WALL_T / 2 + 1)]
    # ... plus a central channel above the spring so the leaf can rise out the
    # top between the front/back arch plates (the plates also tie the posts).
    ch = P.DOOR_CHANNEL / 2
    cuts.append(box(dc - hw, dc + hw, -ch, ch, spring, P.DOOR_APEX + 1))
    # threshold slot: its floor is the sill = the finished floor plane
    gw = P.DOOR_GROOVE_W / 2
    cuts.append(box(dc - hw, dc + hw, -gw, gw, P.DOOR_GROOVE_FLOOR,
                    P.DOOR_CUT_BOTTOM))
    return difference([surface, union(cuts, engine="manifold")], engine="manifold")


def door_jamb():
    """Pointed-arch doorway SURFACE on base_swall_2x1 (two-part wall).

    The connector (locating bosses + flex sockets) lives in the base; this
    surface carries the carved field and the opening. Its foot band is the
    threshold sill, so a leaf standing at the floor plane is flush with the
    floor tiles.
    """
    body = wall_body()
    cuts = []
    _ashlar_cuts(cuts, P.TILE, P.WALL_TOTAL)
    _wall_trim(cuts)
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    return _doorway(as_wall_surface(body, P.TILE), 0.0, P.DOOR_W)


def door_leaf():
    """Flat-printed leaf: elevation profile in XY, thickness in Z (print flat).

    The pointed body matches the arch; a narrow grab tab continues above it so
    the DM can lift the whole leaf up and out of the open-top slot.
    """
    hw = P.DOOR_W / 2 - P.CLEAR
    spring = P.DOOR_SPRING - P.DOOR_GROOVE_FLOOR
    apex = spring + hw                       # 45 deg gable, matches the arch
    poly = [(-hw, 0), (hw, 0), (hw, spring), (0, apex), (-hw, spring)]
    leaf = trimesh.creation.extrude_polygon(Polygon(poly), height=P.DOOR_LEAF_T)
    tab_top = P.DOOR_TAB_TOP - P.DOOR_GROOVE_FLOOR
    tab = box(-P.DOOR_TAB_W / 2, P.DOOR_TAB_W / 2, apex - 2.0, tab_top,
              0, P.DOOR_LEAF_T)
    parts = [leaf, tab]
    # two raised iron bands + rivets, kept inside the lower rectangular panel
    zt = P.DOOR_LEAF_T
    for y0, y1 in ((1.4, 2.4), (3.8, 4.8)):
        parts.append(box(-hw + 1.4, hw - 1.4, y0, y1, zt, zt + 0.8))
        for x in (-9.0, 0.0, 9.0):
            parts.append(cyl(0.7, zt + 0.8, zt + 1.4, center=(x, (y0 + y1) / 2)))
    ring = trimesh.creation.torus(major_radius=2.0, minor_radius=0.5,
                                  major_segments=24, minor_segments=8)
    ring.apply_translation([0, 8.2, zt])
    return union(parts + [ring], engine="manifold")


def door_single_jamb():
    """2in doorway SURFACE on base_swall_2x1: one 1in door bay + one 1in pier.

    Both halves ride the same 2in wall base (two flex sockets on the floor edge),
    so the piece mates to the floor grid exactly like a straight wall. The door
    bay is offset into one 1in half; the pier is the "wall on the other side".
    """
    L = P.TILE
    body = wall_body(L)
    cuts = []
    _ashlar_cuts(cuts, L, P.WALL_TOTAL)
    _wall_trim(cuts, L)
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    dc = -P.DOOR_SINGLE_LEN / 2             # door-bay centre in the left 1in
    return _doorway(as_wall_surface(body, L), dc, P.DOOR_SINGLE_W)


def door_single_leaf():
    """Flat-printed single leaf + grab tab for the narrow doorway."""
    hw = P.DOOR_SINGLE_W / 2 - P.CLEAR
    spring = (P.DOOR_APEX - P.DOOR_SINGLE_W / 2) - P.DOOR_GROOVE_FLOOR
    apex = spring + hw
    poly = [(-hw, 0), (hw, 0), (hw, spring), (0, apex), (-hw, spring)]
    leaf = trimesh.creation.extrude_polygon(Polygon(poly), height=P.DOOR_LEAF_T)
    tab_top = P.DOOR_TAB_TOP - P.DOOR_GROOVE_FLOOR
    tab = box(-P.DOOR_TAB_W / 2, P.DOOR_TAB_W / 2, apex - 2.0, tab_top,
              0, P.DOOR_LEAF_T)
    zt = P.DOOR_LEAF_T
    parts = [leaf, tab,
             box(-hw + 1.2, hw - 1.2, 2.0, 3.0, zt, zt + 0.8)]
    for x in (-3.0, 0.0, 3.0):
        parts.append(cyl(0.6, zt + 0.8, zt + 1.4, center=(x, 2.5)))
    ring = trimesh.creation.torus(major_radius=1.4, minor_radius=0.45,
                                  major_segments=20, minor_segments=8)
    ring.apply_translation([0, 7.0, zt])
    return union(parts + [ring], engine="manifold")


# -------------------------------------------------------------------- column
def column():
    ph = P.COL_PLINTH
    z_p0, z_p1 = 0.0, 3.0
    z_s0, z_s1 = z_p1 - 0.01, z_p1 + P.COL_SHAFT_H
    z_c0, z_c1 = z_s1 - 0.01, z_s1 + P.COL_CAP_H
    plinth = box(-ph / 2, ph / 2, -ph / 2, ph / 2, z_p0, z_p1)
    pl = frustum(ph, ph, z_p1 - 0.8, ph - 1.2, ph - 1.2, z_p1 + 0.8)  # 45 deg top
    shaft = trimesh.creation.cylinder(radius=P.COL_SHAFT_R,
                                      height=z_s1 - z_s0, sections=8)
    shaft.apply_translation([0, 0, (z_s0 + z_s1) / 2])
    # capital flares 45 deg from the shaft to the plinth width
    cap = frustum(2 * P.COL_SHAFT_R + 2.0, 2 * P.COL_SHAFT_R + 2.0, z_c0,
                  ph, ph, z_c0 + (ph - (2 * P.COL_SHAFT_R + 2.0)) / 2)
    ztop = z_c0 + (ph - (2 * P.COL_SHAFT_R + 2.0)) / 2
    cap_top = box(-ph / 2, ph / 2, -ph / 2, ph / 2, ztop - 0.01, ztop + P.COL_CAP_H)
    rings = []
    for z in (z_s0 + 1.6, z_c0 - 1.4):
        ring = trimesh.creation.torus(major_radius=P.COL_SHAFT_R - 0.2,
                                      minor_radius=0.7,
                                      major_segments=48, minor_segments=10)
        ring.apply_translation([0, 0, z])
        rings.append(ring)
    body = union([plinth, pl, shaft, cap, cap_top] + rings, engine="manifold")
    # 12 shallow flutes on the shaft
    cuts = []
    for k in range(12):
        a = 2 * np.pi * k / 12
        r = P.COL_SHAFT_R
        c = trimesh.creation.cylinder(radius=1.2, height=P.COL_SHAFT_H - 1.8, sections=14)
        c.apply_translation([r * np.cos(a) * 1.02, r * np.sin(a) * 1.02,
                             (z_s0 + z_s1) / 2])
        cuts.append(c)
    return difference([body, union(cuts, engine="manifold")], engine="manifold")


# --------------------------------------------------------------------- stair
def stair():
    """Solid 2x2 staircase rising STAIR_H from the base top, low side at -X."""
    n = P.STAIR_STEPS
    rise = P.STAIR_H / n
    tread = P.TILE / n
    boxes = []
    for i in range(n):
        x0 = -P.TILE / 2 + i * tread
        boxes.append(box(x0, P.TILE / 2, -P.TILE / 2, P.TILE / 2,
                         0, P.BASE_H + (i + 1) * rise))
    return union(boxes, engine="manifold")


# ------------------------------------------------------------ raised floors
def platform():
    """Plain raised-floor SURFACE on base_floor.

    It is a floor tile lifted one half-inch: the foot is on the base top (it
    closes the flex sockets, R1.12), the 5 mm band BASE_H..TILE_TOTAL is the
    floor-level foot, and the raised field runs TILE_TOTAL..TILE_TOTAL +
    PLATFORM_H so the top is 12.7 above a neighbouring finished floor.
    """
    return surface_body(P.TILE, P.TILE, P.SURFACE_H + P.PLATFORM_H)


def platform_corner_round():
    """Raised-floor SURFACE with the filleted outer corner (round-corner tile).

    The plan outline is the base outline inset by LOCATE_CLEAR on all sides, so
    two platform tiles keep the same seam clearance as floor tiles.
    """
    t = P.TILE
    shape = round_corner_shape(t).buffer(-P.LOCATE_CLEAR, resolution=64)
    body = trimesh.creation.extrude_polygon(
        shape, height=P.SURFACE_H + P.PLATFORM_H)
    body.apply_translation([0, 0, P.BASE_H])
    return union([body, surface_skirt(t, t)], engine="manifold")


# --------------------------------------------------------------------- dais
def dais():
    """Raised dais SURFACE on base_floor: 45 deg edge, rune border, recess.

    Authored in the old one-piece frame (0..DAIS_H) and then lifted so its top
    sits TILE_TOTAL + DAIS_H; the decorated body is inset to the surface rim and
    gets the floor-level foot (BASE_H..TILE_TOTAL) plus the locating skirt.
    """
    h = P.DAIS_H
    body = box(-P.TILE / 2, P.TILE / 2, -P.TILE / 2, P.TILE / 2,
               0, h - P.DAIS_CHAMFER + 0.01)
    cap = frustum(P.TILE, P.TILE, h - P.DAIS_CHAMFER,
                  P.TILE - 2 * P.DAIS_CHAMFER, P.TILE - 2 * P.DAIS_CHAMFER, h)
    body = union([body, cap], engine="manifold")
    cuts = []
    inset = P.TILE / 2 - P.DAIS_INSET
    W, BW = P.MORTAR_W, P.MORTAR_BEVEL_W
    D, BD = P.MORTAR_D, P.MORTAR_BEVEL_D

    def side(x0, x1, y0, y1):
        cuts.append(box(x0, x1, y0 - (BW - W) / 2, y1 + (BW - W) / 2, h - BD, h + 1))
        cuts.append(box(x0, x1, y0, y1, h - D, h + 1))

    side(-inset, inset, inset - W / 2, inset + W / 2)
    side(-inset, inset, -inset - W / 2, -inset + W / 2)
    for s in (-1, 1):
        cuts.append(box(s * inset - (BW - W) / 2, s * inset + (BW - W) / 2,
                        -inset, inset, h - BD, h + 1))
        cuts.append(box(s * inset - W / 2, s * inset + W / 2, -inset, inset, h - D, h + 1))
    cuts.append(cyl(P.DAIS_RECESS_R, h - P.DAIS_RECESS_D, h + 1, sections=64))
    for sx in (-1, 1):
        for sy in (-1, 1):
            b = box(-1.8, 1.8, -1.8, 1.8, h - 0.7, h + 1)
            b.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 4, [0, 0, 1]))
            b.apply_translation([sx * inset, sy * inset, 0])
            cuts.append(b)
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    # lift the authored field to the raised plane, inset it to the surface rim
    body.apply_translation([0, 0, P.TILE_TOTAL])
    s = (P.TILE - 2 * P.LOCATE_CLEAR) / P.TILE
    body.apply_scale([s, s, 1.0])
    foot = surface_rim(P.TILE, P.TILE, P.SURFACE_H + 0.02)
    return union([body, foot, surface_skirt(P.TILE, P.TILE)], engine="manifold")


# -------------------------------------------------------------- vault door
def vault_frame():
    """2in doorway frame SURFACE with a round bore and a back retaining lip.

    A doorway is a WALL, so the frame rides `base_swall_2x1` like every straight
    wall: same locating pockets, same seat, top at TILE_TOTAL + WALL_H.
    Authored in the historic one-piece frame and lifted by `as_wall_surface`,
    so the bore, lip and ashlar are not retyped. The bore bottom clears the
    surface's foot locating pockets by 1 mm (VAULT_Z carries that lift).
    Printed lying on its back (PRINT_ROT), so the round bore is a vertical hole
    with no overhang.
    """
    body = wall_body()
    cuts = []
    # ashlar only below the bore: a vertical joint crossing the thin lintel
    # above the bore would leave a sub-0.6 mm sliver (R1.1).
    zlo, zhi = P.BASE_H + 1.0, 24.0
    _face_cuts(cuts, "y", P.WALL_T / 2, +1, -P.TILE / 2, P.TILE / 2, zlo, zhi)
    _face_cuts(cuts, "y", -P.WALL_T / 2, -1, -P.TILE / 2, P.TILE / 2, zlo, zhi)
    lip_face = -P.WALL_T / 2 + P.VAULT_LIP_D
    cuts.append(cyl_y(P.VAULT_BORE / 2, lip_face, P.WALL_T / 2 + 1, P.VAULT_Z))
    cuts.append(cyl_y(P.VAULT_LIP / 2, -P.WALL_T / 2 - 1, lip_face, P.VAULT_Z))
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    return as_wall_surface(body, P.TILE)


def place_wheel_in_bore(wheel, frame_x, frame_y):
    """Stand the flat-printed wheel in a frame stamped with its min corner at
    (frame_x, frame_y), seated against the back lip (the one seat the demo and
    the checks share)."""
    m = wheel.copy()
    m.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    fx = frame_x + P.TILE / 2
    fy = frame_y + P.WALL_T / 2
    m.apply_translation([fx, fy - P.WALL_T / 2 + P.VAULT_LIP_D, P.VAULT_WHEEL_Z])
    return m


def vault_wheel():
    """Rotating wheel: spoked disc that sits in the bore against the back lip."""
    r = P.VAULT_BORE / 2 - P.VAULT_CLEAR
    t = P.VAULT_DISC_T
    parts = [cyl(r, 0, t, sections=72), cyl(4.0, t, t + 3.0, sections=32)]
    for k in range(6):
        a = 2 * np.pi * k / 6
        sp = box(-1.5, 1.5, 0, r - 3.0, t, t + 2.2)
        sp.apply_transform(trimesh.transformations.rotation_matrix(a, [0, 0, 1]))
        parts.append(sp)
        parts.append(cyl(1.2, t, t + 1.6,
                         center=((r - 2.5) * np.cos(a), (r - 2.5) * np.sin(a)),
                         sections=16))
        parts.append(cyl(0.9, t, t + 1.2,
                         center=(7.2 * np.cos(a + np.pi / 6), 7.2 * np.sin(a + np.pi / 6)),
                         sections=14))
    parts += [box(-1.6, 1.6, -0.5, 0.5, t + 3.0, t + 3.7),
              box(-0.5, 0.5, -1.6, 1.6, t + 3.0, t + 3.7)]
    return union(parts, engine="manifold")


# -------------------------------------------------------------------- props
def chest():
    """Iron-banded chest with a domed lid; printable upright, no supports."""
    feet = [box(x - 1.5, x + 1.5, y - 1.5, y + 1.5, 0, 2)
            for x in (-8, 8) for y in (-4, 4)]
    body = box(-10, 10, -6, 6, 2, 11)
    lid_cyl = trimesh.creation.cylinder(radius=6, height=20, sections=48)
    lid_cyl.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    lid_cyl.apply_translation([0, 0, 11])
    lid = intersection([lid_cyl, box(-10.1, 10.1, -6.1, 6.1, 11, 18)], engine="manifold")
    bands = [box(x - 0.9, x + 0.9, -6.3, 6.3, 2, 11) for x in (-6.5, 6.5)]
    lock = box(-2, 2, -6.6, -5.9, 6, 11)
    studs = []
    for x in (-6.5, 6.5):
        for z in (4.5, 8.5):
            for y in (-6.5, 6.5):
                s = trimesh.creation.icosphere(subdivisions=1, radius=0.55)
                s.apply_translation([x, y, z])
                studs.append(s)
    body = union(feet + [body, lid, lock] + bands + studs, engine="manifold")
    keyhole = [cyl_y(0.7, -8.0, -5.6, 8.6, xc=0.0, sections=16),
               box(-0.45, 0.45, -8.0, -6.0, 7.0, 8.0)]
    return difference([body, union(keyhole, engine="manifold")], engine="manifold")


def barrel():
    """Staved barrel: 12 stave grooves, two iron hoops, recessed lid + bung."""
    parts = [cyl(8.5, 0, 1.5, sections=48), cyl(9.0, 1.5, 18.5, sections=48),
             cyl(8.5, 18.5, 20, sections=48)]
    for z in (3.0, 15.0):
        parts.append(cyl(9.5, z, z + 1.6, sections=48))
    body = union(parts, engine="manifold")
    cuts = []
    for k in range(12):
        a = 2 * np.pi * k / 12
        g = box(-0.35, 0.35, 8.5, 9.7, 2.4, 18.2)
        g.apply_transform(trimesh.transformations.rotation_matrix(a, [0, 0, 1]))
        cuts.append(g)
    cuts.append(cyl(6.5, 18.3, 21, sections=48))
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    bung = cyl(1.3, 18.2, 19.7, sections=12)
    return union([body, bung], engine="manifold")


def brazier():
    """Pedestal brazier with an open coal bowl (open top, R1.2-compliant)."""
    body = union([cyl(8, 0, 2, sections=48), cyl(4, 2, 14, sections=32),
                  cyl(10, 14, 20, sections=48)], engine="manifold")
    body = difference([body, cyl(8, 17, 21, sections=48)], engine="manifold")
    rim = trimesh.creation.torus(major_radius=10, minor_radius=0.7,
                                 major_segments=48, minor_segments=10)
    rim.apply_translation([0, 0, 20])
    body = union([body, rim], engine="manifold")
    coals = []
    for k in range(4):
        a = 2 * np.pi * k / 4 + 0.4
        s = trimesh.creation.icosphere(subdivisions=1, radius=1.8)
        s.apply_translation([4.5 * np.cos(a), 4.5 * np.sin(a), 18.3])
        coals.append(s)
    return union([body] + coals, engine="manifold")


def treasure():
    """Coin hoard: flat base, low mound, scattered coins and gems."""
    base = cyl(13, 0, 2, sections=48)
    ico = trimesh.creation.icosphere(subdivisions=2, radius=12)
    ico.apply_scale([1, 1, 0.45])
    ico.apply_translation([0, 0, 2])
    dome = intersection([ico, box(-13, 13, -13, 13, 2, 10)], engine="manifold")
    parts = [base, dome]
    for k in range(5):
        a = 2 * np.pi * k / 5
        coin = cyl(2.4, 6.1, 6.7, center=(5.5 * np.cos(a), 5.5 * np.sin(a)), sections=16)
        parts.append(coin)
    for a, r in ((0.9, 8.5), (3.9, 7.5)):
        g = trimesh.creation.icosphere(subdivisions=1, radius=1.6)
        g.apply_translation([r * np.cos(a), r * np.sin(a), 6.9])
        parts.append(g)
    return union(parts, engine="manifold")


def sarcophagus():
    """Stone sarcophagus with a gabled lid and a raised rune cross."""
    base = box(-20, 20, -10, 10, 0, 3)
    body = box(-17, 17, -8, 8, 2.9, 13)
    lid = frustum(34, 16, 12.9, 34, 6, 19)     # ~39 deg roof, printable
    cross = [box(-0.8, 0.8, -8.7, -7.9, 4.5, 11.5),
             box(-6, 6, -8.7, -7.9, 7.0, 9.0)]
    return union([base, body, lid] + cross, engine="manifold")


# --------------------------------------------------- material / feature pieces
def wall_rubble():
    """Rough rubble masonry SURFACE: irregular courses, deep joints, proud stones."""
    body = wall_body()
    cuts = []
    W, BW, D, BD = P.MORTAR_W, P.MORTAR_BEVEL_W, P.MORTAR_D, P.MORTAR_BEVEL_D
    courses = [7.0, 11.5, 15.0, 20.0, 24.5, 28.5]
    joints = {0: [-16, -7, 3, 12], 1: [-19, -9, 1, 11, 19],
              2: [-13, -3, 8, 18], 3: [-17, -5, 5, 15], 4: [-11, 0, 10]}
    for sign in (1, -1):
        yf = sign * P.WALL_T / 2

        def mk(u_lo, u_hi, z0, z1, depth):
            a0, a1 = yf - sign * depth, yf + sign * P.MAG_CLEAN
            cuts.append(box(u_lo, u_hi, min(a0, a1), max(a0, a1), z0, z1))

        for i in range(len(courses) - 1):
            z0c, z1c = courses[i], courses[i + 1]
            mk(-P.TILE, P.TILE, z1c - BW / 2, z1c + BW / 2, BD)
            mk(-P.TILE, P.TILE, z1c - W / 2, z1c + W / 2, D)
            for j, u in enumerate(joints.get(i, [])):
                wid = W + (0.5 if j % 2 else 0.0)
                mk(u - BW / 2, u + BW / 2, z0c + BW / 2, z1c - BW / 2, BD)
                mk(u - wid / 2, u + wid / 2, z0c + W, z1c - W, D)
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    adds = []
    for x, z, w, h in ((-14, 17, 7, 3.2), (8, 21, 8, 3.0),
                       (-3, 9.5, 6, 2.8), (16, 13, 6, 3.2)):
        adds.append(box(x - w / 2, x + w / 2, P.WALL_T / 2 - 0.1,
                        P.WALL_T / 2 + 0.8, z - h / 2, z + h / 2))
    body = union([body] + adds, engine="manifold")
    return as_wall_surface(body, P.TILE)


def wall_wood():
    """Plank wall SURFACE: vertical boards, top/bottom beams, iron studs."""
    body = wall_body()
    cuts = []
    for sign in (1, -1):
        yf = sign * P.WALL_T / 2

        def cut(x0, x1, z0, z1):
            a, b = yf - sign * 0.6, yf + sign * 0.05
            cuts.append(box(x0, x1, min(a, b), max(a, b), z0, z1))

        for x in np.arange(-24, 24.1, 6.0):
            cut(x - 0.45, x + 0.45, 9, 27)
        for z in (8.0, 27.0):
            cut(-25.4, 25.4, z - 0.8, z + 0.8)
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    adds = []
    for sign in (1, -1):
        yb = sign * P.WALL_T / 2
        for x in (-21, -9, 3, 15, 21):
            for z in (12.0, 22.0):
                s = trimesh.creation.icosphere(subdivisions=1, radius=0.6)
                s.apply_translation([x, yb, z])
                adds.append(s)
    body = union([body] + adds, engine="manifold")
    return as_wall_surface(body, P.TILE)


def wall_steel():
    """Riveted steel plate wall SURFACE: plate seams, rivets and vertical ribs."""
    body = wall_body()
    cuts = []
    for sign in (1, -1):
        yf = sign * P.WALL_T / 2

        def seam(x0, x1, z0, z1):
            a, b = yf - sign * 0.7, yf + sign * 0.05
            cuts.append(box(x0, x1, min(a, b), max(a, b), z0, z1))

        for x in (-12.7, 0.0, 12.7):
            seam(x - 0.4, x + 0.4, 7, 28)
        for z in (13.0, 19.0, 25.0):
            seam(-25.4, 25.4, z - 0.4, z + 0.4)
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    adds = []
    for sign in (1, -1):
        yb = sign * P.WALL_T / 2
        for x in (-19.0, -6.35, 6.35, 19.0):
            for z in (10.0, 16.0, 22.0):
                s = trimesh.creation.icosphere(subdivisions=1, radius=0.55)
                s.apply_translation([x, yb, z])
                adds.append(s)
        for x in (-8.5, 8.5):
            a, b = yb - sign * 0.3, yb + sign * 1.0
            adds.append(box(x - 1.4, x + 1.4, min(a, b), max(a, b), 7, 28))
    body = union([body] + adds, engine="manifold")
    return as_wall_surface(body, P.TILE)


def wall_art():
    """Carved wall panel SURFACE with a raised frame and crossed-axe motif."""
    body = wall_body()
    cuts = []
    _ashlar_cuts(cuts, P.TILE, P.WALL_TOTAL)
    cuts.append(box(-17, 17, P.WALL_T / 2 - 1.0, P.WALL_T / 2 + 1, 11, 24))
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    yf = P.WALL_T / 2
    adds = [box(-17, 17, yf - 1.0, yf - 0.2, 10.2, 11.0),
            box(-17, 17, yf - 1.0, yf - 0.2, 24.0, 24.8),
            box(-17, -16.2, yf - 1.0, yf - 0.2, 10.2, 24.8),
            box(16.2, 17, yf - 1.0, yf - 0.2, 10.2, 24.8)]
    for ang in (np.pi / 4, -np.pi / 4):
        bar = box(-1.0, 1.0, yf - 1.0, yf - 0.2, -8, 8)
        bar.apply_transform(trimesh.transformations.rotation_matrix(ang, [0, 1, 0]))
        bar.apply_translation([0, 0, 17.5])
        adds.append(bar)
    boss = box(-2.2, 2.2, yf - 1.0, yf - 0.1, -2.2, 2.2)
    boss.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 4, [0, 1, 0]))
    boss.apply_translation([0, 0, 17.5])
    adds.append(boss)
    body = union([body] + adds, engine="manifold")
    return as_wall_surface(body, P.TILE)


def window_square():
    """Plain square-window wall SURFACE on base_swall_2x1.

    The opening is the authored 16 x 16 (sill 5 mm above the finished floor
    plane); only its frame moved — the connector now comes from the base, so
    the surface has no bore of its own. Sits at the same heights and joint as
    every other wall surface.
    """
    body = as_wall_surface(wall_body(), P.TILE)
    z0 = P.TILE_TOTAL + P.WINDOW_SQ_SILL
    z1 = z0 + P.WINDOW_SQ_CLEAR
    cut = box(-P.WINDOW_SQ_CLEAR / 2, P.WINDOW_SQ_CLEAR / 2,
              -P.WALL_T / 2 - 1, P.WALL_T / 2 + 1, z0, z1)
    return difference([body, cut], engine="manifold")


def wall_window():
    """Barred window SURFACE: gabled opening, iron bars and a sill."""
    body = wall_body()
    cuts = []
    _ashlar_cuts(cuts, P.TILE, P.WALL_TOTAL)
    poly = [(-10, 12), (10, 12), (10, 16), (0, 26), (-10, 16)]
    cuts.append(prism_xz(poly, -P.WALL_T / 2 - 1, P.WALL_T / 2 + 1))
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    yf = P.WALL_T / 2
    sill = box(-12, 12, yf - 0.1, yf + 2.5, 10.5, 12)
    bars = [box(x - 0.5, x + 0.5, -yf, yf, 12, 20) for x in (-4.0, 4.0)]
    body = union([body, sill] + bars, engine="manifold")
    return as_wall_surface(body, P.TILE)


def wall_mossy():
    """Weathered outside wall SURFACE: broken top edge, moss and creeping vines."""
    body = wall_body()
    cuts = []
    _ashlar_cuts(cuts, P.TILE, P.WALL_TOTAL)
    cuts.append(box(-P.TILE, P.TILE, -P.WALL_T, P.WALL_T, 30.8, 35))  # weathered top
    for x, w in ((-22, 12), (-4, 14), (18, 12)):
        wdg = box(x - w / 2, x + w / 2, -P.WALL_T, P.WALL_T, 27.5, 34)
        wdg.apply_transform(trimesh.transformations.rotation_matrix(np.radians(14), [0, 1, 0]))
        cuts.append(wdg)
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    adds = []
    yf = P.WALL_T / 2
    for x, z, r in ((-20, 7, 2.6), (-12, 7, 2.2), (-4, 7, 2.8), (6, 7, 2.0),
                    (16, 7, 2.6), (22, 7, 2.2), (-16, 11, 1.8), (-5, 20, 1.6),
                    (11, 9, 1.8), (19, 24, 1.5)):
        s = trimesh.creation.icosphere(subdivisions=1, radius=r)
        s.apply_scale([1.25, 1.0, 0.65])
        s.apply_translation([x, yf - 0.2, z])
        adds.append(s)
    for x, z0, z1 in ((-18, 18, 27), (-2, 22, 29), (14, 16, 26)):
        adds.append(box(x - 0.5, x + 0.5, yf - 0.4, yf + 0.4, z0, z1))
    body = union([body] + adds, engine="manifold")
    return as_wall_surface(body, P.TILE)


def floor_large():
    """2x2 floor of large slabs (a cross joint + border) instead of brick.

    A two-part SURFACE: it sits on `base_floor`; the connector lives there.
    The cross is the 5-ft division itself (R7.15), cut by the shared major-joint
    profile so it matches every other floor in the set.
    """
    h = P.FLOOR_LARGE_H
    body = surface_body(P.TILE, P.TILE, h)
    cuts = grid_channel_cuts(P.TILE, P.TILE, P.BASE_H + h)
    return difference([body, union(cuts, engine="manifold")], engine="manifold")


def _scaled_loop(poly, factor):
    c = poly.centroid
    return [(c.x + (x - c.x) * factor, c.y + (y - c.y) * factor)
            for (x, y) in list(poly.exterior.coords)[:-1]]


def floor_rock():
    """Cracked natural rock floor: convex Voronoi plates at varied heights.

    A two-part SURFACE on `base_floor`: a solid plate carries the rock plates,
    and the tallest plate lands exactly on FLOOR_ROCK_H so the floor reads level
    with the dressed tiles.
    """
    h = P.FLOOR_ROCK_H
    plate_h = P.FLOOR_ROCK_PLATE_H
    body = surface_body(P.TILE, P.TILE, plate_h)
    rng = np.random.default_rng(7)
    inset = P.TILE / 2 - 0.8
    far = 4 * inset
    pts = rng.uniform(-inset, inset, (13, 2))
    vor = Voronoi(np.vstack([pts, [[-far, -far], [far, -far],
                                   [-far, far], [far, far]]]))
    tile = Polygon([(-inset, -inset), (inset, -inset), (inset, inset), (-inset, inset)])
    cells, heights = [], []
    for reg in vor.regions:
        if not reg or -1 in reg:
            continue
        cell = Polygon(vor.vertices[reg]).intersection(tile)
        if cell.is_empty:
            continue
        if cell.geom_type == "MultiPolygon":
            cell = max(cell.geoms, key=lambda g: g.area)
        if cell.area < 12:
            continue
        cell = cell.buffer(-0.35, join_style=2)
        if cell.is_empty:
            continue
        if cell.geom_type == "MultiPolygon":
            cell = max(cell.geoms, key=lambda g: g.area)
        cells.append(cell)
        heights.append(P.FLOOR_ROCK_LOW_H
                       + (h - P.FLOOR_ROCK_LOW_H) * rng.random())
    # normalise so the tallest plate is exactly the declared surface height
    scale = h / max(heights)
    plates = []
    tops = []
    for cell, top_h in zip(cells, heights):
        top_h *= scale
        tops.append(top_h)
        bottom = [(x, y, P.BASE_H + plate_h - 0.5)
                  for (x, y) in list(cell.exterior.coords)[:-1]]
        top = [(x, y, P.BASE_H + top_h) for (x, y) in _scaled_loop(cell, 0.88)]
        plates.append(trimesh.convex.convex_hull(np.array(bottom + top)))
    body = union([body] + plates, engine="manifold")
    # R7.15: the rock keeps its shape; the 5-ft division is a joint cut THROUGH
    # every plate down to a common floor just under the lowest slab, so a groove
    # through stone reads as a joint between slabs at every height it crosses.
    joint = grid_channel_cuts(P.TILE, P.TILE, P.BASE_H + h,
                              floor=P.BASE_H + min(tops) - P.FLOOR_ROCK_JOINT_DROP,
                              w=P.FLOOR_ROCK_JOINT_W,
                              bevel_w=P.FLOOR_ROCK_JOINT_BEVEL_W,
                              bevel_d=P.FLOOR_ROCK_JOINT_BEVEL_D)
    return difference([body, union(joint, engine="manifold")], engine="manifold")


def floor_carpet():
    """Rug on a stone margin: raised bordered mat with a woven grid.

    A two-part SURFACE on `base_floor`. The rug embeds 0.3 mm into the stone
    plate so the part is one body (R7.13); its pile tops out at FLOOR_CARPET_H.
    The 5-ft division is a seam woven into the pile (R7.15): the rug keeps its
    weave, and the squares read without cutting a slot through to the stone.
    """
    h = P.FLOOR_CARPET_H
    plate_h = P.FLOOR_CARPET_PLATE_H
    body = surface_body(P.TILE, P.TILE, plate_h)
    zt = P.BASE_H + plate_h
    rug = box(-23, 23, -23, 23, zt - 0.3, zt + 1.2)
    body = union([body, rug], engine="manifold")
    weave = []
    for x in np.arange(-20, 20.1, 3.0):
        weave.append(box(x - 0.35, x + 0.35, -20, 20, zt + 0.85, zt + 1.6))
    for y in np.arange(-20, 20.1, 3.0):
        weave.append(box(-20, 20, y - 0.35, y + 0.35, zt + 0.85, zt + 1.6))
    weave.append(box(-21, 21, 20.6, 21.6, zt - 0.2, zt + 1.7))
    weave.append(box(-21, 21, -21.6, -20.6, zt - 0.2, zt + 1.7))
    weave.extend(grid_channel_cuts(P.TILE, P.TILE, zt + 1.2,
                                   depth=P.FLOOR_CARPET_GRID_D, bevel_d=0.20))
    return difference([body, union(weave, engine="manifold")], engine="manifold")


def table():
    """Wooden trestle table with a plank top, four legs and a stretcher."""
    top = box(-18, 18, -10, 10, 20, 23)
    legs = [box(x - 1.5, x + 1.5, y - 1.5, y + 1.5, 0, 20.3)
            for x in (-14, 14) for y in (-7, 7)]
    stretchers = [box(-15.5, 15.5, y - 1.5, y + 1.5, 6, 9) for y in (-7, 7)]
    body = union([top] + legs + stretchers, engine="manifold")
    grooves = [box(-18, 18, y - 0.4, y + 0.4, 22.2, 24) for y in (-6, -2, 2, 6)]
    return difference([body, union(grooves, engine="manifold")], engine="manifold")


def fireplace():
    """2in hearth wall SURFACE: gabled firebox, mantel shelf, logs and coals.

    Rides `base_swall_2x1` like every straight wall. The firebox, fire and
    mantel are authored in the historic one-piece frame and lifted by
    `as_wall_surface`, so nothing is retyped: the firebox floor lands on the
    finished-floor plane and the decor field starts there. The 5 mm foot band
    is narrowed to the 12.7 mm wall base (the 16 mm body overhangs it above the
    floor plane), so the hearth sits on its base instead of digging into the
    neighbouring floor tile.
    """
    base = box(-25.4, 25.4, -P.WALL_T / 2, P.WALL_T / 2, 0, 6)
    upright = box(-25.4, 25.4, -8, 8, 6, 30.4)
    cap = frustum(50.8, 16, 30.4, 49.8, 15, 31.4)
    body = union([base, upright, cap], engine="manifold")
    cuts = []
    for sign in (1, -1):
        _face_cuts(cuts, "y", sign * 8, sign, -25.4, 25.4, 7, 29)
    poly = [(-12, 6), (12, 6), (12, 12), (0, 24), (-12, 12)]
    cuts.append(prism_xz(poly, 2, 9))
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    mantel = box(-23, 23, 8, 12, 24.5, 26.5)
    body = union([body, mantel], engine="manifold")
    fire = []
    for z, r, y in ((6.7, 1.9, 4.0), (7.4, 1.7, 6.0)):
        log = trimesh.creation.cylinder(radius=r, height=16, sections=14)
        log.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
        log.apply_translation([0, y, z])
        fire.append(log)
    for k in range(5):
        a = 2 * np.pi * k / 5
        s = trimesh.creation.icosphere(subdivisions=1, radius=0.9)
        s.apply_translation([7.0 * np.cos(a), 4.5 + 1.5 * np.sin(a), 6.6])
        fire.append(s)
    body = union([body] + fire, engine="manifold")
    return as_wall_surface(body, P.TILE)


def frieze():
    """Accent plaque for the wall's frieze recess; prints flat."""
    plate = box(-P.FRIEZE_X / 2 + 0.4, P.FRIEZE_X / 2 - 0.4,
                -(P.FRIEZE_Z1 - P.FRIEZE_Z0) / 2 + 0.4,
                (P.FRIEZE_Z1 - P.FRIEZE_Z0) / 2 - 0.4, 0, 1.6)
    runes = []
    for i, x in enumerate(np.linspace(-14, 14, 5)):
        h = 1.2 if i % 2 == 0 else 0.8
        runes.append(box(x - 0.8, x + 0.8, -0.8, 0.8, 1.6, 1.6 + h))
    return union([plate] + runes, engine="manifold")


# --------------------------------------------------------------- new tiles
def floor_mosaic():
    """Flagstone floor with a recessed rune medallion (inlay ring + cross).

    A two-part SURFACE on `base_floor`; the medallion field is recessed
    FLOOR_MOSAIC_MED_D into the walkable plate and its ring/cross inlay sits
    FLOOR_MOSAIC_INLAY_DROP below the walkable plane, so the 5-ft joint reads
    across the medallion too (R7.15). The grid joints stop at the medallion rim
    and the inlay carries the division through the middle of the tile.
    """
    h = P.FLOOR_MOSAIC_H
    body = surface_body(P.TILE, P.TILE, h)
    zt = P.BASE_H + h
    med_r, med_d = P.FLOOR_MOSAIC_MED_R, P.FLOOR_MOSAIC_MED_D
    drop = P.FLOOR_MOSAIC_INLAY_DROP
    cuts = []
    _floor_flagstones(cuts, zt)
    cuts.append(cyl(med_r, zt - med_d, zt + 1, sections=72))
    cuts.extend(grid_channel_cuts(P.TILE, P.TILE, zt,
                                  clip=cyl(med_r, -1.0, zt + 2, sections=72)))
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    zr = zt - med_d - drop
    ring = trimesh.creation.torus(major_radius=10.5, minor_radius=0.8,
                                  major_segments=64, minor_segments=10)
    ring.apply_translation([0, 0, zr])
    # cross embeds 0.2 below the inlay plane so the union is one body (R7.13)
    cross = [box(-1.2, 1.2, -8, 8, zr - 0.2, zr + 0.8),
             box(-8, 8, -1.2, 1.2, zr - 0.2, zr + 0.8)]
    return union([body, ring] + cross, engine="manifold")


def floor_grate():
    """Dwarven drain grate: sunken pit with a raised bar grid.

    A two-part SURFACE on `base_floor`. The grate top is deliberately 1 mm
    lower than a walkable floor (FLOOR_GRATE_H), and the pit floor stays above
    the base top so the surface is still a solid, printable plate. The 5-ft
    division crosses the rim as a joint and the pit as the major bar on the same
    lines (R7.15), so the squares read across the whole tile.
    """
    h = P.FLOOR_GRATE_H
    body = surface_body(P.TILE, P.TILE, h)
    zt = P.BASE_H + h
    pit = zt - P.FLOOR_GRATE_PIT_D
    cuts = []
    _floor_flagstones(cuts, zt)
    cuts.extend(grid_channel_cuts(P.TILE, P.TILE, zt))
    cuts.append(box(-13, 13, -13, 13, pit, zt + 1))
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    # bars embed 0.3 into the pit floor so they print as one body (R7.13)
    b0 = pit - 0.3
    b1 = pit + P.FLOOR_GRATE_BAR_H
    bars = [box(-13, 13, y - 0.7, y + 0.7, b0, b1) for y in (-9, -4.5, 0, 4.5, 9)]
    bars += [box(x - 0.7, x + 0.7, -13, 13, b0, b1) for x in (-9, 0, 9)]
    return union([body] + bars, engine="manifold")


def wall_arch():
    """2in open archway/passage SURFACE (no door); 45 deg gable soffit + keystone."""
    body = wall_body()
    cuts = []
    _ashlar_cuts(cuts, P.TILE, P.WALL_TOTAL)
    _wall_trim(cuts)
    poly = [(-15, 6), (15, 6), (15, 11), (0, 26), (-15, 11)]
    cuts.append(prism_xz(poly, -P.WALL_T / 2 - 1, P.WALL_T / 2 + 1))
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    keystone = box(-3, 3, P.WALL_T / 2 - 0.1, P.WALL_T / 2 + 0.9, 26.5, 30)
    body = union([body, keystone], engine="manifold")
    return as_wall_surface(body, P.TILE)


def wall_pilaster():
    """2in wall SURFACE with an engaged, fluted half-column and moulded base/capital."""
    body = wall_body()
    cuts = []
    _ashlar_cuts(cuts, P.TILE, P.WALL_TOTAL)
    _wall_trim(cuts)
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    r, y0 = 6.0, P.WALL_T / 2
    col = cyl(r, P.BASE_H, 27, center=(0, y0), sections=32)
    base = frustum(2 * r + 4, 2 * r + 4, P.BASE_H, 2 * r, 2 * r, P.BASE_H + 2, cx=0, cy=y0)
    cap = frustum(2 * r, 2 * r, 24, 2 * r + 4, 2 * r + 4, 26, cx=0, cy=y0)
    cap_top = box(-(r + 2), r + 2, y0 - (r + 2), y0 + (r + 2), 26, 27.5)
    body = union([body, col, base, cap, cap_top], engine="manifold")
    flutes = []
    for k in range(5):
        a = np.radians(30 + 30 * k)
        c = cyl(0.7, P.BASE_H + 2, 24,
                center=(r * 0.98 * np.cos(a), y0 + r * 0.98 * np.sin(a)), sections=12)
        flutes.append(c)
    body = difference([body, union(flutes, engine="manifold")], engine="manifold")
    return as_wall_surface(body, P.TILE)


def annular_sector(r_in, r_out, a0, a1, n=18):
    th = np.linspace(a0, a1, n)
    pts = [(r_out * np.cos(t), r_out * np.sin(t)) for t in th]
    pts += [(r_in * np.cos(t), r_in * np.sin(t)) for t in reversed(th)]
    return Polygon(pts)


def stairs_spiral():
    """2x2 spiral stair around a central newel, rising one storey."""
    n = 10
    rise = P.STAIR_H / n
    base = box(-P.TILE / 2, P.TILE / 2, -P.TILE / 2, P.TILE / 2, 0, P.BASE_H)
    newel = cyl(4.5, 0, P.BASE_H + P.STAIR_H, sections=32)
    parts = [base, newel]
    for k in range(n):
        a0 = 2 * np.pi * k / n
        a1 = 2 * np.pi * (k + 1) / n
        poly = annular_sector(4.9, 22.5, a0, a1)
        step = trimesh.creation.extrude_polygon(poly, height=P.BASE_H + (k + 1) * rise)
        parts.append(step)
    return union(parts, engine="manifold")


# ------------------------------------------------------------- catacomb walls
def wall_niche():
    """2in wall SURFACE with two side-by-side arched ossuary niches (45 deg tops)."""
    body = wall_body()
    cuts = []
    _ashlar_cuts(cuts, P.TILE, P.WALL_TOTAL)
    _wall_trim(cuts)
    depth = 4.0
    for cx in (-13.0, 13.0):
        hw, z0, spring = 8.0, 8.0, 14.0
        apex = spring + hw
        poly = [(cx - hw, z0), (cx + hw, z0), (cx + hw, spring),
                (cx, apex), (cx - hw, spring)]
        cuts.append(prism_xz(poly, P.WALL_T / 2 - depth, P.WALL_T / 2 + 1))
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    return as_wall_surface(body, P.TILE)


def wall_crypt():
    """2in wall SURFACE with a large arched tomb niche and a low sarcophagus lid."""
    body = wall_body()
    cuts = []
    _ashlar_cuts(cuts, P.TILE, P.WALL_TOTAL)
    _wall_trim(cuts)
    depth = 4.0
    hw, z0, spring = 15.0, 6.0, 12.0
    apex = spring + hw
    poly = [(-hw, z0), (hw, z0), (hw, spring), (0, apex), (-hw, spring)]
    cuts.append(prism_xz(poly, P.WALL_T / 2 - depth, P.WALL_T / 2 + 1))
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    lid = box(-11, 11, P.WALL_T / 2 - depth, P.WALL_T / 2 - 0.6, z0, z0 + 4)
    body = union([body, lid], engine="manifold")
    return as_wall_surface(body, P.TILE)


# --------------------------------------------------------------- prop pieces
def cupboard():
    """Open-front dwarven cupboard with shelves, plinth and cornice."""
    W, D, H, t = 26.0, 11.0, 30.0, 2.0
    parts = [box(-W / 2 - 1, W / 2 + 1, -D / 2 - 1, D / 2 + 1, 0, 2),   # plinth
             box(-W / 2, W / 2, -D / 2, D / 2, 2, 4),                    # bottom
             box(-W / 2, W / 2, -D / 2, D / 2, H - 2, H),                # top
             box(-W / 2, -W / 2 + t, -D / 2, D / 2, 2, H),               # left
             box(W / 2 - t, W / 2, -D / 2, D / 2, 2, H),                 # right
             box(-W / 2, W / 2, -D / 2, -D / 2 + t, 2, H),               # back
             box(-W / 2 + t, W / 2 - t, -D / 2, D / 2, 10, 11.5),        # shelf
             box(-W / 2 + t, W / 2 - t, -D / 2, D / 2, 19, 20.5),        # shelf
             box(-W / 2 - 1, W / 2 + 1, -D / 2 - 1, D / 2 + 1, H - 2.5, H - 1)]
    return union(parts, engine="manifold")


def statue():
    """Blocky dwarven statue: plinth, stout body, bearded helm, shield and axe."""
    parts = [box(-12, 12, -12, 12, 0, 3), frustum(24, 24, 3.0, 21, 21, 4.5),
             box(-8, 8, -6, 7, 4.5, 16.1),                 # robe
             box(-9, 9, -6, 7, 15.9, 25.1),                # torso
             box(-11, 11, -6, 7, 23, 26),                  # shoulders
             frustum(11, 3.0, 16, 7, 2.2, 25, cy=6.6),     # beard
             box(-5, 5, -5, 6, 24.9, 31),                  # head
             box(-6.5, 6.5, -6, 6.5, 30, 31.5)]            # helmet brim
    dome = trimesh.creation.icosphere(subdivisions=2, radius=5.5)
    dome.apply_scale([1, 1, 0.75])
    dome.apply_translation([0, 0, 31])
    dome = intersection([dome, box(-6, 6, -6, 6, 31, 40)], engine="manifold")
    parts.append(dome)
    for x in (-5.5, 5.5):
        horn = trimesh.creation.cone(radius=1.4, height=4.5, sections=12)
        horn.apply_translation([x, 0, 33])
        parts.append(horn)
    parts += [box(-11.5, -8.5, -4, 4, 15, 24), box(8.5, 11.5, -4, 4, 15, 24)]
    shield = trimesh.creation.cylinder(radius=6.5, height=2, sections=32)
    shield.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    shield.apply_translation([-10, 7.0, 19])
    parts.append(shield)
    haft = trimesh.creation.cylinder(radius=1.2, height=28, sections=12)
    haft.apply_translation([12, 0, 18])
    parts += [haft, box(11.5, 17.0, -1.0, 1.0, 29, 35)]
    # shield boss (diamond) and helmet nose guard
    boss = box(-1.7, 1.7, -0.4, 0.4, -1.7, 1.7)
    boss.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 4, [0, 1, 0]))
    boss.apply_translation([-10, 8.3, 19])
    parts += [boss, box(-0.9, 0.9, 5.4, 6.6, 29, 33)]
    body = union(parts, engine="manifold")
    beard_grooves = [box(x - 0.3, x + 0.3, 7.0, 8.7, 16.5, 24)
                     for x in (-3.0, 0.0, 3.0)]
    return difference([body, union(beard_grooves, engine="manifold")], engine="manifold")


def gold_pile():
    """Large gold hoard: mound, stacked bars, coins and gems."""
    base = cyl(16, 0, 2.5, sections=56)
    ico = trimesh.creation.icosphere(subdivisions=2, radius=15)
    ico.apply_scale([1, 1, 0.5])
    ico.apply_translation([0, 0, 2.5])
    dome = intersection([ico, box(-16, 16, -16, 16, 2.4, 14)], engine="manifold")
    parts = [base, dome]
    for x, y, z, ang in ((-6, -4, 7, 0.2), (2, -2, 8, -0.3),
                         (6, 5, 7.5, 0.5), (-2, 6, 7, 0.1)):
        bar = box(-4, 4, -2, 2, 0, 2.2)
        bar.apply_transform(trimesh.transformations.rotation_matrix(ang, [0, 0, 1]))
        bar.apply_translation([x, y, z])
        parts.append(bar)
    for x, y, z in ((-10, 6, 6), (8, -8, 6), (0, 9, 6.5), (-7, -9, 6), (10, 2, 6.5),
                    (-11, -1, 6), (5, 8, 6.3), (-3, -10, 5.8), (11, -4, 6.1)):
        parts.append(cyl(2.2, z, z + 0.7, center=(x, y), sections=16))
    for x, y, z in ((-4, 0, 11), (6, -4, 10), (1, 7, 10.5)):
        g = trimesh.creation.icosphere(subdivisions=1, radius=1.8)
        g.apply_translation([x, y, z])
        parts.append(g)
    # small crown: a hollow ring with four points, seated on the hoard
    ring = difference([cyl(5.0, 9.0, 11.0, sections=32),
                       cyl(3.8, 8.9, 11.1, sections=32)], engine="manifold")
    parts.append(ring)
    for k in range(4):
        a = 2 * np.pi * k / 4 + np.pi / 4
        c = trimesh.creation.cone(radius=0.9, height=2.0, sections=10)
        c.apply_translation([4.4 * np.cos(a), 4.4 * np.sin(a), 10.5])
        parts.append(c)
    return union(parts, engine="manifold")


# ------------------------------------------------------------------ assembly
_CORNER_EDGES = {0: ("bottom", "left"), 90: ("bottom", "right"),
                 180: ("top", "right"), 270: ("top", "left")}


def corner_arms(surface, base, x=0.0, y=0.0, ang=0):
    """The two straight wall pairs that form an L corner (there is no corner piece).

    `x, y` is the block MIN CORNER and `ang` turns the L about Z exactly as the
    retired one-piece corner was posed, so the room layouts did not move. The
    vertical arm owns the 12.7 x 12.7 corner square; the horizontal arm starts
    one wall thickness in, so the two bases BUTT face-to-face instead of
    interpenetrating and the square becomes the small post at the inside corner.
    Both arms carry the normal glued locating-boss joint on their own
    base_swall_<n>x1.

    Returns {"surface_v", "base_v", "surface_h", "base_h"} in the assembled
    pose; the demos and `checks` both read this, so the corner has one layout.
    """
    L = P.TILE + P.WALL_T
    h_edge, v_edge = _CORNER_EDGES[int(round(ang)) % 360]
    vx = x if v_edge == "left" else x + L - P.WALL_T
    vy = y if h_edge == "bottom" else y + L - P.TILE
    hx = x if v_edge == "right" else x + P.WALL_T
    hy = y if h_edge == "bottom" else y + L - P.WALL_T
    out = {}
    for tag, px, py, deg in (("v", vx, vy, 90), ("h", hx, hy, 0)):
        s, b = surface.copy(), base.copy()
        if deg:
            R = trimesh.transformations.rotation_matrix(np.radians(deg), [0, 0, 1])
            s.apply_transform(R)
            b.apply_transform(R)
        cx, cy = px + b.extents[0] / 2, py + b.extents[1] / 2
        out[f"surface_{tag}"] = stamp_pose_origin(s, cx, cy)
        out[f"base_{tag}"] = stamp_pose_origin(b, cx, cy)
    return out


def stamp(mesh, x, y, z=0.0):
    """World placement: footprint min-corner at (x,y), resting on z."""
    m = mesh.copy()
    b = m.bounds
    m.apply_translation([x - b[0][0], y - b[0][1], z - b[0][2]])
    return m


def stamp_center(mesh, cx, cy, z=0.0):
    """World placement: footprint centre at (cx,cy), resting on z."""
    m = mesh.copy()
    b = m.bounds
    m.apply_translation([cx - (b[0][0] + b[1][0]) / 2,
                         cy - (b[0][1] + b[1][1]) / 2, z - b[0][2]])
    return m


def stamp_pose_center(mesh, cx, cy, z=0.0):
    """Footprint centre at (cx,cy), keeping the part's own z (assembled pose)."""
    m = mesh.copy()
    b = m.bounds
    m.apply_translation([cx - (b[0][0] + b[1][0]) / 2,
                         cy - (b[0][1] + b[1][1]) / 2, z])
    return m


def stamp_pose_origin(mesh, x, y, z=0.0):
    """Local origin at (x,y), keeping the part's own z (assembled pose).

    Both halves of a two-part tile are modelled around the same origin, so
    placing them by origin (not by bbox) keeps a decorated surface registered
    to its base even when decoration bulges past the base footprint.
    """
    m = mesh.copy()
    m.apply_translation([x, y, z])
    return m


def stamp_origin(mesh, x, y, z=0.0):
    """World placement: the part's LOCAL ORIGIN at (x,y), resting on z.

    Use for peg/socket parts (tree trunk/canopy, grass tuft) whose interface is
    at local (0,0) but whose bbox centre is shifted by asymmetric branches/blades.
    """
    m = mesh.copy()
    b = m.bounds
    m.apply_translation([x, y, z - b[0][2]])
    return m


def upright_leaf(leaf, x, y, z):
    """Rotate the flat-printed leaf to stand in an XZ doorway at (x,y).

    Centre the FULL decorated thickness in the (widened) channel, so the raised
    bands have the same slip clearance as the body.
    """
    m = leaf.copy()
    R = trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])
    m.apply_transform(R)                       # elevation->Z, thickness-> -Y
    b = m.bounds
    m.apply_translation([x - (b[0][0] + b[1][0]) / 2,
                         y - (b[0][1] + b[1][1]) / 2,
                         z - b[0][2]])
    return m
