"""Draws the original pixel-art example images (released CC0, like everything in examples/images).

  controller_16x11.png   16 x 11 pixel game controller (generic, no brand), 4 colours, one pixel per block
  play_overlay.png       full-panel lettering overlay: white = raised, black = nothing
  blockquest_16x11.png   16 x 11 pixel block monster (an original design) on red, with blockquest_overlay.png
  *_accent.png           accent masks for the stencils: white = that part of the art prints in the 4th colour
"""
import os

from PIL import Image

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")

CONTROLLER_PALETTE = {
    ".": (0, 137, 123),     # teal background (textured)
    "G": (55, 71, 79),      # controller body charcoal
    "W": (250, 250, 250),   # d-pad white
    "R": (229, 57, 53),     # buttons red
}

CONTROLLER = [
    "................",
    ".GGGGGGGGGGGGGG.",
    ".GGWGGGGGGGGRGG.",
    ".GWWWGGGGGGRGRG.",
    ".GGWGGGGGGGGRGG.",
    ".GGGGG....GGGGG.",
    "................",
    "................",
    "................",
    "................",
    "................",
]

BLOCKQUEST_PALETTE = {
    ".": (229, 57, 53),     # red background (textured), same colour as the box
    "B": (26, 26, 26),      # monster outline black (sunken)
    "Y": (255, 202, 40),    # eyes yellow
    "W": (250, 250, 250),   # fangs white
}

BLOCKQUEST = [              # an original pixel monster: angry brows, yellow eyes, fangs
    "................",
    "................",
    ".BB....BB.......",
    "..BB..BB........",
    "..YB..BY........",
    "..YY..YY........",
    "................",
    ".BBBBBBBB.......",
    ".BWBWWBWB.......",
    "..BBBBBB........",
    "................",
]

