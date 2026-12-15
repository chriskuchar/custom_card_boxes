"""Colour built into the box itself instead of a glued-on tile.

inlay:   a tile's design becomes the first layers of the face-down lid (and/or base): flush, one piece, no glue.
texture: every box part is split into random coloured cubes (a block / voxel look on every face).
relief:  raised blocks on the walls. One colour, or each square painted from a palette so the
          colour boundary is the square itself.

Both write a new case folder whose case.json lists each part as one or more coloured STLs, so `project` and `render`
use it like any other case.
"""
import json
import os
import shutil

import manifold3d as mf
import numpy as np
import shapely
import trimesh
from shapely import affinity
from shapely.ops import unary_union

from .geometry import _from_manifold, _to_manifold, extrude, polygons, union

PANEL_OPTIONAL = ("lid_panel_min", "base_panel_min")


# ---------------------------------------------------------------- case folders with multi-colour parts

def load_case(case_dir):
    with open(os.path.join(case_dir, "case.json")) as f:
        return json.load(f)


def case_parts(case_dir, case_slot=1, case_colour="#9e9e9e"):
    """name -> [(mesh, slot, colour)]. A part listed as a plain STL name is one body on case_slot."""
    info = load_case(case_dir)
    files = info.get("parts", {"lid": "lid.stl", "base": "base.stl"})
    out = {}
    for name, entry in files.items():
        if isinstance(entry, str):
            out[name] = [(trimesh.load(os.path.join(case_dir, entry)), case_slot, case_colour)]
        else:
            out[name] = [(trimesh.load(os.path.join(case_dir, e["stl"])), e.get("slot", case_slot),
                          e.get("colour", case_colour)) for e in entry]
    return out


def base_panel_min(case_dir, info):
    """Corner of the base panel in base.stl coordinates: centred on the base's footprint."""
    if "base_panel_min" in info:
        return info["base_panel_min"]
    entry = info["parts"]["base"]
    stl = entry if isinstance(entry, str) else entry[0]["stl"]
    base = trimesh.load(os.path.join(case_dir, stl))
    sec = base.section(plane_origin=[0, 0, 0.5], plane_normal=[0, 0, 1]).bounds
    pw, pl = info["panel"]["width"], info["panel"]["height"]
    return [(sec[0][0] + sec[1][0]) / 2 - pw / 2, (sec[0][1] + sec[1][1]) / 2 - pl / 2]


def _closed(mesh):
    """True when every shell is a closed solid. Separate squares of one colour share an STL, and trimesh
    only calls the merged mesh watertight when those shells do not touch."""
    if mesh is None or not len(getattr(mesh, "faces", [])):
        return False
    if mesh.is_watertight:
        return True
    shells = mesh.split(only_watertight=False)
    return bool(len(shells)) and all(s.is_watertight for s in shells)


def _write_case(out_dir, src_dir, info, parts):
    """parts: name -> [(mesh, slot, colour)] ; copies nothing else, writes STLs and case.json."""
    os.makedirs(out_dir, exist_ok=True)
    listing = {}
    for name, pieces in parts.items():
        entries = []
        for mesh, slot, colour in pieces:
            fname = f"{name}_slot{slot}_{colour.lstrip('#')}.stl" if len(pieces) > 1 else f"{name}.stl"
            mesh.export(os.path.join(out_dir, fname))
            entries.append({"stl": fname, "slot": slot, "colour": colour, "watertight": _closed(mesh)})
        listing[name] = entries
    info = dict(info, parts=listing, derived_from=os.path.relpath(src_dir, out_dir))
    with open(os.path.join(out_dir, "case.json"), "w") as f:
        json.dump(info, f, indent=2)
    for name in ("README.md",):
        src = os.path.join(src_dir, name)
        if os.path.exists(src) and not os.path.exists(os.path.join(out_dir, name)):
            shutil.copy(src, out_dir)
    return listing


# ---------------------------------------------------------------- what a tile looks like from above

