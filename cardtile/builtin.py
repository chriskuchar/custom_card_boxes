"""Colour built into the box itself instead of a glued-on tile.

inlay:   a tile's design becomes the first layers of the face-down lid (and/or base): flush, one piece, no glue.
texture: every box part is split into random coloured cubes (a block / voxel look on every face).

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


def _write_case(out_dir, src_dir, info, parts):
    """parts: name -> [(mesh, slot, colour)] ; copies nothing else, writes STLs and case.json."""
    os.makedirs(out_dir, exist_ok=True)
    listing = {}
    for name, pieces in parts.items():
        entries = []
        for mesh, slot, colour in pieces:
            fname = f"{name}_slot{slot}_{colour.lstrip('#')}.stl" if len(pieces) > 1 else f"{name}.stl"
            mesh.export(os.path.join(out_dir, fname))
            entries.append({"stl": fname, "slot": slot, "colour": colour,
                            "watertight": bool(mesh.is_watertight)})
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
