"""Lay a case and its tiles out on one build plate as a slot-mapped 3MF."""
import json
import os

import trimesh

from . import bambu_3mf


def _shelf_pack(sizes, bed, gap=8.0):
    """Very small shelf packer: rows from the front of the bed. Returns centre positions or None if it overflows."""
    x = y = row_h = gap
    out = []
    for w, h in sizes:
        if x + w + gap > bed:
            x, y, row_h = gap, y + row_h + gap, gap
        out.append((x + w / 2, y + h / 2))
        x += w + gap
        row_h = max(row_h, h)
    return out if y + row_h <= bed else None


def build(out_path, objects, bed=256.0):
    """objects: list of (name, [(part_name, mesh, slot), ...])."""
    sizes = []
    for _, parts in objects:
        lo = min(m.bounds[0][0] for _, m, _ in parts), min(m.bounds[0][1] for _, m, _ in parts)
        hi = max(m.bounds[1][0] for _, m, _ in parts), max(m.bounds[1][1] for _, m, _ in parts)
        sizes.append((hi[0] - lo[0], hi[1] - lo[1]))
    order = sorted(range(len(objects)), key=lambda i: -sizes[i][1])
    pos = _shelf_pack([sizes[i] for i in order], bed)
    if pos is None:
        print(f"note: parts don't fit one {bed:.0f} mm plate; press Arrange in the slicer to use more plates")
        pos = [(bed / 2 + 30 * k, bed / 2) for k in range(len(order))]
    placed = [None] * len(objects)
    for k, i in enumerate(order):
        placed[i] = pos[k]
    bambu_3mf.write(out_path, [(name, parts, placed[i]) for i, (name, parts) in enumerate(objects)])
    print("wrote", out_path)


def tile_parts(tile_dir, label):
    with open(os.path.join(tile_dir, "tile.json")) as f:
        info = json.load(f)
    return (label, [(f"{label}_slot{p['slot']}", trimesh.load(os.path.join(tile_dir, p["stl"])), p["slot"])
                    for p in info["parts"]])