def face_regions(tile_dir):
    """([(slot, colour, polygon)], outline): the colour you see looking straight down on the tile, in tile
    coordinates, and the tile's outline."""
    with open(os.path.join(tile_dir, "tile.json")) as f:
        info = json.load(f)
    tops = []   # (z, slot, colour, polygon)
    for p in info["parts"]:
        m = trimesh.load(os.path.join(tile_dir, p["stl"]))
        up = m.face_normals[:, 2] > 0.999
        z = np.round(m.triangles_center[up, 2], 3)
        tris = m.triangles[up][:, :, :2]
        for level in np.unique(z):
            sel = tris[z == level]
            polys = shapely.polygons(sel)
            region = shapely.union_all(shapely.buffer(polys[shapely.area(polys) > 1e-9], 2e-3, join_style=2))
            tops.append((float(level), p["slot"], p["colour"], region.buffer(-2e-3, join_style=2).simplify(0.01)))
    covered = None
    by_slot = {}
    for z, slot, colour, region in sorted(tops, key=lambda t: -t[0]):
        visible = region if covered is None else region.difference(covered)
        covered = region if covered is None else covered.union(region)
        if not visible.is_empty:
            by_slot.setdefault((slot, colour), []).append(visible)
    # simplify the outline and every colour but the lowest (the plate), then give the plate exactly what's left,
    # so the colours tile the face with no gaps or overlaps
    outline = _tidy(covered.buffer(0.01, join_style=2).buffer(-0.01, join_style=2))
    lowest = min(by_slot, key=lambda k: min(z for z, s, c, _ in tops if (s, c) == k))
    out, taken = [], None
    for key, regs in by_slot.items():
        if key == lowest:
            continue
        g = _tidy(unary_union(regs).intersection(outline))
        if taken is not None:
            g = _tidy(g.difference(taken))
        taken = g if taken is None else unary_union([taken, g])
        out.append((key[0], key[1], g))
    out.append((lowest[0], lowest[1], _tidy(outline.difference(taken) if taken is not None else outline)))
    return out, outline


def _tidy(g):
    g = g.buffer(0).simplify(0.01)
    return unary_union([p for p in polygons(g) if p.area > 0.05])


def _place(geom, origin, panel_h):
    """Tile coordinates -> face-down part coordinates (seen from outside, the face is mirrored in Y)."""
    g = affinity.scale(geom, 1.0, -1.0, origin=(0, 0))
    return affinity.translate(g, origin[0], origin[1] + panel_h)


def inlay(case_dir, out_dir, lid_tile=None, base_tile=None, depth=0.6, case_slot=1, case_colour="#9e9e9e"):
    """Cut the panel `depth` mm into the face of the lid (and base) and fill it with the tile's colours."""
    info = load_case(case_dir)
    parts = case_parts(case_dir, case_slot, case_colour)
    pl = info["panel"]["height"]
    origins = {"lid": info["lid_panel_min"], "base": base_panel_min(case_dir, info)}
    for name, tile_dir in (("lid", lid_tile), ("base", base_tile)):
        if not tile_dir:
            continue
        regions, outline = face_regions(tile_dir)
        regions = [(s, c, _place(g, origins[name], pl)) for s, c, g in regions]
        cutter = union(extrude(_place(outline, origins[name], pl), -1.0, depth))
        pieces = []
        for mesh, slot, colour in parts[name]:
            pieces.append((_from_manifold(_to_manifold(mesh) - _to_manifold(cutter)), slot, colour))
        for slot, colour, g in regions:
            solid = union(extrude(g.buffer(-0.001), 0.0, depth))
            if solid is not None:
                pieces.append((solid, slot, colour))
        parts[name] = _merge_slots(pieces)
    info = dict(info, base_panel_min=origins["base"], inlay={"depth": depth, "lid": bool(lid_tile),
                                                              "base": bool(base_tile)})
    return _write_case(out_dir, case_dir, info, parts)


def _merge_slots(pieces):
    by = {}
    for mesh, slot, colour in pieces:
        by.setdefault(slot, [colour, []])[1].append(mesh)
    return [(union(ms), slot, colour) for slot, (colour, ms) in sorted(by.items())]


# ---------------------------------------------------------------- raised blocks on the side walls