FONT = {
    "P": ["XXXX.", "X...X", "X...X", "XXXX.", "X....", "X....", "X...."],
    "L": ["X....", "X....", "X....", "X....", "X....", "X....", "XXXXX"],
    "A": [".XXX.", "X...X", "X...X", "XXXXX", "X...X", "X...X", "X...X"],
    "Y": ["X...X", "X...X", ".X.X.", "..X..", "..X..", "..X..", "..X.."],
    "B": ["XXXX.", "X...X", "X...X", "XXXX.", "X...X", "X...X", "XXXX."],
    "O": [".XXX.", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX."],
    "C": [".XXXX", "X....", "X....", "X....", "X....", "X....", ".XXXX"],
    "K": ["X...X", "X..X.", "X.X..", "XX...", "X.X..", "X..X.", "X...X"],
    "Q": [".XXX.", "X...X", "X...X", "X...X", "X.X.X", "X..X.", ".XX.X"],
    "U": ["X...X", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX."],
    "E": ["XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "XXXXX"],
    "S": [".XXXX", "X....", "X....", ".XXX.", "....X", "....X", "XXXX."],
    "T": ["XXXXX", "..X..", "..X..", "..X..", "..X..", "..X..", "..X.."],
    "R": ["XXXX.", "X...X", "X...X", "XXXX.", "X.X..", "X..X.", "X...X"],
    "D": ["XXXX.", "X...X", "X...X", "X...X", "X...X", "X...X", "XXXX."],
}


def pixel_image(rows, palette, name):
    img = Image.new("RGB", (len(rows[0]), len(rows)))
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            img.putpixel((c, r), palette[ch])
    img.save(os.path.join(HERE, f"{name}.png"))
    img.resize((img.width * 32, img.height * 32), Image.NEAREST).save(os.path.join(HERE, f"{name}_preview.png"))


def overlay(lines, name, panel_mm=(92.0, 61.0), px_per_mm=10):
    """Lettering laid out at real size on a canvas the same shape as the tile panel.

    lines: [(text, letter pixel size in mm, (centre x, centre y) in mm from the panel's bottom-left)]
    """
    w, h = int(panel_mm[0] * px_per_mm), int(panel_mm[1] * px_per_mm)
    img = Image.new("L", (w, h), 0)
    grow = 1.0                       # squares overlap slightly so diagonal pixels join
    for text, letter_px_mm, centre_mm in lines:
        step = letter_px_mm * px_per_mm
        width = (len(text) * 6 - 1) * step
        x0 = centre_mm[0] * px_per_mm - width / 2
        y0 = h - centre_mm[1] * px_per_mm - 3.5 * step
        for i, ch in enumerate(text):
            for r, row in enumerate(FONT[ch]):
                for c, v in enumerate(row):
                    if v == "X":
                        x = x0 + (i * 6 + c) * step
                        y = y0 + r * step
                        for yy in range(int(y - grow), int(y + step + grow)):
                            for xx in range(int(x - grow), int(x + step + grow)):
                                if 0 <= xx < w and 0 <= yy < h:
                                    img.putpixel((xx, yy), 255)
    img.save(os.path.join(HERE, f"{name}.png"))


# Accent masks: white = the art there takes the 4th colour. Shapes are in 768 x 1024 units, scaled to the image.
ACCENTS = {
    "king_card": [("rect", (262, 45, 500, 172)), ("rect", (265, 830, 505, 962))],           # both crowns
    "basketball_player": [("circle", (448, 160, 52)), ("rect", (465, 218, 628, 372))],     # ball, hoop and net
    "action_figure": [("poly", [(200, 455), (250, 430), (262, 470), (258, 560), (235, 668),
                                (112, 668), (112, 630)])],                                  # cape
    "gsp_dog": [("thin", (550, 10, 2500))],                                                # grass
}


def accent_mask(name, shapes):
    """Draw an accent mask the same size as examples/images/<name>_stencil.jpg."""
    import numpy as np
    from PIL import ImageDraw
    from skimage import measure, morphology

    def _largest(mask):
        labels = measure.label(mask)
        return max(measure.regionprops(labels), key=lambda r: r.area_bbox).label

    art = Image.open(os.path.join(HERE, f"{name}_stencil.jpg")).convert("L")
    sx, sy = art.width / 768, art.height / 1024
    img = Image.new("L", art.size, 0)
    draw = ImageDraw.Draw(img)
    for kind, s in shapes:
        if kind == "rect":
            draw.rectangle([s[0] * sx, s[1] * sy, s[2] * sx, s[3] * sy], fill=255)
        elif kind == "circle":
            draw.ellipse([(s[0] - s[2]) * sx, (s[1] - s[2]) * sy, (s[0] + s[2]) * sx, (s[1] + s[2]) * sy], fill=255)
        elif kind == "poly":
            draw.polygon([(x * sx, y * sy) for x, y in s], fill=255)
        elif kind == "thin":
            # thin white strokes (grass blades) below y0, but not the main subject: the thick shapes (wider than
            # 2r px) bigger than min_px, such as the dog's body and legs. Small thick clumps of grass still count.
            y0, r, min_px = s
            white = np.asarray(art) > 128
            opened = measure.label(morphology.opening(white, morphology.disk(r)))
            thick = np.isin(opened, [p.label for p in measure.regionprops(opened) if p.area > min_px])
            thick = morphology.dilation(thick, morphology.disk(6))
            rows = np.arange(art.height)[:, None]
            frame = morphology.dilation(measure.label(white) == _largest(white), morphology.disk(2))
            keep = white & ~frame & ~thick & (rows > y0 * sy)
            img = Image.fromarray(np.maximum(np.asarray(img), keep.astype(np.uint8) * 255))
            draw = ImageDraw.Draw(img)
    img.save(os.path.join(HERE, f"{name}_accent.png"))


if __name__ == "__main__":
    os.makedirs(HERE, exist_ok=True)
    pixel_image(CONTROLLER, CONTROLLER_PALETTE, "controller_16x11")
    overlay([("PLAY", 2.6, (46.0, 14.0))], "play_overlay")
    pixel_image(BLOCKQUEST, BLOCKQUEST_PALETTE, "blockquest_16x11")
    overlay([("BLOCKQUEST", 1.45, (46.0, 55.0)), ("CARDS", 1.2, (72.0, 27.0))], "blockquest_overlay")
    for name, shapes in ACCENTS.items():
        accent_mask(name, shapes)
    print("wrote", sorted(os.listdir(HERE)))
