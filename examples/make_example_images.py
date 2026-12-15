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


def coloured_squares(rows, palette, name, seed=4):
    """The same picture, with every background square one of the four colours. The monster squares stay."""
    import random
    rng = random.Random(seed)
    shades = [".", "B", "Y", "W"]
    img = Image.new("RGB", (len(rows[0]), len(rows)))
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch == ".":
                ch = rng.choices(shades, weights=[5, 2, 2, 1])[0]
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


# Logos for two made-up card games, drawn at the clip box's 92 x 61 mm panel size (white = raised art).
# Each writes <name>_stencil.png and <name>_accent.png; the accent mask is white where the art takes the 4th colour.
LOGO_PX = 20                                         # pixels per mm
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_CHALK = "/usr/share/fonts/truetype/tlwg/Purisa-Bold.ttf"


def _canvas():
    return Image.new("L", (92 * LOGO_PX, 61 * LOGO_PX), 0)


def _mm(*v):
    return [x * LOGO_PX for x in v]


def _text_layer(text, font_path, height_mm, centre_mm, angle=0.0):
    """Text as its own layer, scaled to a cap height, rotated about its centre."""
    from PIL import ImageDraw, ImageFont
    font = ImageFont.truetype(font_path, int(height_mm * LOGO_PX * 1.35))
    l, t, r, b = font.getbbox(text)
    layer = Image.new("L", (r - l + 40, b - t + 40), 0)
    ImageDraw.Draw(layer).text((20 - l, 20 - t), text, fill=255, font=font)
    layer = layer.rotate(angle, resample=Image.BICUBIC, expand=True)
    out = _canvas()
    out.paste(layer, (int(centre_mm[0] * LOGO_PX - layer.width / 2), int(centre_mm[1] * LOGO_PX - layer.height / 2)))
    return out.point(lambda v: 255 if v > 128 else 0)


def _star(cx, cy, r_out, r_in, points, turn=0.0):
    import math
    pts = []
    for k in range(points * 2):
        r = r_out if k % 2 == 0 else r_in
        a = math.pi * k / points + turn
        pts.append(((cx + r * math.cos(a)) * LOGO_PX, (cy + r * math.sin(a)) * LOGO_PX))
    return pts


def _card(img, centre, angle, label):
    """A small playing card: plate-coloured face hides anything behind it, white outline, big label."""
    from PIL import ImageDraw, ImageFont
    w, h = 14 * LOGO_PX, 21 * LOGO_PX
    card = Image.new("L", (w + 40, h + 40), 0)
    face = Image.new("L", card.size, 0)
    d, f = ImageDraw.Draw(card), ImageDraw.Draw(face)
    d.rounded_rectangle([20, 20, 20 + w, 20 + h], radius=2.2 * LOGO_PX, outline=255, width=int(1.0 * LOGO_PX))
    f.rounded_rectangle([20, 20, 20 + w, 20 + h], radius=2.2 * LOGO_PX, fill=255)
    font = ImageFont.truetype(FONT_BOLD, int(11 * LOGO_PX * 1.35))
    l, t, r, b = font.getbbox(label)
    d.text((20 + (w - (r - l)) / 2 - l, 20 + (h - (b - t)) / 2 - t), label, fill=255, font=font)
    card, face = (c.rotate(angle, resample=Image.BICUBIC, expand=True) for c in (card, face))
    pos = (int(centre[0] * LOGO_PX - card.width / 2), int(centre[1] * LOGO_PX - card.height / 2))
    img.paste(0, pos, face.point(lambda v: 255 if v > 128 else 0))
    img.paste(255, pos, card.point(lambda v: 255 if v > 128 else 0))


def _border(draw):
    draw.rounded_rectangle(_mm(1.6, 1.6, 90.4, 59.4), radius=2.4 * LOGO_PX, outline=255, width=int(1.1 * LOGO_PX))


def _save_logo(name, art, accent):
    art.save(os.path.join(HERE, f"{name}_stencil.png"))
    accent.save(os.path.join(HERE, f"{name}_accent.png"))


