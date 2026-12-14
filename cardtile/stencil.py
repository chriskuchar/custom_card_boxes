"""Black/white graphic -> tile: a backing plate with the white parts of the image raised on top,
optionally split into main art and an accent colour by a painted mask."""
import numpy as np
from PIL import Image
from shapely import affinity
from shapely.geometry import Polygon
from shapely.ops import unary_union
from skimage import measure, morphology

from .geometry import extrude, polygons, union


def _light(path, threshold=128, invert=False, size=None):
    img = Image.open(path).convert("RGBA")
    if size and img.size != size:
        img = img.resize(size, Image.NEAREST)
    rgba = np.asarray(img).astype(float)
    grey = (0.299 * rgba[..., 0] + 0.587 * rgba[..., 1] + 0.114 * rgba[..., 2]) * (rgba[..., 3] / 255)
    mask = grey > threshold
    if invert:
        mask = ~mask & (rgba[..., 3] > 0)
    return mask


def image_mask(path, threshold=128, invert=False, rotate=0, crop=True, speck_px=20, accent=None):
    """True where the image is light (or dark with invert). Alpha counts as dark.

    accent: optional second image of the same picture, white where the art should take the accent colour.
    It is cropped and rotated exactly like the art, and returned as a second mask.
    """
    mask = morphology.remove_small_objects(_light(path, threshold, invert), max_size=speck_px)
    acc = _light(accent, size=mask.shape[::-1]) if accent else None
    if crop and mask.any():
        rows, cols = np.where(mask)
        box = slice(rows.min(), rows.max() + 1), slice(cols.min(), cols.max() + 1)
        mask = mask[box]
        acc = acc[box] if acc is not None else None
    k = (rotate // 90) % 4
    if accent:
        return np.rot90(mask, k=k), np.rot90(acc, k=k)
    return np.rot90(mask, k=k)


def trace(mask):
    """Pixel mask -> shapely geometry in pixel units (y up). Nested outlines become holes (even-odd)."""
    rows = mask.shape[0]
    shape = Polygon()
    for c in measure.find_contours(np.pad(mask, 2).astype(float), 0.5):
        if len(c) < 4:
            continue
        pts = np.column_stack([c[:, 1] - 2, rows - (c[:, 0] - 2)])
        poly = Polygon(pts).buffer(0)
        if not poly.is_empty:
            shape = shape.symmetric_difference(poly)
    return shape


def fit(shape, mask_shape, panel, margin, mode="contain"):
    """Scale pixel-space geometry into the panel. contain keeps proportions; stretch fills the panel."""
    rows, cols = mask_shape
    minx, miny, maxx, maxy = panel.bounds
    w, h = maxx - minx - 2 * margin, maxy - miny - 2 * margin
    sx, sy = w / cols, h / rows
    if mode == "contain":
        sx = sy = min(sx, sy)
    shape = affinity.scale(shape, sx, sy, origin=(0, 0))
    ox = minx + margin + (w - cols * sx) / 2
    oy = miny + margin + (h - rows * sy) / 2
    return affinity.translate(shape, ox, oy)


def _clean(geom, min_area):
    return unary_union([g for g in polygons(geom) if g.area >= min_area])


def art_geometry(path, panel, margin=1.0, mode="contain", threshold=128, invert=False, rotate=0,
                 crop=True, simplify=0.04, min_area=0.25, thicken=0.0, accent=None):
    """thicken (mm) widens every white line by this much so hairlines survive a 0.4 mm nozzle.

    With accent (a mask image), returns (main art, accent art): the art under the mask's white areas is split off.
    """
    masks = image_mask(path, threshold, invert, rotate, crop, accent=accent)
    mask = masks[0] if accent else masks
    art = fit(trace(mask), mask.shape, panel, margin, mode).simplify(simplify)
    if thicken > 0:
        art = art.buffer(thicken / 2, join_style=1)
    art = _clean(art.intersection(panel.buffer(-0.2)), min_area)
    if not accent:
        return art
    region = fit(trace(masks[1]), mask.shape, panel, margin, mode).buffer(0)
    return _clean(art.difference(region), min_area), _clean(art.intersection(region), min_area)


def build(path, panel, plate_t=1.0, art_h=0.8, accent=None, accent_h=None, **kw):
    """Returns plate, raised art, accent art (None without an accent mask), and the art outline."""
    plate = union(extrude(panel, 0, plate_t))
    if not accent:
        art = art_geometry(path, panel, **kw)
        return plate, union(extrude(art, plate_t, plate_t + art_h)), None, art
    art, acc = art_geometry(path, panel, accent=accent, **kw)
    top = plate_t + (accent_h if accent_h is not None else art_h)
    return plate, union(extrude(art, plate_t, plate_t + art_h)), union(extrude(acc, plate_t, top)), art
