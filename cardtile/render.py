"""Previews without a GPU: a small numpy z-buffer renderer, stills and turntable MP4s."""
import json
import os
from multiprocessing import Pool

import numpy as np
import trimesh
from PIL import Image

W, H, SS = 800, 600, 2


def rgb(hex_colour):
    h = hex_colour.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def scene_arrays(parts):
    """parts: list of (mesh, (r, g, b)) -> centred triangle array and per-triangle colours."""
    tris = np.concatenate([m.triangles for m, _ in parts])
    cols = np.concatenate([np.tile(c, (len(m.faces), 1)) for m, c in parts])
    pts = tris.reshape(-1, 3)
    return tris - (pts.max(0) + pts.min(0)) / 2, cols


def _camera(azim, elev, dist):
    a, e = np.radians(azim), np.radians(elev)
    eye = dist * np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    f = -eye / np.linalg.norm(eye)
    r = np.cross(f, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    return eye, np.stack([r, np.cross(r, f), -f])


def render(tris, cols, azim=-60, elev=35, dist=None, fov=28.0):
    w, h = W * SS, H * SS
    if dist is None:
        dist = 2.6 * np.abs(tris).max() / np.tan(np.radians(fov) / 2) * 0.55
    eye, R = _camera(azim, elev, dist)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    facing = np.einsum("ij,ij->i", n, eye - tris.mean(1)) > 0
    v, n, c = (tris[facing] - eye) @ R.T, n[facing], cols[facing]

    shade = 0.28 + 0.2 * np.clip(n @ R[2], 0, 1)
    for L, k in (([0.4, -0.5, 0.8], 0.6), ([-0.6, 0.3, 0.4], 0.25)):
        L = np.array(L) / np.linalg.norm(L)
        shade = shade + k * np.clip(n @ L, 0, 1)
    colour = np.clip(c * shade[:, None], 0, 1)

    f = 0.5 * h / np.tan(np.radians(fov) / 2)
    z = -v[..., 2]
    px, py = w / 2 + f * v[..., 0] / z, h / 2 - f * v[..., 1] / z
    yy, xx = np.mgrid[0:h, 0:w]
    img = np.empty((h, w, 3))
    img[:] = np.linspace(0.97, 0.82, h)[:, None, None]
    zbuf = np.full((h, w), np.inf)
    for i in range(len(v)):
        x0, x1 = int(max(px[i].min(), 0)), int(min(np.ceil(px[i].max()), w - 1))
        y0, y1 = int(max(py[i].min(), 0)), int(min(np.ceil(py[i].max()), h - 1))
        if x1 < x0 or y1 < y0:
            continue
        X, Y = xx[y0:y1 + 1, x0:x1 + 1] + 0.5, yy[y0:y1 + 1, x0:x1 + 1] + 0.5
        (ax, bx, cx), (ay, by, cy) = px[i], py[i]
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            continue
        l1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den
        l2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den
        l3 = 1 - l1 - l2
        inside = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        if not inside.any():
            continue
        depth = l1 * z[i, 0] + l2 * z[i, 1] + l3 * z[i, 2]
        zb = zbuf[y0:y1 + 1, x0:x1 + 1]
        win = inside & (depth < zb)
        zb[win] = depth[win]
        img[y0:y1 + 1, x0:x1 + 1][win] = colour[i]
    return np.asarray(Image.fromarray((img * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS))


_SCENE = None


def _init(scene):
    global _SCENE
    _SCENE = scene


def _frame(args):
    i, frames, dist = args
    t = i / frames
    return render(*_SCENE, azim=-90 + 360 * t, elev=38 * np.cos(2 * np.pi * t), dist=dist)


def turntable(parts, out_mp4, frames=240, fps=30, workers=None):
    import imageio.v2 as imageio
    scene = scene_arrays(parts)
    dist = 2.6 * np.abs(scene[0]).max() / np.tan(np.radians(28) / 2) * 0.55
    with Pool(workers or os.cpu_count(), initializer=_init, initargs=(scene,)) as pool:
        imgs = pool.map(_frame, [(i, frames, dist) for i in range(frames)])
    imageio.mimwrite(out_mp4, imgs, fps=fps, codec="libx264", quality=8, macro_block_size=8)


def stills(parts, prefix, views=None):
    tris, cols = scene_arrays(parts)
    views = views or {"top": (-60, 35), "bottom": (-60, -35), "topdown": (-90, 88)}
    out = []
    for name, (a, e) in views.items():
        path = f"{prefix}_{name}.png"
        Image.fromarray(render(tris, cols, a, e)).save(path)
        out.append(path)
    return out


def load_tile(tile_dir):
    with open(os.path.join(tile_dir, "tile.json")) as f:
        info = json.load(f)
    return [(trimesh.load(os.path.join(tile_dir, p["stl"])), rgb(p["colour"])) for p in info["parts"]]


def _turn_over(m, y=0.0, z=0.0):
    """Rotate 180 degrees about X, then shift by (0, y, z)."""
    T = np.diag([1.0, -1.0, -1.0, 1.0])
    T[1, 3], T[2, 3] = y, z
    m = m.copy()
    m.apply_transform(T)
    return m


def assemble_clip_box(case_dir, info, lid_tile, base_tile, case_colour):
    """Closed hinged box: the face-down lid is turned over onto the base; tiles sit on the outside faces."""
    from .builtin import base_panel_min, case_parts
    pieces = case_parts(case_dir, case_colour=case_colour)
    lid = [(m, rgb(c)) for m, _, c in pieces["lid"]]
    base = [(m, rgb(c)) for m, _, c in pieces["base"]]
    pl = info["panel"]["height"]
    px, py = info["lid_panel_min"]

    for mesh, c in load_tile(lid_tile) if lid_tile else []:
        m = _turn_over(mesh, py + pl)
        m.apply_translation([px, 0, 0])
        lid.append((m, c))
    lid_lo = np.min([m.bounds[0] for m, _, _ in pieces["lid"]], axis=0)
    lid_hi = np.max([m.bounds[1] for m, _, _ in pieces["lid"]], axis=0)
    base_top = max(m.bounds[1][2] for m, _, _ in pieces["base"])
    y, z = lid_hi[1] + lid_lo[1], lid_hi[2] + base_top
    parts = base + [(_turn_over(m, y, z), c) for m, c in lid]

    bx, by = base_panel_min(case_dir, info)
    for mesh, c in load_tile(base_tile) if base_tile else []:
        m = _turn_over(mesh, by + pl)
        m.apply_translation([bx, 0, 0])
        parts.append((m, c))
    return parts


def assemble_case(case_dir, lid_tile=None, base_tile=None, case_colour="#9e9e9e"):
    """Closed case with its tiles."""
    with open(os.path.join(case_dir, "case.json")) as f:
        info = json.load(f)
    if info.get("kind") == "clip_box":
        return assemble_clip_box(case_dir, info, lid_tile, base_tile, case_colour)
    p = info["params"]
    W, L = info["outer"]
    base, lid = trimesh.load(os.path.join(case_dir, "base.stl")), trimesh.load(os.path.join(case_dir, "lid.stl"))
    col = rgb(case_colour)
    parts = [(base, col)]

    lid_top = info["base_h"] - p["lip_h"] + p["lid_h"]
    flip = np.diag([1.0, -1.0, -1.0, 1.0])
    flip[1, 3], flip[2, 3] = L, lid_top
    lid = lid.copy()
    lid.apply_transform(flip)
    parts.append((lid, col))

    pw, pl = info["panel"]["width"], info["panel"]["height"]
    for tile, on_lid in ((lid_tile, True), (base_tile, False)):
        if not tile:
            continue
        for mesh, c in load_tile(tile):
            m = mesh.copy()
            if on_lid:
                m.apply_translation([(W - pw) / 2, (L - pl) / 2, lid_top])
            else:
                m.apply_transform(np.diag([1.0, -1.0, -1.0, 1.0]))
                m.apply_translation([(W - pw) / 2, (L + pl) / 2, 0])
            parts.append((m, c))
    return parts
