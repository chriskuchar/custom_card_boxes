"""Pixel art -> block tile. Every image pixel becomes a block; each colour gets a filament slot and a height.

The most common colour is the background: it also forms the backing plate and, by default, gets random
"texture" heights so the surface looks built from blocks. An optional overlay image (white = raised) adds finer
detail such as lettering on top of the blocks.
"""
import numpy as np
from PIL import Image
from shapely.geometry import box
from shapely.ops import unary_union

from .geometry import extrude, union
from .stencil import art_geometry
from .tile import hex_of

MAX_SLOTS = 4


def load_palette_image(path, max_colours=None):
    img = Image.open(path).convert("RGBA")
    rgb = img.convert("RGB")
    if max_colours:
        rgb = rgb.quantize(colors=max_colours, dither=Image.Dither.NONE).convert("RGB")
    arr = np.asarray(rgb)
    alpha = np.asarray(img)[..., 3]
    return arr, alpha


def build(path, panel, plate_t=0.8, slot_overrides=None, heights=None, default_height=1.4,
          texture_levels=(0.6, 1.2, 1.8), texture=True, seed=7, max_colours=None,
          overlay=None, overlay_colour="#ffffff", overlay_height=2.6):
    arr, alpha = load_palette_image(path, max_colours)
    rows, cols = arr.shape[:2]
    hexes = np.array([[hex_of(arr[r, c]) for c in range(cols)] for r in range(rows)])
    counts = {}
    for h in hexes[alpha > 0]:
        counts[h] = counts.get(h, 0) + 1
    background = max(counts, key=counts.get)
    hexes[alpha == 0] = background

    colours = sorted(counts, key=lambda h: -counts[h])
    if overlay and overlay_colour not in colours:
        colours.append(overlay_colour)
    slots = dict(slot_overrides or {})
    free = iter([s for s in range(1, 17) if s not in slots.values()])
    for c in colours:
        slots.setdefault(c, next(free))
    if len(set(slots[c] for c in colours)) > MAX_SLOTS:
        raise SystemExit(f"{len(colours)} colours found; a 4-slot AMS holds 4. Use --max-colours 4 "
                         f"or reduce the palette in your image editor.")

    heights = dict(heights or {})
    rng = np.random.default_rng(seed)
    minx, miny, maxx, maxy = panel.bounds
    cw, ch = (maxx - minx) / cols, (maxy - miny) / rows
    # the overlay is drawn at panel proportions, so map its full canvas (not its cropped content) onto the panel
    lettering = art_geometry(overlay, panel, margin=0.0, mode="stretch", crop=False) if overlay else None

    regions = {}   # (slot, height) -> [cell polygons]
    corners = {(0, 0), (0, cols - 1), (rows - 1, 0), (rows - 1, cols - 1)}
    for r in range(rows):
        for c in range(cols):
            colour = hexes[r, c]
            if colour in heights:
                h = heights[colour]
            elif colour == background and texture:
                h = max(texture_levels) if (r, c) in corners else float(rng.choice(texture_levels))
            elif colour == background:
                h = min(texture_levels)
            else:
                h = default_height
            # overlap neighbours slightly so blocks that touch only at a corner still union into a manifold solid
            cell = box(minx + c * cw, maxy - (r + 1) * ch, minx + (c + 1) * cw, maxy - r * ch)
            regions.setdefault((slots[colour], h), []).append(cell.buffer(0.02, join_style=2))

    solids = {}
    for (slot, h), cells in regions.items():
        region = unary_union(cells).intersection(panel)
        if lettering is not None:
            region = region.difference(lettering)
        solids.setdefault(slot, []).extend(extrude(region, plate_t, plate_t + h))
    solids.setdefault(slots[background], []).extend(extrude(panel, 0, plate_t))
    if lettering is not None:
        solids.setdefault(slots[overlay_colour], []).extend(extrude(lettering, plate_t, plate_t + overlay_height))

    colour_of_slot = {}
    for c in colours:
        colour_of_slot.setdefault(slots[c], c)
    parts = [(slot, colour_of_slot[slot], union(meshes)) for slot, meshes in solids.items()]
    info = {"grid": [cols, rows], "cell_mm": [cw, ch], "background": background,
            "slots": {c: slots[c] for c in colours}}
    return parts, info
