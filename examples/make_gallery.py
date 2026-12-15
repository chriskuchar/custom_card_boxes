"""README gallery: contact sheets of the tiles and cases, and looping GIFs from the turntable MP4s."""
import os
import sys

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
PREVIEWS = os.path.join(OUT, "previews")


def content_box(im, pad=12):
    """Bounding box of everything that isn't the render's plain gradient background."""
    a = np.asarray(im.convert("RGB")).astype(int)
    rows, cols = np.where(np.abs(a - a[:, :1]).sum(2) > 24)
    return (max(cols.min() - pad, 0), max(rows.min() - pad, 0),
            min(cols.max() + pad, im.width), min(rows.max() + pad, im.height))


def sheet(paths, cols, out):
    ims = [Image.open(p).convert("RGB") for p in paths]
    boxes = [content_box(im) for im in ims]
    w = max(b[2] - b[0] for b in boxes)
    h = max(b[3] - b[1] for b in boxes)
    rows = (len(ims) + cols - 1) // cols
    canvas = Image.new("RGB", (w * cols, h * rows), "white")
    for i, (im, b) in enumerate(zip(ims, boxes)):
        cx, cy = (b[0] + b[2]) // 2, (b[1] + b[3]) // 2
        canvas.paste(im.crop((cx - w // 2, cy - h // 2, cx - w // 2 + w, cy - h // 2 + h)),
                     ((i % cols) * w, (i // cols) * h))
    canvas.save(out)


def with_blockquest_single(names):
    """BLOCKQUEST is shown twice: one colour, then the same blocks in the tile's four colours."""
    out = []
    for n in names:
        if n == "blockquest":
            out.append("blockquest_single")
        out.append(n)
    return out


def sheets(names):
    sheet([os.path.join(PREVIEWS, f"{n}_tile_topdown.png") for n in names], 4, os.path.join(OUT, "tiles_sheet.png"))
    cases = with_blockquest_single(names)
    sheet([os.path.join(PREVIEWS, f"{n}_case_top.png") for n in cases], 4, os.path.join(OUT, "cases_sheet.png"))
    builtin = [os.path.join(PREVIEWS, f"{n}_builtin_top.png") for n in with_blockquest_single(names)]
    if all(os.path.exists(p) for p in builtin):
        sheet(builtin, 4, os.path.join(OUT, "builtin_sheet.png"))


def gifs(names, every=4, size=(300, 270)):
    import imageio.v2 as imageio
    for n in names:
        mp4 = os.path.join(PREVIEWS, f"{n}_case.mp4")
        if not os.path.exists(mp4):
            continue
        frames = [Image.fromarray(f).crop((100, 30, 700, 570)).resize(size, Image.LANCZOS)
                  for i, f in enumerate(imageio.get_reader(mp4)) if i % every == 0]
        frames = [f.convert("P", palette=Image.Palette.ADAPTIVE, colors=96) for f in frames]
        frames[0].save(os.path.join(PREVIEWS, f"{n}_case.gif"), save_all=True, append_images=frames[1:],
                       duration=133, loop=0, optimize=True, disposal=2)


if __name__ == "__main__":
    names = sys.argv[1:]
    sheets(names)
    gifs(with_blockquest_single(names))
    print("gallery updated")
