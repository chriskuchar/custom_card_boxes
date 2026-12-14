"""Shared tile output: one STL per filament slot, a slot-mapped 3MF, and tile.json describing both."""
import json
import os

from . import bambu_3mf


def parse_slot_overrides(items):
    """["#ff0000=2", ...] -> {"#ff0000": 2}"""
    out = {}
    for item in items or []:
        colour, slot = item.split("=")
        out[normalise_hex(colour)] = int(slot)
    return out


def normalise_hex(c):
    c = c.strip().lower()
    if not c.startswith("#"):
        c = "#" + c
    if len(c) == 4:
        c = "#" + "".join(ch * 2 for ch in c[1:])
    return c


def hex_of(rgb):
    return "#%02x%02x%02x" % tuple(int(v) for v in rgb[:3])


def write_tile(out_dir, name, parts, panel, extra=None):
    """parts: list of (slot, hex_colour, mesh). Writes STLs, a 3MF and tile.json."""
    os.makedirs(out_dir, exist_ok=True)
    entries = []
    for slot, colour, mesh in sorted(parts, key=lambda p: p[0]):
        fname = f"{name}_slot{slot}_{colour[1:]}.stl"
        mesh.export(os.path.join(out_dir, fname))
        entries.append({"slot": slot, "colour": colour, "stl": fname,
                        "height": float(mesh.bounds[1][2]), "watertight": bool(mesh.is_watertight)})
    bambu_3mf.write(os.path.join(out_dir, f"{name}.3mf"),
                    [(name, [(f"{name}_slot{s}", m, s) for s, _, m in parts], (128, 128))])
    minx, miny, maxx, maxy = panel.bounds
    info = {"name": name, "size": [maxx - minx, maxy - miny, max(e["height"] for e in entries)],
            "parts": entries, **(extra or {})}
    with open(os.path.join(out_dir, "tile.json"), "w") as f:
        json.dump(info, f, indent=2)
    print(f"{name}: {info['size'][0]:.1f} x {info['size'][1]:.1f} x {info['size'][2]:.1f} mm, " +
          ", ".join(f"slot {e['slot']} {e['colour']}" for e in entries) +
          ("" if all(e["watertight"] for e in entries) else "  (WARNING: a part is not watertight)"))
    return info