def relief(case_dir, out_dir, only=("lid", "base"), cell=5.0, levels=(0.4, 0.8, 1.2), weights=(3, 4, 3),
           margin=2.0, rim=1.5, seed=7, case_slot=1, case_colour="#9e9e9e", underside=("base",),
           under_levels=(0.0, 0.4, 0.8), lid_levels=(0.0, 0.5, 1.0), lid_grid=(16, 11), palette=None):
    """Raise random-height square blocks on the flat outer walls.

    With no palette every block stays the box colour, so the texture is shape only. With a palette, each
    wall square and each sunken face square is painted one of those colours: the colour boundary is the
    square, not a second grid. Anything that is not a square (hinges, clips, the rim) stays the box colour.
    The walls print standing up, so each block's underside is bevelled at 45 degrees and needs no support.
    Blocks stay `margin` mm away from anything that sticks out of a wall (hinge knuckles, clip catches) and
    `rim` mm away from the wall's top and bottom, so the hinge, clips and the closing edges are untouched.
    Parts in `underside` also get the blocks sunk into the face on the build plate (it has to stay flat). On the
    lid they follow the panel's `lid_grid` (the pixel tile's blocks) and only the box-colour body is cut, so on a
    built-in lid the design stays flush and the background sinks around it.
    """
    info = load_case(case_dir)
    parts = case_parts(case_dir, case_slot, case_colour)
    rng = np.random.default_rng(seed)
    # a second stream so choosing colours never changes which blocks stand out
    colour_rng = np.random.default_rng(seed + 1)
    p = np.array(weights, float) / sum(weights)
    report = {}
    for name in only:
        pieces = parts[name]
        body = [i for i, (_, s, _) in enumerate(pieces) if s == case_slot]
        whole = union([m for m, _, _ in pieces])
        walls = _walls(whole, cell, margin, rim)
        blocks = []
        for wall in walls:
            for t0, t1, z0, z1 in wall["cells"]:
                blocks.append(_block(wall, t0, t1, z0, z1, float(rng.choice(levels, p=p))))
        i = body[0]
        mesh, slot, colour = pieces[i]
        acc = _to_manifold(mesh)
        if blocks:
            acc = mf.Manifold.batch_boolean([acc] + [_to_manifold(b) for b in blocks], mf.OpType.Add)
        squares, face_z, face_levels = [], None, under_levels
        if name in underside and name == "lid" and "lid_panel_min" in info:
            pw, ph = info["panel"]["width"], info["panel"]["height"]
            grid = (*info["lid_panel_min"], pw, ph, *lid_grid)
            squares, face_z = _face_squares(whole, cell, 1.0, grid=grid)
            face_levels = lid_levels
        elif name in underside:
            squares, face_z = _face_squares(whole, cell, 2.0)
        under = _underside_from(squares, face_z, face_levels, (1,) * len(face_levels), rng) if squares else []
        if under:
            acc = mf.Manifold.batch_boolean([acc] + [_to_manifold(c) for c in under], mf.OpType.Subtract)
        if palette and any(s != case_slot for _, s, _ in palette):
            painted = _paint_squares(acc, walls, squares, face_z, face_levels, levels, palette,
                                     colour_rng, case_slot, case_colour)
            others = [piece for k, piece in enumerate(pieces) if k != i]
            parts[name] = _merge_slots(others + painted)
        else:
            pieces[i] = (_from_manifold(acc), slot, colour)
        report[name] = len(blocks)
    info = dict(info, relief={"cell": cell, "levels": list(levels), "margin": margin, "seed": seed,
                              "underside": list(underside),
                              "colours": [list(c) for c in palette] if palette else None})
    return _write_case(out_dir, case_dir, info, parts), report