def dos_logo():
    """DOS: an orange starburst with a tilted white DOS punched out of it, and a fan of two cards."""
    import numpy as np
    from PIL import ImageChops, ImageDraw, ImageFilter
    art = _canvas()
    _border(ImageDraw.Draw(art))
    burst = _canvas()
    ImageDraw.Draw(burst).polygon(_star(61, 30.5, 25.5, 19.5, 16, 0.1), fill=255)
    letters = _text_layer("DOS", FONT_BOLD, 14, (61, 30.5), angle=8)
    gap = letters.filter(ImageFilter.MaxFilter(2 * int(1.1 * LOGO_PX) + 1))
    accent = ImageChops.subtract(burst, gap)
    art = ImageChops.lighter(art, ImageChops.lighter(accent, letters))
    _card(art, (13.5, 31), 14, "2")
    _card(art, (22.5, 30), -8, "2")
    accent = Image.fromarray(np.minimum(np.asarray(accent), np.asarray(art)))
    _save_logo("dos", art, accent)


def hopscotch_logo():
    """HOPSCOTCH-BO: a chalk hopscotch court numbered 1-8, a pink stone, a hopping stick figure, chalk title."""
    from PIL import ImageChops, ImageDraw, ImageFont
    art = _canvas()
    d = ImageDraw.Draw(art)
    _border(d)
    line = int(0.9 * LOGO_PX)
    font = ImageFont.truetype(FONT_BOLD, int(4.4 * LOGO_PX * 1.35))
    s, x0, yc = 10.0, 5.0, 40.0                     # square size, court start, court centre line (mm)
    cells = [(0, 0, "1"), (1, 0, "2"), (2, 0, "3"), (3, -0.5, "4"), (3, 0.5, "5"), (4, 0, "6"),
             (5, -0.5, "7"), (5, 0.5, "8")]
    for col, row, label in cells:
        x, y = x0 + col * s, yc + row * s - s / 2
        d.rectangle(_mm(x, y, x + s, y + s), outline=255, width=line)
        l, t, r, b = font.getbbox(label)
        d.text(((x + s / 2) * LOGO_PX - (r - l) / 2 - l, (y + s / 2) * LOGO_PX - (b - t) / 2 - t), label,
               fill=255, font=font)
    hx = x0 + 6 * s                                 # "home": a half circle at the end of the court
    d.arc(_mm(hx - s, yc - s, hx + s, yc + s), start=-90, end=90, fill=255, width=line)
    accent = _canvas()
    a = ImageDraw.Draw(accent)
    a.ellipse(_mm(x0 + 2 * s + 7.0, yc + 2.0, x0 + 2 * s + 9.3, yc + 4.3), fill=255)     # the stone, on 3
    title = _text_layer("HOPSCOTCH-BO", FONT_CHALK, 5.8, (46, 13), angle=2)
    accent = ImageChops.lighter(accent, title)
    # hopping stick figure, one leg up, arms out
    fx, fy = 82.0, 33.0
    d.ellipse(_mm(fx - 2.6, fy - 9.6, fx + 2.6, fy - 4.4), outline=255, width=line)
    for seg in [((fx, fy - 4.4), (fx, fy + 4)), ((fx, fy - 2), (fx - 4.5, fy - 5)), ((fx, fy - 2), (fx + 4.5, fy - 4)),
                ((fx, fy + 4), (fx - 1.5, fy + 11)), ((fx, fy + 4), (fx + 4, fy + 6.5)),
                ((fx + 4, fy + 6.5), (fx + 2.5, fy + 9.5))]:
        d.line(_mm(*seg[0], *seg[1]), fill=255, width=line)
    art = ImageChops.lighter(art, accent)
    _save_logo("hopscotch_bo", art, accent)


if __name__ == "__main__":
    os.makedirs(HERE, exist_ok=True)
    pixel_image(CONTROLLER, CONTROLLER_PALETTE, "controller_16x11")
    overlay([("PLAY", 2.6, (46.0, 14.0))], "play_overlay")
    pixel_image(BLOCKQUEST, BLOCKQUEST_PALETTE, "blockquest_16x11")
    coloured_squares(BLOCKQUEST, BLOCKQUEST_PALETTE, "blockquest_16x11_colours")
    overlay([("BLOCKQUEST", 1.45, (46.0, 55.0)), ("CARDS", 1.2, (72.0, 27.0))], "blockquest_overlay")
    for name, shapes in ACCENTS.items():
        accent_mask(name, shapes)
    dos_logo()
    hopscotch_logo()
    print("wrote", sorted(os.listdir(HERE)))