def _walls(mesh, cell, margin, rim, step=0.25):
    """Find the four flat outer walls of a box-shaped part and the cells on each that can take a block."""
    lo, hi = mesh.bounds
    zs = np.arange(lo[2] + step / 2, hi[2], step)
    sections = []
    for z in zs:
        sec = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if sec is None:
            sections.append(None)
            continue
        flat, _ = sec.to_2D(to_2D=np.eye(4))
        sections.append(unary_union(flat.polygons_full).buffer(0))
    # the walls' outer faces: the extreme of the section through the middle of the part, at mid height
    mid = sections[len(zs) // 2]
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    from shapely.geometry import LineString
    xb = mid.intersection(LineString([(lo[0] - 1, cy), (hi[0] + 1, cy)])).bounds
    yb = mid.intersection(LineString([(cx, lo[1] - 1), (cx, hi[1] + 1)])).bounds
    walls = [  # outward normal, tangent, position of the face, range along it
        {"n": (-1, 0), "t": (0, 1), "c": xb[0], "range": (lo[1], hi[1])},
        {"n": (1, 0), "t": (0, 1), "c": xb[2], "range": (lo[1], hi[1])},
        {"n": (0, -1), "t": (1, 0), "c": yb[1], "range": (lo[0], hi[0])},
        {"n": (0, 1), "t": (1, 0), "c": yb[3], "range": (lo[0], hi[0])},
    ]
    for w in walls:
        ts = np.arange(w["range"][0], w["range"][1], step)
        n, t = np.array(w["n"], float), np.array(w["t"], float)
        on_wall = np.zeros((len(zs), len(ts)), bool)
        sticks_out = np.zeros_like(on_wall)
        for k, g in enumerate(sections):
            if g is None:
                continue
            base = w["c"] * np.abs(n)[None, :] + ts[:, None] * t[None, :]
            inside = base - 0.15 * n
            outside = base + 0.8 * n
            on_wall[k] = shapely.contains_xy(g, inside[:, 0], inside[:, 1]) & \
                ~shapely.contains_xy(g, (base + 0.15 * n)[:, 0], (base + 0.15 * n)[:, 1])
            sticks_out[k] = shapely.contains_xy(g, outside[:, 0], outside[:, 1])
        from scipy import ndimage
        # clear wall: at least `rim` from the wall's edges and `margin` from anything sticking out
        clear = ndimage.binary_erosion(on_wall, iterations=int(np.ceil(rim / step)), border_value=0)
        ok = clear & ~ndimage.binary_dilation(sticks_out, iterations=int(np.ceil(margin / step)))
        # cells: fixed size grid over the wall, keep those entirely on clear wall
        cols = np.where(ok.any(0))[0]
        rows = np.where(ok.any(1))[0]
        w["cells"] = []
        if not len(cols) or not len(rows):
            continue
        t_lo, t_hi = ts[cols[0]], ts[cols[-1]]
        z_lo, z_hi = zs[rows[0]], zs[rows[-1]]
        nt = max(int((t_hi - t_lo) // cell), 1)
        nz = max(int((z_hi - z_lo) // cell), 1)
        ct, cz = (t_hi - t_lo) / nt, (z_hi - z_lo) / nz

        def clear_cell(a0, a1, b0, b1):
            ti = (ts >= a0) & (ts <= a1)
            zi = (zs >= b0) & (zs <= b1)
            return ti.any() and zi.any() and ok[np.ix_(zi, ti)].all()

        # whole cells first; where a whole cell doesn't fit (narrow strips between tabs), its clear quarters
        for i in range(nt):
            for j in range(nz):
                a0, b0 = t_lo + i * ct, z_lo + j * cz
                if clear_cell(a0, a0 + ct, b0, b0 + cz):
                    w["cells"].append((a0, a0 + ct, b0, b0 + cz))
                    continue
                for qa in (a0, a0 + ct / 2):
                    for qb in (b0, b0 + cz / 2):
                        if clear_cell(qa, qa + ct / 2, qb, qb + cz / 2):
                            w["cells"].append((qa, qa + ct / 2, qb, qb + cz / 2))
    return walls


def _face_squares(mesh, cell, rim, grid=None):
    """The squares `_underside` sinks, in the order it assigns their depths, and the face's z.

    grid=(x0, y0, w, h, nx, ny) lays the cells on that panel grid (a pixel tile's blocks)."""
    from shapely.geometry import box as sbox
    sec = mesh.section(plane_origin=[0, 0, mesh.bounds[0][2] + 0.1], plane_normal=[0, 0, 1])
    if sec is None:
        return [], None
    flat, _ = sec.to_2D(to_2D=np.eye(4))
    shape = unary_union(flat.polygons_full).buffer(0)
    foot = max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)
    inner = foot.buffer(-rim)
    if grid:
        x0, y0, w, h, nx, ny = grid
        cx, cy = w / nx, h / ny
    else:
        x0, y0, x1, y1 = inner.bounds
        nx, ny = max(int((x1 - x0) // cell), 1), max(int((y1 - y0) // cell), 1)
        cx, cy = (x1 - x0) / nx, (y1 - y0) / ny
    squares = []
    for i in range(nx):
        for j in range(ny):
            sq = sbox(x0 + i * cx, y0 + j * cy, x0 + (i + 1) * cx, y0 + (j + 1) * cy)
            if grid:
                sq = sq.intersection(inner)
                if sq.area < 0.3 * cx * cy:
                    continue
            elif not inner.contains(sq):
                continue
            squares.append(sq)
    return squares, mesh.bounds[0][2]


def _underside_from(squares, z0, levels, weights, rng):
    """Cutters for those squares: random depths, nested so deeper cells sit inside shallower ones."""
    if not squares or z0 is None:
        return []
    p = np.array(weights, float) / sum(weights)
    depth = [(sq, float(rng.choice(levels, p=p))) for sq in squares]
    cutters = []
    for k, d in enumerate(sorted(set(levels))):
        if d <= 0:
            continue
        region = unary_union([sq for sq, dd in depth if dd >= d]).buffer(-0.02 * k, join_style=2)
        for poly in getattr(region, "geoms", [region]):
            if poly.is_empty:
                continue
            c = trimesh.creation.extrude_polygon(poly, d + 0.5)
            c.apply_translation([0, 0, z0 - 0.5])
            cutters.append(c)
    return cutters


def _underside(mesh, cell, rim, levels, weights, rng, grid=None):
    """Sunken blocks on the face that sits on the build plate: random depths in square cells, the outer `rim`
    left flat. Returned as cutters, nested so deeper cells sit inside shallower ones (no coplanar overlaps).
    grid=(x0, y0, w, h, nx, ny) lays the cells on that panel grid instead (to match a pixel tile's blocks)."""
    squares, z0 = _face_squares(mesh, cell, rim, grid)
    return _underside_from(squares, z0, levels, weights, rng)


def _block(wall, t0, t1, z0, z1, depth):
    """One block on a wall: `depth` mm proud, its underside bevelled at 45 degrees (prints without support)."""
    from shapely.geometry import Polygon
    d = min(depth, (z1 - z0) * 0.6)
    profile = Polygon([(-0.3, z0), (0, z0), (d, z0 + d), (d, z1), (-0.3, z1)])   # (out from the wall, z)
    m = trimesh.creation.extrude_polygon(profile, t1 - t0)                       # X = out, Y = z, Z = along
    n = np.array([*wall["n"], 0.0])
    t = np.array([*wall["t"], 0.0])
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = n, [0, 0, 1], t
    M[:3, 3] = wall["c"] * np.abs(n) + t0 * t
    m.apply_transform(M)          # trimesh fixes the winding itself when M is a reflection
    return m


def _square_prism(wall, t0, t1, z0, z1, outward, edge=0.05):
    """The wall square and the block on it. `outward` clears the tallest block; 0.8 mm reaches the
    0.3 mm the block is sunk into the wall. Nothing past this square is included."""
    inward = 0.8
    n = np.array([*wall["n"], 0.0])
    t = np.array([*wall["t"], 0.0])
    box = trimesh.creation.box(extents=[inward + outward, (z1 - z0) + 2 * edge, (t1 - t0) + 2 * edge])
    box.apply_translation([(outward - inward) / 2, (z0 + z1) / 2, (t1 - t0) / 2])
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = n, [0, 0, 1], t
    M[:3, 3] = wall["c"] * np.abs(n) + t0 * t
    box.apply_transform(M)
    return box


def _paint_squares(mesh, walls, squares, face_z, face_levels, wall_levels, palette, rng, case_slot, case_colour):
    """Cut each relief square out of `mesh` as one colour from the palette. The box colour keeps the
    squares that land on it, plus every part of the body that is not a square."""
    colour_of = {slot: colour for colour, slot, _ in palette}
    colour_of.setdefault(case_slot, case_colour)
    weights = np.array([w for _, _, w in palette], float)
    weights /= weights.sum()
    outward = max(wall_levels) + 0.6
    prisms = {}

    def pick():
        return palette[int(rng.choice(len(palette), p=weights))]

    for wall in walls:
        for t0, t1, z0, z1 in wall["cells"]:
            _, slot, _ = pick()
            if slot != case_slot:
                prisms.setdefault(slot, []).append(_square_prism(wall, t0, t1, z0, z1, outward))
    if squares and face_z is not None:
        height = max(face_levels) + 0.5
        for sq in squares:
            _, slot, _ = pick()
            if slot == case_slot:
                continue
            grown = sq.buffer(0.05, join_style=2)
            for poly in polygons(grown):
                slab = trimesh.creation.extrude_polygon(poly, height + 0.3)
                slab.apply_translation([0, 0, face_z - 0.3])
                prisms.setdefault(slot, []).append(slab)
    rest = mesh
    pieces = []
    for slot in sorted(prisms):
        region = mf.Manifold.batch_boolean([_to_manifold(p) for p in prisms[slot]], mf.OpType.Add)
        piece = _from_manifold(rest ^ region)
        rest = rest - region
        if len(piece.faces):
            pieces.append((piece, slot, colour_of[slot]))
    body = _from_manifold(rest)
    if len(body.faces):
        pieces.append((body, case_slot, colour_of[case_slot]))
    return pieces


# ---------------------------------------------------------------- block texture on every face

def texture(case_dir, out_dir, palette, cell=4.0, seed=3, only=None, case_slot=1, case_colour="#9e9e9e"):
    """Split each part's case-slot body into cubes of `cell` mm, each cube a random colour from palette.

    palette: [(colour, slot, weight)]. Pieces already on other slots (an inlay) are kept as they are.
    """
    info = load_case(case_dir)
    parts = case_parts(case_dir, case_slot, case_colour)
    rng = np.random.default_rng(seed)
    weights = np.array([w for _, _, w in palette], float)
    weights /= weights.sum()
    for name, pieces in parts.items():
        if only and name not in only:
            continue
        out = []
        for mesh, slot, colour in pieces:
            if slot != case_slot:
                out.append((mesh, slot, colour))
                continue
            out.extend(_voxel_split(mesh, palette, weights, cell, rng))
        parts[name] = _merge_slots(out)
    info = dict(info, texture={"cell": cell, "seed": seed, "palette": [list(p) for p in palette]})
    listing = _write_case(out_dir, case_dir, info, parts)
    return listing, swap_estimate([p for pieces in parts.values() for p in pieces])


def _voxel_split(mesh, palette, weights, cell, rng):
    lo, hi = mesh.bounds
    n = np.ceil((hi - lo) / cell).astype(int) + 1
    choice = rng.choice(len(palette), size=tuple(n), p=weights)
    rest = _to_manifold(mesh)
    out = []
    for k, (colour, slot, _) in enumerate(palette):
        # cubes that touch only along an edge must overlap to join into a valid solid; a different overlap per
        # colour keeps the boundaries of different colours from landing exactly on top of each other
        grow = 0.01 + 0.004 * k
        if k == len(palette) - 1:
            piece = rest
        else:
            idx = np.argwhere(choice == k)
            cubes = [mf.Manifold.cube([cell + 2 * grow] * 3).translate(list(lo + i * cell - grow)) for i in idx]
            region = mf.Manifold.batch_boolean(cubes, mf.OpType.Add)
            piece = rest ^ region
            rest = rest - region
        m = _from_manifold(piece)
        if len(m.faces):
            out.append((m, slot, colour))
    return out


def swap_estimate(pieces, layer=0.2):
    """Rough filament changes with every piece on one plate: a layer with N colours needs about N - 1."""
    zmax = max(m.bounds[1][2] for m, _, _ in pieces)
    swaps = 0
    for z in np.arange(layer / 2, zmax, layer):
        present = set()
        for m, slot, _ in pieces:
            if slot not in present and m.bounds[0][2] <= z <= m.bounds[1][2]:
                if m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1]) is not None:
                    present.add(slot)
        swaps += max(len(present) - 1, 0)
    return swaps
